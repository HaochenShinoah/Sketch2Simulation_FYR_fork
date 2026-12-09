"""E3, the Optimizer of M2 (plan section 5, row E3; section 7.1, "The engine: one sequence").

One engine in one order (decided, no switches): the base row, phase 0 screening
(Morris), phase 1 initial design (Sobol), phase 2 Bayesian optimization and a stop
(decision 14, plan section 9.6). At M2 phase 2 is the single-objective constrained loop
on OpEx (BoTorch qLogNEI with the measurable slacks as GP outputs, the feasibility
classifier and one trust region; the M2 cell of plan section 8).

Built by session M (``m2-optimizer``) under the orchestrator's brief
``orch_brief_M_optimizer.md`` (2026-11-28, auto mode). The renderings the plan leaves
open wait for the answers to ``m_optimizer_brief.md``; until then only what no point of
that brief touches is built.

Modules:

* :mod:`sketch2sim.optim.engine.problems`: the published analytic test functions of the
  M2 harness (Branin, Hartmann in 3 and 6 dimensions), on numpy only.

This package imports nothing at package level: a module that needs torch, BoTorch,
GPyTorch, SciPy or SALib imports it itself, so that the rest stays importable without
them.
"""
