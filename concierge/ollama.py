"""A small client for the local Ollama server, which runs the models."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import requests
from urllib3.exceptions import ReadTimeoutError

# 127.0.0.1, not "localhost": on Windows "localhost" can resolve to the IPv6
# address first, which Ollama does not listen on, and every call then waits
# about two seconds for the fallback.
DEFAULT_URL = "http://127.0.0.1:11434"
DOWNLOAD_PAGE = "https://ollama.com/download"
UNREACHABLE = "I can't reach Ollama, the program that runs my model. Open the Ollama app, or restart me."
# What a reply that is not the form asked for says, wherever it is shown, the chat included (R1,
# the user's answer of 6 December 2026): it used to be "The model did not return valid JSON: "
# and the reply's first 200 characters, braces and all.
BROKEN_FORM = "The model's reply came back broken, not in the form I asked for, so I couldn't use it. Try again."
# A line of Ollama's stream that is not JSON. It used to escape as a JSONDecodeError.
UNREADABLE_LINE = "Ollama sent part of its reply in a form I couldn't read."
# Kept with the error when a chat's stream ends with no last line from Ollama.
STOPPED_EARLY = "The reply stopped before Ollama said it was done."

# What kind of trouble an OllamaError is, so the task runtime can say it in its own plain words.
# Its message stays what it was for every kind but a broken form: the chat shows the message.
UNREACHED = "unreachable"   # Ollama can't be reached, or no kind was given
SLOW = "slow"               # Ollama took too long to answer, or stalled in the middle of one
MODEL_ERROR = "model_error"  # Ollama reported an error of its own, or sent a line that is not JSON
MALFORMED = "malformed"     # a form's reply that is not JSON
DETAIL_CHARS = 2000         # how much of Ollama's own text, or of an unreadable line, is kept


class OllamaError(RuntimeError):
    """Something went wrong talking to Ollama. `kind` says what (above); `detail` keeps
    Ollama's own text where it gave one; for a broken form, `content` is the whole reply,
    `reason` Ollama's `done_reason` and `tokens` what it read and wrote."""

    def __init__(self, message: str = "", kind: str = UNREACHED, *, detail: str = "", content: str = "",
                 reason: str = "", tokens: tuple[int, int] = (0, 0)):
        super().__init__(message)
        self.kind, self.detail, self.content, self.reason, self.tokens = kind, detail, content, reason, tuple(tokens)


def _read_timeout(exc: requests.RequestException) -> bool:
    """Whether Ollama stalled. Before its first byte requests raises ReadTimeout; in the middle
    of a stream it raises a ConnectionError whose first argument (and context, never its cause:
    it is raised without `from`) is urllib3's ReadTimeoutError. ConnectTimeout is a Timeout too,
    and is Ollama not being reached."""
    if isinstance(exc, requests.ConnectTimeout):
        return False
    if isinstance(exc, requests.ReadTimeout):
        return True
    return isinstance(exc, requests.ConnectionError) and (
        bool(exc.args) and isinstance(exc.args[0], ReadTimeoutError) or isinstance(exc.__context__, ReadTimeoutError))


def _unreached(exc: requests.RequestException) -> OllamaError:
    # The message is the same either way, as the chat shows it; the kind tells them apart.
    return OllamaError(UNREACHABLE, SLOW if _read_timeout(exc) else UNREACHED)


def _whole(done: bool) -> None:
    """A chat's stream that ended with no last line from Ollama (`done`) ended part-way: Ollama
    went away, or something between the two closed it cleanly. Taken as it stood, its words were
    a whole answer, called finished (the review of 6 Dec 2026). A reader that closes the stream
    early, as a page's note does once it has its lines, never reaches this."""
    if not done:
        raise OllamaError(UNREACHABLE, UNREACHED, detail=STOPPED_EARLY)


def _normalize_url(host: str) -> str:
    """Turn an OLLAMA_HOST value such as "0.0.0.0" or "localhost:11434" into a URL."""
    if not host.startswith("http"):
        host = f"http://{host}"
    scheme, rest = host.split("://", 1)
    rest = rest.rstrip("/")
    for name in ("0.0.0.0", "localhost"):
        if rest == name or rest.startswith(f"{name}:"):
            rest = "127.0.0.1" + rest[len(name):]
    if ":" not in rest:
        rest += ":11434"
    return f"{scheme}://{rest}"


class Ollama:
    def __init__(self, base_url: str | None = None):
        self.base_url = _normalize_url(base_url or os.environ.get("OLLAMA_HOST") or DEFAULT_URL)
        # When each model was last asked something, by its name without the tag: Noir's own
        # model is let go from the graphics memory once it has sat unused a while (noir.py).
        self.used: dict[str, float] = {}

    def _use(self, model: str) -> None:
        self.used[model.split(":")[0]] = time.time()

    # ------------------------------------------------------------ server

    def is_running(self) -> bool:
        try:
            return requests.get(f"{self.base_url}/api/version", timeout=2).ok
        except requests.RequestException:
            return False

    def version(self) -> str:
        return self._get("/api/version")["version"]

    @staticmethod
    def find_program() -> str:
        """Ollama's own program: on the PATH, or where its installer puts it. An app
        started from the Start menu or Finder keeps the PATH it was born with, so an
        Ollama installed a minute ago is looked for by name too."""
        found = shutil.which("ollama")
        if found:
            return found
        home = Path.home()
        if sys.platform == "win32":
            places = [Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local")) / "Programs/Ollama/ollama.exe"]
        elif sys.platform == "darwin":
            places = [Path("/Applications/Ollama.app/Contents/Resources/ollama"),
                      home / "Applications/Ollama.app/Contents/Resources/ollama", Path("/usr/local/bin/ollama")]
        else:
            places = [Path("/usr/local/bin/ollama"), Path("/usr/bin/ollama")]
        return next((str(place) for place in places if place.is_file()), "")

    @classmethod
    def is_installed(cls) -> bool:
        return bool(cls.find_program())

    def start(self) -> None:
        """Start Ollama without waiting: its own app where there is one (it sits by the
        clock and starts with the computer), else `ollama serve` quietly in the background."""
        program = self.find_program()
        if not program:
            raise OllamaError(
                f"Ollama is not installed. Download it from {DOWNLOAD_PAGE}, "
                "install it, and run this again."
            )
        quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
        app = Path(program).with_name("ollama app.exe")
        if sys.platform == "win32" and app.is_file():
            subprocess.Popen([str(app)], creationflags=subprocess.CREATE_NO_WINDOW, **quiet)
            return
        bundle = Path(program).parents[2] if len(Path(program).parents) > 2 else None
        if sys.platform == "darwin" and bundle is not None and bundle.suffix == ".app":
            subprocess.Popen(["open", str(bundle)], **quiet)
            return
        flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        subprocess.Popen([program, "serve"], creationflags=flags, start_new_session=sys.platform != "win32", **quiet)

    def ensure_running(self, wait_seconds: float = 20) -> None:
        """Start Ollama in the background if it is installed but stopped, and wait for it."""
        if self.is_running():
            return
        self.start()
        deadline = time.monotonic() + wait_seconds
        while time.monotonic() < deadline:
            if self.is_running():
                return
            time.sleep(0.5)
        raise OllamaError("Ollama is installed but did not start. Open the Ollama app and try again.")

    # ------------------------------------------------------------ models

    def list_models(self) -> list[str]:
        return [m["name"] for m in self._get("/api/tags").get("models", [])]

    def models(self) -> list[dict]:
        """Every installed model, with its size on disk and details."""
        return self._get("/api/tags").get("models", [])

    def delete(self, name: str) -> None:
        try:
            # Ollama answers a delete with nothing in it: read as JSON, that failed, and a
            # model that had just been deleted was reported as "I can't reach Ollama".
            self._check(requests.delete(f"{self.base_url}/api/delete", json={"model": name}, timeout=30), read_body=False)
        except requests.RequestException as exc:
            raise _unreached(exc) from exc

    def has_model(self, name: str) -> bool:
        wanted = name if ":" in name else f"{name}:latest"
        return wanted in self.list_models()

    def show(self, name: str) -> dict:
        return self._post("/api/show", {"model": name})

    def capabilities(self, name: str) -> list[str]:
        return self.show(name).get("capabilities", [])

    def pull(self, tag: str, on_progress: Callable[[str, int, int], None] | None = None) -> None:
        """Download a model. on_progress(status, completed bytes, total bytes)."""
        for event in self._stream("/api/pull", {"model": tag}):
            if on_progress:
                on_progress(event.get("status", ""), event.get("completed", 0), event.get("total", 0))

    def create(self, name: str, base: str, system: str, parameters: dict | None = None) -> None:
        """Create a named model from a base model with its own system prompt."""
        body = {"model": name, "from": base, "system": system}
        if parameters:
            body["parameters"] = parameters
        for _ in self._stream("/api/create", body):
            pass

    def loaded(self) -> list[dict]:
        """Models in memory right now, with Ollama's own size figures."""
        return self._get("/api/ps").get("models", [])

    def refresh(self, name: str, keep_alive: str) -> None:
        """Restart a loaded model's unload timer. Loads it if it is not loaded."""
        self._post("/api/generate", {"model": name, "keep_alive": keep_alive, "stream": False})

    def unload(self, name: str) -> None:
        # Short timeout: this also runs while Windows is closing the window,
        # which allows a handler only about five seconds.
        self._check(
            requests.post(
                f"{self.base_url}/api/generate", json={"model": name, "keep_alive": 0}, timeout=4
            )
        )

    # -------------------------------------------------------------- chat

    def chat_parts(
        self,
        model: str,
        messages: list[dict],
        think: bool | None = None,
        options: dict | None = None,
        keep_alive: str | None = None,
    ) -> Iterator[tuple[str, str]]:
        """Stream ("thought", text) pieces of the model's thinking, then
        ("text", text) pieces of its reply. Thoughts only come with think=True
        on a model that can think."""
        body = {"model": model, "messages": messages}
        if keep_alive is not None:
            body["keep_alive"] = keep_alive
        if think is not None:
            body["think"] = think
        if options:
            body["options"] = options
        self.last_tokens, self.last_reason = (0, 0), ""
        self._use(model)
        done = False
        for event in self._stream("/api/chat", body, timeout=600):
            self._count(event)
            done = done or bool(event.get("done"))
            message = event.get("message", {})
            if message.get("thinking"):
                yield "thought", message["thinking"]
            if message.get("content"):
                yield "text", message["content"]
        _whole(done)

    def chat(
        self,
        model: str,
        messages: list[dict],
        think: bool | None = None,
        options: dict | None = None,
        keep_alive: str | None = None,
    ) -> Iterator[str]:
        """Stream the reply's text as it is generated.

        keep_alive is how long the model stays loaded after this reply, such
        as "10m"; None leaves Ollama's default of five minutes.
        """
        body = {"model": model, "messages": messages}
        if keep_alive is not None:
            body["keep_alive"] = keep_alive
        if think is not None:
            body["think"] = think
        if options:
            body["options"] = options
        self.last_tokens, self.last_reason = (0, 0), ""
        self._use(model)
        done = False
        for event in self._stream("/api/chat", body, timeout=300):
            self._count(event)
            done = done or bool(event.get("done"))
            text = event.get("message", {}).get("content", "")
            if text:
                yield text
        _whole(done)

    # Tokens the last chat() or chat_parts() read and wrote, from Ollama's own count in
    # its last piece. For "tokens saved" under answers written on this computer.
    last_tokens: tuple[int, int] = (0, 0)
    # Why the last reply ended, in Ollama's own word: "length" when it ran out of room or
    # reached the most it may write, "stop" when the model was done. A reply that ended for
    # length used to be handed on like any other (three answers of the baseline of 5 Dec 2026).
    last_reason: str = ""
    # The whole text the last chat_json() was given, kept whole when it is not JSON too. The
    # error says only its first 200 characters; the evaluations' recorders keep all of it.
    # Nothing in the engine reads it.
    last_content: str = ""

    def _count(self, event: dict) -> None:
        if event.get("done"):
            self.last_tokens = (event.get("prompt_eval_count") or 0, event.get("eval_count") or 0)
            self.last_reason = str(event.get("done_reason") or "")

    def chat_json(
        self,
        model: str,
        messages: list[dict],
        schema: dict,
        think: bool | None = None,
        keep_alive: str | None = None,
        options: dict | None = None,
    ) -> dict:
        """One reply forced into a JSON schema. options: Ollama's, such as a bigger
        num_ctx for a picture.

        Ollama constrains the model's output to the schema, so an "enum" field
        can only ever hold one of the listed values. This is how code, not the
        model, decides what the possible answers are.
        """
        body = {"model": model, "messages": messages, "format": schema, "stream": False,
                "options": {"temperature": 0, **(options or {})}}
        if think is not None:
            body["think"] = think
        if keep_alive is not None:
            body["keep_alive"] = keep_alive
        # Cleared first, as chat() clears them: a form that never reached Ollama must not carry
        # the call before's count.
        self.last_tokens, self.last_reason, self.last_content = (0, 0), "", ""
        self._use(model)
        reply = self._post("/api/chat", body)
        # Counted like a streamed answer, so a form its model fills (a research plan)
        # shows up in the tokens a job used.
        self.last_tokens = (reply.get("prompt_eval_count") or 0, reply.get("eval_count") or 0)
        self.last_reason = str(reply.get("done_reason") or "")
        content = reply["message"]["content"]
        self.last_content = content
        try:
            return json.loads(content)
        except ValueError as exc:
            # Raised from the ValueError: folderwatch tells a bad reply from a missing model by it.
            raise OllamaError(BROKEN_FORM, MALFORMED, content=content, reason=self.last_reason,
                              tokens=self.last_tokens) from exc

    # --------------------------------------------------------- transport

    # Ollama can stop at any time (closed from the tray, or still starting). That is
    # an OllamaError like any other, so every window shows it in plain words
    # instead of failing on a connection error it doesn't know.

    def _get(self, path: str) -> dict:
        try:
            return self._check(requests.get(f"{self.base_url}{path}", timeout=10))
        except requests.RequestException as exc:
            raise _unreached(exc) from exc

    def _post(self, path: str, body: dict) -> dict:
        try:
            return self._check(requests.post(f"{self.base_url}{path}", json=body, timeout=120))
        except requests.RequestException as exc:
            raise _unreached(exc) from exc

    def _stream(self, path: str, body: dict, timeout: float = 60) -> Iterator[dict]:
        try:
            with requests.post(f"{self.base_url}{path}", json=body, stream=True, timeout=timeout) as resp:
                self._check(resp, read_body=False)
                for line in resp.iter_lines():
                    if not line:
                        continue
                    try:
                        event = json.loads(line)
                    except ValueError as exc:
                        raise OllamaError(UNREADABLE_LINE, MODEL_ERROR,
                                          detail=(line.decode("utf-8", "replace") if isinstance(line, bytes) else str(line))[:DETAIL_CHARS]) from exc
                    if "error" in event:
                        raise OllamaError(event["error"], MODEL_ERROR, detail=str(event["error"])[:DETAIL_CHARS])
                    yield event
        except requests.RequestException as exc:
            raise _unreached(exc) from exc

    @staticmethod
    def _check(resp: requests.Response, read_body: bool = True) -> dict:
        if not resp.ok:
            try:
                message = resp.json().get("error", resp.text)
            except ValueError:
                message = resp.text
            raise OllamaError(f"Ollama {resp.status_code}: {message}", MODEL_ERROR, detail=str(message)[:DETAIL_CHARS])
        return resp.json() if read_body else {}
