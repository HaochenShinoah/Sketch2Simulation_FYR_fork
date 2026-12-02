# Progress note: stream C-R, the rehearsal runner

## RESUME

- Machine: A until Wed 2 Dec about 13:00, in the worktree folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\c-r-rehearsal-9bb307`, branch `sprint/c-r-rehearsal`. From Wed 14:30: machine C, a fresh session in the main checkout `C:\work\Sketch2Simulation_FYR_fork` (resume prompt at the end of this note); the folder on machine A then stops pushing.
- Brief: `briefs/BRIEF_C-R_chain.md` (amendment 10), with the sections of `briefs/BRIEF_C-R_rehearsal.md` that its section 3 keeps. Read the plan documents with `git show origin/sprint/dec7:<path>`; this branch stays cut at 0a39ad4 (no re-cut needed: no merged code is used).
- Last commit: see `git log -1`. Done in the new brief: task 0 (dec72ad); task 1 (4ca51cd), with task 2's whole-chain stand-in runs in its tests; task 5, part 1 (dc3f3e3) and part 2 on my side (77897b7).
- Exact next step: task 2's second half: the review agent over `tools/sprint/run_case.py`, `tools/sprint/status.py`, `tests/optim/c_r_helpers.py`, `tests/optim/test_run_case.py` and `tests/optim/test_status.py` was started on 2 December at about 06:40 (machine A); fix its findings once and record them here. If a fresh session finds no findings recorded here, it starts one review agent again. Then wait for P-S1's answer on the plant (task 5, part 2: "P-S1 reports both found") and for the commands of the other streams.
- Waits on whom: task 3 (the endpoint check) needs the key file on machine C (Haochen, Wed 13:30 to 15:00). Task 4 and Oracle 3's fork stage need Haochen's approval of Oracle 3 (question 1) and its row in FREEZE.md. `TEST_STOP_AFTER` changes only on Haochen's word (amendment 10.12, point 1). Task 5, points 3 and 4: Fri 12:00 on machine C; point 4 also waits for Haochen's decision on the section's feed (USER_SHEET.md section 7, point 6). Probes 21a and 21b are withdrawn.
- Not to start: HYSYS on machine A; task 3 before machine C; Oracle 3's fork stage before the approval.

Brief of 1 December (kept where the new brief says so): `docs/optimization/sprint/briefs/BRIEF_C-R_rehearsal.md`, read with `RULES.md`, every amendment in `briefs/AMENDMENTS.md` and `ANSWERS_FORMAT.md`.

## Questions for Haochen

1. **Oracle 3: approve the source sheet and both images** (brief, section 12, question 1). Step 3 (the fork's record of both renderings, without HYSYS) and step 5 (the fork build of the clean rendering) wait for this, and for Oracle 3's row in FREEZE.md's table "Development cases" with the drawing hashes. Step 3 also needs the key file in the folder it runs from; only you copy it (on machine A this worktree folder, or on machine C the main checkout). Steps 4, 6 and 7 do not wait. Files to look at, all in `docs/optimization/sprint/dev_cases/oracle3/`:
   - `source.md`: the source sheet, every value CHOSEN with its reason, and the hand check (sections 2 and 6);
   - `answers.json`: the answer sheet, version 1, status draft; its four component names (`n-Pentane`, `2-Mpentane`, `n-Hexane`, `n-Heptane`) are still to be checked by hand in the HYSYS component list before it is confirmed;
   - `setting_oracle3.xlsx`: only the sheet `run` filled;
   - `oracle3_clean.png` and `oracle3_degraded.png`: the two renderings; `drawing.json` holds their hashes.

   For the row of Oracle 3 in FREEZE.md's table "Development cases" (the advising session adds it): `source.json` SHA-256 `cc8c3c499acb93559075c873f27881f2235254de627405b5975e06be6c5512c6`; `oracle3_clean.png` `3e13eff878bedbb4c84b0d7c2a8968225274a1108e5fe8b6db62fd6c6f2476fe` (1600 x 1000); `oracle3_degraded.png` `65f890ffa3d6907cb5b9bc0af4b2a2ba4138de225151ae8ec97e64a82c13bc12` (1006 x 644); components n-pentane, 2-methylpentane, n-hexane, n-heptane; Peng-Robinson. A change asked at the approval changes these hashes; this line is then rewritten.
2. ~~Live agent calls on Oracle 3~~: answered by amendment 10, item 9 (live calls allowed on Oracle 3 without asking each time; at most 40 calls of `reader` and `builder` per run of the build stage).
3. **`TEST_STOP_AFTER`** (amendment 10.12, point 1): the `--stop-after` value of a base-case attempt of a test. Today `("loop",)`; `STRUCTURE.md` proposes `("dry_run",)`. The change is prepared behind the one constant, with its test, and is switched only after your word is recorded here under "Decisions received" and FREEZE.md holds the new line.

For the advising session (task 4 of the new brief): is Oracle 3's sheet re-written under `USER_SHEET.md` with the package `"not given"` (`USER_SHEET.md` section 7, point 5)? Until you answer, version 1 stays (it holds the package as the user's reading).

## Working folder and branch

- Machine A, from 2 December about 01:00 until the move: the worktree folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\c-r-rehearsal-9bb307` (made by the desktop app), branch `sprint/c-r-rehearsal`, cut at 0a39ad4 (the head of `sprint/dec7`). `import sketch2sim` resolves inside that folder. Nothing is edited, switched or committed in the main checkout of machine A or in another session's folder.
- Machine C, from Wednesday 2 December about 14:30: the main checkout `C:\work\Sketch2Simulation_FYR_fork`, the same branch (resume prompt below). From then on the folder on machine A does not push this branch.

## Done (step, commit)

| Step | What | Tests | Commit |
|---|---|---|---|
| 0 | Branch `sprint/c-r-rehearsal` cut at 0a39ad4 and pushed; this note | none | 9074efc |
| 1 | Oracle 3 designed: `source.md` (choices and hand check), `source.json` (with the block `drawing` that the drawing script reads), `answers.json` (version 1, draft), `setting_oracle3.xlsx` (sheet `run` only; `settings check` exit 0). Paraffins n-pentane, 2-methylpentane (branched, the heavy key), n-hexane, n-heptane; Peng-Robinson; product n-pentane at 99.0 mol % in the distillate; feed 10 t/h on a mass basis; the DEFAULT stage rule of `case_basis` gives 25 to 27 stages on these development values. Both sheets also pass B-S1's own format checks and `check_against_source` (run from a scratch copy of its `answers.py`, not imported) | `test_draw_oracle3.py`: 12 passed | f1b7267 |
| 2 | `tools/sprint/draw_oracle3.py`: reads every tag, name, stream label and printed text, and the layout, from the block `drawing` of `source.json` and holds none; Pillow's own font, so the same bytes on every machine with this venv. `oracle3_clean.png` (tags, legend), `oracle3_degraded.png` (generic tags U-1 to U-10, no legend, scale 0.62, rotation 1.3 degrees, JPEG quality 35), `drawing.json`. Two runs gave the same hashes; both images looked at with the Read tool. Pressure drops are printed "dP" (the bundled font has no Greek capital delta) | `test_draw_oracle3.py`: 19 passed | 03854dd |
| 7, part 1 | `tools/sprint/run_case.py`, the chain command: the checks (`freeze_check.txt`: a test's given files by SHA-256 in FREEZE.md above its table "Development cases", and equal to FREEZE.md at the tag `test-freeze` once it exists; a development case's drawing in a JSON record beside its source sheet and `drawing.json`'s source-sheet hash; `answer_check.txt`: checks 1 to 8 of `ANSWERS_FORMAT.md`, check 7 through `settings check`), then `fork`, `d0`, `loop` (B-S1's command, one run folder for the chain), `dry_run` and `search` (`run_search --arm engine`, the search with `--verify-front` so that F1 re-solves the front), each a child process with its deadline; the census around each HYSYS stage ends only a process new in its own second census, by id and start time; stop records; `prompt_audit.txt`; `level.json`. `tests/optim/c_r_helpers.py` (stand-in children, a made-up case, a process table that starts HYSYS on request) | `test_run_case.py`: 29 passed | 0c19c21 |
| 7, part 2 | `tools/sprint/status.py`, the status page (per stream branch: last commit, the owned note's "Next step", requests by addressee; `--run`); `stop_record_public.json` keys `stage`, `error_class`, `code_file`, `line` (P-S1's request). Not yet reviewed | `test_status.py`: 6 passed; with the files above, 54 passed | c358dcf |
| new 0 | Task 0 of `BRIEF_C-R_chain.md`: the RESUME block; `STREAM` of `status.py` widened to `[A-Z]-(?:S\d|R|CB)`, so that requests to P-S1 and R-S1 are listed | `test_status.py`: 7 passed | dec72ad |
| new 1 | Task 1: `run_case.py` with the ten stages of `STRUCTURE.md` section 2 (`checks`, `fork` or `--fork-from` copied, `basis`, `d0`, `loop`, `accept` with the reviewer after it, `export`, `dry_run` as the folder check, `search` for a test or a development rehearsal, `audit` always and last); the child commands of 3.1 point 7; the new flags, each passed only to the children STRUCTURE.md names; `--source-sheet` required; `book` and `remark`; run ids in `status.jsonl`; the hash chain's inputs in `run_case_command.json` and `freeze_check.txt`; L1 from the basis block and D0's read-back, L2 from `acceptance.json` and the folder check; the package may be "not given"; the prompt audit also looks for provenance texts and citations; `TEST_STOP_AFTER` kept `("loop",)` with the change to `("dry_run",)` tested behind the constant. Task 2's first half is in the same tests: one stand-in run through every stage writes the layout of 3.1, each stage reads the newest complete result of the stage before, and a stop in every stage still runs `audit` and writes both stop records | `test_run_case.py`: 60 passed; all of C-R's tests: 86 passed | 4ca51cd |

| new 5.1 | Task 5, part 1: `sketch2sim/optim/web_wrapper.py`, the one path to the web: one line of `web/web_log.jsonl` per search and per fetch with the fields of `STRUCTURE.md` section 9; every fetched page and every search's result list saved byte for byte in `web/pages/` under its SHA-256; refuses to start without a block list (missing or empty); a page on the list (host and its sub-hosts, `www.` ignored, or an address prefix) is refused before any request; a redirect to a listed page is dropped unsaved; a search drops listed hits (its line then reads `blocked` true); an address that is not http(s) with a host is refused; the transport is injected (`NoTransport` until task 3 decides the route); no network library, no case name | `test_web_wrapper.py`: 18 passed | dc3f3e3 |
| new 5.2 | Task 5, part 2, my side: `make_plant(folder, "a" or "b")` in `tests/optim/c_r_helpers.py` makes the two stand-in open-book run folders: the page with the planted number (73.25, made up) fetched and saved by `web_wrapper.py` from a stand-in web, and one line of `loop/<run_id>/write_log.jsonl` that writes the number with origin `web` and `ref` the page's SHA-256 (run a), or with origin `llm` (run b). P-S1's audit has not yet been run on them | `test_web_wrapper.py`: 19 passed | 77897b7 |

## Next step

See the RESUME block at the top.

## Proposed PARTS lines

- `P17 | built on stand-ins | run folder none (stand-in tests in tests/optim/test_run_case.py) | commit 4ca51cd | 2026-12-02 06:35 UTC | run_case.py runs the ten stages of STRUCTURE.md on stand-in children; not yet reviewed (task 2)`
- `P18 | built on stand-ins | run folder none (stand-in tests in tests/optim/test_web_wrapper.py) | commit 77897b7 | 2026-12-02 06:40 UTC | C-R's half: web_wrapper.py logs, saves and blocks on a stand-in web, and the plant's two run folders exist; P-S1's audit of the plant, B-S1's switches and B-S2's image for builder are not yet there`

## The web wrapper's functions (published for B-S1; brief task 5, point 1)

From `sketch2sim/optim/web_wrapper.py` at dc3f3e3 (the module docstring holds the same):

- `WebWrapper(run_folder, *, block_list, transport, clock=None)`: `block_list` is the custodian's file (path); `transport` has `search(query) -> list of {"url", "title", "snippet"}` and `fetch(url) -> (bytes, content type, final url)`; raises `BlockListMissing` when the list is missing or empty.
- `WebWrapper.search(query, *, call_id=None) -> SearchResult` with `hits` (each `Hit`: `url`, `title`, `snippet`), `sha256` and `page_file` of the saved result list, `dropped` (hits removed by the block list).
- `WebWrapper.fetch(url, *, call_id=None) -> Page` with `url`, `final_url`, `sha256`, `page_file`, `content_type`, `content`, `text`; raises `PageBlocked` or `WebUnavailable` (`WebError` is the base class).
- `WebWrapper.page_path(sha256) -> Path`; `read_log(run_folder) -> list of dict`; `LOG_FIELDS`.
- A value the builder takes from a page is written with origin `web` and `ref` equal to the page's `sha256`. `call_id` is the harness call that asked.
- Two points for the advising session: (1) `web_log.jsonl` has no field for the error of a failed request (its line then has `page_file` and `sha256` null); a field `error` could be named in `STRUCTURE.md` section 9 if wanted. (2) A search line reads `blocked` true when the block list removed at least one hit; the number removed is in the returned `SearchResult`, not in the line.

## Proposed caps of the stages (STRUCTURE.md section 12, point 5; for the advising session, by Thu 20:00)

In `run_case.py` today (`STAGE_CAP_MIN`), each a proposal until confirmed:

- `basis` 30 min: one harness call of at most three tries; with a pin deadline of up to 600 s per try (the deadline of A1 and A3 in B-S2's pin today), three tries take at most 30 min. The stage starts no HYSYS.
- `accept` 30 min for the checker, then up to 15 min for the reviewer: the checker opens the built case, runs the gate twice (without and with the pin), saves, reopens and re-reads; D0 on cs4 took well under its 20 min. The reviewer is one harness call.
- `export` 10 min: file copies and hashes, no HYSYS, no model.
- `dry_run` 10 min: `plain_base check` reads the folder; no HYSYS.
- `audit` 15 min: P-S1's tools read the run folder and the code; the chain's own prompt audit and level follow. It is also the reserve that every earlier stage leaves (`RESERVE_MIN`).

## HYSYS runs

None. No HYSYS is started on machine A by this stream.

## Paid model calls

0.

## Decisions received

- 2 December 2026, about 06:10 (message of the advising session): the pause ends on Haochen's word. He approved the plan of one general structure at about 03:37 and allowed building to start. Amendment 10 (2 December, about 03:40) is received: one general chain from the drawing and the user sheet (`STRUCTURE.md`); cs4 is the test bench and never presented from run 6; C-R owns the chain command with the ten stages, Oracle 3 through the chain, the open-book builder's wrapper and switches (parts P17 and P18) and the weekend command; new brief `BRIEF_C-R_chain.md`; probes 21a and 21b withdrawn; old steps 8 to 12 withdrawn; the gates are NG1 to NG5; live calls on Oracle 3 and on cs4's separation section allowed (at most 40 of `reader` and `builder` per builder run); stage `loop` 90 minutes; rules 21 to 23 of RULES.md (the bench rule, no cs4 value in general code or agent texts, open-book runs). First tasks on machine A: task 0, tasks 1 and 2, task 5 parts 1 and 2, on stand-ins; no HYSYS on machine A; stop at about Wed 13:00 with everything pushed; from 88 % of the account's week, pause at a step boundary.
- 2 December 2026, early morning (after about 02:40): PAUSED on Haochen's word, relayed by the advising session; no new step, no review agent, no HYSYS, no model call until resume. Only complete and green work was committed (c358dcf).
- 2 December 2026, early morning (about 01:00): the stream started on machine A, in the worktree folder the app made, on Haochen's word of 1 December, late evening, that the night is used to push the work forward (relayed by the advising session). On machine A it does only the steps that need no HYSYS and no live model call. It moves to machine C on Wednesday at about 14:30.
- Amendment 1 (cost rules of the screening estimate): received. Read for what Oracle 3 exercises in the estimate.
- Amendment 2 (test values stay out of builder-facing documents): received. This stream read `FACTS.md` only at the head of `sprint/dec7` (0a39ad4), and only its section `base_case_for_tests`.
- Amendment 3 (a new case through the cost estimate and the launcher): received. Oracle 3's cold cooler takes the refrigeration row and its feed has no price row; both flags must show in the ledger.
- Amendment 4 (the input side of a new case): received. `case_basis.py` read with `git show origin/sprint/c-cb-case-basis:sketch2sim/optim/case_basis.py` at d8b9a7b; never imported from that branch. Its declared DEFAULT stage range is 10 to 100 equilibrium stages.
- Amendment 5 (rules for every stream): received. Rules 15 to 20; progress notes name a test by its name and unit types only; requests through git; one stream per folder; the six-line resume prompt; the two permissions of 1 December (the chain command may end the AspenHysys.exe it started itself, by its recorded id, and no other; C-R runs the fork's paid model calls for Oracle 3 without asking each time and counts them here).
- Amendment 6 (the minimum target): received. C-R's steps do not change while the gates hold; C-R is the named reserve (it parks at a step boundary if gate G4 or G5 is missed); requests to B-S2 wait until A1 to A3 are pushed; a request about `case_basis.py` goes to C-CB.
- Amendment 7 (Wednesday starts at 13:00): received. Machines B and C from Wednesday 13:00; C-R on machine C from about 14:30.
- Amendment 8 (B-S1 and C-CB on machine A on Tuesday night): received. Machine C starts C-R only. If the account's weekly usage reaches about 80 %, B-S1 and C-CB pause first.
- Amendment 9 and RULES.md rule 17a (after a test's attempt 1; re-labelling a test as a case study): received; nothing in them for this stream now.

## Requests to other streams

Written on 2 December at about 06:40, after task 1 (4ca51cd). `run_case.py` calls each command below as `STRUCTURE.md` 3.1, point 7 gives it; please keep these flags, or say in your note what you use instead.

- **B-S1**: the `spec_loop` flags `--reactions JSON`, `--agents {on,off}`, `--live-llm`, `--free-rounds {on,off}`, `--drawing-to-builder`, `--web`. The chain passes all six to `--stage loop` only; `--stage fork` and `--stage d0` get the flags of today (`--case --image --answers --settings --run-folder --marker --deadline-min --stage`). Please accept the six on `--stage loop` (and say if `d0` needs `--reactions`). The stop records name `spec_loop`'s exit codes 2 to 11 as your `EXIT` names them, and 12 as `limit_reached` (`STRUCTURE.md` 6.4): please confirm 12. The function names of `web_wrapper.py` follow by Thu 20:00 (task 5).
- **B-S2**: the commands `python -m sketch2sim.optim.agents.basis_agent --run-folder DIR --answers JSON [--reactions JSON] [--live-llm]` and `python -m sketch2sim.optim.agents.reviewer --run-folder DIR [--live-llm]`, from the repository root. Please name their exit codes in your note (above all the named stop of `basis` with `questions.json`), so that the public stop record names them; until then a code other than 0 is printed as `exit_unknown`. The reviewer runs whenever `accept/<run_id>/acceptance.json` exists; its exit code never changes the stage's. The image for `builder` when `book` is `open` (`STRUCTURE.md` section 9).
- **A-S1**: (1) `python -m sketch2sim.optim.acceptance --run-folder DIR --answers JSON --marker MD --deadline-min N` (never `--bench` from the chain); exit 0, 13, 14 as `ACCEPTANCE.md` section 3; `run_case.py` reads `accept/<run_id>/acceptance.json` keys `accepted` and `searchable`. (2) `python -m sketch2sim.optim.plain_base export-chain --run-folder DIR --case LABEL --kind KIND --image PNG --answers JSON --workbook XLSX [--reactions JSON]`; the chain passes its own `--kind` (`development` or `test`). (3) Export reads from `run_case_command.json`: `book` (`"open"` or `"closed"`), `remark` (text or null), `fork_from` (the source folder or null), `commit`, `git_status`, and under `inputs` one entry per file a flag names, `{"path", "sha256"}`, keyed `image`, `workbook`, `answers`, `source sheet`, `reactions` (when given) and `fork_from` (the SHA-256 of the folder's `fork_input.json`). (4) `freeze_check.txt` holds one line per file, `<name>: sha256 <64 hex>: <where found>`. (5) `status.jsonl`: one line per stage with `stage`, `exit_code`, `run_id` (null where the stage makes no run-id folder), `mode` (`run` or `copied`). (6) The search of a test (and of a development rehearsal) runs with `--run-folder <chain run folder>/search/<run_id>/`; `record_check --chain-run` finds the chain folder two levels up from that search folder, not one.
- **P-S1**: (1) The commands `python tools/paper/audit_no_cs4.py --run-folder DIR` (always) and `python tools/paper/audit_open_book.py --run-folder DIR` (when `book` is `open`), from the repository root; the chain reads only their exit codes: 0 means no hit; any other code makes the chain end with its exit 7 when nothing stopped before. Please name your exit codes. (2) `run_case.py` holds the letters "cs4" only inside the two file names that `STRUCTURE.md` fixes, `audit_no_cs4.py` and `no_cs4_audit.json`; please list these two as allowed names in the string audit, or say how you want them written. (3) A correction of my answer of c358dcf: the launcher's run folder is now `<chain run folder>/search/<run_id>/` (`STRUCTURE.md` 3.1), two levels down, not the chain folder itself. (4) The plant of task 5, point 2, built at 77897b7: `from tests.optim.c_r_helpers import make_plant, PLANT_NUMBER`; `make_plant(folder, "a")` and `make_plant(folder, "b")` each make a stand-in open-book run folder in the folder your test gives (no committed fixture files) and return `run_folder`, `run_id`, `page_sha256`, `page_file`, `number`, `source`. Each folder holds `run_case_command.json` (`book` `open`), `web/web_log.jsonl` and `web/pages/<sha256>.html|.json` written by `web_wrapper.py` from a stand-in web, and `loop/<run_id>/write_log.jsonl` with one line (the fields of `STRUCTURE.md` 4.5) that writes the planted number: run (a) `source` `web`, `ref` the page's SHA-256; run (b) `source` `llm`, `ref` a call id. Your audit should trace (a) to its page and flag (b). Please run your open-book audit on both and write in your note whether both are found ("Done" of task 5, point 2, needs it), or which form you need instead.
- **R-S1**: the path of P1's fork folder for `--fork-from`: the chain takes a folder that holds `fork_input.json` at its top (the `fork/` folder of the run that built it), and refuses it under any path of the first table of `STRUCTURE.md` section 10. Please name it in your note when P1 has run.
- **The custodian (through the advising session)**: `dev_cases/cs4/drawing.json`: stage `checks` finds the drawing's SHA-256 among the string values of the JSON files beside the source sheet, and checks `drawing.json`'s `source_sheet.sha256` against the source sheet; Oracle 3's file is the precedent. The web block list: its file name and place, for task 5.

## Requests received

Read on 2 December at about 01:10, at the branch heads of A-S1 c816e48, A-S2 1a8380c, A-S3 66fd67d, B-S1 abc7720, B-S2 c53e727 and C-CB d8b9a7b: no request addressed to C-R.

Read again on 2 December at about 02:20 (status page), at the heads of A-S1 484f7d3, A-S2 1a8380c, A-S3 d6ecc9d, B-S1 6a43f95, B-S2 886cfb3, C-CB d8b9a7b and P-S1 635eb21:

- P-S1 (the paper tools): `results_index.py` reads `level.json` by its key `level` and `stop_record_public.json` by the keys `stage`, `error_class`, `code_file` and `line`; the chain folder holds the launcher's run folder itself or one level down. Done at c358dcf: `level.json` has `level` (a string `L0` to `L4`, or null before L0); `stop_record_public.json` has exactly `stage`, `error_class`, `code_file` and `line`, where `line` is a string of digits or null, so that the record holds no JSON number (brief, step 7); the launcher's run folder is the chain's run folder itself (`run_search --run-folder <run folder>`, its searches under `search/<id>/`). Corrected on 2 December at about 06:40 (task 1, 4ca51cd, after `STRUCTURE.md` 3.1): the launcher's run folder is `<chain run folder>/search/<run_id>/`; see "Requests to other streams", P-S1, point 3.

Read on 2 December at about 06:45 with `tools/sprint/status.py` (heads after `git fetch`):

- B-S2 (its note, "C-R: stage `basis`"): the command as `STRUCTURE.md` 3.1 point 7 gives it; with `--live-llm` the child also needs `S2S_OPTIM_LIVE_LLM=1` in its environment; exit codes 0 block written, 2 refused input, 6 named stop (`basis/<run_id>/questions.json`, stop `column_count` or `agent_fallback`), 8 error; complete when `basis/<run_id>/basis_block.json` exists; the cap is C-R's to propose (one call is at most 3 tries of at most 600 s). Taken: the environment variable for the children that get `--live-llm` and the names of the four codes go into `run_case.py` with the fixes of task 2's review (one change, after the review); the proposed cap of `basis` stays 30 minutes.
- P-S1 (its note, "C-R (new brief, task 1)"): `audit_no_cs4.py --run-folder DIR` writes `audit/no_cs4_audit.json`, exit 0 no hit, 1 hits, 2 refused or an error; a hit does not stop the chain; the tool reads the input paths from `run_case_command.json` key `argv`. Taken: the chain records the code; it is the last stage, so nothing is stopped by it; the chain's own exit is 7 when it is not 0 and nothing stopped before. `argv` stays; `inputs` (path and SHA-256 per file) is there too. The plant's form: done at 4e019a3 in P-S1's form (one fetch line in `web/web_log.jsonl` with `blocked` false, the saved page under `web/pages/`, a line of `agents/llm_calls.jsonl` with the call id, the write-log line, `loop/<run_id>/loop_result.json`, `run_case_command.json` with `book` `open`). The two folders are made, not committed: `python tests/optim/c_r_helpers.py plant <folder>` writes `<folder>/plant_a` (folder 1: origin `web`, `ref` the page's SHA-256) and `<folder>/plant_b` (folder 2: origin `llm`, `ref` the call id); a test can also call `make_plant(folder, "a")` and `make_plant(folder, "b")`.

Read again on 2 December at about 06:20 (new plan): the heads of B-S1 dce8c2b, A-S1 e9723ea, B-S2 24acf58, P-S1 d842193, R-S1 c79daa5 for the commands the chain calls; no new request addressed to C-R was looked for beyond P-S1's (done above); the next look is at the start of the next task.

## What this stream read

- In full, at 0a39ad4 of `sprint/dec7`: `RULES.md`, `briefs/BRIEF_C-R_rehearsal.md`, `briefs/AMENDMENTS.md`, `ANSWERS_FORMAT.md`, the C-R block and the introduction of `START_PROMPTS.md`, `PLAN.md` from its section "Three machines" to the end, and sections 1 to 10 of `briefs/BRIEF_B-S1_spec_loop.md`.
- `FREEZE.md`: the Status, the table "Development cases", the section "Search profile, order and commands", the rules of the freeze and the section "Amendments to the rules". A listing of the headings of `FREEZE.md` showed the heading lines of the test sections; one of them names the source of a test. Nothing under those headings was read, the source was not opened or searched for, and nothing of it is used.
- `FACTS.md`: only the section `base_case_for_tests`.
- `case_basis.py` and the note `progress/C-CB.md` at the head of `origin/sprint/c-cb-case-basis` (d8b9a7b); in the other streams' notes, only the lines that name C-R.
- At the start of the session the desktop app placed the index of Claude's auto-memory for this repository in the session's context. No memory file was opened, and nothing of it is used.
- On 2 December at about 06:15, with `git show origin/sprint/dec7:<path>` at d29c419: `RULES.md`, `briefs/BRIEF_C-R_chain.md`, `briefs/AMENDMENTS.md` amendment 10, `STRUCTURE.md` in full, `ACCEPTANCE.md` section 3 (and the field list of `acceptance.json`), `PARTS.md` section 2 and rows P17 and P18, `TIMELINE.md` (machine C and the gates), `USER_SHEET.md`, and of `FREEZE.md` only the Status, the table "Development cases", the section "Search profile, order and commands", the changed rules 9, 11, 13, 19, 20 and the amendment of 2 December. A listing of `FREEZE.md`'s headings was filtered so that the test sections' heading lines were not printed.
- The shared notes folder of the session group (outside the repository) was listed by file name only. No note in it was opened: RULES.md rule 15 keeps build sessions out of the advising session's folders, and requests travel through git.

## What exists only on machine A

Nothing that the stream needs: every file of the stream is committed and pushed after each step. Kept on machine A and not needed on machine C: the worktree folder itself and its local branch `claude/c-r-rehearsal-9bb307` (the app's, unused, at 0a39ad4). This list is checked again before the move.

## Resume prompt (brief `BRIEF_C-R_chain.md`, section 10)

On machine C, from Wednesday 2 December about 14:30, the working folder is the main checkout `C:\work\Sketch2Simulation_FYR_fork`; its first resume runs `git fetch; git switch sprint/c-r-rehearsal; git pull --ff-only` there (no worktree folder on machine C holds the branch).

```
You continue sprint work stream C-R on machine <A|C>, in the working folder that progress/C-R.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_C-R_chain.md, briefs/AMENDMENTS.md and progress/C-R.md in full (git show origin/sprint/dec7:<path> for the first three).
git fetch; stay on sprint/c-r-rehearsal in that folder (never switch to a branch that a worktree folder holds; after the tag test-freeze never switch the main checkout to a branch); git pull --ff-only.
Read the requests addressed to C-R in the other branches' progress notes.
Do the next step named in the RESUME block, editing only files your stream owns.
Commit and push after each step and update the note. HYSYS only under the light gate.
```
