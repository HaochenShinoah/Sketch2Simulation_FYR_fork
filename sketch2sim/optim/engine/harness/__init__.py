"""The M2 benchmark harness of E3 (plan 7.1, "Before HYSYS (M2 first week)"; points 2 and
14 of ``orch_decisions_m_optimizer.md``, 2026-11-28, auto mode, for Haochen's
confirmation).

Runners are started with ``python -m sketch2sim.optim.engine.harness ...``; their results
go to ``benchmarks/m2/<problem>/<arm>/seed_<k>/`` (``rows.jsonl``, ``summary.json``,
``run.json``), the arm's folder naming its budget (``qlognei_b25``). No harness run is a
test.

Modules: :mod:`.problems` (the constrained problems with crash regions, and
``all_problems()``, the registry of every harness problem), :mod:`.standin` (a stand-in
evaluator that applies E1's refusals), :mod:`.runner` (the single-objective runs),
:mod:`.results` (the pooled reference point, the hypervolume curves and the one
multi-objective hypervolume function, moocore's). Williams–Otto and the CSTR PID problem
come from the ``DDO-4-ChemEng`` repository of OptiMaL-PSE-Lab (decision of 2026-11-28), each
in a module of its own; the multi-objective problems and the NSGA-II arm have their own
modules too. Nothing is imported at package level.
"""
