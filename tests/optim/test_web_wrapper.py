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


def _block(tmp_path: Path, *lines: str) -> Path:
    path = tmp_path / "block_list.txt"
    path.write_text("# made-up block list\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return path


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
    return ww.WebWrapper(tmp_path / "run", block_list=_block(tmp_path, "blocked.example", "https://open.example/closed/"), transport=web, clock=_clock())


def test_it_refuses_to_start_without_a_block_list(tmp_path, web):
    with pytest.raises(ww.BlockListMissing):
        ww.WebWrapper(tmp_path / "run", block_list=None, transport=web)
    with pytest.raises(ww.BlockListMissing):
        ww.WebWrapper(tmp_path / "run", block_list=tmp_path / "missing.txt", transport=web)
    empty = tmp_path / "empty.txt"
    empty.write_text("# only a comment\n\n", encoding="utf-8")
    with pytest.raises(ww.BlockListMissing):
        ww.WebWrapper(tmp_path / "run", block_list=empty, transport=web)
    assert not (tmp_path / "run" / "web" / "web_log.jsonl").exists()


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
                    "page_file": page.page_file, "sha256": digest, "blocked": False, "error": None}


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
    wrapper = ww.WebWrapper(tmp_path / "run", block_list=_block(tmp_path, "blocked.example"), transport=None)
    with pytest.raises(ww.WebUnavailable):
        wrapper.search("made-up query")
    with pytest.raises(ww.WebUnavailable):
        wrapper.fetch("https://open.example/a")
    assert len(ww.read_log(tmp_path / "run")) == 2


def test_seq_goes_on_across_wrappers_of_one_run_folder(tmp_path, web):
    web.pages["https://open.example/a"] = (b"one", "text/plain")
    block = _block(tmp_path, "blocked.example")
    first = ww.WebWrapper(tmp_path / "run", block_list=block, transport=web)
    first.fetch("https://open.example/a")
    first.fetch("https://open.example/a")
    second = ww.WebWrapper(tmp_path / "run", block_list=block, transport=web)
    second.fetch("https://open.example/a")
    assert [line["seq"] for line in ww.read_log(tmp_path / "run")] == [1, 2, 3]
    assert len(list((tmp_path / "run" / "web" / "pages").iterdir())) == 1  # one page, saved once


def test_every_line_has_exactly_the_fields_of_structure_section_9(tmp_path, wrapper, web):
    web.pages["https://open.example/a"] = (b"one", "text/plain")
    web.hits["q"] = [{"url": "https://open.example/a", "title": "", "snippet": ""}]
    wrapper.fetch("https://open.example/a")
    wrapper.search("q")
    with pytest.raises(ww.PageBlocked):
        wrapper.fetch("https://blocked.example/")
    for line in ww.read_log(tmp_path / "run"):
        assert set(line) | {"query", "url"} == set(ww.LOG_FIELDS)
        assert ("query" in line) != ("url" in line)
        assert line["error"] is None  # a saved page, a search and a refusal by the block list


def test_the_module_reaches_no_network_and_names_no_case():
    text = (ROOT / "sketch2sim" / "optim" / "web_wrapper.py").read_text(encoding="utf-8")
    imports = re.findall(r"^\s*(?:from|import) ([\w.]+)", text, flags=re.MULTILINE)
    for name in imports:
        assert name.split(".")[0] not in ("socket", "requests", "http", "httpx", "aiohttp"), name
        assert name != "urllib.request", name
    for word in ("cs4", "oracle", "toluene", "benzene", "pentan", "es22", "test2"):
        assert word not in text.lower(), word
    assert json.loads(json.dumps(list(ww.LOG_FIELDS))) == [
        "seq", "time_utc", "call_id", "query", "url", "page_file", "sha256", "blocked", "error"
    ]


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
