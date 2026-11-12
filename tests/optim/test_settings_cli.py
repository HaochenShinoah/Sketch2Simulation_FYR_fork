"""Command line of C0: python -m sketch2sim.optim.settings."""

from __future__ import annotations

from sketch2sim.optim.settings.__main__ import main

from .conftest import WorkbookEditor, fill_run


def test_new_copies_the_template(tmp_path):
    dest = tmp_path / "projects" / "cs4.xlsx"
    assert main(["new", str(dest)]) == 0
    assert dest.is_file()
    assert main(["new", str(dest)]) == 2  # never overwrites


def test_check_and_run(tmp_path, image, capsys):
    workbook = tmp_path / "cs4.xlsx"
    main(["new", str(workbook)])
    assert main(["check", str(workbook)]) == 2  # blank run_name
    assert "run_name is blank" in capsys.readouterr().err

    fill_run(workbook, purity_min=None)
    assert main(["check", str(workbook)]) == 0
    assert "run.purity_min" in capsys.readouterr().out
    runs = tmp_path / "runs"
    assert main(["run", str(image), str(workbook), "--runs-root", str(runs)]) == 3

    with WorkbookEditor(workbook) as wb:
        wb.set("run", "purity_min", 0.995)
    assert main(["run", str(image), str(workbook), "--runs-root", str(runs)]) == 0
    assert "First frozen settings" in capsys.readouterr().out

    image.write_bytes(b"a different sketch")
    assert main(["run", str(image), str(workbook), "--runs-root", str(runs)]) == 4
