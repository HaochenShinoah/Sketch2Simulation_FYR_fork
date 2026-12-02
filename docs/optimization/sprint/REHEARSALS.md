# Rehearsals of stream C-R

Repository path: `docs/optimization/sprint/REHEARSALS.md`. Owner: stream C-R (`RULES.md` section 4). Every stream reads it; only C-R writes it (FREEZE.md rule 13).

One row per started run of the chain command (`tools/sprint/run_case.py`) or of a stage of it that C-R starts, on a development case: Oracle 3 closed-book and open-book, the mechanics run on cs4's separation section (part P18, "mechanics only"), and any cs4 stage the advising session names by message. Every started run gets its row, also one that stopped at once. A test attempt never gets a row here: its rows are in `ATTEMPTS_C.md` of the reader of attempts.

Columns (brief `BRIEF_C-R_rehearsal.md` section 8, with `book` and the label of `BRIEF_C-R_chain.md` section 3): date and time (UTC); case; machine; commit (and `git status` clean or not); kind of run (closed-book chain run, open-book chain run, one stage); `book`; label; stage reached; level (`level.json`); failure (error class, code file and line, from `stop_record_public.json`); change made and its owner (a request below); run folder.

| Date (UTC) | Case | Machine | Commit | Kind | Book | Label | Stage reached | Level | Failure | Change and owner | Run folder |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-02 16:13 to 16:22 | Oracle 3 (`oracle3`), clean rendering | C | a411009 (`sprint/int-gen-1`, detached); `git status`: only the untracked protected copy | one stage, `--stop-after fork` (proof 3 of amendment 16; task 4's first stage) | closed | development run | `fork` exit 0 (`Process_Distillation.hsc`); `audit` exit 1 | L0 | none in a stage (no stop record); the chain's exit 7 comes from the no-cs4 audit: 325 hits in the build's code (12 import, 313 string; the counts of amendment 16A, 16A.6) | none by C-R; requests 1 and 2 below | `runs\c_oracle3_1` |


## Requests

Each request is addressed to one stream by name; its answer is in that stream's progress note.

1. **P-S1** (2 December, about 16:25 UTC; run `runs\c_oracle3_1`). The no-cs4 audit (`tools/paper/audit_no_cs4.py` at a411009) exits 1 on the code that the chain loads: 325 hits in 121 modules (12 import, 313 string), with 706 registry and 148 fork text mentions. Its string hits include `sketch2sim/optim/sizing.py` (many lines), `sketch2sim/optim/spec_manifest.py:349` (the 3 hits of 16A.6, point 2, decided by amendment 16B: R-S1 moves the value, H5 and 16B.7, point 4) and `sketch2sim/optim/spec_loop/__main__.py:1227` ("a joined path"). So every chain run from this build ends with exit 7, whatever its stages did. Please say in your note: which hits are owned by which stream and are being removed, which are allowed (the light gate's own file names, for example), and from which build an Oracle 3 run can end with exit 0. Nothing in C-R's files is among them.
2. **B-S1** (2 December, about 16:25 UTC; run `runs\c_oracle3_1`). The fork stage writes the marker's text with "- stream: B-S1" for every caller (`sketch2sim/optim/spec_loop/__main__.py:1234` at a411009), also when C-R's chain starts it with `--marker logs\notes_C\HYSYS_IN_USE_C-R.md`, and "- account: not given". Amendment 16B, 16B.3, R1 (d), rules the change: the marker's text names the stream that runs the command, and you choose how the command is told it. Please name that way in your note, and say whether the chain should also pass `--account` (your command reads `args.account`), and with what value. The chain passes both from its next commit after your note. **Answered for the stream** at efc796b (B-S1's row R13 (c): from the marker's file name; the marker is made exclusively). Open: the account.
