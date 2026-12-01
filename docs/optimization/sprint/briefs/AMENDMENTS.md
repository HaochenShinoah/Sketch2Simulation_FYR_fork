# Amendments to the briefs

Newest last. An amendment has the force of the brief it names. The advising session writes this file. A stream records each amendment it receives in its progress note, under "Decisions received".

## 1. Cost rules of the screening estimate (1 December 2026, 20:12; streams A-S2 and A-S1)

Approved by Haochen on 1 December:

1. A unit hotter than 400 C is priced as stainless steel.
2. A unit larger than its cost curve covers is priced as several equal units.
3. The hypervolume frame keeps the margin 0.5.
4. A point that the estimate cannot size counts as a failed point, and is reported.

How they are built:

- Rule 1: the material class of a unit is decided once per run, at the base point, from the hottest stream temperature at the unit's ports. Above 400 C: the stainless-steel factors of the same book tables, each marked DEFAULT with table and page. Otherwise carbon steel. The choice is written into the run folder and used for every point of that run, so the price has no step inside a search. It is a general rule: no case tag.
- Rule 2: above s_max, n = ceil(S / s_max) equal units, each priced at S / n; the flag keeps the true size and n. Below s_min nothing changes (the edge, flagged).
- Rule 3: `hv_frame.py` with margin 0.5 is the one frame. The "1.1 x base" wording in the A-S1 brief, section 10, is superseded.
- Rule 4: a converged HYSYS point whose screening size or price cannot be computed does not end the search with `ObjectiveMissing`. It is returned as a failed evaluation with its own failure class, with the reasons kept in the row, and it is counted in the run's report. `engine/loop.py` is not edited for this (it belongs to stream A-S3); A-S1 and A-S2 agree the place through their progress notes. If more than about one point in ten of a run fails this way: stop and ask.

Facts checked the same evening (they correct the A-S2 brief and PLAN.md):

- The strict cs4 CapEx is empty at every cs4 point: the strict costing returns the full sum or nothing, and 15 of the 16 purchases have a gap. So `capex_strict_MUSD` is null with its reasons on cs4, and the brief's stop rule "the strict and screening values differ by more than a factor of 2 where strict computes" cannot fire there. Every row keeps the per-unit sizes and the per-unit cost breakdown; after the search an offline script re-prices the same sizes with cs4's own material rows as a second column.
- Every sizing basis is fixed once per run (the material class, the column vapour-rate rule, the drum rule) and written into the run folder.
- Wording: the ledger keeps `capex_basis = "screening_estimate"`; texts and figure labels say "CapEx, study estimate". The textbook gives about +40 % to -25 % on a plant total for an estimate of this kind. The strict costing uses the same curves and is in the same class. "±30-50 %" is not written anywhere.
- The class rows of the screening estimate stay in the DEFAULT table of `screening_sizing.py` this week; the settings workbook and its loader are unchanged.

Not approved: pricing a compressor below its curve's range on another compressor curve. It stays at the flagged edge.

## 2. Test values stay out of builder-facing documents (1 December 2026, 20:30; all streams)

- The section "simple_test_cases" of `FACTS.md` held values printed on a test drawing. It was replaced by a version without test values. `FREEZE.md` records this under "Disclosures".
- `RULES.md`, section 3, has a new rule 15: a build session reads nothing under `C:\work\test sets` and nothing in the advising session's folders.
- A stream that read the earlier text uses nothing of it: no number, no size and no ratio of a test case in code, tests, defaults or bounds. It says in its progress note whether it had read the section.
