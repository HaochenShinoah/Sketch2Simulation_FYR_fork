"""Stand-in test of the move of the oracle record's path out of ``spec_manifest`` (amendment 16B, H5): the chain's
module keeps the attribute with no bench value, the bench module ``specification_exec`` holds the path, and the
attribute in ``spec_manifest``, when a bench run driver sets it, still points step D1 at another record.

Bench test: the bench path stands here (RULES.md rule 22 allows cs4 names in bench tests)."""

from __future__ import annotations

import ast
from pathlib import Path

from sketch2sim.optim import spec_manifest as sm

BENCH_RECORD = Path("tools/hysys_probes/results/probe16_cs4_oracle.json")


def _code_strings(path: Path) -> list[str]:
    """Every string constant of a module's code that is not a docstring: a bare string statement (a module, class,
    function or attribute docstring) is left out."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = {id(node.value) for node in ast.walk(tree)
                  if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)}
    return [node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings]


def test_spec_manifest_keeps_the_attribute_with_no_bench_value() -> None:
    assert "ORACLE_RECORD_PATH" in vars(sm) and sm.ORACLE_RECORD_PATH is None
    source = Path(sm.__file__).read_text(encoding="utf-8")
    assert "probe16_cs4_oracle" not in source and "tools/hysys_probes" not in source
    assert not [s for s in _code_strings(Path(sm.__file__)) if "cs4" in s.lower()]


def test_the_bench_module_holds_the_path_and_a_set_attribute_overrides_it(monkeypatch, tmp_path) -> None:
    from sketch2sim.optim import specification_exec as sx

    assert sx.ORACLE_RECORD_PATH == BENCH_RECORD
    assert sx.oracle_record_path() == BENCH_RECORD
    assert str(sx.oracle_record_path()) == str(BENCH_RECORD)  # the match report's field reads as before
    copy = tmp_path / "copy_of_the_record.json"
    monkeypatch.setattr(sm, "ORACLE_RECORD_PATH", copy)  # as the frozen run drivers of D1 do
    assert sx.oracle_record_path() == copy


def test_a_frozen_run_driver_still_reads_and_sets_the_attribute(tmp_path) -> None:
    """The run drivers of D1 (frozen) read the attribute, set it to a copy around a run, and set the value they read
    back; step D1 reads the copy in between (``_read_oracle`` returns nothing for a missing file)."""
    from sketch2sim.optim import specification_exec as sx

    previous = sm.ORACLE_RECORD_PATH
    sm.ORACLE_RECORD_PATH = tmp_path / "no_such_record.json"
    try:
        assert sx.oracle_record_path() == tmp_path / "no_such_record.json"
        assert sx._read_oracle() == (None, None)
    finally:
        sm.ORACLE_RECORD_PATH = previous
    assert sm.ORACLE_RECORD_PATH is None and sx.oracle_record_path() == BENCH_RECORD
