import pytest

from concierge import cli, noir
from concierge.catalog import recommend
from tests.test_catalog import machine, nvidia


def show(report, monkeypatch, capsys, built_from):
    monkeypatch.setattr(noir, "load_state", lambda: {"base_model": built_from})
    rec = recommend(report)
    cli._print_recommendation(rec)
    cli._print_in_use(rec)
    return capsys.readouterr().out


def test_laptop_without_graphics_card(monkeypatch, capsys):
    out = show(machine(ram=16, ram_free=8), monkeypatch, capsys, "qwen3:1.7b")
    assert "Recommended for this computer: Qwen 3 1.7B (qwen3:1.7b)" in out
    assert "of memory" in out  # system memory, not graphics memory
    assert "Noir is using: Qwen 3 1.7B (qwen3:1.7b) on Test CPU" in out
    assert "Not the recommended" not in out


def test_desktop_with_big_graphics_card(monkeypatch, capsys):
    out = show(machine(gpus=[nvidia(16)]), monkeypatch, capsys, "qwen3.5:4b")
    assert "Recommended for this computer: Qwen 3.5 4B (qwen3.5:4b)" in out
    assert "of graphics memory" in out
    assert "Noir is using: Qwen 3.5 4B (qwen3.5:4b) on Test RTX" in out


def test_says_when_noir_is_not_on_the_recommended_model(monkeypatch, capsys):
    out = show(machine(gpus=[nvidia(16)]), monkeypatch, capsys, "qwen3:1.7b")
    assert "Noir is using: Qwen 3 1.7B (qwen3:1.7b)" in out
    assert "Not the recommended Qwen 3.5 4B" in out


# ---------------------------------------------------------------- measure, with the room it is loaded with

class _Card:
    """Ollama and the graphics card, as measure sees them: what was loaded, with how much room."""

    def __init__(self):
        self.loads, self.unloaded = [], []

    def ensure_running(self):
        return None

    def has_model(self, tag):
        return True

    def loaded(self):
        return [{"name": "gemma4:12b", "size_vram": int(6.6 * 1024 ** 3)}]

    def unload(self, name):
        self.unloaded.append(name)

    def _post(self, path, body):
        self.loads.append(body)
        return {}


def _measured(monkeypatch, argv):
    import io
    import sys

    from concierge import cli

    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO()))  # main() sets the console's own up; pytest's has no reconfigure
    card = _Card()
    monkeypatch.setattr(cli, "Ollama", lambda: card)
    readings = iter([2.6, 11.3])
    monkeypatch.setattr(cli, "_nvidia_used_gb", lambda: next(readings))
    return cli.main(argv), card


def test_measure_loads_the_model_with_noirs_own_room_unless_told(monkeypatch, capsys):
    from concierge import noir

    code, card = _measured(monkeypatch, ["measure", "gemma4:12b"])
    assert code == 0 and card.loads[0]["options"] == {"num_ctx": noir.NUM_CTX}
    out = capsys.readouterr().out
    assert f"(num_ctx {noir.NUM_CTX})" in out
    assert "For models.yaml:\n    memory_gb: 8.7\n    measured: true" in out  # models.yaml's figures are for Noir's own room


def test_measure_takes_the_room_to_measure_with(monkeypatch, capsys):
    code, card = _measured(monkeypatch, ["measure", "gemma4:12b", "--context", "8192"])
    assert code == 0 and card.loads[0]["options"] == {"num_ctx": 8192}
    out = capsys.readouterr().out
    assert "The card used:    8.70 GB (num_ctx 8192)" in out
    # Not a figure for models.yaml, which is for the room Noir loads with.
    assert "For models.yaml" not in out and "not a figure for models.yaml" in out


@pytest.mark.parametrize("room", ["16", "0", "-1"])
def test_measure_refuses_a_room_too_small_to_load_with(monkeypatch, capsys, room):
    code, card = _measured(monkeypatch, ["measure", "gemma4:12b", "--context", room])
    assert code == 1 and card.loads == [] and "too small" in capsys.readouterr().out
