# archive_v0.7_proposal: the edits of 2026-11-15 to 17 (not adopted)

This folder holds eleven files exactly as a ChatGPT session left them between 2026-11-15 and 2026-11-17, byte for byte. `archive_index.json` lists each file with the path it had in the repository, its size and its sha256. The files were copied here on 2026-11-26, before the plan, the schemas, the figure, the facts file and the check sheet were restored from the copies of 2026-11-13.

| file here | where it was | what it is |
|---|---|---|
| `AGENT_STRUCTURE_PLAN.md` | `docs/optimization/` | the plan labelled "v0.7" |
| `MANIFEST_SCHEMAS.md` | `docs/optimization/` | the schemas labelled "v0.6" |
| `HYSYS_COM_OPTIMIZATION_FACTS.md` | `docs/optimization/` | the facts file as edited: a note of 2026-11-15 at its head and a section 15 on the limits of the evidence |
| `M1_GUI_CHECK.md` | `docs/optimization/` | the check sheet as edited: a note of 2026-11-15, reworded passages and an added checklist |
| `agent_structure.svg` | `docs/optimization/` | the figure as the generator below wrote it |
| `MODEL_ADEQUACY_POLICY.md` | `docs/optimization/` | a policy document, new in those edits |
| `REFERENCE_LIST.md` | `docs/optimization/` | the reference list as prepared on 2026-11-17, new in those edits |
| `agent_structure.html` | `docs/optimization/` | an interactive guide to the v0.7 design, new in those edits |
| `generate_architecture.py` | `tools/optim/` | the generator of the guide and of the figure, new in those edits |
| `architecture_figure.py` | `tools/optim/` | the figure renderer that the generator imports, new in those edits |
| `fork_README.md` | `README.md` of the repository | the README as it then stood |

## Not adopted (W1)

These edits are not adopted (change list of 2026-11-26, `../PROPOSED_CHANGES_v0.8.md`, item W1). The plan of record is v0.8 and the schemas are v0.7: the texts of 2026-11-13 with the change list of 2026-11-26 applied. The labels plan v0.7 and schemas v0.6 belong to the files in this folder and are not reused.

The verdict of the review gives the reasons. The chat answer that came before the edits is sound, and its principles are kept (W2, W3, W10). The file edits went beyond that answer: they changed about a dozen approved rules while naming two (among them A17, B1, B3, A11b and A12c), left the words the gate decides on undefined, and shipped policy sheets with no defaults. They also marked as decided a design that the answer itself had put after an M1 investigation.

## What was kept from them

- **The reference list.** `../REFERENCE_LIST.md` is the list of this folder with the corrections of the review (six entries) and the entries added on 2026-11-26 (change list, Part C).
- **The correct statements about the limits of the evidence.** They are now in section 15 of `../HYSYS_COM_OPTIMIZATION_FACTS.md`.
- **The trays-against-stages point.** Turton's 42 sieve trays are not 42 equilibrium stages: W13.

## The interactive guide and its generator

`agent_structure.html`, `generate_architecture.py` and `architecture_figure.py` describe the v0.7 design: 34 of the guide's 57 cards do (change list, open point 7). `generate_architecture.py` writes `agent_structure.svg` and `agent_structure.html` into `docs/optimization/` of the repository it sits in, so one run from `tools/optim/` would overwrite the figure of the plan. The two scripts were moved here for that reason. Where they now lie, the default output folder would be a new `docs/docs/optimization/`; to look at their output, run the generator with `--output-dir` and a folder of your own.

The guide stays archived unless Haochen asks for a version written against v0.8.

## Reading these files

They are records and are not edited. Paths, links and version labels inside them are those of the days they were written.
