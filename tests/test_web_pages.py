"""Opening a page for a task: its own words, the day it says it is from, and an honest word
on how opening it went. Each test is something a real page did on 2 and 3 December 2026."""

from datetime import datetime

import pytest

from concierge import research
from concierge.research import BLOCKED, EMPTY, PUBLISHED, READ, SKIPPED, UNREACHED, UPDATED

TODAY = datetime(2026, 12, 3)
ARTICLE = "The lab opened a new centre with four hundred staff on Tuesday. " * 10


def reply(body, kind="text/html; charset=utf-8", ok=True):
    """What a site sends back, as the reader sees it."""
    sent = body if isinstance(body, bytes) else body.encode("utf-8")

    class Reply:
        headers = {"content-type": kind}

        class raw:
            @staticmethod
            def read(size, decode_content=True):
                return sent[:size]

    Reply.ok = ok
    return lambda *told, **more: Reply()


def test_a_script_cut_off_by_the_size_limit_is_not_the_pages_words():
    # Of a very large page only the first part arrives, and it can end inside a script that
    # never closes: 2,000 characters of JavaScript once went to the model as "the page".
    cut = "<html><body><h1>Top stories</h1><p>One real line.</p><script>var a = function(){ window.x = {b: 1}; document.write('<p>no</p>'"
    assert research.page_text(cut) == "Top stories\nOne real line."
    assert research.page_text("<p>Kept.</p><style>p { color: red") == "Kept."
    assert research.page_text("<p>Before.</p><script>var x = 1;</script><p>After.</p>") == "Before.\nAfter."  # one that ends is only dropped


def test_the_articles_own_words_are_kept_and_what_is_around_them_left():
    around = "<div>Other headline: something else entirely</div><div>Accept all cookies</div>"
    assert research.article_text(f"<html><body>{around}<article><h1>The lab</h1><p>{ARTICLE}</p></article>{around}</body></html>") == f"The lab\n{ARTICLE.strip()}"
    assert "Other headline" in research.article_text(f"<body>{around}<article><p>Short.</p></article><p>{ARTICLE}</p></body>")  # too little marked as the article: the whole page
    assert research.article_text(f"<body><main><p>{ARTICLE}</p></main><aside>Menu</aside></body>") == ARTICLE.strip()


def test_a_page_with_no_charset_in_its_header_is_read_as_utf8():
    words = "It’s a “quiet” launch — café résumé. " * 12
    html = f"<html><body><article><p>{words}</p></article></body></html>"
    opened = research.open_page("https://example.org/a", get=reply(html, kind="text/html"))
    assert opened.read and "’" in opened.text and "â€" not in opened.text  # each mark was two wrong letters
    # A charset the page itself names is believed, in its header or in its first lines.
    latin = f"<html><head><meta charset=\"iso-8859-1\"></head><body><article><p>{'café résumé ' * 40}</p></article></body></html>".encode("iso-8859-1")
    assert "café" in research.open_page("https://example.org/b", get=reply(latin, kind="text/html")).text
    assert "café" in research.open_page("https://example.org/c", get=reply(latin, kind="text/html; charset=ISO-8859-1")).text
    assert research.open_page("https://example.org/d", get=reply(latin, kind="text/html; charset=no-such-thing")).read  # an unknown name never stops the page


def test_the_day_is_the_one_the_page_states_for_programs_and_nothing_else():
    def said(head, body=""):
        return research.published(f"<html><head>{head}</head><body>{body}</body></html>", TODAY)

    assert said('<meta property="article:published_time" content="2026-12-01T08:00:00Z">') == ("2026-12-01", PUBLISHED)
    assert said("<meta name='date' content='2026-11-30'>") == ("2026-11-30", PUBLISHED)
    assert said('<script type="application/ld+json">{"@type":"NewsArticle","datePublished":"2026-12-02T09:15:00+00:00","dateModified":"2026-12-03T01:00:00+00:00"}</script>') == ("2026-12-02", PUBLISHED)
    # Only a day it was changed: said to be that, never called the day it was published.
    assert said('<meta property="article:modified_time" content="2026-12-02T10:00:00Z">') == ("2026-12-02", UPDATED)
    assert said('<script type="application/ld+json">{"dateModified":"2026-11-20"}</script>') == ("2026-11-20", UPDATED)
    assert said('<meta property="article:modified_time" content="2026-12-02"><meta property="article:published_time" content="2026-11-01">') == ("2026-11-01", PUBLISHED)
    # A date in the page's words, or in a <time> tag (often a comment's, or today's), is no date of the page.
    assert said("", "<p>Published 1 December 2026.</p><time datetime=\"2026-12-01\">1 Dec</time><p>On 2026-12-01 the lab said</p>") == ("", "")
    # What is no real day, or a day still to come, is nothing.
    for wrong in ("2026-13-45", "tomorrow", "", "2027-06-01", "1970-01-01"):
        assert said(f'<meta property="article:published_time" content="{wrong}">') == ("", ""), wrong


def test_opening_a_page_says_how_it_went():
    dated = f'<html><head><meta property="article:published_time" content="2026-12-01T08:00:00Z"></head><body><article><p>{ARTICLE}</p></article></body></html>'
    opened = research.open_page("https://example.org/news", get=reply(dated))
    assert (opened.state, opened.read, opened.date, opened.dated) == (READ, True, "2026-12-01", PUBLISHED) and opened.text == ARTICLE.strip()
    assert len(research.open_page("https://example.org/news", get=reply(dated), chars=100).text) == 100
    refused = research.open_page("https://example.org/news", get=reply(dated, ok=False))
    assert (refused.state, refused.read, refused.text, refused.date) == (BLOCKED, False, "", "")
    # A page that opens and holds no article (a shell filled in by scripts, a cookie wall) is not one that was read.
    shell = "<html><body><div id='app'></div><p>Enable JavaScript to continue.</p><script>boot()</script></body></html>"
    assert research.open_page("https://example.org/app", get=reply(shell)).state == EMPTY
    assert research.open_page("https://example.org/file", get=reply(b"%PDF", kind="application/pdf")).state == EMPTY
    assert research.open_page("https://example.org/paper.pdf", get=reply(dated)).state == SKIPPED
    assert research.open_page("https://youtube.com/watch?v=1", get=reply(dated)).state == SKIPPED

    def down(*told, **more):
        raise OSError("no route")

    assert research.open_page("https://example.org/news", get=down).state == UNREACHED
    # The chat's reader still gives the page's words, or nothing.
    assert research.read_page("https://example.org/news", get=reply(dated)) == ARTICLE.strip()
    assert research.read_page("https://example.org/news", get=down) == ""


def test_a_wikipedia_article_is_read_the_way_wikipedia_asks_to_be_read():
    asked = []

    def get(url, **params):
        asked.append((url, params))
        return {"query": {"pages": [{"title": "Eiffel Tower", "extract": "The Eiffel Tower is a wrought-iron lattice tower in Paris.\n\n\n" * 12,
                                     "revisions": [{"timestamp": "2026-11-28T14:02:11Z"}]}]}}

    opened = research.wikipedia_page("https://en.wikipedia.org/wiki/Eiffel_Tower#History", get=get)
    assert (opened.state, opened.date, opened.dated) == (READ, "2026-11-28", UPDATED)  # the day of its last change, said to be that
    assert opened.text.startswith("The Eiffel Tower is a wrought-iron lattice tower in Paris.\nThe Eiffel Tower")
    assert asked[0][0] == research.WIKIPEDIA.format(language="en") and asked[0][1]["titles"] == "Eiffel Tower" and asked[0][1]["explaintext"] == 1
    research.wikipedia_page("https://ko.m.wikipedia.org/wiki/%EC%97%90%ED%8E%A0%ED%83%91", get=get)
    assert asked[1][0] == research.WIKIPEDIA.format(language="ko") and asked[1][1]["titles"] == "에펠탑"
    # What is no article is left to the ordinary reader.
    for other in ("https://example.org/wiki/Eiffel_Tower", "https://en.wikipedia.org/wiki/Special:Search", "https://en.wikipedia.org/w/index.php?title=x"):
        assert research.wikipedia_page(other, get=get) is None
    assert research.wikipedia_page("https://en.wikipedia.org/wiki/Nothing", get=lambda url, **params: {"query": {"pages": [{"title": "Nothing", "missing": True}]}}).state == EMPTY

    def down(url, **params):
        raise OSError("no route")

    assert research.wikipedia_page("https://en.wikipedia.org/wiki/Eiffel_Tower", get=down).state == UNREACHED


def test_a_result_with_other_results_glued_onto_it_is_cut_back_to_its_own():
    # The free search now and then hands back a row whose title and snippet run on into the
    # next rows': a complaint quoted from one site was listed under another's name.
    second = {"title": "Uplift desk complaints", "href": "https://b.example/2", "body": "Owners report the motor is loud and the frame arrives scratched in some orders."}
    third = {"title": "Standing desk forum thread", "href": "https://c.example/3", "body": "Forum members discuss whether the crossbar is needed for the taller frames at all."}
    glued = {"title": "Desk review of the year Uplift desk complaints Standing desk forum thread", "href": "https://a.example/1",
             "body": "Our reviewers liked the desk and its warranty. " + second["body"] + " " + third["body"]}
    cleaned = research.unglued([glued, second, third])
    assert cleaned[0]["title"] == "Desk review of the year" and cleaned[0]["body"] == "Our reviewers liked the desk and its warranty."
    assert cleaned[1:] == [second, third] and glued["title"].endswith("forum thread")  # the others as they were, and nothing changed in place
    # Rows that only share a few words are left alone.
    plain = [{"title": "Desk review", "href": "https://a.example/1", "body": "A desk review."}, {"title": "Desk", "href": "https://b.example/2", "body": "A desk."}]
    assert research.unglued(plain) == plain


def test_the_news_search_gives_no_date_because_the_search_engines_own_was_wrong(monkeypatch):
    import ddgs

    class Search:
        def news(self, question, max_results=None):
            return [{"title": "AI lab opens", "url": "https://example.org/a", "body": "A lab opens.", "source": "Example", "date": "2026-11-15T00:00:00", "image": "x"}]

    monkeypatch.setattr(ddgs, "DDGS", Search)
    assert research.news("AI news") == [{"title": "AI lab opens", "href": "https://example.org/a", "body": "A lab opens.", "source": "Example"}]


def test_a_search_for_a_task_is_written_down_as_one_that_left_this_computer(tmp_path, monkeypatch):
    monkeypatch.setattr(research, "settings_path", lambda: tmp_path / "research.json")
    sent = []
    monkeypatch.setattr(research, "record_sent", lambda who, what: sent.append((who, what)))
    monkeypatch.setattr(research, "search_key", lambda: "")
    before = research.lookups()
    research.searching()
    assert sent == [("DuckDuckGo", "a web search")] and research.lookups() == before + 1


def test_a_test_has_no_internet():
    import ddgs
    import requests

    with pytest.raises(requests.ConnectionError, match="tests have none"):
        requests.get("https://example.org")
    with pytest.raises(requests.ConnectionError):
        ddgs.DDGS()
    # The page reader's own default is caught the same way, and says the page was not reached.
    assert research.open_page("https://example.org/news").state == UNREACHED
