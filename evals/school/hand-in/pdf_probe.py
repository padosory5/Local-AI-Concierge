"""Can a checked draft be made into a file to hand in with nothing new installed? (25 December 2026, before "Hand it in" is designed.)

A made-up draft with formulas is written as a page, drawn by the maths library the app ships, and printed to a PDF by the browser that is
already on the computer: no window, a throwaway profile, no way to any site. Then Noir's own PDF reader (connections/paper.py) reads it back:
is each question there under its number, on a page of its own (Gradescope asks a student which page holds which question)?

    python evals/school/hand-in/pdf_probe.py     # a few seconds; writes pdf_probe.json, made-<browser>.pdf and page-1.png beside itself"""
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT, HERE = Path(__file__).resolve().parents[3], Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
KATEX = ROOT / "concierge/ui/workspace/web/vendor/katex"
BROWSERS = {"edge": ("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", "C:/Program Files/Microsoft/Edge/Application/msedge.exe"),
            "chrome": ("C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe")}
DRAFT = [("1", "Equalising storage covers the hours when demand is higher than what the plant sends. Fire storage holds a flow for its duration. Emergency storage is for when the supply is cut off."),
         ("2", "Peak-day demand:\n\n$$1.5 \\times 15{,}000 = 22{,}500\\ \\mathrm{m^3}$$\n\nEqualising storage is 22% of it, $0.22 \\times 22{,}500 = 4{,}950\\ \\mathrm{m^3}$."),
         ("3", "With $\\frac{V_1}{V_2} = \\frac{1.8}{1.5}$ their tank is too big by $5{,}940 - 4{,}950 = 990\\ \\mathrm{m^3}$. The < and & signs stay as typed.")]


def page(title: str, course: str) -> str:
    def said(text):
        pieces = re.split(r"(\$\$.+?\$\$|\$.+?\$)", text, flags=re.S)
        return "".join(f'<span class="m" data-block="{int(one.startswith("$$"))}">{html.escape(one.strip("$"))}</span>' if one.startswith("$") else html.escape(one).replace("\n\n", "<br><br>") for one in pieces)
    parts = "".join(f"<section><h2>Question {label}</h2><p>{said(text)}</p></section>" for label, text in DRAFT)
    base = KATEX.as_uri()
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title><link rel="stylesheet" href="{base}/katex.min.css">
<style>@page {{ size: Letter; margin: 25mm 22mm; }} body {{ font: 12pt/1.6 Georgia, serif; }} h1 {{ font-size: 17pt; margin: 0 0 2mm; }} h2 {{ font-size: 12.5pt; }} section + section {{ break-before: page; }}</style></head>
<body><h1>{html.escape(title)}</h1><div>{html.escape(course)}</div>{parts}<script src="{base}/katex.min.js"></script>
<script>for (const one of document.querySelectorAll(".m")) katex.render(one.textContent, one, {{ displayMode: one.dataset.block === "1", throwOnError: false, trust: false }});</script></body></html>"""


def main() -> None:
    from concierge.connections import paper

    said = {}
    for name, places in BROWSERS.items():
        exe = next((one for one in places if Path(one).is_file()), "")
        if not exe:
            said[name] = "not installed"
            continue
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            source, made = Path(folder) / "draft.html", Path(folder) / "made.pdf"
            source.write_text(page("Problem set 5", "CIVE 310"), encoding="utf-8")
            began = time.monotonic()
            subprocess.run([exe, "--headless=new", "--disable-gpu", f"--user-data-dir={Path(folder) / 'profile'}", "--no-first-run", "--host-resolver-rules=MAP * ~NOTFOUND",
                            "--allow-file-access-from-files", "--no-pdf-header-footer", f"--print-to-pdf={made}", source.as_uri()], capture_output=True, timeout=60, check=False)
            took = round(time.monotonic() - began, 1)
            if not made.is_file():
                said[name] = {"seconds": took, "made": False}
                continue
            shutil.copy(made, HERE / f"made-{name}.pdf")
            read = paper.read(made)
            said[name] = {"seconds": took, "made": True, "bytes": made.stat().st_size, "pages": read["pages"], "questions": [(one["label"], one["from"][0] if isinstance(one["from"], (list, tuple)) else one["from"]) for one in read["questions"]],
                          "words": read["text"][:400]}
    (HERE / "pdf_probe.json").write_text(json.dumps(said, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(said, ensure_ascii=False, indent=1))
    import pypdfium2
    first = next((HERE / f"made-{name}.pdf" for name in said if (HERE / f"made-{name}.pdf").is_file()), None)
    if first:
        book = pypdfium2.PdfDocument(str(first))
        book[1].render(scale=1.1).to_pil().save(HERE / "page-2.png")
        book.close()


if __name__ == "__main__":
    main()
