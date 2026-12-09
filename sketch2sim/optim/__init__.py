"""Simulator-in-the-loop, multi-objective optimization layer.

The layer runs after the fork's pipeline (steps A1 to B4.1, which stay as they
are): it opens the saved ``.hsc``, completes, specifies and converges it, and
then optimizes it with Aspen HYSYS deciding every number. The LLM proposes,
deterministic code validates, the simulator decides.

Plan of record: ``docs/optimization/AGENT_STRUCTURE_PLAN.md``; data contracts:
``docs/optimization/MANIFEST_SCHEMAS.md``; verified COM facts:
``docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md``.

Built so far (milestone M1): the settings workbook template and its
deterministic loader C0 (:mod:`sketch2sim.optim.settings`), the run folder
(:mod:`sketch2sim.optim.run_folder`), the capital-recovery helpers and the
real-tray count (:mod:`sketch2sim.optim.economics`), the reactor module beside
HYSYS (:mod:`sketch2sim.optim.reactor`, W10), and ``HysysSession`` with the
start check of decision 16 and the registry of verified COM members
(:mod:`sketch2sim.optim.hysys`). Importing this package needs only the fork's
core dependencies; the numeric toolchain of the optional dependency group
``optim`` is imported by the modules that use it.
"""
