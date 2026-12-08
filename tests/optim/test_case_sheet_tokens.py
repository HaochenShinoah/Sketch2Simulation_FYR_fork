"""The audit's tokens against the package ``sketch2sim.optim.case_sheet``.

It does for ``case_sheet`` what ``test_no_file_of_the_package_holds_a_token_of_the_audit`` of
``tests/optim/test_results_page.py`` does for ``results_page``: every file of the package, line by
line with its comments and docstrings, against the committed token list of
``tools/paper/audit_no_cs4.py``, with that audit's own matcher, loaded as
``tests/optim/r_s1_helpers.py`` loads it. The names of the package's files are fixed here, so that a
new file cannot stay unseen. A hit names the file and the line, never the token. The audit tool and
the package are not changed by this test.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "sketch2sim" / "optim" / "case_sheet"


def test_no_file_of_the_package_holds_a_token_of_the_audit(monkeypatch):
    from tests.optim import r_s1_helpers

    matcher = r_s1_helpers.p_s1_matcher(monkeypatch)
    files = sorted(path for path in PACKAGE.iterdir() if path.is_file())
    assert [path.name for path in files] == [
        "__init__.py",
        "__main__.py",
        "catalogue.py",
        "commands.py",
        "compare.py",
        "convert.py",
        "examples.py",
        "reader.py",
        "selfcheck.py",
        "source_convert.py",
        "tables.py",
        "writer.py",
    ]
    hits = []
    for path in files:
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if matcher.find(line):
                hits.append(f"{path.name}:{n}")
    assert hits == []
