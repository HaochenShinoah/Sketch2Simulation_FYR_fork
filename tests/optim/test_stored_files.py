"""``stored_files`` (brief A-S1, intake, task 3, point 6): the general helpers that the
front and report code reads stored runs with. No HYSYS; made-up files."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from sketch2sim.optim import pareto_run
from sketch2sim.optim import stored_files as sf


def manifest(*ids):
    return {"inputs": {}, "invocations": [{"run_id": i, "n": n} for n, i in enumerate(ids)]}


def test_one_invocation_by_its_run_id():
    assert sf.single_invocation(manifest("a", "b"), "b")["n"] == 1
    for bad, run_id in (
        (manifest("a"), "b"),
        (manifest("a", "a"), "a"),
        ({"invocations": []}, "a"),
        ({"inputs": {}, "invocations": [{"run_id": 1}]}, "a"),
    ):
        with pytest.raises(sf.StoredFileError):
            sf.single_invocation(bad, run_id)


def test_a_redirected_path_is_refused(tmp_path):
    with pytest.raises(sf.StoredFileError, match="redirected"):
        sf.plain_path(tmp_path / "a" / ".." / "b")
    assert sf.plain_path(tmp_path) == tmp_path.absolute()


@pytest.mark.skipif(os.name != "nt", reason="share-read custody is Windows only")
def test_a_held_file_cannot_be_written_or_replaced(tmp_path):
    path = tmp_path / "record.json"
    path.write_text("{}", encoding="utf-8")
    with sf.stable_reader(path) as stream:
        assert stream.read() == b"{}"
        with pytest.raises(PermissionError):
            path.write_text("changed", encoding="utf-8")
        with pytest.raises(PermissionError):
            os.replace(tmp_path / "record.json", tmp_path / "moved.json")
    path.write_text("free again", encoding="utf-8")


def test_the_front_code_takes_them_from_here():
    assert pareto_run.single_invocation is sf.single_invocation
    assert pareto_run.stable_reader is sf.stable_reader
    text = Path(pareto_run.__file__).read_text(encoding="utf-8")
    assert "m2_invocation" not in text


def test_the_module_holds_no_case_token():
    text = Path(sf.__file__).read_text(encoding="utf-8")
    for token in ("cs4", "probe11", "probe16", "oracle", "run 6", "run6"):
        assert token not in text, token
