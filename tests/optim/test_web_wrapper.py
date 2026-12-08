"""The web wrapper ``sketch2sim/optim/web_wrapper.py`` (stream C-R, task 5, point 1).

On a stand-in web: no network, made-up addresses and pages. The stand-in records every
request, so that a page on the block list is shown to be refused before any request.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path

import pytest

from sketch2sim.optim import web_wrapper as ww

ROOT = Path(__file__).resolve().parents[2]


class StandInWeb:
    """A made-up web: search hits and pages by address, redirects, failures on request."""

    def __init__(self):
        self.requests: list[tuple[str, str]] = []
        self.hits: dict[str, list[dict[str, str]]] = {}
        self.pages: dict[str, tuple[bytes, str]] = {}
        self.redirects: dict[str, str] = {}
        self.fail: set[str] = set()

    def search(self, query):
        self.requests.append(("search", query))
        if query in self.fail:
            raise OSError("made-up failure")
        return list(self.hits.get(query, []))

    def fetch(self, url):
        self.requests.append(("fetch", url))
        if url in self.fail:
            raise OSError("made-up failure")
        final = self.redirects.get(url, url)
        content, kind = self.pages[final]
        return content, kind, final


def _lines(path: Path, lines) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _part(path: Path, kind: str, *lines: str) -> Path:
    """One part of a made-up block list (format s2s-web-block-1): its first line, then ``lines``."""
    return _lines(path, [f"# s2s-web-block-1 {kind}", *lines])


def _blocks(tmp_path: Path, *lines: str, case: tuple[str, ...] = ("none",)) -> dict[str, Path]:
    """The two parts of a made-up block list: ``lines`` in the general part, ``case`` in the case part."""
    return {
        "block_general": _part(tmp_path / "block_general.txt", "general", *lines),
        "block_case": _part(tmp_path / "block_case.txt", "case", *case),
    }


def _clock():
    t = dt.datetime(2026, 12, 2, 6, 0, 0, tzinfo=dt.timezone.utc)
    step = dt.timedelta(seconds=1)
    state = {"t": t}

    def now():
        state["t"] += step
        return state["t"]

    return now


@pytest.fixture()
def web():
    return StandInWeb()


@pytest.fixture()
def wrapper(tmp_path, web):
    return ww.WebWrapper(tmp_path / "run", **_blocks(tmp_path, "blocked.example", "https://open.example/closed/"), transport=web, clock=_clock())


def test_a_fetch_is_saved_under_its_sha256_and_logged(tmp_path, wrapper, web):
    web.pages["https://open.example/a"] = (b"<html>made-up page 12.5</html>", "text/html; charset=utf-8")
    page = wrapper.fetch("https://open.example/a", call_id="call-1")
    digest = hashlib.sha256(b"<html>made-up page 12.5</html>").hexdigest()
    assert page.sha256 == digest and page.page_file == f"pages/{digest}.html"
    assert (tmp_path / "run" / "web" / page.page_file).read_bytes() == b"<html>made-up page 12.5</html>"
    assert wrapper.page_path(digest) == tmp_path / "run" / "web" / page.page_file
    assert "12.5" in page.text
    (line,) = ww.read_log(tmp_path / "run")
    assert line == {"seq": 1, "time_utc": "2026-12-02T06:00:01.000000Z", "call_id": "call-1", "url": "https://open.example/a",
                    "final_url": "https://open.example/a", "page_file": page.page_file, "sha256": digest, "blocked": False,
                    "block_reason": None, "error": None}


def test_a_search_saves_its_hits_and_drops_the_blocked_ones(tmp_path, wrapper, web):
    web.hits["made-up query"] = [
        {"url": "https://open.example/a", "title": "A", "snippet": "made-up snippet"},
        {"url": "https://www.blocked.example/b", "title": "B", "snippet": "must not reach the builder"},
        {"url": "https://sub.blocked.example/c", "title": "C", "snippet": "nor this"},
        {"url": "https://open.example/closed/d", "title": "D", "snippet": "nor this"},
    ]
    result = wrapper.search("made-up query", call_id="call-2")
    assert [h.url for h in result.hits] == ["https://open.example/a"] and result.dropped == 3
    saved = (tmp_path / "run" / "web" / result.page_file).read_text(encoding="utf-8")
    assert "blocked.example" not in saved and "closed" not in saved and "made-up snippet" in saved
    assert hashlib.sha256((tmp_path / "run" / "web" / result.page_file).read_bytes()).hexdigest() == result.sha256
    (line,) = ww.read_log(tmp_path / "run")
    assert line["query"] == "made-up query" and "url" not in line
    assert line["blocked"] is True and line["sha256"] == result.sha256 and line["page_file"] == result.page_file
    assert line["dropped"] == [
        {"url": "https://www.blocked.example/b", "block_reason": "general:2"},
        {"url": "https://sub.blocked.example/c", "block_reason": "general:2"},
        {"url": "https://open.example/closed/d", "block_reason": "general:3"},
    ]


@pytest.mark.parametrize("url", [
    "https://blocked.example/x",
    "http://www.blocked.example/y",
    "https://deep.sub.blocked.example/z",
    "HTTPS://Blocked.Example/upper",
    "https://open.example/closed/page",
    "not a url at all",
    "ftp://open.example/file",
    "https:///no-host",
])
def test_a_page_on_the_block_list_is_refused_before_any_request(tmp_path, wrapper, web, url):
    with pytest.raises(ww.PageBlocked):
        wrapper.fetch(url, call_id="call-3")
    assert web.requests == []
    (line,) = ww.read_log(tmp_path / "run")
    assert line["blocked"] is True and line["page_file"] is None and line["sha256"] is None
    assert list((tmp_path / "run" / "web" / "pages").iterdir()) == []


def test_a_page_not_on_the_list_is_fetched(wrapper, web):
    web.pages["https://notblocked.example/x"] = (b"made up", "text/plain")
    assert wrapper.fetch("https://notblocked.example/x").page_file.endswith(".txt")
    web.pages["https://open.example/closedish"] = (b"made up", "text/plain")
    assert wrapper.fetch("https://open.example/closedish").sha256


def test_a_redirect_to_a_blocked_page_is_dropped_unsaved(tmp_path, wrapper, web):
    web.redirects["https://open.example/r"] = "https://blocked.example/target"
    web.pages["https://blocked.example/target"] = (b"must not be saved", "text/html")
    with pytest.raises(ww.PageBlocked):
        wrapper.fetch("https://open.example/r")
    (line,) = ww.read_log(tmp_path / "run")
    assert line["blocked"] is True and line["url"] == "https://open.example/r" and line["page_file"] is None
    assert list((tmp_path / "run" / "web" / "pages").iterdir()) == []


def test_a_failed_request_has_its_line_too(tmp_path, wrapper, web):
    web.fail |= {"https://open.example/down", "failing query"}
    with pytest.raises(ww.WebUnavailable):
        wrapper.fetch("https://open.example/down")
    with pytest.raises(ww.WebUnavailable):
        wrapper.search("failing query")
    lines = ww.read_log(tmp_path / "run")
    assert [(x["seq"], x.get("url"), x.get("query"), x["page_file"], x["blocked"]) for x in lines] == [
        (1, "https://open.example/down", None, None, False),
        (2, None, "failing query", None, False),
    ]
    assert [x["error"] for x in lines] == ["OSError: made-up failure", "OSError: made-up failure"]
    assert all(x["sha256"] is None for x in lines)


class _AuthError(Exception):
    status_code = 401


def test_the_error_text_holds_no_key(tmp_path, wrapper, web):
    made_up_key = "sk-proj-madeUpKey0123456789abcdef"

    def failing_search(query):
        raise OSError(f"refused for {made_up_key} (Bearer abc123def456)")

    def failing_fetch(url):
        raise _AuthError(f"Incorrect API key provided: {made_up_key}")

    web.search = failing_search
    web.fetch = failing_fetch
    with pytest.raises(ww.WebUnavailable):
        wrapper.search("made-up query")
    with pytest.raises(ww.WebUnavailable):
        wrapper.fetch("https://open.example/a")
    search_line, fetch_line = ww.read_log(tmp_path / "run")
    assert search_line["error"].startswith("OSError: refused for [removed]")
    assert "abc123def456" not in search_line["error"]
    assert fetch_line["error"] == "_AuthError"
    assert made_up_key not in (tmp_path / "run" / "web" / "web_log.jsonl").read_text(encoding="utf-8")


def test_without_a_transport_every_request_is_refused(tmp_path):
    wrapper = ww.WebWrapper(tmp_path / "run", **_blocks(tmp_path, "blocked.example"), transport=None)
    with pytest.raises(ww.WebUnavailable):
        wrapper.search("made-up query")
    with pytest.raises(ww.WebUnavailable):
        wrapper.fetch("https://open.example/a")
    assert len(ww.read_log(tmp_path / "run")) == 2


def test_seq_goes_on_across_wrappers_of_one_run_folder(tmp_path, web):
    web.pages["https://open.example/a"] = (b"one", "text/plain")
    block = _blocks(tmp_path, "blocked.example")
    first = ww.WebWrapper(tmp_path / "run", **block, transport=web)
    first.fetch("https://open.example/a")
    first.fetch("https://open.example/a")
    second = ww.WebWrapper(tmp_path / "run", **block, transport=web)
    second.fetch("https://open.example/a")
    assert [line["seq"] for line in ww.read_log(tmp_path / "run")] == [1, 2, 3]
    assert len(list((tmp_path / "run" / "web" / "pages").iterdir())) == 1  # one page, saved once


def test_every_line_has_exactly_the_fields_of_its_kind(tmp_path, wrapper, web):
    """STRUCTURE.md section 9, with amendment 22, 22.6, sentences 7 and 8: a fetch line also
    carries final_url and block_reason, a search line dropped."""
    web.pages["https://open.example/a"] = (b"one", "text/plain")
    web.hits["q"] = [{"url": "https://open.example/a", "title": "", "snippet": ""}]
    wrapper.fetch("https://open.example/a")
    wrapper.search("q")
    with pytest.raises(ww.PageBlocked):
        wrapper.fetch("https://blocked.example/")
    lines = ww.read_log(tmp_path / "run")
    assert [tuple(line) for line in lines] == [ww.FETCH_FIELDS, ww.SEARCH_FIELDS, ww.FETCH_FIELDS]
    assert all(line["error"] is None for line in lines)  # a saved page, a search and a refusal by the block list
    assert ww.FETCH_FIELDS == ("seq", "time_utc", "call_id", "url", "final_url", "page_file", "sha256", "blocked", "block_reason", "error")
    assert ww.SEARCH_FIELDS == ("seq", "time_utc", "call_id", "query", "page_file", "sha256", "blocked", "dropped", "error")


def test_the_module_names_no_case_and_reaches_the_network_only_through_its_transport():
    """The network is reached by the standard library's urllib (a page) and the fork's client
    (a search), and the fork's client is imported only inside the live path, so that an
    import of the module loads no key."""
    import ast

    text = (ROOT / "sketch2sim" / "optim" / "web_wrapper.py").read_text(encoding="utf-8")
    top = set()
    for node in ast.parse(text).body:
        if isinstance(node, ast.Import):
            top |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            top.add(node.module)
    assert top <= {"__future__", "datetime", "hashlib", "html", "ipaddress", "json", "os", "re", "sys", "threading",
                   "unicodedata", "collections.abc", "dataclasses", "pathlib", "typing", "urllib.parse", "urllib.request"}, top
    imports = re.findall(r"^\s*(?:from|import) ([\w.]+)", text, flags=re.MULTILINE)
    for name in imports:
        assert name.split(".")[0] not in ("socket", "requests", "http", "httpx", "aiohttp"), name
    for word in ("cs4", "oracle", "toluene", "benzene", "pentan", "es22", "test2"):
        assert word not in text.lower(), word
    assert json.loads(json.dumps(list(ww.LOG_FIELDS))) == [
        "seq", "time_utc", "call_id", "query", "url", "final_url", "page_file", "sha256", "blocked", "block_reason",
        "dropped", "error"
    ]


# ---------------------------------------------------------------- the caps of a build run


def test_at_most_five_searches_per_run_folder_then_refused_and_logged(tmp_path, web):
    block = _blocks(tmp_path, "blocked.example")
    wrapper = ww.WebWrapper(tmp_path / "run", **block, transport=web, clock=_clock())
    web.fail.add("q0")
    with pytest.raises(ww.WebUnavailable):
        wrapper.search("q0")  # a failed search is a call too
    for i in range(1, ww.MAX_SEARCHES):
        wrapper.search(f"q{i}")
    with pytest.raises(ww.WebCapReached):
        wrapper.search("one more")
    assert [r for r in web.requests if r[0] == "search"] == [("search", f"q{i}") for i in range(ww.MAX_SEARCHES)]
    last = ww.read_log(tmp_path / "run")[-1]
    assert last["query"] == "one more" and last["error"].startswith("WebCapReached") and last["page_file"] is None
    again = ww.WebWrapper(tmp_path / "run", **block, transport=web)  # the count is the run folder's
    with pytest.raises(ww.WebCapReached):
        again.search("and another")
    assert len([r for r in web.requests if r[0] == "search"]) == ww.MAX_SEARCHES


def test_at_most_ten_pages_per_run_folder_and_a_refusal_by_the_list_is_no_request(tmp_path, web):
    for i in range(ww.MAX_FETCHES + 1):
        web.pages[f"https://open.example/p{i}"] = (f"page {i}".encode(), "text/plain")
    wrapper = ww.WebWrapper(tmp_path / "run", **_blocks(tmp_path, "blocked.example"), transport=web, clock=_clock())
    with pytest.raises(ww.PageBlocked):
        wrapper.fetch("https://blocked.example/x")
    for i in range(ww.MAX_FETCHES):
        wrapper.fetch(f"https://open.example/p{i}")
    with pytest.raises(ww.WebCapReached):
        wrapper.fetch(f"https://open.example/p{ww.MAX_FETCHES}")
    assert len([r for r in web.requests if r[0] == "fetch"]) == ww.MAX_FETCHES
    assert ww.read_log(tmp_path / "run")[-1]["error"].startswith("WebCapReached")


def test_a_new_wrapper_counts_a_redirect_to_a_listed_page_but_no_refusal_before_the_request(tmp_path, web):
    web.redirects["https://open.example/r"] = "https://blocked.example/t"
    web.pages["https://blocked.example/t"] = (b"made up", "text/plain")
    web.pages["https://open.example/a"] = (b"made up", "text/plain")
    block = _blocks(tmp_path, "blocked.example")
    first = ww.WebWrapper(tmp_path / "run", **block, transport=web, max_fetches=3)
    with pytest.raises(ww.PageBlocked):
        first.fetch("https://blocked.example/x")  # refused before any request: not counted
    with pytest.raises(ww.PageBlocked):
        first.fetch("https://open.example/r")  # a request, then refused: counted
    first.fetch("https://open.example/a")
    second = ww.WebWrapper(tmp_path / "run", **block, transport=web, max_fetches=3)
    second.fetch("https://open.example/a")
    with pytest.raises(ww.WebCapReached):
        second.fetch("https://open.example/a")
    assert len([r for r in web.requests if r[0] == "fetch"]) == 3


def test_the_caps_can_be_set_lower(tmp_path, web):
    wrapper = ww.WebWrapper(tmp_path / "run", **_blocks(tmp_path, "blocked.example"), transport=web,
                            max_searches=1, max_fetches=0)
    wrapper.search("q")
    with pytest.raises(ww.WebCapReached):
        wrapper.search("q again")
    with pytest.raises(ww.WebCapReached):
        wrapper.fetch("https://open.example/a")
    assert web.requests == [("search", "q")]


# ---------------------------------------------------------------- the web block list (amendment 22, 22.6)

GENERAL = ["cache.example.org", "label: mirrorproxy", "https://find.example.com/", "www.copies.example.com"]
CASE = ["press.example.net", "https://journal.example.net/v2/article77", "text: 10.9999/made.up.42", "text: A Made Up Title Of A Source"]
SHARED_CASES = ROOT / "tests" / "paper" / "web_block_cases.json"
ORACLE3_PART = ROOT / "docs" / "optimization" / "sprint" / "dev_cases" / "oracle3" / "web_block.txt"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture()
def blocks(tmp_path):
    return ww.BlockList.from_files(_part(tmp_path / "g.txt", "general", *GENERAL), _part(tmp_path / "c.txt", "case", *CASE))


def _made_up_wrapper(tmp_path, web, **kwargs):
    return ww.WebWrapper(tmp_path / "run", block_general=_part(tmp_path / "g.txt", "general", *GENERAL),
                         block_case=_part(tmp_path / "c.txt", "case", *CASE), transport=web, clock=_clock(), **kwargs)


@pytest.mark.parametrize(("address", "reason"), [
    ("https://cache.example.org/x", "general:2"),
    ("http://deep.cache.example.org/y", "general:2"),
    ("https://www.cache.example.org", "general:2"),
    ("https://CACHE.Example.org:443/a", "general:2"),
    ("http://cache.example.org:80/", "general:2"),
    ("https://cache.example.org./a", "general:2"),
    ("https://someone@cache.example.org/", "general:2"),
    ("https://cache.example.org/#/route", "general:2"),
    ("https://\uff43\uff41\uff43\uff48\uff45.example.org/x", "general:2"),  # full-width letters
    ("https://cache\u3002example\u3002org/", "general:2"),  # ideographic full stops
    ("https://notcache.example.org/", None),
    ("https://cache.example.org.other.test/", None),
    ("https://en.mirrorproxy.example.com/p", "general:3"),
    ("https://mirrorproxyx.example.com/", None),
    ("https://open.example.test/v?f=mirrorproxy.html", None),  # a file ending is no host
    ("http://find.example.com/q?x=1", "general:4"),  # http and https alike
    ("https://find.example.com", "general:4"),
    ("https://FIND.example.com/Q?X=1", "general:4"),
    ("https://find.example.com:8443/", None),
    ("https://copies.example.com/b", "general:5"),  # the entry's www. is dropped too
    ("https://journal.example.net/V2/Article77?ref=1", "case:3"),
    ("https://journal.example.net/v2/article%37%37", "case:3"),
    ("https://journal.example.net/v2/x/../article77", "case:3"),
    ("https://journal.example.net/v2/./article77", "case:3"),
    ("https://journal.example.net//v2//article77", "case:3"),
    ("https://journal.example.net/v2/article7", None),
    ("https://shop.press.example.net/i", "case:2"),
    ("https://keep.example.test/web/1/https://press.example.net/b", "case:2"),  # carried in the path
    ("https://keep.example.test/web/1/https:/press.example.net/b", "case:2"),
    ("https://keep.example.test/web/1/press.example.net/b", "case:2"),
    ("https://keep.example.test/search?q=cache:press.example.net/b", "case:2"),
    ("https://reader.example.test/view?url=press.example.net%2Fb", "case:2"),  # carried in the query
    ("https://reader.example.test/view?url=//press.example.net/b", "case:2"),
    ("https://reader.example.test/view?url%3Dpress.example.net", "case:2"),
    ("https://reader.example.test/view?u=https%3A%2F%2Fjournal.example.net%2Fv2%2Farticle77", "case:3"),
    ("https://r.example.test/a?u=https%3A%2F%2Fr2.example.test%2Fb%3Fu%3Dhttps%253A%252F%252Fpress.example.net", "case:2"),
    ("https://doi.example.org/10.9999/made.up.42", "case:4"),  # a text entry in an address
    ("https://site.example.test/a%20made%20up%20title%20of%20a%20source", "case:5"),
    ("https://site.example.test/s?q=a+made+up+title+of+a+source", "case:5"),
    ("ftp://cache.example.org/x", "not_checkable"),
    ("https:///nohost", "not_checkable"),
    ("https://open.example.test:99999/", "not_checkable"),
    ("https://cache.example.org\\.x.test/", "not_checkable"),
    ("https://open .example.test/", "not_checkable"),
    ("not an address", "not_checkable"),
    ("", "not_checkable"),
    ("https://open.example.test/page", None),
])
def test_the_matching_of_sentence_5(blocks, address, reason):
    assert blocks.reasons(address) == ([reason] if reason else [])
    assert blocks.reason(address) == reason
    assert blocks.blocks(address) is (reason is not None)


def test_the_logged_reason_prefers_the_case_part_then_the_lowest_line(tmp_path):
    blocks = ww.BlockList.from_files(_part(tmp_path / "g.txt", "general", "press.example.net"),
                                     _part(tmp_path / "c.txt", "case", "press.example.net", *(f"x{i}.example.test" for i in range(8)),
                                           "https://press.example.net/"))
    assert blocks.reasons("https://press.example.net/a") == ["case:11", "case:2", "general:2"]  # sorted as P-S1's audit sorts
    assert blocks.reason("https://press.example.net/a") == "case:2"  # the case part first, then the lowest line


@pytest.mark.parametrize(("text", "reason"), [
    (b'<html><head><meta name="citation_doi" content="10.9999/made.up.42"></head><body>x</body></html>', "case:4"),
    (b"<p>A Made Up Title&nbsp;Of A Source</p>", "case:5"),
    (b"<p>A Made Up <i>Title</i>\nof a source</p>", "case:5"),
    ("<p>A \uff2d\uff41\uff44\uff45 Up Title Of A Source</p>".encode(), "case:5"),  # full-width letters
    (b"<p>Another made-up title of another source</p>", None),
])
def test_a_text_entry_is_found_in_a_pages_text_and_in_its_raw_text(blocks, text, reason):
    assert blocks.page_reasons(text) == ([reason] if reason else [])


def _shared_cases() -> dict:
    """P-S1's stand-in cases of the matching (its request to C-R of 2 December, about 23:20;
    amendment 22, 22.6), read where the tree holds them: a build of sprint/int-gen-1."""
    if not SHARED_CASES.is_file():
        pytest.skip("P-S1's tests/paper/web_block_cases.json is not in this tree")
    data = json.loads(SHARED_CASES.read_text(encoding="utf-8"))
    assert data["format"] == "s2s-web-block-cases-1"
    return data


def test_the_wrapper_agrees_with_p_s1s_shared_cases(tmp_path):
    data = _shared_cases()
    blocks = ww.BlockList.from_files(_lines(tmp_path / "g.txt", data["general"]), _lines(tmp_path / "c.txt", data["case"]))
    assert [(c["address"], blocks.reasons(c["address"])) for c in data["cases"]] == [(c["address"], c["reasons"]) for c in data["cases"]]
    assert [blocks.page_reasons(t["text"].encode("utf-8")) for t in data["texts"]] == [t["reasons"] for t in data["texts"]]


def test_a_malformed_part_of_p_s1s_shared_cases_is_refused_at_its_line(tmp_path):
    data = _shared_cases()
    for i, case in enumerate(data["malformed"]):
        kind = "case" if case["part"][0].endswith(" case") else "general"
        with pytest.raises(ww.BlockListRefused) as caught:
            ww.read_block_part(_lines(tmp_path / f"m{i}.txt", case["part"]), kind)
        assert caught.value.line == case["line"], case


@pytest.mark.parametrize(("kind", "lines", "line"), [
    ("general", ["*.cache.example.org"], 2),
    ("general", ["https://*.cache.example.org/"], 2),
    ("general", ["cache .example.org"], 2),
    ("general", ["cache.example.org  # a cache"], 2),
    ("general", ["keep: cache.example.org"], 2),
    ("general", ["text: some made-up words"], 2),
    ("general", ["none"], 2),
    ("general", ["localhost"], 2),  # one label: written as label:
    ("general", ["cache.example.org", "", "# a comment", "   ", "https://*.x.example.org/"], 6),
    ("case", ["none", "press.example.net"], 2),
    ("case", ["press.example.net", "none"], 3),
    ("case", ["ftp://press.example.net/x"], 2),
    ("case", ["label: a.b"], 2),
    ("case", ["label:"], 2),
    ("case", ["text:   "], 2),
])
def test_a_malformed_line_is_refused_by_its_number_never_its_text(tmp_path, kind, lines, line):
    with pytest.raises(ww.BlockListMalformed) as caught:
        ww.read_block_part(_part(tmp_path / "p.txt", kind, *lines), kind)
    assert (caught.value.part, caught.value.line) == (kind, line)
    assert f"line {line}" in str(caught.value)
    for text in lines:
        assert not text.strip() or text.strip() not in str(caught.value), text


@pytest.mark.parametrize(("kind", "first"), [
    ("general", "# another made-up list"),
    ("general", "# s2s-web-block-1 General"),
    ("general", "# s2s-web-block-1 case"),  # a case part given as the general part
    ("case", "# s2s-web-block-1 general"),
    ("case", ""),
    ("case", "press.example.net"),
])
def test_a_part_without_its_own_first_line_is_refused_at_line_1(tmp_path, kind, first):
    path = tmp_path / "p.txt"
    path.write_text(first + "\npress.example.net\n", encoding="utf-8")
    with pytest.raises(ww.BlockListMalformed) as caught:
        ww.read_block_part(path, kind)
    assert (caught.value.part, caught.value.line) == (kind, 1)


def test_it_refuses_to_start_without_both_parts_of_the_block_list(tmp_path, web):
    parts = _blocks(tmp_path, "blocked.example")
    for kwargs in (
        {"block_general": parts["block_general"], "block_case": None},
        {"block_general": None, "block_case": parts["block_case"]},
        {"block_general": parts["block_general"], "block_case": tmp_path / "missing.txt"},
        {"block_general": tmp_path / "missing.txt", "block_case": parts["block_case"]},
    ):
        with pytest.raises(ww.BlockListMissing):
            ww.WebWrapper(tmp_path / "run", transport=web, **kwargs)
    with pytest.raises(TypeError):
        ww.WebWrapper(tmp_path / "run", transport=web)  # the case part has no default
    only_comments = _part(tmp_path / "comments.txt", "case", "# only a comment", "")
    with pytest.raises(ww.BlockListMissing) as caught:
        ww.WebWrapper(tmp_path / "run", block_general=parts["block_general"], block_case=only_comments, transport=web)
    assert (caught.value.part, caught.value.line) == ("case", None)
    latin = tmp_path / "latin.txt"
    latin.write_bytes(b"# s2s-web-block-1 case\n\xe9t\xe9.example.test\n")  # not UTF-8
    with pytest.raises(ww.BlockListMissing):
        ww.WebWrapper(tmp_path / "run", block_general=parts["block_general"], block_case=latin, transport=web)
    malformed = _part(tmp_path / "malformed.txt", "case", "*.example.test")
    with pytest.raises(ww.BlockListMalformed):
        ww.WebWrapper(tmp_path / "run", block_general=parts["block_general"], block_case=malformed, transport=web)
    assert not (tmp_path / "run").exists()  # nothing is written before both parts are read
    assert issubclass(ww.BlockListMissing, ww.BlockListRefused) and issubclass(ww.BlockListMalformed, ww.BlockListRefused)
    assert issubclass(ww.BlockListRefused, ww.WebError)


def test_the_general_part_is_the_repositorys_unless_another_is_given(tmp_path, web):
    assert ww.GENERAL_PART == ROOT / "sketch2sim" / "optim" / "web_block_general.txt"
    ww.WebWrapper(tmp_path / "run", block_case=_part(tmp_path / "c.txt", "case", "none"), transport=web)
    record = json.loads((tmp_path / "run" / "web" / "block_list.json").read_text(encoding="utf-8"))
    general = ww.read_block_part(ww.GENERAL_PART, "general")
    assert record["parts"][0] == {"kind": "general", "sha256": _sha(ww.GENERAL_PART), "entries": len(general.entries)}
    assert general.sha256 == _sha(ww.GENERAL_PART)


def test_the_wrapper_writes_web_block_list_json_when_it_starts(tmp_path, web):
    general = _part(tmp_path / "g.txt", "general", *GENERAL)
    case = tmp_path / "made_up_case_part.txt"
    # a byte order mark and CRLF: the SHA-256 is over the part's bytes as they stand (P-S1's reading)
    case.write_bytes(("\ufeff# s2s-web-block-1 case\r\n# a comment\r\n" + "\r\n".join(CASE) + "\r\n").encode("utf-8"))
    ww.WebWrapper(tmp_path / "run", block_general=general, block_case=case, transport=web)
    path = tmp_path / "run" / "web" / "block_list.json"
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "format": "s2s-web-block-record-1",
        "parts": [
            {"kind": "general", "sha256": _sha(general), "entries": 4},
            {"kind": "case", "sha256": _sha(case), "entries": 4},
        ],
    }
    text = path.read_text(encoding="utf-8").lower()
    for word in ("made_up_case_part", "press.example", "journal", "made.up.42", "made up title", str(tmp_path).lower()):
        assert word not in text, word
    assert ww.read_log(tmp_path / "run") == []


def test_a_run_folder_keeps_one_block_list(tmp_path, web):
    parts = _blocks(tmp_path, "blocked.example")
    ww.WebWrapper(tmp_path / "run", transport=web, **parts)
    ww.WebWrapper(tmp_path / "run", transport=web, **parts)  # the same parts: it starts again
    other = _part(tmp_path / "other.txt", "case", "press.example.net")
    with pytest.raises(ww.BlockListRefused, match="block_list.json"):
        ww.WebWrapper(tmp_path / "run", transport=web, block_general=parts["block_general"], block_case=other)


def test_a_fetch_line_carries_final_url_and_its_block_reason(tmp_path, web):
    wrapper = _made_up_wrapper(tmp_path, web)
    web.redirects["https://open.example.test/r1"] = "https://open.example.test/landing"
    web.pages["https://open.example.test/landing"] = (b"made up", "text/plain")
    web.redirects["https://open.example.test/r2"] = "https://press.example.net/book"
    web.pages["https://press.example.net/book"] = (b"made up", "text/plain")
    assert wrapper.fetch("https://open.example.test/r1").final_url == "https://open.example.test/landing"
    for url in ("http://CACHE.example.org:80/x", "https://open.example.test/r2", "https://open.example.test:99999/"):
        with pytest.raises(ww.PageBlocked):
            wrapper.fetch(url)
    assert [(x["url"], x["final_url"], x["blocked"], x["block_reason"], x["error"], x["page_file"]) for x in ww.read_log(tmp_path / "run")] == [
        ("https://open.example.test/r1", "https://open.example.test/landing", False, None, None, ww.read_log(tmp_path / "run")[0]["page_file"]),
        ("http://CACHE.example.org:80/x", None, True, "general:2", None, None),
        ("https://open.example.test/r2", "https://press.example.net/book", True, "case:2", None, None),
        ("https://open.example.test:99999/", None, True, "not_checkable", None, None),
    ]
    assert web.requests == [("fetch", "https://open.example.test/r1"), ("fetch", "https://open.example.test/r2")]
    assert len(list((tmp_path / "run" / "web" / "pages").iterdir())) == 1


@pytest.mark.parametrize(("page", "reason"), [
    (b'<html><head><meta name="citation_doi" content="10.9999/made.up.42"></head><body>x</body></html>', "case:4"),
    (b"<p>A Made Up&nbsp;Title <i>Of</i>\nA source</p>", "case:5"),
])
def test_a_fetched_page_whose_text_holds_a_text_entry_is_refused_unsaved(tmp_path, web, page, reason):
    wrapper = _made_up_wrapper(tmp_path, web, max_fetches=2)
    web.pages["https://open.example.test/p"] = (page, "text/html")
    web.pages["https://open.example.test/q"] = (b"made up", "text/plain")
    with pytest.raises(ww.PageBlocked):
        wrapper.fetch("https://open.example.test/p")
    (line,) = ww.read_log(tmp_path / "run")
    assert (line["blocked"], line["block_reason"], line["error"], line["final_url"]) == (True, reason, None, "https://open.example.test/p")
    assert line["page_file"] is None and line["sha256"] is None
    assert list((tmp_path / "run" / "web" / "pages").iterdir()) == []
    wrapper.fetch("https://open.example.test/q")  # the refused page was a request: the cap of 2 is reached
    with pytest.raises(ww.WebCapReached):
        wrapper.fetch("https://open.example.test/q")
    again = ww.WebWrapper(tmp_path / "run", block_general=tmp_path / "g.txt", block_case=tmp_path / "c.txt", transport=web, max_fetches=2)
    with pytest.raises(ww.WebCapReached):
        again.fetch("https://open.example.test/q")


def test_a_search_line_names_each_dropped_hit_with_its_reason(tmp_path, web):
    wrapper = _made_up_wrapper(tmp_path, web)
    web.hits["q"] = [
        {"url": "https://open.example.test/a", "title": "A made-up page", "snippet": ""},
        {"url": "https://shop.press.example.net/i", "title": "", "snippet": ""},
        {"url": "https://open.example.test/b", "title": "A Made  Up Title of a Source", "snippet": ""},
        {"url": "https://reader.example.test/view?url=cache.example.org%2Fx", "title": "", "snippet": ""},
        {"url": "", "title": "no address", "snippet": ""},
        {"url": "https://open.example.test/c", "title": "", "snippet": "see 10.9999/made.up.42"},
    ]
    result = wrapper.search("q", call_id="c1")
    assert [h.url for h in result.hits] == ["https://open.example.test/a"] and result.dropped == 5
    (line,) = ww.read_log(tmp_path / "run")
    assert line["blocked"] is True and line["error"] is None
    assert line["dropped"] == [
        {"url": "https://shop.press.example.net/i", "block_reason": "case:2"},
        {"url": "https://open.example.test/b", "block_reason": "case:5"},
        {"url": "https://reader.example.test/view?url=cache.example.org%2Fx", "block_reason": "general:2"},
        {"url": "", "block_reason": "not_checkable"},
        {"url": "https://open.example.test/c", "block_reason": "case:4"},
    ]
    saved = (tmp_path / "run" / "web" / result.page_file).read_text(encoding="utf-8")
    for word in ("press.example", "Made  Up Title", "made.up.42", "cache.example.org"):
        assert word not in saved, word
    web.hits["clean"] = [{"url": "https://open.example.test/a", "title": "A made-up page", "snippet": ""}]
    wrapper.search("clean")
    last = ww.read_log(tmp_path / "run")[-1]
    assert (last["blocked"], last["dropped"]) == (False, [])


def test_a_query_that_holds_a_text_entry_is_not_refused(tmp_path, web):
    """22.6 blocks addresses, hits and pages, not a query (P-S1's audit lists such a query)."""
    wrapper = _made_up_wrapper(tmp_path, web)
    assert wrapper.search("A Made Up Title Of A Source").hits == ()
    (line,) = ww.read_log(tmp_path / "run")
    assert (line["blocked"], line["dropped"], line["error"]) == (False, [], None)


def test_a_failed_or_capped_request_has_no_final_url_and_no_dropped_list(tmp_path, web):
    wrapper = _made_up_wrapper(tmp_path, web, max_searches=1, max_fetches=0)
    web.fail.add("down")
    with pytest.raises(ww.WebUnavailable):
        wrapper.search("down")
    with pytest.raises(ww.WebCapReached):
        wrapper.search("again")
    with pytest.raises(ww.WebCapReached):
        wrapper.fetch("https://open.example.test/a")
    assert [(x.get("dropped", "-"), x.get("final_url", "-"), x.get("block_reason", "-")) for x in ww.read_log(tmp_path / "run")] == [
        (None, "-", "-"), (None, "-", "-"), ("-", None, None)]


BLOCKED_BY_THE_GENERAL_PART = [
    "https://web.archive.org/web/2020/https://made-up.example.test/page",
    "https://archive.ph/made-up",
    "https://webcache.googleusercontent.com/search?q=cache:made-up.example.test/x",
    "https://made-up-example-test.translate.goog/x",
    "https://r.jina.ai/https://made-up.example.test/",
    "https://www.scribd.com/document/1/made-up",
    "https://www.researchgate.net/publication/1_made_up",
    "https://sci-hub.se/10.0000/made.up",
    "https://libgen.rs/book/index.php?md5=made-up",
    "https://www.google.com/search?q=made+up",
    "https://books.google.co.uk/books?id=made-up",
    "https://www.bing.com/search?q=made+up",
    "https://duckduckgo.com/html/?q=made+up",
    "https://www.semanticscholar.org/paper/made-up",
    "https://ezproxy.lib.made-up.example.test/login?url=https://made-up.example.test/",
    # kind (d), amendment 23, point 1, and amendment 252, 252.4 point 5: this public repository,
    # the private one in which it was built, the one it was forked from (README.md names it),
    # their raw-file hosts and their copies
    "https://github.com/HaochenShinoah/Sketch2Solve/blob/main/README.md",
    "https://haochenshinoah.github.io/Sketch2Solve/",
    "https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork/blob/main/README.md",
    "http://www.github.com/haochenshinoah/sketch2simulation_fyr_fork.git",
    "https://github.com/OptiMaL-PSE-Lab/Sketch2Simulation/tree/main/sketch2sim",
    "https://raw.githubusercontent.com/HaochenShinoah/Sketch2Simulation_FYR_fork/main/README.md",
    "https://media.githubusercontent.com/media/made-up/made-up/main/made_up.xlsx",
    "https://codeload.github.com/OptiMaL-PSE-Lab/Sketch2Simulation/zip/refs/heads/main",
    "https://api.github.com/repos/HaochenShinoah/Sketch2Simulation_FYR_fork/contents/README.md",
    "https://haochenshinoah.github.io/Sketch2Simulation_FYR_fork/",
    "https://cdn.jsdelivr.net/gh/OptiMaL-PSE-Lab/Sketch2Simulation@main/README.md",
    "https://raw.githack.com/made-up/made-up/main/made_up.py",
    "https://sourcegraph.com/github.com/HaochenShinoah/Sketch2Simulation_FYR_fork",
    "https://deepwiki.com/OptiMaL-PSE-Lab/Sketch2Simulation",
    "https://made-up.example.test/read?u=https%3A%2F%2Fgithub.com%2FHaochenShinoah%2FSketch2Simulation_FYR_fork",
]
OPEN_UNDER_THE_GENERAL_PART = [
    "https://webbook.nist.gov/chemistry/",
    "https://en.wikipedia.org/wiki/Distillation",
    "https://pubchem.ncbi.nlm.nih.gov/compound/made-up",
    "https://www.engineeringtoolbox.com/made-up-d_1.html",
    "https://made-up.example.test/handbook/table",
    # kind (d) names three repositories, not the host github.com
    "https://github.com/made-up-owner/made-up-repository",
    "https://cdn.jsdelivr.net/npm/made-up@1.0.0/index.js",
]


def test_the_general_part_of_the_repository_keeps_out_kinds_a_to_d_and_names_no_case(tmp_path):
    part = ww.read_block_part(ww.GENERAL_PART, "general")
    assert {e.kind for e in part.entries} <= {"host", "label", "prefix"} and len(part.entries) >= 30
    text = ww.GENERAL_PART.read_text(encoding="utf-8")
    comments = [line for line in text.splitlines() if line.startswith("#")]
    for kind in ("(a)", "(b)", "(c)", "(d)"):
        assert any(line.startswith(f"# {kind}") for line in comments), kind
    for word in ("cs4", "oracle", "es22", "test2", "toluene", "benzene", "pentan"):
        assert word not in text.lower(), word
    blocks = ww.BlockList(part, ww.read_block_part(_part(tmp_path / "c.txt", "case", "none"), "case"))
    for address in BLOCKED_BY_THE_GENERAL_PART:
        reasons = blocks.reasons(address)
        assert reasons and all(r.startswith("general:") for r in reasons), address
    for address in OPEN_UNDER_THE_GENERAL_PART:
        assert blocks.reasons(address) == [], address


def test_oracle_3s_case_part_holds_only_none():
    part = ww.read_block_part(ORACLE3_PART, "case")
    assert [e.kind for e in part.entries] == ["none"]
    blocks = ww.BlockList(ww.read_block_part(ww.GENERAL_PART, "general"), part)
    assert blocks.reasons("https://made-up.example.test/handbook/table") == []


# ---------------------------------------------------------------- the endpoint transport (point 7)


class _Responses:
    def __init__(self, owner):
        self.owner = owner

    def create(self, **request):
        self.owner.requests.append(request)
        answer = self.owner.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer


class StandInEndpoint:
    """A made-up Responses endpoint: it records each request and answers in turn."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.requests: list[dict] = []
        self.options: list[dict] = []
        self.responses = _Responses(self)

    def with_options(self, **options):
        self.options.append(options)
        return self


def _answer(*, sources=(), citations=(), text="", searched=True, rid="resp_madeup_1", model="made-up-model"):
    output = []
    if searched:
        output.append({"type": "web_search_call", "status": "completed",
                       "action": {"type": "search", "query": "q", "sources": [{"type": "url", "url": u} for u in sources]}})
    notes = [{"type": "url_citation", "url": u, "title": t, "start_index": s, "end_index": e} for (u, t, s, e) in citations]
    output.append({"type": "message", "content": [{"type": "output_text", "text": text, "annotations": notes}]})
    return {"id": rid, "model": model, "status": "completed", "output": output, "usage": {"input_tokens": 100, "output_tokens": 20}}


class _BadRequest(Exception):
    status_code = 400


class _Response:
    def __init__(self, content, kind, final):
        self._content, self.headers, self._final = content, {"Content-Type": kind}, final

    def read(self, n=-1):
        return self._content if n is None or n < 0 else self._content[:n]

    def geturl(self):
        return self._final

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class StandInOpener:
    """A made-up urllib opener: pages by address, each with its content type and final address."""

    def __init__(self, pages):
        self.pages, self.requests = pages, []

    def open(self, request, timeout=None):
        self.requests.append((request.full_url, dict(request.header_items()), timeout))
        return _Response(*self.pages[request.full_url])


def test_a_search_is_one_call_of_the_endpoints_web_search_tool():
    text = "First page. Second page."
    endpoint = StandInEndpoint(_answer(
        sources=["https://one.example/a", "https://two.example/b", "https://one.example/a"],
        citations=[("https://two.example/b", "Two", 12, 24)], text=text))
    hits = ww.EndpointTransport(client=endpoint, model="gpt-6-made-up").search("made-up query")
    assert [h["url"] for h in hits] == ["https://one.example/a", "https://two.example/b"]  # the sources, each once
    assert (hits[0]["title"], hits[0]["snippet"]) == ("", "")
    assert (hits[1]["title"], hits[1]["snippet"]) == ("Two", "")  # no word of the model's answer
    (request,) = endpoint.requests
    assert request["tools"] == [{"type": "web_search"}]
    assert request["include"] == ["web_search_call.action.sources"]
    assert request["store"] is False and request["reasoning"] == {"effort": ww.SEARCH_EFFORT}
    assert request["model"] == "gpt-6-made-up" and "made-up query" in request["input"]
    assert endpoint.options == [{"max_retries": 0, "timeout": ww.SEARCH_TIMEOUT_S}]
    assert hits.meta == {
        "transport": "endpoint web_search", "model": "made-up-model", "requested_model": "gpt-6-made-up",
        "response_id": "resp_madeup_1", "status": "completed", "route": "sources", "web_search_calls": 1,
        "include_refused": False, "usage": {"input_tokens": 100, "output_tokens": 20},
    }


def test_without_sources_the_hits_come_from_the_url_citations():
    endpoint = StandInEndpoint(_answer(citations=[("https://a.example/1", "A", 0, 6), ("https://b.example/2", "B", 7, 12)],
                                       text="Alpha. Beta."))
    hits = ww.EndpointTransport(client=endpoint, model="made-up-chat-model").search("q")
    assert [(h["url"], h["title"], h["snippet"]) for h in hits] == [
        ("https://a.example/1", "A", ""), ("https://b.example/2", "B", "")]
    assert hits.meta["route"] == "citations"
    assert "reasoning" not in endpoint.requests[0]  # not a reasoning model


def test_a_call_that_did_not_search_gives_no_hit():
    hits = ww.EndpointTransport(client=StandInEndpoint(_answer(searched=False, text="none")), model="m").search("q")
    assert list(hits) == [] and hits.meta["route"] == "none" and hits.meta["web_search_calls"] == 0


def test_the_hits_of_one_search_are_capped():
    sources = [f"https://s{i}.example/" for i in range(ww.MAX_HITS + 5)]
    hits = ww.EndpointTransport(client=StandInEndpoint(_answer(sources=sources)), model="m").search("q")
    assert [h["url"] for h in hits] == sources[: ww.MAX_HITS]


def test_an_endpoint_that_refuses_the_sources_is_asked_once_more_without_them():
    endpoint = StandInEndpoint(_BadRequest("Invalid value for 'include': web_search_call.action.sources"),
                               _answer(citations=[("https://a.example/", "A", 0, 1)], text="A"))
    hits = ww.EndpointTransport(client=endpoint, model="m").search("q")
    assert len(endpoint.requests) == 2 and "include" not in endpoint.requests[1]
    assert hits.meta["include_refused"] is True and hits.meta["route"] == "citations"


def test_any_other_refusal_is_not_asked_again():
    endpoint = StandInEndpoint(_BadRequest("Invalid value for 'tools'"), _answer())
    with pytest.raises(_BadRequest):
        ww.EndpointTransport(client=endpoint, model="m").search("q")
    assert len(endpoint.requests) == 1


def test_the_saved_result_list_names_the_call_but_no_blocked_page_and_no_word_of_the_model(tmp_path):
    endpoint = StandInEndpoint(_answer(sources=["https://blocked.example/x", "https://open.example/y"],
                                       citations=[("https://open.example/y", "Y", 0, 25)],
                                       text="The made-up value is 41.97 units."))
    wrapper = ww.WebWrapper(tmp_path / "run", **_blocks(tmp_path, "blocked.example"),
                            transport=ww.EndpointTransport(client=endpoint, model="m"), clock=_clock())
    result = wrapper.search("q", call_id="c1")
    assert [h.url for h in result.hits] == ["https://open.example/y"] and result.dropped == 1
    saved = (tmp_path / "run" / "web" / result.page_file).read_text(encoding="utf-8")
    via = json.loads(saved)["via"]
    assert (via["model"], via["response_id"], via["route"]) == ("made-up-model", "resp_madeup_1", "sources")
    assert "blocked.example" not in saved and "41.97" not in saved and "made-up value" not in saved
    assert json.loads(saved)["hits"] == [{"url": "https://open.example/y", "title": "Y", "snippet": ""}]
    (line,) = ww.read_log(tmp_path / "run")
    assert line["blocked"] is True and line["error"] is None and line["call_id"] == "c1"


def test_a_page_is_fetched_with_the_standard_library_not_by_the_model():
    opener = StandInOpener({"https://open.example/a": (b"<p>made up</p>", "text/html; charset=utf-8", "https://open.example/b")})
    endpoint = StandInEndpoint()
    transport = ww.EndpointTransport(client=endpoint, model="m", opener=opener)
    assert transport.fetch("https://open.example/a") == (b"<p>made up</p>", "text/html; charset=utf-8", "https://open.example/b")
    ((url, headers, timeout),) = opener.requests
    assert url == "https://open.example/a" and headers["User-agent"] == ww.USER_AGENT and timeout == ww.FETCH_TIMEOUT_S
    assert endpoint.requests == []


def test_a_page_larger_than_the_cap_is_refused():
    opener = StandInOpener({"https://open.example/big": (b"x" * 11, "text/plain", "https://open.example/big")})
    transport = ww.EndpointTransport(client=StandInEndpoint(), model="m", opener=opener, max_page_bytes=10)
    with pytest.raises(ww.WebUnavailable, match="larger"):
        transport.fetch("https://open.example/big")


@pytest.mark.parametrize("url", ["file:///C:/made/up.txt", "ftp://open.example/x", "data:text/plain,x"])
def test_the_transport_fetches_only_http_and_https(url):
    opener = StandInOpener({})
    with pytest.raises(ww.WebUnavailable):
        ww.EndpointTransport(client=StandInEndpoint(), model="m", opener=opener).fetch(url)
    assert opener.requests == []


def test_the_real_opener_has_no_file_ftp_or_data_handler_and_no_redirect_off_http():
    import urllib.request

    opener = ww.http_opener()
    kinds = {type(h).__name__ for h in opener.handlers}
    assert not kinds & {"FileHandler", "FTPHandler", "CacheFTPHandler", "DataHandler"}, kinds
    handler = next(h for h in opener.handlers if isinstance(h, urllib.request.HTTPRedirectHandler))
    request = urllib.request.Request("https://open.example/a")
    with pytest.raises(ww.WebUnavailable):
        handler.redirect_request(request, None, 302, "Found", {}, "file:///C:/made/up.txt")
    assert handler.redirect_request(request, None, 302, "Found", {}, "https://open.example/b").full_url == "https://open.example/b"


def test_no_live_search_or_fetch_under_pytest(tmp_path):
    transport = ww.EndpointTransport()
    with pytest.raises(ww.WebUnavailable, match="pytest"):
        transport.search("q")
    with pytest.raises(ww.WebUnavailable, match="pytest"):
        transport.fetch("https://open.example/a")
    wrapper = ww.WebWrapper(tmp_path / "run", **_blocks(tmp_path, "blocked.example"), transport=transport)
    with pytest.raises(ww.WebUnavailable):
        wrapper.search("q")
    assert "pytest" in ww.read_log(tmp_path / "run")[-1]["error"]


@pytest.mark.parametrize(("environ", "under_pytest", "refused"), [
    ({}, False, True),
    ({"S2S_OPTIM_LIVE_LLM": "0"}, False, True),
    ({"S2S_OPTIM_LIVE_LLM": "1"}, False, False),
    ({"S2S_OPTIM_LIVE_LLM": "1"}, True, True),
])
def test_a_live_request_needs_the_live_switch(environ, under_pytest, refused):
    assert (ww.live_refusal("search", environ=environ, under_pytest=under_pytest) is not None) == refused


def test_an_injected_client_needs_a_model():
    with pytest.raises(ww.WebUnavailable, match="model"):
        ww.EndpointTransport(client=StandInEndpoint(_answer())).search("q")


def test_the_default_model_is_the_one_model_of_the_configuration():
    assert ww.default_model({"descriptor": "a", "basis": "a", "embeddings": "e"}) == "a"
    with pytest.raises(ww.WebUnavailable):
        ww.default_model({"descriptor": "a", "basis": "b"})


# ---------------------------------------------------------------- the plant (task 5, point 2)


def test_the_plant_makes_its_two_run_folders(tmp_path):
    from tests.optim import c_r_helpers as helpers

    a = helpers.make_plant(tmp_path / "plant_a", "a")
    b = helpers.make_plant(tmp_path / "plant_b", "b")
    for plant in (a, b):
        folder = plant["run_folder"]
        (line,) = ww.read_log(folder)
        assert line["url"] == helpers.PLANT_URL and line["blocked"] is False
        assert line["page_file"] == plant["page_file"] and line["sha256"] == plant["page_sha256"]
        calls = [json.loads(x) for x in (folder / "agents" / "llm_calls.jsonl").read_text(encoding="utf-8").splitlines()]
        assert [c["call_id"] for c in calls] == [line["call_id"]] == ["call-plant"]
        assert (folder / "loop" / plant["run_id"] / "loop_result.json").is_file()
        page = (folder / "web" / plant["page_file"]).read_text(encoding="utf-8")
        assert str(helpers.PLANT_NUMBER) in page
        assert hashlib.sha256((folder / "web" / plant["page_file"]).read_bytes()).hexdigest() == plant["page_sha256"]
        (write,) = [json.loads(x) for x in (folder / "loop" / plant["run_id"] / "write_log.jsonl").read_text(encoding="utf-8").splitlines()]
        assert write["value"] == helpers.PLANT_NUMBER
        assert json.loads((folder / "run_case_command.json").read_text(encoding="utf-8"))["book"] == "open"
    write_a = json.loads((a["run_folder"] / "loop" / a["run_id"] / "write_log.jsonl").read_text(encoding="utf-8"))
    write_b = json.loads((b["run_folder"] / "loop" / b["run_id"] / "write_log.jsonl").read_text(encoding="utf-8"))
    # run (a) names the saved page that holds the number; run (b) writes the same number as llm
    assert write_a["source"] == "web" and write_a["ref"] == a["page_sha256"]
    assert write_b["source"] == "llm" and write_b["ref"] == "call-plant"
    assert a["page_sha256"] == b["page_sha256"]


def test_the_plant_command_writes_both_folders(tmp_path):
    import subprocess
    import sys

    from tests.optim import c_r_helpers as helpers

    done = subprocess.run([sys.executable, str(helpers.HERE), "plant", str(tmp_path / "plants")], capture_output=True, timeout=120, check=True)
    lines = [json.loads(x) for x in done.stdout.decode("utf-8").splitlines()]
    assert [x["source"] for x in lines] == ["web", "llm"]
    for name in ("plant_a", "plant_b"):
        assert (tmp_path / "plants" / name / "web" / "web_log.jsonl").is_file()
