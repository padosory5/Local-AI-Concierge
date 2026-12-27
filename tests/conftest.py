import pytest

from concierge import activity, auto, cloud, execution, usage


@pytest.fixture(autouse=True, scope="session")
def data_folder_kept_apart(tmp_path_factory):
    """Nothing a test does may reach the user's own data folder, not even a sorting
    job still finishing on its thread after its test has ended and undone the
    fixtures below. One did, and counted 30 practice files on the real Today page."""
    with pytest.MonkeyPatch.context() as patch:
        home = tmp_path_factory.mktemp("appdata")
        patch.setenv("LOCALAPPDATA", str(home))
        patch.setenv("XDG_DATA_HOME", str(home))
        yield


@pytest.fixture(autouse=True)
def sendings_kept_apart(tmp_path, monkeypatch):
    """Pretend cloud replies in tests must never show up in the user's own What I see page."""
    monkeypatch.setattr(cloud, "_sent_path", lambda: tmp_path / "sent.json")


@pytest.fixture(autouse=True)
def work_log_kept_apart(tmp_path, monkeypatch):
    """Jobs done in tests must never be counted on the user's own Today page."""
    monkeypatch.setattr(activity, "_path", lambda: tmp_path / "activity.json")


@pytest.fixture(autouse=True)
def usage_kept_apart(tmp_path, monkeypatch):
    """Pretend answers must never fill the user's own usage meter, and a practice
    engine made in one test mustn't leave the next one counting in memory."""
    monkeypatch.setattr(usage, "usage_path", lambda: tmp_path / "usage.json")
    monkeypatch.setattr(usage, "_memory", None)
    monkeypatch.setattr(auto, "_log_path", lambda: tmp_path / "auto.json")


@pytest.fixture(autouse=True)
def the_internet_kept_out(monkeypatch):
    """Every test runs as on a computer with no internet. A task's web search used to be one
    function a test handed over; once it became the engine's own search, a test that forgot
    its stand-in searched the real web and opened real pages (3 Dec 2026), and one older
    test turned out to fetch the shared agents' list from GitHub at every run. Being offline
    is something the code already has to cope with, so that is what a test gets."""
    import ddgs
    import requests

    def offline(*told, **more):
        raise requests.ConnectionError("a test reached for the internet, and tests have none")

    monkeypatch.setattr(requests.sessions.Session, "request", offline)
    monkeypatch.setattr(ddgs, "DDGS", offline)
    monkeypatch.setattr(execution, "SEARCH_AGAIN_SECONDS", 0.01)  # the second try of a search that gave nothing


@pytest.fixture(autouse=True)
def the_browsers_kept_out(monkeypatch):
    """No test names a program to the real browsers. Setting the browser helper up writes where Chrome, Edge and Brave look
    for the programs an extension may start: on a developer's computer that is their own browser. A test's helper writes to
    a stand-in kept in memory instead, unless it brings its own."""
    from concierge import browser

    monkeypatch.setattr(browser, "Registry", browser.MemoryRegistry)


@pytest.fixture(autouse=True)
def the_desktop_kept_out(monkeypatch):
    """No test puts an icon by the clock, shows a notice of Windows', or writes what Windows starts as the user signs in: on a
    developer's computer that is their own desktop. A test of those brings a stand-in for the desk they go through."""
    from concierge.ui.workspace import background

    def absent(*told, **more):
        raise AssertionError("a test reached for the real desktop, and tests have none")

    for name in ("icon", "notify", "show", "hold", "read", "write", "erase"):
        monkeypatch.setattr(background.Desk, name, absent)


@pytest.fixture(autouse=True)
def the_users_browser_kept_out(monkeypatch):
    """No test opens a page in the real default browser, shows a folder, or starts a browser to print a PDF. A test of handing in
    brings a stand-in for each."""
    from concierge import hand_in

    def absent(*told, **more):
        raise AssertionError("a test reached for the user's own browser or folders, and tests have none")

    monkeypatch.setattr(hand_in, "_open", absent)
    monkeypatch.setattr(hand_in, "_show", absent)
    monkeypatch.setattr(hand_in.Printer, "make", absent)


@pytest.fixture(autouse=True)
def the_plans_apps_kept_out(monkeypatch):
    """No test starts Codex or Claude Code. They are real programs on a developer's computer,
    signed in to a real plan: a test that forgot its stand-in would spend it, and send its
    made-up task to a company."""
    from concierge import plans

    def absent(*told, **more):
        raise OSError("a test reached for a plan's app, and tests have none")

    monkeypatch.setattr(plans, "_quietly", absent)
    monkeypatch.setattr(plans, "_openly", absent)
