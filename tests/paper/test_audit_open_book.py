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
