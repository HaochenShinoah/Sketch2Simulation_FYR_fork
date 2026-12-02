"""The spec loop: from the fork's build of a new drawing to a converged base case.

Stream B-S1 of the sprint (``docs/optimization/sprint/briefs/BRIEF_B-S1_spec_loop.md``
with amendment 4 of ``briefs/AMENDMENTS.md``). Code templates give each unit
type its degrees of freedom, a value filler proposes the values, code checks
every write against the COM registry and writes under the solver hold, reads
what is unsolved and allows a few repair rounds; rules accept the result and
write it as a plain base folder.

Modules so far: :mod:`.answers` (the answer sheet and source sheet format of
``docs/optimization/sprint/ANSWERS_FORMAT.md``). Importing this package needs
only the standard library.
"""
