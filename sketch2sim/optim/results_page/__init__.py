"""The results page of a run: one HTML file for a person, beside the run folder.

A run writes many files for the reader (``report.md``, ``a3_tradeoff.md``, the plots and the
JSON records). This package reads them after the run and writes one self-contained page
in three parts: the verified epsilon-Pareto front, the plain Pareto front and the report
(:mod:`.build`; the page's template is ``template.html`` beside it). It changes no file of
the run folder and makes no folder in it.

Command (``python -m sketch2sim.optim.results_page``)::

    --run RUNFOLDER [--out FILE]

The page of ``runs/NAME`` is ``runs/NAME.results.html`` (NAME as ``--run`` gives it: a run
folder that is a link keeps its own name) unless ``--out`` names another file, which may not
lie inside the run folder. It is written through a temporary file beside it
(``NAME.results.html.tmp``) and one replace, so that a page is whole or absent. Exit codes: 0
the page is written (one line with its path); 2 a usage error; 3 no page for this run (one
line that names the file or the key that is missing or unreadable: ``level.json`` with
``evidence.L3.search``, and in that search folder ``pareto_front.json`` with at least one
point that counts); 5 an error of the builder or of the command, or a page that cannot be
written (one line with a code word, the traceback on the error stream); 130 a Ctrl+C: the
temporary file is removed, and the page's place is as it was, unless the Ctrl+C came after the
replace, when the new page stands. Each line is one JSON object on standard output; none holds
a value of the run's files.

The package imports the standard library and its own modules alone, and no other module of
``sketch2sim``.
"""
