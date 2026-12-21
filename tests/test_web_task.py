"""A task done by searching the web: what is sent, what is opened, what the model is given,
and what the report claims. Each test here is a way the first real request ("Find the most
recent news about AI.", 2 Dec 2026) went wrong, or a claim the report must never make: a date
no page gave, a page said to be read that was not, a number nobody wrote."""

import time

from concierge import execution, research
from concierge.execution import APPROVAL, FAILED, FINISHED, STEP, STOPPED
from tests.test_execution import Model, Web, brief, ended, filling, page, row, started, until

NEWS = "Find the most recent news about AI."


def day(ago):
    return time.strftime("%Y-%m-%d", time.localtime(time.time() - ago * 86400))


def ask(title, web, model=None, **more):
    runtime, heard = started(model or Model(pieces=noting, form=filling(query="AI news")), web=web, web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title=title, description="", **more))
    assert ended(heard)
    return runtime, heard


NL = chr(10)


def noting(messages):
    """The stand-in model's note of a page: the page's own first sentence, as a line."""
    words = messages[1]["content"].split("):\n", 1)[1]
    return ["- " + words.split(". ")[0].strip() + ".\n"]


def steps(heard):
    return [event["text"] for event in heard if event["type"] == STEP]


def news_web():
    """Four results, from the web search and the news search: two pages open, one dated a
    day ago and one undated, one site refuses, and one comes back with no words."""
    rows = [row(1, "AI lab opens a new centre", "AI news: a lab opens a centre."), row(2, "Chip maker ships AI parts", "AI news: chips ship."),
            row(3, "AI rules proposed", "AI news: rules are proposed for AI.")]
    news = [row(4, "AI start-up raises money", "AI news: a start-up raises money."), dict(row(1), title="AI lab opens a new centre")]
    pages = {rows[0]["href"]: page(1, "The lab opened a centre with 400 staff.", day(1), research.PUBLISHED),
             rows[1]["href"]: page(2, "The chip maker shipped its parts to three makers."),
             rows[2]["href"]: research.Opened(rows[2]["href"], research.EMPTY)}
    return Web(rows=rows, news=news, pages=pages)


def test_the_search_is_a_short_query_and_the_news_is_asked_too_when_the_tasks_words_ask_for_it():
    web = news_web()
    _, heard = ask(NEWS, web)
    # Not the task's whole sentence: sent whole, it found six index pages with the sites' own descriptions.
    assert web.searched == ["AI news"] and web.newsed == ["AI news"] and web.counted == 1
    assert heard[1]["detail"] == {"kind": "sent", "note": "AI news"} and heard[1]["text"] == "Searching the web and the news"
    # A row both searches gave is one result.
    assert heard[2]["text"] == "Got 4 results" and len(heard[2]["detail"]["items"]) == 4
    # A task that asks for nothing recent is not sent to the news search, whatever the model's form said.
    quiet = news_web()
    ask("Search the web for how a heat pump works", quiet, Model(pieces=noting, form=lambda messages, schema: {"query": "heat pump", "news": True, "points": [], "missing": "", "about": []}))
    assert quiet.searched == ["heat pump"] and quiet.newsed == []


def test_the_query_is_the_models_only_when_it_is_short_and_about_the_task():
    task = "Find the most recent news about AI."
    assert execution._query({"query": "AI news 2026"}, task) == "AI news 2026"
    assert execution._query({"query": '"AI" news'}, task) == "AI news"  # quote marks would narrow the search
    for wrong in ({}, {"query": ""}, {"query": "weather in Lisbon"}, {"query": "AI " * 60}, {"query": "one two three four five six seven eight nine ten eleven twelve AI"}):
        assert execution._query(wrong, task) == task  # never more than the task's own words leaves
    assert len(execution._query({}, "word " * 200)) <= execution.MAX_QUERY_CHARS * 2


def test_a_date_in_the_query_is_not_sent_to_the_news_search():
    web = news_web()
    ask(NEWS, web, Model(pieces=noting, form=filling(query="AI news December 2026")))
    assert web.searched == ["AI news December 2026"] and web.newsed == ["AI news"]


def test_whether_news_is_asked_for_is_read_from_the_tasks_words():
    for words in ("Find the most recent news about AI.", "What have AI companies announced this week?", "Latest AI research", "오늘의 AI 뉴스"):
        assert execution.NEWS_WORDS.search(words), words
    for words in ("How does a heat pump work?", "Compare two standing desks", "Who built the Eiffel Tower?"):
        assert not execution.NEWS_WORDS.search(words), words
    assert execution._reach("AI news today") == 3 and execution._reach("announced this week") == 8 and execution._reach("recent AI research") == execution.RECENT_DAYS


def test_the_report_has_each_headline_its_own_date_what_it_says_and_its_address():
    _, heard = ask(NEWS, news_web())
    done = heard[-1]
    assert done["type"] == FINISHED
    answer, listed = done["text"].split(execution.SOURCES_HEAD)
    # The answer's points are written out by code, each with the site of the note it named.
    assert "- The desks help a little. (example1.org)" in answer
    entries = [entry.strip().split("\n") for entry in listed.split("### ")[1:]]
    first = next(entry for entry in entries if entry[0] == "AI lab opens a new centre")
    assert first[1] == f"example1.org · published {execution._day_words(day(1))} · read from the page"
    assert first[2] == "- The lab opened a centre with 400 staff." and first[-1] == "https://example1.org/desks"
    # A page that gives no day has none: the day is never the search engine's, and never today's.
    second = next(entry for entry in entries if entry[0] == "Chip maker ships AI parts")
    assert second[1] == "example2.org · no date found on the page · read from the page"
    # Every entry ends with its address, and nothing but the opened pages is called read.
    assert all(entry[-1].startswith("https://") for entry in entries)
    assert sum("read from the page" in entry[1] for entry in entries) == 2


def test_a_page_that_was_not_opened_is_never_said_to_be_read():
    _, heard = ask(NEWS, news_web())
    done = heard[-1]
    by_address = {source["path"]: source for source in done["sources"]}
    refused, empty, read = by_address["https://example4.org/desks"], by_address["https://example3.org/desks"], by_address["https://example1.org/desks"]
    assert refused["read"] is False and refused["note"] == "no date: the page was not opened · not opened (the site refused): only the search result's own words"
    assert refused["excerpt"] == "AI news: a start-up raises money." and refused["date"] == ""  # the search result's own words, and called that
    assert empty["read"] is False and "the page came back without its words" in empty["note"]
    assert read["read"] is True and read["date"] == day(1) and read["dated"] == research.PUBLISHED and "The lab opened a centre" in read["excerpt"]
    entry = done["text"].split("### AI start-up raises money")[1].split("###")[0]
    assert "not opened (the site refused): only the search result's own words" in entry and "“AI news: a start-up raises money.”" in entry
    # The step counts what was read, not what the search returned ("Read 6 results" was said of six snippets).
    told = next(event for event in heard if event["type"] == STEP and event["text"].startswith("Read "))
    assert told["text"] == "Read 2 of 4 pages" and told["stage"] == "pages"
    went = {one["address"]: (one["read"], one["went"]) for one in told["detail"]["items"]}
    assert went["https://example4.org/desks"] == (False, "not opened: the site refused")
    assert went["https://example1.org/desks"] == (True, f"published {execution._day_words(day(1))} · 1 line noted")


def test_the_model_is_given_each_pages_own_words_and_then_the_notes_with_title_site_and_date():
    model = Model(pieces=noting, form=filling(query="AI news"))
    ask(NEWS, news_web(), model)
    # One page to a call, with the task and the page's words: the model once got snippets and site names only.
    assert len(model.asked) == 2
    assert model.asked[0][1]["content"].startswith(f"QUESTION: {NEWS}\n\nPAGE (example1.org):\nThe lab opened a centre with 400 staff.")
    notes = model.forms[-1][0][1]["content"]
    assert f"[1] AI lab opens a new centre (example1.org, published {execution._day_words(day(1))})\n- The lab opened a centre with 400 staff." in notes
    assert "[2] Chip maker ships AI parts (example2.org, no date found on the page)" in notes
    assert notes.startswith("Today is ") and f"TASK: {NEWS}" in notes
    # A point can name only a note that is there.
    assert model.forms[-1][1]["properties"]["points"]["items"]["properties"]["from"]["items"]["enum"] == [1, 2]
    assert model.forms[-1][1]["properties"]["points"]["maxItems"] == execution.MAX_POINTS


def test_a_number_the_page_does_not_give_is_left_out_of_its_notes_and_said():
    def inventing(messages):
        return ["- The lab opened a centre with 400 staff.\n", "- It will hire 9,000 more by 2031.\n"]

    web = news_web()
    _, heard = ask(NEWS, web, Model(pieces=inventing, form=filling(query="AI news")))
    text = heard[-1]["text"]
    assert "9,000" not in text and "2031" not in text and "400 staff" in text
    # Page 1 kept its true line and lost the made-up one; page 2 holds neither number and lost both.
    assert any("left out 3 noted lines with a number the page doesn't give" in line for line in steps(heard))
    assert execution._noted("- Sales rose 12.5% in 2026.\n- NOTHING else here matters much.", "Sales rose 12.5% in 2026 they said") == (["Sales rose 12.5% in 2026.", "NOTHING else here matters much."], 0)
    assert execution._noted("NOTHING RELEVANT", "any page") == ([], 0)
    assert execution._unfounded("1,200 people and 3 dogs", "about 1200 people") == []  # a comma is no difference, one digit is not a claim


def test_a_point_of_the_answer_with_a_number_its_notes_do_not_hold_is_left_out_and_said():
    points = [{"says": "The centre has 400 staff.", "from": [1]}, {"says": "It cost 80 million.", "from": [1]}, {"says": "Chips went to three makers.", "from": [7]},
              {"says": "See https://made-up.example/page for more on the chips.", "from": [2]}]
    _, heard = ask(NEWS, news_web(), Model(pieces=noting, form=filling(query="AI news", points=points, missing="No word on the 55 other labs.")))
    answer = heard[-1]["text"].split(execution.SOURCES_HEAD)[0]
    assert "- The centre has 400 staff. (example1.org)" in answer
    assert "80 million" not in answer and "three makers" not in answer  # a number from nowhere, and a point that names no note
    assert "made-up.example" not in answer and "- See for more on the chips. (example2.org)" in answer  # an address is never the model's to write
    assert "55 other labs" not in answer  # what is "missing" may not bring a number of its own either
    assert "Left out 2 points of the answer with a number the pages it named don't give" in steps(heard)


def test_the_forms_other_field_written_as_a_point_is_not_a_point_of_any_page():
    # "- missing: The notes do not agree on a single forecast. (three sites)" stood among the points of a real answer.
    points = [{"says": "The centre has 400 staff.", "from": [1]}, {"says": "missing: The notes do not say who paid for it.", "from": [1, 2]}]
    _, heard = ask(NEWS, news_web(), Model(pieces=noting, form=filling(query="AI news", points=points)))
    answer = heard[-1]["text"].split(execution.SOURCES_HEAD)[0].strip()
    assert answer.split(NL + NL)[-2:] == ["- The centre has 400 staff. (example1.org)", "The notes do not say who paid for it."] and "missing:" not in answer
    # Where the form's own field was filled as well, that one stands and the stray point goes.
    _, heard = ask(NEWS, news_web(), Model(pieces=noting, form=filling(query="AI news", points=points, missing="Nothing on who paid.")))
    answer = heard[-1]["text"].split(execution.SOURCES_HEAD)[0].strip()
    assert answer.endswith("- The centre has 400 staff. (example1.org)" + NL + NL + "Nothing on who paid.") and "do not say who paid" not in answer


def test_pages_older_than_the_task_asks_for_are_kept_out_of_the_answer_and_said_to_be_older():
    rows = [row(1, "AI lab opens a centre", "AI news: a lab opens."), row(2, "AI chips ship", "AI news: chips ship."), row(3, "AI rules", "AI news: rules for AI.")]
    pages = {rows[0]["href"]: page(1, "The lab opened a centre nine weeks ago.", day(63), research.PUBLISHED),
             rows[1]["href"]: page(2, "The chips shipped this week.", day(2), research.PUBLISHED),
             rows[2]["href"]: page(3, "Rules were proposed, on a page with no date.")}
    model = Model(pieces=noting, form=filling(query="AI news"))
    _, heard = ask("What have AI companies announced this week?", Web(rows=rows, pages=pages), model)
    notes = model.forms[-1][0][1]["content"]
    assert "chips shipped" in notes and "no date" in notes and "nine weeks ago" not in notes  # the old page is not what the answer is written from
    assert notes.index("AI chips ship") < notes.index("AI rules")  # newest first, the undated after
    assert any("1 older than the task asks for" in line for line in steps(heard))
    old = heard[-1]["text"].split("### AI lab opens a centre")[1].split("###")[0]
    assert f"published {execution._day_words(day(63))} · read from the page · {execution.OLDER}" in old
    # With nothing newer, it says so first and answers from what there is, each with its date.
    only_old = {rows[0]["href"]: pages[rows[0]["href"]]}
    _, heard = ask("What have AI companies announced this week?", Web(rows=rows[:1], pages=only_old))
    assert heard[-1]["text"].startswith(execution.NOTHING_NEWER) and execution.OLDER not in heard[-1]["text"]
    # A task that asks for nothing recent leaves an old page where it was.
    _, heard = ask("Search the web for how AI chips are made", Web(rows=rows, pages=pages))
    assert execution.OLDER not in heard[-1]["text"] and execution.NOTHING_NEWER not in heard[-1]["text"]


def test_with_no_page_opened_it_says_so_first_and_quotes_only_the_search_results():
    rows = [row(1, "Desk review one", "The desk wobbles at full height."), row(2, "Desk review two", "The desk motor is loud.")]
    model = Model(pieces=noting, form=filling(query="standing desk reviews"))
    _, heard = ask("Search the web for reviews of standing desks", Web(rows=rows), model)
    done = heard[-1]
    assert done["type"] == FINISHED and done["text"].startswith(execution.NONE_OPENED)
    assert model.asked == []  # no page, so no page was noted
    assert execution.SNIPPETS_ARE in model.forms[-1][0][0]["content"]  # the model is told what it is given
    assert "Writing the answer from the search results' own words" in steps(heard)
    assert all(source["read"] is False for source in done["sources"]) and "read from the page" not in done["text"]
    assert "“The desk wobbles at full height.”" in done["text"]
    # Results with no words of their own, and no page that opens: there is nothing to answer from, and it says that.
    bare = [{"title": "Desk review", "href": "https://example1.org/desks", "body": ""}]
    _, heard = ask("Search the web for reviews of standing desks", Web(rows=bare))
    assert heard[-1]["type"] == FAILED and heard[-1]["text"].startswith("The search found pages, and none of them could be opened")


def test_when_few_pages_open_the_report_says_how_many_it_rests_on():
    rows = [row(n, f"Desk review {n}", "A standing desk review.") for n in (1, 2, 3)]
    _, heard = ask("Search the web for reviews of standing desks", Web(rows=rows, pages={rows[0]["href"]: page(1, "The desk wobbles at full height.")}))
    assert heard[-1]["text"].startswith("Only 1 of the 3 pages could be opened, so this rests on that one page.")


def test_more_pages_are_opened_when_too_few_of_the_first_would_open_one_from_a_site():
    rows = [row(n, f"Desk review {n}", "A standing desk review of the desk.") for n in range(1, 9)]
    rows.insert(1, {"title": "Desk review 1 again", "href": "https://example1.org/more", "body": "A standing desk review of the desk."})
    web = Web(rows=rows, pages={rows[0]["href"]: page(1, "The desk wobbles at full height."), "https://example6.org/desks": page(6, "The desk motor is loud.")})
    _, heard = ask("Search the web for reviews of standing desks", web)
    opened = [line for line in steps(heard) if line.startswith("Opening")]
    assert opened[0].startswith(f"Opening {execution.WEB_PICKS} pages: ") and opened[1].startswith(f"Opening {execution.WEB_SPARES} more, since some would not open: ")
    assert len(web.opened) == execution.WEB_PICKS + execution.WEB_SPARES
    sites = [research._site(address) for address in web.opened]
    assert len(sites) == len(set(sites))  # one page from a site: three from one made a report lean on it
    # With enough of the first open, nothing more is asked of anyone.
    plenty = Web(rows=rows, pages={one["href"]: page(0, "The desk wobbles at full height.") for one in rows})
    ask("Search the web for reviews of standing desks", plenty)
    assert len(plenty.opened) == execution.WEB_PICKS


def test_the_stages_of_a_web_task_are_search_pages_and_write():
    runtime, heard = started(Model(pieces=noting, form=filling(query="AI news")), web=news_web(), web_allowed=lambda: None)
    runtime.start(brief(capabilities=["web"], execution="auto", title=NEWS, description=""))
    assert until(lambda: [event["type"] for event in heard] == [APPROVAL])
    runtime.answer("r1", True)
    assert ended(heard)
    assert [(one["key"], one["label"]) for one in heard[1]["stages"]] == [("search", "Search the web"), ("pages", "Open the pages and note what each says"), ("write", "Write the answer")]
    assert [event["stage"] for event in heard if event["type"] == STEP] == ["search", "search"] + ["pages"] * 8 + ["write"]
    assert steps(heard)[2] == "Opening 4 pages: example1.org, example2.org, example3.org, example4.org"
    assert [text for text in steps(heard) if text.startswith("Reading ")] == ["Reading example1.org", "Reading example2.org"]


def test_each_page_is_told_as_it_goes_and_the_plan_comes_with_the_question():
    # What the operations screen draws under a node (4 Dec 2026): the pages picked, by title and
    # address and not only inside a sentence; one that would not open, with why, as soon as that
    # is known; one being read; and what came of reading it. And a task waiting for its yes says
    # what the yes would set going.
    runtime, heard = started(Model(pieces=noting, form=filling(query="AI news")), web=news_web(), web_allowed=lambda: None)
    runtime.start(brief(capabilities=["web"], execution="auto", title=NEWS, description=""))
    assert until(lambda: [event["type"] for event in heard] == [APPROVAL])
    assert heard[0]["way"] == "web" and [one["key"] for one in heard[0]["stages"]] == ["search", "pages", "write"]
    runtime.answer("r1", True)
    assert ended(heard) and heard[-1]["type"] == FINISHED
    assert heard[1]["type"] == "Started" and heard[1]["stages"] == heard[0]["stages"]  # the plan asked about is the plan it starts with
    told = [(event["text"], event["detail"]) for event in heard if event["type"] == STEP and event.get("stage") == "pages"]
    opening, detail = told[0]
    assert detail == {"kind": "picked", "items": [{"title": title, "address": f"https://example{n}.org/desks"} for n, title in
                                                 ((1, "AI lab opens a new centre"), (2, "Chip maker ships AI parts"), (3, "AI rules proposed"), (4, "AI start-up raises money"))]}
    about = {text: detail for text, detail in told[1:-1]}
    assert list(about) == ["Not opened: example3.org (the page came back without its words)", "Not opened: example4.org (the site refused)",
                           "Reading example1.org", "Noted 1 line from example1.org", "Reading example2.org", "Noted 1 line from example2.org"]
    assert all(one["kind"] == "page" and one["address"].startswith("https://example") and one["title"] for one in about.values())
    assert about["Reading example1.org"] == {"kind": "page", "title": "AI lab opens a new centre", "address": "https://example1.org/desks", "reading": True}
    assert about["Noted 1 line from example1.org"]["read"] is True and about["Noted 1 line from example1.org"]["went"] == f"published {execution._day_words(day(1))} · 1 line noted"
    assert about["Not opened: example4.org (the site refused)"] == {"kind": "page", "title": "AI start-up raises money", "address": "https://example4.org/desks",
                                                                 "read": False, "went": "not opened: the site refused"}
    # Nothing is said of a page before it happened: each "Noted" comes after its own "Reading", and the summary comes last.
    order = [text for text, _ in told]
    assert order.index("Reading example2.org") > order.index("Noted 1 line from example1.org") and order[-1] == "Read 2 of 4 pages"
    assert told[-1][1]["kind"] == "pages" and [one["read"] for one in told[-1][1]["items"]] == [True, True, False, False]


def test_the_weather_is_asked_of_its_service_and_no_page_is_opened():
    asked = []

    def look_up(question, kind):
        asked.append(kind)
        return research.Findings(kind, text="Lisbon: 18 degrees, clear.", sources=[research.Source("https://open-meteo.com", "Open-Meteo")], when="2026-12-03T10:00")

    web = news_web()
    runtime, heard = started(Model(pieces=("18 degrees and clear in Lisbon.",)), look_up=look_up, web=web, web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title="What is the weather in Lisbon today?", description=""))
    assert ended(heard) and heard[-1]["type"] == FINISHED
    assert asked == [research.WEATHER] and web.searched == web.opened == []
    assert [(one["key"], one["label"]) for one in heard[0]["stages"]] == [("search", "Ask a weather service"), ("write", "Write the answer")]
    assert steps(heard)[:2] == ["Asking a weather service", "Got its answer"]
    assert heard[-1]["sources"] == [{"path": "https://open-meteo.com", "quote": "Open-Meteo"}]


def test_a_feed_with_no_answer_becomes_a_search():
    def look_up(question, kind):
        raise LookupError("not listed")

    web = news_web()
    runtime, heard = started(Model(pieces=noting, form=filling(query="AI share price")), look_up=look_up, web=web, web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title="What is the share price of an AI lab today?", description=""))
    assert ended(heard) and heard[-1]["type"] == FINISHED and web.searched == ["AI share price"]


def test_a_service_that_does_not_answer_is_said_and_the_web_is_searched_instead():
    # Open-Meteo's forecast timed out, and the task ended "Something went wrong on my side (ReadTimeout)".
    import requests

    for error, service in ((requests.ReadTimeout("read timed out"), "weather"), (KeyError("current"), "weather"), (requests.ConnectionError("down"), "price")):
        def look_up(question, kind, error=error):
            raise error

        web = news_web()
        title, query = ("What is the weather in Lisbon today?", "Lisbon weather today") if service == "weather" else ("What is the price of Bitcoin right now?", "Bitcoin price")
        runtime, heard = started(Model(pieces=noting, form=filling(query=query)), look_up=look_up, web=web, web_allowed=lambda: True)
        runtime.start(brief(capabilities=["web"], execution="auto", title=title, description=""))
        assert ended(heard) and heard[-1]["type"] == FINISHED, heard[-1]
        assert steps(heard)[:2] == [f"Asking a {service} service", f"The {service} service did not answer: searching the web instead"]
        assert web.searched == [query] and "## Sources, and what each says" in heard[-1]["text"]  # a report from pages, which name where each line came from


def test_stopped_while_reading_pages_nothing_is_called_finished():
    import threading

    hold = threading.Event()

    def slow(messages):
        hold.wait(3)
        yield "- The lab opened a centre.\n"

    runtime, heard = started(Model(pieces=slow, form=filling(query="AI news")), web=news_web(), web_allowed=lambda: True)
    runtime.start(brief(capabilities=["web"], execution="auto", title=NEWS, description=""))
    assert until(lambda: any(event.get("text", "").startswith("Reading ") for event in heard))
    runtime.stop("r1")
    hold.set()
    assert ended(heard) and heard[-1]["type"] == STOPPED and not any(event["type"] == FINISHED for event in heard)


def test_sent_back_it_is_given_its_own_answer_and_not_the_list_of_sources_code_wrote():
    model = Model(pieces=noting, form=filling(query="AI news"))
    before = f"- The lab opened a centre. (example1.org)\n\n{execution.SOURCES_HEAD}\n\n### AI lab opens\nexample1.org\nhttps://example1.org/desks"
    ask(NEWS, news_web(), model, note="Shorter.", before=before)
    given = model.forms[-1][0][1]["content"]
    assert "YOUR EARLIER RESULT:\n- The lab opened a centre. (example1.org)\n\nWHAT THE PERSON WANTS CHANGED: Shorter." in given
    assert execution.SOURCES_HEAD not in given


def test_a_long_page_is_cut_to_the_room_the_model_has():
    assert execution._fitting("a" * 10000, 340) == "a" * 1000
    assert len(execution._fitting("가" * 10000, 340)) == 340  # a letter that is no plain one counts as a whole token
    long = research.Opened("https://example1.org/desks", research.READ, "The desk wobbles. " * 2000)
    model = Model(pieces=noting, form=filling(query="standing desk reviews"))
    ask("Search the web for reviews of standing desks", Web(rows=[row(1)], pages={row(1)["href"]: long}), model)
    assert execution._tokens(model.asked[0][1]["content"]) < execution.PAGE_TOKENS + 400


def test_a_page_that_is_one_long_list_is_not_copied_out():
    def listing(messages):
        for n in range(200):
            yield f"- The desk wobbles at full height, item {'x' * n}.\n"

    model = Model(pieces=listing, form=filling(query="standing desk reviews"))
    _, heard = ask("Search the web for reviews of standing desks", Web(rows=[row(1)], pages={row(1)["href"]: page(1, "The desk wobbles at full height.")}), model)
    entry = heard[-1]["text"].split("### ")[1]
    assert entry.count("\n- ") == execution.NOTE_LINES
