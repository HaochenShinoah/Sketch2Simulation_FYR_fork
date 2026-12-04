"""Stand-in tests of the audit of an open-book run (tools/paper/audit_open_book.py).

Two made-up plant folders in the fields of STRUCTURE.md sections 4.5 and 9: in the first
the planted number is written with origin web and must be traced to its saved page (check
b); in the second the same number is written with origin llm and must be listed under
check c. Every value, address and name is invented. No HYSYS, no model call, no web.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from tools.paper import audit_open_book as ob

PLANT = 37.25
PAGE = (
    "<html><head><style>.x{width:88.75px}</style></head><body>"
    "<p>Made-up page: the feed enters at 37.25 &deg;C and 1,200.5 kPa.</p>"
    "<script>var hidden = 99.99;</script></body></html>"
).encode("utf-8")
SHA = hashlib.sha256(PAGE).hexdigest()
RUN_ID = "20261204T120000Z-cccccc"


def _jsonl(path: Path, lines) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")


def _write(seq, value, source, ref, member="Temperature"):
    return {
        "seq": seq, "time_utc": "2026-12-04T12:00:00Z", "part": "round0", "round": 0, "hold": 1,
        "object_kind": "stream", "object_name": "FEED-Z", "member": member, "access": "set",
        "value": value, "unit": "C", "source": source, "ref": ref, "slot": "FEED-Z/T",
        "by": "builder", "call_id": "cb1", "ok": True, "error": None, "read_back": value, "read_back_ok": True,
    }


def make_plant(root: Path, *, origin: str, book: str = "open", blocked: bool = False) -> Path:
    run = root / f"plant_{origin}"
    pages = run / "web" / "pages"
    pages.mkdir(parents=True)
    (pages / "p1.html").write_bytes(PAGE)
    _jsonl(
        run / "web" / "web_log.jsonl",
        [{"seq": 1, "time_utc": "2026-12-04T11:59:00Z", "call_id": "cw1", "url": "https://example.invalid/made-up",
          "page_file": "pages/p1.html", "sha256": SHA, "blocked": blocked}],
    )
    _jsonl(run / "agents" / "llm_calls.jsonl", [{"call_id": "cw1", "agent": "builder", "try": 1, "outcome": "accepted"}])
    ref = SHA if origin == "web" else "cb1"
    _jsonl(
        run / "loop" / RUN_ID / "write_log.jsonl",
        [_write(1, PLANT, origin, ref), _write(2, 12.5, "answer", "ans-7", member="Pressure")],
    )
    (run / "loop" / RUN_ID / "loop_result.json").write_text(json.dumps({"solved": True, "book": book}), encoding="utf-8")
    (run / "run_case_command.json").write_text(json.dumps({"argv": ["--web"], "book": "open"}), encoding="utf-8")
    return run


def _result(run: Path) -> dict:
    return json.loads((run / "audit" / "open_book_audit.json").read_text(encoding="utf-8"))


def test_the_web_plant_is_traced_to_its_saved_page(tmp_path, capsys):
    run = make_plant(tmp_path, origin="web")
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_PASS
    result = _result(run)
    assert result["passed"] and result["web_values"] == 1 and result["pages"] == 1
    assert result["checks"]["b"] == {"passed": True, "problems": []}
    assert result["web_numbers_with_another_origin_count"] == 0
    assert result["format"] == "s2s-open-book-audit-1" and "significant digits" in result["method"]
    assert "PASS" in capsys.readouterr().out


def test_the_same_number_with_another_origin_is_listed_under_c(tmp_path, capsys):
    run = make_plant(tmp_path, origin="llm")
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_PASS  # (c) is for a reader; it does not fail
    result = _result(run)
    [other] = result["web_numbers_with_another_origin"]
    assert other["value"] == PLANT and other["source"] == "llm" and other["page_sha256"] == SHA
    assert result["checks"]["c"]["passed"] is None
    assert "(c) " in capsys.readouterr().out


def test_failures_of_a_b_d_and_e(tmp_path, capsys):
    # (a) a page changed after it was logged, and a logged page that is gone
    run = make_plant(tmp_path / "a", origin="web")
    (run / "web" / "pages" / "p1.html").write_bytes(PAGE + b" ")
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_FAIL
    problems = _result(run)["checks"]["a"]["problems"]
    assert any("hashes to" in p for p in problems)
    (run / "web" / "pages" / "p1.html").unlink()
    ob.main(["--run-folder", str(run)])
    assert any("does not exist" in p for p in _result(run)["checks"]["a"]["problems"])
    # (b) a web value its page does not hold; a ref that is no page; a blocked page
    run = make_plant(tmp_path / "b", origin="web")
    _jsonl(run / "loop" / RUN_ID / "write_log.jsonl", [_write(1, 37.5, "web", SHA), _write(2, 3.0, "web", "0" * 64)])
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_FAIL
    problems = _result(run)["checks"]["b"]["problems"]
    assert any("does not hold the value" in p for p in problems) and any("not the SHA-256" in p for p in problems)
    run = make_plant(tmp_path / "b2", origin="web", blocked=True)
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_FAIL
    assert any("blocked false" in p for p in _result(run)["checks"]["b"]["problems"])
    # (d) a web call that is not in the call log
    run = make_plant(tmp_path / "d", origin="web")
    _jsonl(run / "agents" / "llm_calls.jsonl", [{"call_id": "other"}])
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_FAIL
    assert _result(run)["checks"]["d"]["problems"]
    # (e) the build run says closed while it wrote a web value
    run = make_plant(tmp_path / "e", origin="web", book="closed")
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_FAIL
    assert any("loop_result.json: book is 'closed'" in p for p in _result(run)["checks"]["e"]["problems"])
    capsys.readouterr()


def test_the_page_text_rule():
    text = ob.page_text(PAGE)
    numbers = ob.page_numbers(text)
    assert ob.page_holds(text, numbers, 37.25)
    assert ob.page_holds(text, numbers, 1200.5)  # a thousands separator
    assert not ob.page_holds(text, numbers, 99.99)  # inside a script block
    assert not ob.page_holds(text, numbers, 88.75)  # inside a style block
    assert ob.page_holds(text, numbers, [37.25, 1200.5])
    assert not ob.page_holds(text, numbers, [37.25, 5.0])
    assert ob.page_holds(text, numbers, "feed enters")
    assert ob.page_holds(text, numbers, 37.3)  # the page's 37.25, rounded half up
    assert ob.page_holds(text, numbers, 37)  # and to two digits
    assert not ob.page_holds(text, numbers, 37.4)
    # a page that prints fewer digits than the written value does not hold it
    coarse = ob.page_text(b"<p>about 37 C, and 1200 kPa</p>")
    few = ob.page_numbers(coarse)
    assert not ob.page_holds(coarse, few, 37.25) and ob.page_holds(coarse, few, 37.0)
    assert ob.page_holds(coarse, few, 1200) and not ob.page_holds(coarse, few, 1200.5)
    assert [ob.written_digits(ob.Decimal(x)) for x in ("37.0", "1200", "0.05", "37.25", "1e-05")] == [2, 4, 1, 4, 1]
    assert ob.equal_at_fewer(few, ob.Decimal("37.25"))  # (c): equal at the page's two digits
    assert not ob.equal_at_fewer(ob.page_numbers("7"), ob.Decimal("7.25"))  # one digit: too few
    assert not ob.page_holds(text, numbers, float("nan"))


def test_the_log_is_checked_line_by_line_and_calls_need_an_id(tmp_path, capsys):
    run = make_plant(tmp_path, origin="web")
    _jsonl(
        run / "web" / "web_log.jsonl",
        [
            {"seq": 1, "time_utc": "t", "call_id": "cw1", "url": "https://example.invalid/a",
             "page_file": "pages/p1.html", "sha256": SHA, "blocked": False},
            {"seq": 2, "time_utc": "t", "call_id": "cw1", "url": "https://example.invalid/a",
             "page_file": "pages/p1.html", "sha256": "f" * 64, "blocked": False},  # a second line, wrong hash
            {"seq": 3, "time_utc": "t", "call_id": "cw1", "url": "https://example.invalid/b", "blocked": False},  # no page saved
            {"seq": 4, "time_utc": "t", "query": "made-up query", "blocked": True},  # no call_id
        ],
    )
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_FAIL
    result = _result(run)
    a = result["checks"]["a"]["problems"]
    assert any(p.startswith("web log seq 2:") and "hashes to" in p for p in a)
    assert any(p.startswith("web log seq 3:") and "no page_file" in p for p in a)
    assert not any(p.startswith("web log seq 1:") for p in a)
    assert result["checks"]["b"]["passed"]  # the line that agrees with the page reads blocked false
    assert result["checks"]["d"]["problems"] == ["web log seq 4: no call_id"]
    capsys.readouterr()


def test_a_ref_to_a_searchs_result_list_fails_b_and_c_reads_a_list_by_its_hits(tmp_path, capsys):
    """C-R's request of 2 Dec, 15:51: a value's ref names a fetched page (its log line has url),
    never a search's result list (its line has query), even when the list prints the value.
    (c) reads a result list by its hits' titles and snippets only: the query is the model's
    words and via is the wrapper's own record of the search, neither a page of the web."""
    run = make_plant(tmp_path, origin="web")
    listing = json.dumps(
        {
            "query": "made-up table 55.75",
            "hits": [{"url": "https://example.invalid/t", "title": "Made-up table: 12.5 kPa and 66.5 C", "snippet": ""}],
            "via": {"transport": "made-up", "usage": {"input_tokens": 8742}, "web_search_calls": 1},
        }
    ).encode("utf-8")
    list_sha = hashlib.sha256(listing).hexdigest()
    _add_log(
        run,
        [{"seq": 2, "time_utc": "t", "call_id": "cw1", "query": "made-up table 55.75", "page_file": "pages/list.json",
          "sha256": list_sha, "blocked": False, "dropped": [], "error": None}],
        pages=[("list.json", listing)],
    )
    _jsonl(
        run / "loop" / RUN_ID / "write_log.jsonl",
        [
            _write(1, PLANT, "web", SHA),  # a fetched page: traced
            _write(2, 12.5, "web", list_sha, member="Pressure"),  # the list prints it, and is no fetched page
            _write(3, 66.5, "llm", "cb1", member="T2"),  # a hit's title prints it: listed under (c)
            _write(4, 8742, "llm", "cb1", member="N"),  # only in via: not a web number
            _write(5, 55.75, "llm", "cb1", member="T3"),  # only in the query: not a web number
        ],
    )
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_FAIL
    result = _result(run)
    [problem] = result["checks"]["b"]["problems"]
    assert problem.startswith(f"{RUN_ID} seq 2 ") and "result list list.json of a search" in problem
    assert [(o["value"], o["page_file"]) for o in result["web_numbers_with_another_origin"]] == [(66.5, "list.json")]
    assert all(result["checks"][k]["passed"] for k in ("a", "d", "e"))
    capsys.readouterr()


def test_a_request_that_failed_saved_no_page_and_needs_none(tmp_path, capsys):
    """The wrapper's lines of a fetch that failed, of a fetch its cap refused and of a search
    that failed (C-R's web_wrapper.py at afccab1): url or query, blocked false, no page, an
    error. Check (a) asks a page only of a fetch line without an error."""
    run = make_plant(tmp_path, origin="web")
    none = {"final_url": None, "page_file": None, "sha256": None, "blocked": False, "block_reason": None}
    _add_log(
        run,
        [
            {"seq": 2, "time_utc": "t", "call_id": "cw1", "url": "https://example.invalid/fail", **none, "error": "OSError: made up"},
            {"seq": 3, "time_utc": "t", "call_id": "cw1", "url": "https://example.invalid/u", **none,
             "error": "WebCapReached: at most 10 pages per build run"},
            {"seq": 4, "time_utc": "t", "call_id": "cw1", "query": "made-up", "page_file": None, "sha256": None, "blocked": False,
             "dropped": None, "error": "WebUnavailable: the search failed: OSError"},
        ],
    )
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_PASS
    assert _result(run)["checks"]["a"] == {"passed": True, "problems": []}
    capsys.readouterr()


def test_c_reads_blocked_pages_too_and_e_needs_a_record_of_book(tmp_path, capsys):
    run = make_plant(tmp_path / "c", origin="llm", blocked=True)
    ob.main(["--run-folder", str(run)])
    [other] = _result(run)["web_numbers_with_another_origin"]
    assert other["page_blocked"] is True and other["value"] == PLANT
    run = make_plant(tmp_path / "e", origin="web")
    (run / "run_case_command.json").unlink()
    (run / "loop" / RUN_ID / "loop_result.json").unlink()
    assert ob.main(["--run-folder", str(run)]) == ob.EXIT_FAIL
    assert any("no file records book" in p for p in _result(run)["checks"]["e"]["problems"])
    capsys.readouterr()


def test_a_run_without_web_values_passes_and_the_script_runs_by_its_path(tmp_path):
    run = tmp_path / "no_web"
    run.mkdir()
    done = subprocess.run(
        [sys.executable, str(Path(ob.__file__)), "--run-folder", str(run), "--out", str(tmp_path / "r.json")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == ob.EXIT_PASS, done.stderr
    result = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert result["pages"] == 0 and result["web_values"] == 0 and result["passed"]
    assert ob.main(["--run-folder", str(tmp_path / "absent")]) == ob.EXIT_REFUSED


# -- check (f): the web block list (amendment 22, 22.6) ----------------------------------------

import pytest  # noqa: E402

CASES = json.loads((Path(__file__).with_name("web_block_cases.json")).read_text(encoding="utf-8"))


def _part(tmp_path: Path, name: str, lines) -> Path:
    path = tmp_path / name
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _parts(tmp_path: Path):
    return [ob.read_block_part(_part(tmp_path, "general.txt", CASES["general"])), ob.read_block_part(_part(tmp_path, "case.txt", CASES["case"]))]


def test_the_shared_matching_cases(tmp_path):
    parts = _parts(tmp_path)
    for case in CASES["cases"]:
        assert ob.block_reasons(case["address"], parts) == case["reasons"], case["address"]
    for case in CASES["texts"]:
        assert ob.page_text_reasons(case["text"].encode("utf-8"), parts) == case["reasons"], case["text"]


def test_malformed_parts_are_refused_by_line_number_only(tmp_path):
    for i, bad in enumerate(CASES["malformed"]):
        path = _part(tmp_path, f"bad{i}.txt", bad["part"])
        with pytest.raises(ob.Refused) as caught:
            ob.read_block_part(path)
        text = str(caught.value)
        if bad["line"] is not None:
            assert f"line {bad['line']}" in text, bad
        for entry in bad["part"][1:]:
            if not entry.startswith("#"):
                assert entry not in text, bad  # the entry itself is never printed


def _block_run(tmp_path: Path, parts_files, *, record=None) -> Path:
    run = make_plant(tmp_path, origin="web")
    parts = [ob.read_block_part(p) for p in parts_files]
    record = record if record is not None else {"parts": [{"kind": p.kind, "sha256": p.sha256, "entries": len(p.entries)} for p in parts]}
    (run / "web" / "block_list.json").write_text(json.dumps(record), encoding="utf-8")
    return run


def _add_log(run: Path, lines, pages=()) -> None:
    log = run / "web" / "web_log.jsonl"
    old = log.read_text(encoding="utf-8")
    for name, data in pages:
        (run / "web" / "pages" / name).write_bytes(data)
    log.write_text(old + "".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")


def test_f_passes_a_clean_run_and_fails_each_kind_of_leak(tmp_path, capsys):
    files = [_part(tmp_path, "general.txt", CASES["general"]), _part(tmp_path, "case.txt", CASES["case"])]
    args = ["--block-list", str(files[0]), "--block-list", str(files[1])]
    run = _block_run(tmp_path / "clean", files)
    refused_line = {"seq": 2, "call_id": "cw1", "url": "https://archive.example.org/x", "page_file": None, "sha256": None,
                    "blocked": True, "error": None, "block_reason": "general:2"}
    hashed_line = {"seq": 3, "call_id": "cw1", "url": "a" * 64, "final_url": "b" * 64, "page_file": None, "sha256": None,
                   "blocked": True, "error": None, "block_reason": "case:2"}
    _add_log(run, [refused_line, hashed_line])
    assert ob.main(["--run-folder", str(run), *args]) == ob.EXIT_PASS
    result = _result(run)
    assert result["checks"]["f"] == {"passed": True, "problems": []}
    assert [p["kind"] for p in result["block_list"]] == ["general", "case"]
    # a fetch that went out to a blocked place, a redirect to one, a kept hit, a title, a page text
    listing = json.dumps({"query": "q", "hits": [
        {"url": "https://allowed.example.io/a", "title": "fine", "snippet": ""},
        {"url": "https://shop.publisher.example.net/x", "title": "x", "snippet": ""},
        {"url": "https://allowed.example.io/b", "title": "An Example Title of the Source Paper", "snippet": ""},
    ]}).encode("utf-8")
    page = b"<html><body>See 10.0000/EXAMPLE.0001 for the source.</body></html>"
    leaky = _block_run(tmp_path / "leaky", files)
    _add_log(
        leaky,
        [
            {"seq": 2, "call_id": "cw1", "url": "http://search.example.com/q", "page_file": None, "sha256": None, "blocked": False},
            {"seq": 3, "call_id": "cw1", "url": "https://allowed.example.io/r", "final_url": "https://cache.example.io/web/1/https://journal.example.net/vol9/paper123",
             "page_file": None, "sha256": None, "blocked": False},
            {"seq": 4, "call_id": "cw1", "query": "q", "page_file": "pages/list.json", "sha256": hashlib.sha256(listing).hexdigest(), "blocked": True},
            {"seq": 5, "call_id": "cw1", "url": "https://allowed.example.io/p", "page_file": "pages/p2.html", "sha256": hashlib.sha256(page).hexdigest(), "blocked": False},
        ],
        pages=[("list.json", listing), ("p2.html", page)],
    )
    assert ob.main(["--run-folder", str(leaky), *args]) == ob.EXIT_FAIL
    problems = _result(leaky)["checks"]["f"]["problems"]
    assert "web log seq 2: its url is on the block list (general:4)" in problems
    assert "web log seq 3: its final_url is on the block list (case:3)" in problems
    assert "result list list.json, hit 1: on the block list (case:2)" in problems
    assert "result list list.json, hit 2: on the block list (case:5)" in problems
    assert "page p2.html: its text holds a text entry (case:4)" in problems
    assert len(problems) == 5
    assert "journal.example.net" not in capsys.readouterr().out  # an address or entry is never printed


def test_f_refuses_parts_that_differ_from_the_run(tmp_path, capsys):
    files = [_part(tmp_path, "general.txt", CASES["general"]), _part(tmp_path, "case.txt", CASES["case"])]
    args = ["--block-list", str(files[0]), "--block-list", str(files[1])]
    other = _part(tmp_path, "case2.txt", [*CASES["case"], "extra.example.org"])
    run = _block_run(tmp_path / "a", [files[0], other])  # the run recorded another case part
    assert ob.main(["--run-folder", str(run), *args]) == ob.EXIT_REFUSED
    run2 = _block_run(tmp_path / "b", files)
    (run2 / "web" / "block_list.json").unlink()
    assert ob.main(["--run-folder", str(run2), *args]) == ob.EXIT_REFUSED
    assert ob.main(["--run-folder", str(run2), "--block-list", str(files[0])]) == ob.EXIT_REFUSED  # one part only
    err = capsys.readouterr().err
    assert "differ from web/block_list.json" in err and "block_list.json is missing" in err and "one general and one case part" in err
    # without --block-list, (f) is not run and decides nothing
    assert ob.main(["--run-folder", str(run2)]) == ob.EXIT_PASS
    assert _result(run2)["checks"]["f"] == {"passed": None, "problems": []} and _result(run2)["block_list"] is None
    assert "(f) not run" in capsys.readouterr().out


def test_f_alone_fails_a_run_and_reads_each_line_by_its_kind(tmp_path, capsys):
    """Review 5: a run whose only fault is (f); a hashed address on a line that went out; a
    refusal after a redirect; a refused line with a saved page; a fetched JSON page that
    looks like a result list; a search whose query holds a text entry (listed, not failed)."""
    files = [_part(tmp_path, "general.txt", CASES["general"]), _part(tmp_path, "case.txt", CASES["case"])]
    args = ["--block-list", str(files[0]), "--block-list", str(files[1])]
    blocked_page = b"<html><body>a page from a cache</body></html>"
    run = _block_run(tmp_path / "only_f", files)
    _add_log(
        run,
        [{"seq": 2, "call_id": "cw1", "url": "https://archive.example.org/x", "page_file": "pages/p2.html",
          "sha256": hashlib.sha256(blocked_page).hexdigest(), "blocked": False}],
        pages=[("p2.html", blocked_page)],
    )
    assert ob.main(["--run-folder", str(run), *args]) == ob.EXIT_FAIL
    result = _result(run)
    assert all(result["checks"][k]["passed"] for k in ("a", "b", "d", "e"))
    assert result["checks"]["f"]["problems"] == ["web log seq 2: its url is on the block list (general:2)"]
    json_page = json.dumps({"query": "x", "hits": [], "note": "10.0000/example.0001"}).encode("utf-8")
    listing = json.dumps({"query": "q", "hits": []}).encode("utf-8")
    run2 = _block_run(tmp_path / "kinds", files)
    _add_log(
        run2,
        [
            {"seq": 2, "call_id": "cw1", "url": "c" * 64, "page_file": "pages/p3.html",
             "sha256": hashlib.sha256(blocked_page).hexdigest(), "blocked": False},
            {"seq": 3, "call_id": "cw1", "url": "https://journal.example.net/vol9/paper123", "final_url": "https://other.example.test/",
             "page_file": None, "sha256": None, "blocked": True},
            {"seq": 4, "call_id": "cw1", "url": "https://allowed.example.test/a", "page_file": "pages/p4.html",
             "sha256": hashlib.sha256(blocked_page).hexdigest(), "blocked": True},
            {"seq": 5, "call_id": "cw1", "url": "https://allowed.example.test/j", "page_file": "pages/data.json",
             "sha256": hashlib.sha256(json_page).hexdigest(), "blocked": False},
            {"seq": 6, "call_id": "cw1", "query": "An Example Title of the Source Paper", "page_file": "pages/list.json",
             "sha256": hashlib.sha256(listing).hexdigest(), "blocked": False},
        ],
        pages=[("p3.html", blocked_page), ("p4.html", blocked_page), ("data.json", json_page), ("list.json", listing)],
    )
    assert ob.main(["--run-folder", str(run2), *args]) == ob.EXIT_FAIL
    result = _result(run2)
    assert result["checks"]["f"]["problems"] == [
        "web log seq 2: its url is on the block list (not_checkable)",
        "web log seq 3: its url is on the block list (case:3)",
        "web log seq 4: refused (blocked true) and yet a page was saved",
        "page data.json: its text holds a text entry (case:4)",
    ]
    assert result["queries_with_text_entry"] == ["web log seq 6: the search's query holds a text entry (case:5)"]
    capsys.readouterr()
