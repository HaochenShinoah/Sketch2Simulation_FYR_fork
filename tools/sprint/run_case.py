"""The chain command: one launch builds a case from its drawing and user sheet to an
accepted base folder (and, for a test, searches on from it).

    python tools/sprint/run_case.py --kind {development,test} --case LABEL --image PNG
        --workbook XLSX --answers JSON --source-sheet JSON [--reactions JSON]
        --run-folder DIR --marker MD --deadline-min N [--agents {off,on}] [--live-llm]
        [--cards AGENTS] [--fork-from DIR] [--remark TEXT] [--account LABEL] [--free-rounds {on,off}]
        [--drawing-to-builder] [--web --web-block-case PATH]
        [--stop-after STAGE | --search-only] [--solve-budget N] [--morris-r N] [--backbone-evals N] [--seed N]
        [--variables JSON] [--search-nets {kind,test}]

Stream C-R (BRIEF_C-R_chain.md, task 1; STRUCTURE.md, sections 2 and 3). Run it from the
repository's root (the folder that holds the key file). Each stage is a child process with
its deadline; the chain stops at the first exit code that is not zero. The stages, in
this order:

  checks   freeze_check.txt and answer_check.txt, with the workbook's own check
           (python -m sketch2sim.optim.settings check WORKBOOK), then B-S1's loader on
           the answer sheet (python -m sketch2sim.optim.spec_loop.answers check ANSWERS;
           amendment 26, 26.8) with what is left of the stage's deadline, once the
           module, asked with check --help, has shown that command (amendment 31,
           31.3, item 3); a failed check starts no stage
  fork     python -m sketch2sim.optim.spec_loop ... --stage fork [--account LABEL]; with
           --fork-from the folder is copied into <run folder>/fork/ instead (status line
           "copied")
  basis    python -m sketch2sim.optim.agents.basis_agent --run-folder DIR --answers JSON
           [--reactions JSON] [--live-llm] [--cards basis]
  d0       python -m sketch2sim.optim.spec_loop ... --stage d0 [--account LABEL]
  loop     python -m sketch2sim.optim.spec_loop ... --stage loop [--account LABEL]
           [--reactions JSON] --agents {off,on} [--live-llm] [--free-rounds {on,off}]
           [--drawing-to-builder] [--web --web-block-case PATH]  (the build stage)
  accept   python -m sketch2sim.optim.acceptance --run-folder DIR --answers JSON --marker
           MD --deadline-min N; then, whenever accept/<run_id>/acceptance.json exists,
           python -m sketch2sim.optim.agents.reviewer --run-folder DIR [--live-llm]
           [--cards reviewer]. The stage's exit code is the checker's: 0 accepted and
           searchable; 13 not accepted and 14 accepted, not searchable, each a stop before
           export
  export   python -m sketch2sim.optim.plain_base export-chain --run-folder DIR --case LABEL
           --kind KIND --image PNG --answers JSON --workbook XLSX [--reactions JSON]
  dry_run  python -m sketch2sim.optim.plain_base check <run folder>/base (the folder check)
  search   only with --kind test, or with --kind development --stop-after search (a
           rehearsal, never a run of record, on a line without --search-nets test), and
           on a --search-only line (below); a development case's --search-only line with
           --search-nets test is the search line of a case study (amendment 217, 217.2,
           item 9): python -m sketch2sim.optim.run_search --base
           <run folder>/base --workbook XLSX [--reactions JSON]
           --run-folder <run folder>/search/<run_id>
           --arm engine --seed N --deadline-min M --verify-front --marker MD --stream S
           --agents {off,on} [--live-llm] [--cards a1] --optimizer stopping.hv_window=1000
           --optimizer eval_timeout_s=120 [--a4-max-calls 30 --a4-wall-cap-s 1000
           --restart-limit 42 --restart-wait-step-s 30] [--solve-budget N] [--morris-r N]
           [--backbone-evals N] [--variables JSON] (the fixed flags: the first keeps the
           launcher's plateau rule off, so a search ends only on its budget, amendment 19,
           19.4, point 3; the second is the limit of one evaluation, 120 s, amendment 100,
           100.2, item 2; A4's caps, 30 calls and 1000 s of A4's time per run, and the
           restart pair, 42 HYSYS restarts in a row and a wait step of 30 s, are no fixed
           flags: a test's search line has them, amendment 130, 130.3, item 2, and
           amendment 180, 180.5, item 4, and so does a development line with --search-nets
           test, at the same places, amendment 217, 217.2, item 9); the chain's wait for it also covers the
           launcher's cold verification (below, after "Deadlines")
  audit    always and last, also after a stop: python tools/paper/audit_no_cs4.py
           --run-folder DIR, and python tools/paper/audit_open_book.py --run-folder DIR
           when the book is open, with --block-list GENERAL --block-list CASE (the two
           parts of the web block list that the run used) when it ran with --web; then
           the chain's own prompt_audit.txt and level.json

A development run ends after dry_run (then audit). A test runs on to search, unless
--stop-after dry_run makes it a base-case attempt (TEST_STOP_AFTER), which ends with an
accepted, exported and checked base (then audit). The source sheet is never passed
to a child and never copied into the run folder: only the checks and the prompt audit
read it.

The search of a finished base-case attempt runs as its own command (amendment 18, K6;
ruled by the advising session on 2 December, about 18:50): the attempt's line with
--search-only in place of --stop-after dry_run, the same --run-folder, and the search's
own --deadline-min. It refuses (exit 2, before any stage) unless the run folder holds a
finished base-case attempt of the same command: run_case_command.json with the same kind,
case and commit, the same --search-nets in its command line (amendment 217, 217.2, item 9;
amendment 220, 220.7), the same SHA-256 of every file a flag names, and dry_run as its last
stage before audit; status.jsonl with dry_run exit 0 and no line of search; no stop
record. The one exception is the retry (amendment 96, 96.6, item 2): a search that stopped
before its child process started may be started again in the same folder, by a
--search-only line that passes the other checks above and is the stopped command's own
line: its flags but --deadline-min, and git status, as run_case_command_search.json holds
them, compared like with like (each flag as parsed, so that their order, "--flag=value"
or a default given do not count, a path as resolved; git status as git status --porcelain
prints it); the refusal names each key that differs (amendment 117, 117.6, item 2 (b)).
It takes a folder whose last command ended with its records (an end line after its start line in run_case_log.jsonl),
whose stop record is the search's, of a class of BEFORE_CHILD (no time left, a marker,
the census, a child that could not start) and without a child's result, and whose lines
of search in status.jsonl, one for each search command, all have "child_started": false
(a folder of a build before this rule has no such key, so its search is never retried).
An interrupt is no such stop: the chain cannot tell one outside its wait from one in the
instant after the child's start, so one Ctrl+C in the search stage spends the search even
where its child had not started (the safe side). The retry first moves the stopped
command's records into a new folder search_stopped_<n> (STOPPED_SEARCH_FILES, under their
own names), so that the attempt's own records stay as they are; a move that fails ends
the command with exit 1 and spends the folder (its start line has no end line after it).
The retry's use_beside_limits.json holds each stopped command's own entries after the
attempt's, each "what" marked with that command's folder, as "search_stopped_1 search". A
--search-only command that does not end with exit 0 says in its last line ("note")
whether a retry may follow, after "An AspenHysys.exe may be left: check Task Manager. " where a
census left one.

It runs no check and no stage before search; search gets all of --deadline-min but the
audit's reserve (the stage's cap of 1785 does not cut it; a test's search line takes
--deadline-min 1800, so that its search gets those 1785: amendment 100, 100.2, item 2, with
the numbers of amendment 179, 179.8, item 5, and amendment 181, 181.2, item 11; it
is refused with any other, a retry included: amendment 117, 117.6, item 2 (c)); then audit
runs again over the whole folder. The attempt's run_case_command.json stays as it is.

Flags:
  --kind               development (a development case) or test (a frozen test case)
  --case               the case's label; equal to the label of its answer and source sheets
  --image              the drawing
  --workbook           the settings workbook
  --answers            the answer sheet (ANSWERS_FORMAT.md; the package may be "not given")
  --source-sheet       the machine-readable source sheet (required for both kinds)
  --reactions          reactions.json (USER_SHEET.md, section 2.2), when the drawing has a
                       reactor; passed to basis, loop, export and search (the search forms
                       its constraint entries of the sheet's limits from it: amendment 121,
                       121.3, item 3)
  --run-folder         a new run folder: one that does not exist yet, or an empty one. One
                       command per run folder (amendment 117, 117.6, item 2 (d)): a command
                       takes a new folder by creating its run_case_log.jsonl, which may not
                       exist yet, in one step of the file system, so that of two commands
                       started into one new folder exactly one goes on and the other is
                       refused (exit 2) before it writes anything. Each command holds a lock
                       on that file while it runs, which the operating system lets go when
                       the process ends (a crash included); a --search-only line takes it
                       before it reads the folder, and is refused while another command of
                       the folder holds it
  --marker             logs/notes_<machine>/HYSYS_IN_USE_<stream>.md, passed to the stages
                       that start HYSYS, which write and remove it; the chain itself holds
                       no marker
  --deadline-min       the wall deadline of the whole chain, in minutes; for a development
                       command at least its least deadline (below, after "Deadlines"); a
                       test's --search-only line takes 1800 exactly (above)
  --agents, --live-llm passed to basis (--live-llm), loop, the reviewer (--live-llm) and
                       search. With --live-llm these four children, and no other, get
                       S2S_OPTIM_LIVE_LLM=1 (the chain removes it from every other child,
                       and from all of them without --live-llm); loop and search get
                       --live-llm and the switch only with --agents on, since they have
                       no agent without it (spec_loop refuses --live-llm alone). A chain
                       run with --agents off is a part test; a test needs --agents on
                       --live-llm. --agents on needs --live-llm: without it no child gets
                       the switch and every agent call ends in llm_disabled, so the chain
                       refuses it before any stage (amendment 27, 27.2, item 5)
  --cards              the agents whose handbook cards are on: a comma-separated list of
                       basis, a1, reviewer and builder, each once, in any order (the switch
                       of briefs/HANDBOOK_RAG_2026-12-04.md, sections 1 and 4; amendments
                       119.3, 121.4, items 1, 4, 5 and 8, and 122.2). Left out, it names no
                       agent: every child's command line is today's, and the two command
                       records hold "cards": null. Each child gets --cards with its own names
                       only, and only when the list holds one (CARDS_CHILD): the basis child
                       --cards basis, the reviewer --cards reviewer, the search --cards a1
                       (a --search-only line may name the others too, by the chain's own
                       rule: they reach no child there). Refused (exit 2) before anything
                       is written: a name that is not one of the four, a name given twice,
                       an empty list or name, the switch without --agents on --live-llm (as
                       the open-book switches without --agents on), and builder: its child,
                       stage loop, takes --cards only by B-S1's flag on python -m
                       sketch2sim.optim.spec_loop, which no build holds yet, so until one
                       does the chain refuses the name and passes nothing to loop. Name an
                       agent only once its step (the page, section 5) is in the build, not
                       only its child's flag: before step 3 the reviewer refuses its own
                       name (exit 2), so the chain records reviewer_exit 2 on accept's line,
                       no review.json is written, and the run may still end 0 at dry_run;
                       before step 2 A1's call site ignores the switch; before step 1 the
                       basis agent refuses its own name (exit 2), and the chain stops at
                       basis
  --fork-from         development only: a fork folder of an earlier run, with its
                       fork_input.json; copied instead of running the fork; refused when
                       its image hash differs from --image or it has no fork_input.json
  --remark             copied into run_case_command.json (export copies it into
                       handover.json)
  --account            the account that the session running the chain works under, as a
                       label (letters, digits, '.', '_', '-'; never an address), passed to
                       fork, d0 and loop, which write it into the marker (RULES.md section
                       5) and into command.jsonl; without it their marker reads "account:
                       not given". Copied into run_case_command.json (key "account")
  --free-rounds        on or off, passed to loop
  --drawing-to-builder, --web
                       development only: the open-book switches, passed to loop; either
                       one makes the book "open" (run_case_command.json, key "book");
                       each needs --agents on, as loop does: --drawing-to-builder for the
                       builder, --web for the builder's plan and values calls (loop's web
                       step, B-S1's 41e88dd)
  --web-block-case     with --web, and only with it: the case part of the web block list
                       (amendment 22, 22.6; format s2s-web-block-1), such as the file
                       web_block.txt of a development case's folder. Before any stage the
                       web wrapper's own reader reads both parts in a child process of
                       their own: the general part sketch2sim/optim/web_block_general.txt
                       of this checkout and this case part; a part that is missing, cannot
                       be read or is not well formed refuses the command (the reason names
                       the part and the line, never an entry). The case part goes to loop;
                       both parts go to the open-book audit as --block-list; both SHA-256
                       values go into run_case_command.json (key "web_block")
  --stop-after         the last stage before audit: for a development case any stage from
                       checks to search (default dry_run); for a test only dry_run (a
                       base-case attempt; TEST_STOP_AFTER)
  --search-only        the search of the finished base-case attempt in --run-folder, as
                       its own command (above); not with --stop-after or --fork-from, and
                       not with an open book
  --search-nets        kind (the default) or test (amendment 217, 217.2, item 9). With kind
                       every line is built as before the switch: a test's search line
                       carries A4's caps and the restart pair (TEST_A4_CAPS, SEARCH_RESTART),
                       a development case's line neither. With test a development case's
                       search line carries both, exactly as a test's line does and at the
                       same places, and the chain's wait for the search child is counted at
                       the restart pair (below, "The search child's wait"). Refused (exit 2)
                       before anything is written: test with --kind test (a test's line
                       carries the nets by its kind), and test on a line without --agents on
                       --live-llm (the launcher refuses A4's caps without A4's observer). On
                       a line that never reaches the search (--stop-after dry_run) the
                       switch is recorded and changes nothing there; the attempt's
                       --search-only line must carry the same value (refused otherwise,
                       exit 2; amendment 220, 220.7), and a retry's line the stopped search
                       command's value (only --deadline-min is free)
  --solve-budget, --morris-r, --backbone-evals, --seed (default 1), --variables
                       passed to search (--variables: development only)
  --fake               stand-in children; accepted only when a test hands the chain its
                       stand-ins (main(argv, hooks=...))

The bench list: the paths in back quotes in the first column of the first table of
STRUCTURE.md, section 10 (this checkout's page, else its copy at origin/sprint/dec7): a
path from the checkout root; a name after "with" or in parentheses, or a bare file name,
inside the folder of the path before it; an extension alone, the files of that extension
beside the files before it in the cell; a name after "on" is a branch, not a path. Each
path under this checkout and under the main checkout. The run folder, every file a flag
names and --fork-from must lie outside it; a page that cannot be read refuses the command.
The chain reads the page, never a bench file.

Deadlines (minutes): checks 5, fork 95, basis 30, d0 50, loop 180, accept 30 (the reviewer
then gets up to 15 more), export 10, dry_run 10, search 1785; fork 95 and d0 50 for every
case, the tests too (amendment 22, 22.4, items 1 and 3). No stage gets more than what
is left of --deadline-min after a reserve of 15 for the audit (the log says which rule set
each deadline); a stage with no time left is not started, and a reviewer with no time left
is skipped. The audit always gets its own 15. A child that keeps its own --deadline-min
(fork, d0, loop, accept, search) gets a grace of 5 minutes more; then the chain ends the
child and every process the child started after its own start (psutil), but never an
AspenHysys.exe (only the census below ends one) and never an older process.

The search child's wait (amendment 117, 117.6, item 2 (a); rule 24). The launcher may start
its cold verification F1 at any time before its own deadline, and arms F1, from F1's start,
for WATCH_F1_MIN plus one evaluation's overrun of its deadline; so the chain waits for the
search child its deadline, then WATCH_F1_MIN and that overrun, then the grace. The figures
are the launcher's own, in sketch2sim/optim/run_search.py of this checkout: WATCH_F1_MIN,
and overrun_s at the fixed flag's eval_timeout_s=120, at the restart limit and wait step
that the search's line passes and at the HYSYS session's longest wait: a test's line
passes the restart pair of SEARCH_RESTART (amendment 180, 180.5, item 4), and so does a
development line with --search-nets test (amendment 217, 217.2, item 9 (b)), whose wait
is then counted as a test's; a development line without it passes no restart flag, so
that its overrun is counted at the session's restart defaults
(session_restart_defaults). They are read in a child process when the search stage
begins, before its marker check and its census (the chain imports nothing of the
pipeline); with WATCH_F1_MIN 375 (amendment 181, 181.2, item 11), 375 and 31 min for a
development line without --search-nets test, so the chain waits the search's deadline and
411 min; 375 and 461 min for a test's line and a development line with --search-nets test,
so 841 min (836 and the grace of 5). A figure that cannot be read stops the
stage before its
child (exit 4; after a --search-only command, a --search-only retry may follow). The launcher's own deadline and nets are unchanged and
end the run; what the launcher does after F1 (its report, A3, its own audit) has only the
grace. A search that ends after the chain's --deadline-min but within this wait is no
stop: no time left is asked only before a stage starts, search is the last stage before
the audit, and the audit always gets its own 15.

The least --deadline-min of a development command (amendment 22, 22.4, item 13): the cap
of checks, plus the caps of the stages it runs after checks, plus the reviewer's 15 when
accept runs, plus the reserve of 15, plus the grace of 5 for each of those stages whose
child keeps its own deadline; a fork copied with --fork-from counts nothing. A command
below it is refused (exit 2): 460 from checks to dry_run, 360 with --fork-from, 120 with
--stop-after fork, 2250 through search (the loop's 180 since amendment 201, 201.1, item 2;
370, 270 and 2160 with its 90 before). The search's wait for F1 (above) adds nothing: it
comes after the last stage before the audit and shortens no stage's cap. A test (its
deadline is Haochen's word at the tag) and --search-only have no such least deadline; a
test's --search-only line takes --deadline-min 1800 exactly (117.6, item 2 (c); 179.8, item
5; 181.2, item 11).

The model client's limit (amendment 22, 22.4, item 16): the basis child and the reviewer
child get S2S_LLM_TIMEOUT set to their agent's deadline per try in the harness's pin,
pin_entry_for(agent).deadline_s of sketch2sim/optim/agents/_harness.py (today 600 s and
300 s), never a number of the chain's own. The search child, when it runs live with the
agents on, gets the longest deadline per try over the whole pin (AGENT_PIN; today 600 s):
the bound to which the launcher holds a live run's client limit (it refuses a longer one
with exit 2); way (a) of C-R's request 4, amendment 52, 52.7. The chain reads it in a
child process of its own (the chain itself loads nothing of the pipeline), within the
stage's deadline, and logs it ("client_timeout"). When the pin cannot be read, basis and
a live search are not started (exit 4) and the reviewer is skipped. Every other child
keeps the session's S2S_LLM_TIMEOUT.

HYSYS: around fork (when it runs), d0, loop, accept and search the chain takes a process
census (sketch2sim.optim.hysys.processes.census). The chain reads markers where the search
child's light gate reads them: in the marker's folder and its notes_* siblings (amendment
81, 81.2, item 2). Before the stage it goes on only when no AspenHysys.exe runs and no
HYSYS_IN_USE_*.md lies in those folders. Right after the
stage's HYSYS child, before anything else (the reviewer too), and also when that child
could not be started, it takes the second census. It may end only an AspenHysys.exe whose
process id is new in that second census, by that id and its recorded start time, and logs
it. It ends nothing, and stops with exit 6, when the second census fails, when another
stream's HYSYS_IN_USE_*.md lies in those folders (the chain's own marker is one path), or
when the stage refused before starting HYSYS (exit 2 or 3, also as an interrupted child's
own exit code, or a child that could not be started): a new process may then be another
run's. It never touches any other process. A
HYSYS stage's child that the
chain ended at its deadline cannot remove its marker: the chain removes the marker that it
passed when that child has exited, its second census left no HYSYS and no other stream's
marker lies in those folders, and otherwise keeps it (a HYSYS left behind keeps the marker); the
log says which, and why. A child that ends by itself removes its own marker; a marker that it leaves stays, and
the next HYSYS stage does not start.

One Ctrl+C (amendment 81, 81.2, item 1). While the chain waits for a child, the interrupt
ends the child's tree as at a deadline; on Windows it reaches the chain only once the child
has exited, and the child's own exit code counts as after any end. A further Ctrl+C while
the tree is ended is the same request. In a stage the chain then takes the second census
(it ends the stage's new AspenHysys.exe as at a deadline, but nothing after a refusal
before HYSYS; a Ctrl+C in the census itself counts as a failed census), writes a stop
record of class interrupted (first, so that the attempt is spent whatever follows), keeps
or removes the marker as at a deadline, and writes the stage's line (with "interrupted");
a further Ctrl+C in these records, or between the stage's end and them, is the same
request (amendment 94, 94.3, item 1). An interrupt in the stage outside
the chain's wait for its child has no result, so nothing is ended as the stage's own and
the marker stays. In the reviewer after the checker, a stop record of stage accept, the
reviewer's use and accept's line (with "reviewer_interrupted"); elsewhere (a child of the
checks, between children) the stop record is the chain's, and a further Ctrl+C while the
chain writes it, its log line or its notice is the same request (94.3, item 1). An
interrupt in the audit or
the records writes no stop record, as an audit that does not end with 0 writes none. Then
the audit and the records follow (a Ctrl+C there too is recorded), and a last line
{"exit": null, "interrupted": ..., "run_folder": ..., "note": ...} says what the folder
still takes: after --search-only the folder holds a search command, so every retry is
refused and the attempt's search is spent, unless the search had stopped before its
child started, the Ctrl+C came in the audit or the records after it, and the end line was
written (the retry, above);
a stop record refuses the same line and its
--search-only; without one, an attempt whose dry_run ended with exit 0 may still take its
--search-only. The line adds "exit_before" (the exit code that the stages had reached)
when the interrupt came in the audit or the records, and "hysys_left": true when any
stage's second census failed or did not end a new AspenHysys.exe. Then a plain
KeyboardInterrupt is raised: the process ends as an interrupted one, with no exit code of
the chain. A closed window or a killed chain leaves HYSYS and the marker.

Every child gets
S2S_HYSYS_KEEP_OPEN=0 and PYTHONPATH set to this checkout. A fork stage that exits 0
without an .hsc in <run folder>/fork/outputs is a stop.

The checks. A test: each file's SHA-256 is looked up in FREEZE.md as it stands at the tag
test-freeze (this checkout's page while that tag does not exist): the drawing's and the
workbook's in the one section above the table "Development cases" whose heading holds
--case as a word, the other files' anywhere above that table. A development case:
drawing.json beside the source sheet must hold the drawing's SHA-256 under "images" and
the source sheet's under "source_sheet", "sha256". answer_check.txt: checks 1 to 8 of
ANSWERS_FORMAT.md, and each problem of B-S1's loader as "format (loader): <code>,
<where>" (its code and its place only, never a value of the sheet); the rule of a
DEFAULT row is "defaults.csv row <id>" or "step_defaults.csv row <id>" (an id of such a
table under sketch2sim), or
"<module>.<function>" (a function of a module under sketch2sim/optim).

Files written into the run folder:
  run_case_command.json    the command line, the commit, git status, the machine, the path of
                           the sketch2sim package, "book", "remark", "account", "fork_from",
                           "cards" (the names of --cards in the switch's order basis, a1,
                           reviewer, builder, or null without it; 121.4, items 1 and 4),
                           "search_nets" (the value of --search-nets, "kind" without it;
                           amendment 217, 217.2, item 9 (d) and (e)),
                           "web_block" (with --web the SHA-256 of the general and of the
                           case part of the web block list, else null), the page of the
                           bench list, and under "inputs" the path and
                           SHA-256 of every file a flag names (links 1, 2 and 9 of the hash
                           chain, STRUCTURE.md 3.3)
  freeze_check.txt         one line per file, "<name>: sha256 <hex>: <where found>"; the
                           page read, the commit, git status, the machine, the HYSYS build;
                           "result: pass" or "result: FAILED"
  answer_check.txt         checks 1 to 8 of ANSWERS_FORMAT.md, and B-S1's loader (26.8)
  status.jsonl             one line per stage: stage, start, end, exit_code, deadline_s,
                           timed_out, run_id (the newest run-id folder the stage made under
                           <stage>/, or null), mode ("run" or "copied"), and the exit code of
                           a second child (loader_exit, reviewer_exit, open_book_audit_exit)
                           where there is one; "child_started": true when the chain holds
                           the result of the stage's child, false when the stage stopped
                           before it (no time left, a marker, the census, a child that could
                           not start) or has none (a copied fork), null after one Ctrl+C
                           outside the chain's wait (not known: amendment 96, 96.6, item 2);
                           "interrupted": true on the line of a stage
                           that one Ctrl+C ended, "reviewer_interrupted": true on accept's
                           line when it ended the reviewer; on the search's line
                           "verify_wait_s", the part of its wait (deadline_s, the whole wait)
                           for the launcher's cold verification (117.6, item 2 (a), where its
                           figures were read). After --search-only the lines go
                           on: one line of search and one of audit for each search command,
                           a retry's included; the last line of search is the folder's search
  run_case_log.jsonl       first a start line ("event": "start", the process id, the kind,
                           the case, "search_only"), written right after the command has
                           taken the folder (--run-folder; 117.6, item 2 (d)) and before
                           anything that can fail with exit 1 (amendment 96, 96.6, item 1);
                           then the census before and after each HYSYS stage, every process
                           the chain ended (id and start time) and every new one it did not
                           end, with the reason, the deadline rule of each stage, the search
                           child's wait ("search_wait": its deadline, the part for F1 and
                           the figures it rests on, the grace, the whole wait; 117.6, item
                           2 (a)), the source folder of --fork-from; last an end line ("end",
                           its exit, or null and where one Ctrl+C came, and "attempt": the
                           verdict of level.json's key, made again from the final state,
                           so that it stands also where level.json could not be written).
                           A start line with no end line after it: the command still runs,
                           or it ended without its records (an exit 1, or a process ended
                           from outside)
  stage_<child>.out.txt, stage_<child>.err.txt   each child's output
  stop_record.json         on a stop: everything the chain knows about it; written right
                           after stop_record_public.json, which comes first, so that a stop
                           never lacks its public class (amendment 94, 94.3, item 2)
  stop_record_public.json  on a stop: the keys stage, error_class, code_file and line (a
                           string of digits, or null); no message text and no number; a
                           named stop's error_class is named_stop:<code>, the code read
                           from the stage's questions file (only lower-case letters
                           joined by underscores; else named_stop)
  prompt_audit.txt         every logged prompt (the strings of each llm_calls.jsonl, and the
                           transcript of each agents/*.json record, under the run folder) and
                           the fork's script (fork/outputs/*.py), searched for each value of
                           the source sheet classed comparison only or production target, and
                           for each provenance text and citation of the sheet files; a hit is
                           named by the line's id, or by the file and key, never by its value.
                           Hits in the drawing reader's answer and in the fork's script are
                           reported apart from hits in a prompt; one there whose text the
                           drawing prints (under the source sheet's drawing.printed) is
                           marked "printed on the drawing". Two parts are records and no
                           prompt: the cause of an error that a line of llm_calls.jsonl
                           names (key error_cause, which the model never sees; amendment
                           146, 146.4, item 4), and the strings of the handbook's vector
                           cache agents/handbook_vectors.json (amendment 151, 151.1). A hit
                           in either takes that record's mark ("in an error's cause" or
                           "in the vector cache"), stands under a heading of its own and
                           does not count (amendment 150, 150.4, item 1 (a)). The lines
                           "hits: " and "hits not ..." and the result line (the last line
                           that begins with "result: ") rest on the other hits, those in a
                           prompt, inside a card block or reported apart: the result is
                           HITS where one of these bears no mark; where every hit bears a
                           mark, it is "no hit that is not" and the marks that the hits
                           bear, a record's mark too; where none stands, "no hit". The
                           handbook's cards (the page, section 6, item 5; 121.4, item 5): a
                           card block runs from its first line (BLOCK_HEADING or
                           RELATED_HEADING of sketch2sim/optim/agents/handbook.py) to the
                           next last line (BLOCK_END), read from that module's text, which
                           never runs (a line says so where it cannot be read, and then no
                           block is taken); hits inside a block of a prompt are listed
                           apart under a heading of their own, keep their marks and count
                           toward the result (in the reader's answer and the fork's script
                           they stay with the hits reported apart). A book title (column
                           source) or a locator (locator, locator_prefix) of the card files
                           under sketch2sim/optim/agents/ found in a part, or in a harness
                           record's strings outside its transcript, is a hit, named by file,
                           column and row, never by its text, with no mark but a record's
                           (in an error's cause or in the vector cache it takes that
                           record's mark, stands under that record's heading and does not
                           count): a text that ends in a digit never inside a longer
                           number, and at one place only the longest listed text (a missing
                           file is said and skipped)
  level.json               the level of RULES.md section 2.1 that the evidence shows (key
                           "level": "L0" to "L4", or null), each stage's evidence read from
                           the run id that status.jsonl gives for it; key
                           "prompt_audit_result": the result line of prompt_audit.txt (null
                           when the file is missing); key "attempt": whether the folder is
                           an attempt (amendment 96, 96.6, item 1, with F12's rule): every
                           run that passed its argument checks is one, an interrupt included,
                           except a refusal (exit 2) before any HYSYS stage had started
                           HYSYS; {"counts", "why", "exit" (null after an interrupt),
                           "interrupted" (where), "hysys_stages" (those whose child ran, by
                           status.jsonl)}. An exit 1 writes no level.json: its start line
                           with no end line after it stands for the verdict (it counts).
                           With --search-only the folder stays its attempt's: the folder
                           counts as one attempt (a search command adds none: 111.5, item
                           1; 117.6, item 3)
  use_beside_limits.json   each child's minutes beside its cap (amendment 23, 23.1, point 6;
                           rule 24), written on every end, a stop included: a list of
                           {"what", "use", "limit", "unit": "min", "given"}, one entry per
                           line of status.jsonl that the command wrote ("what" its stage; with
                           --search-only after the entries of the commands before it, marked:
                           below), the loader, the reviewer
                           and the open-book audit after their stage's entry where they ran,
                           and last "chain" (with --search-only "chain_search_only"): the
                           command's minutes beside --deadline-min. "use" is the child's
                           minutes from its start to its end (to 0.01 min); "limit" the cap
                           it had (null for a copied fork); "given" the deadline it got,
                           less than the cap where --deadline-min left less
  run_case_command_search.json   with --search-only: the record of the search's own command
                           (the keys of run_case_command.json, and "search_only" true). The
                           attempt's audit/no_cs4_audit.json, prompt_audit.txt, level.json and
                           use_beside_limits.json are first kept as
                           audit/attempt_no_cs4_audit.json, attempt_prompt_audit.txt,
                           attempt_level.json and attempt_use_beside_limits.json, then
                           written again (use_beside_limits.json with the attempt's entries
                           first, each "what" marked "attempt ", as "attempt audit"; in a
                           retry then each stopped search command's own entries, each "what"
                           marked with its folder's name, as "search_stopped_1 search"; so
                           that no "what" stands twice); status.jsonl and
                           run_case_log.jsonl go on
  search_stopped_<n>/      with a retry of a search that stopped before its child started
                           (amendment 96, 96.6, item 2): the stopped command's records, moved
                           here under their own names before the retry writes its own: its
                           run_case_command_search.json, stop records, level.json,
                           use_beside_limits.json, prompt_audit.txt,
                           audit/no_cs4_audit.json and the output files of its search and
                           audit (n counts from 1)

Exit codes:
  0 done: every stage up to the last one, and the audit, exited 0
  2 refused before any stage: flags, files, the bench list, --fork-from, a run folder that
    is not new or that another command took first or still runs in, a part of the web
    block list that is missing or not well formed, a development command's --deadline-min
    below its least deadline, a test's --search-only line without --deadline-min 1800, or
    with --search-only one that holds no finished base-case attempt of the same command, a
    search command whose search may not start again, or a retry whose line differs from
    the stopped command's (the reason is printed)
  3 a check failed (freeze_check.txt or answer_check.txt); no stage started
  4 a stage stopped: its exit code, its deadline or no time left, a fork build without an
    .hsc, accept's 13 or 14, a child that could not be started (basis too when the
    harness's pin cannot be read, search when the launcher's figures cannot be read); see
    stop_record_public.json
  5 a HYSYS stage could not start: an AspenHysys.exe runs, the census failed, or a HYSYS
    marker is present (in the marker's folder or a notes_* sibling)
  6 an AspenHysys.exe new after a stage was not ended (it could not be, or it may be
    another run's): check Task Manager
  7 every stage ran, but the audit stage did not end with 0 (audit/no_cs4_audit.json)
  8 an error of the chain itself (stop_record.json)
  One Ctrl+C has no exit code of the chain: its records, its last line, then the interrupt
  raised again (above, "One Ctrl+C")

The chain holds no path, name or value of any case; it imports nothing of the pipeline but
the process table (sketch2sim.optim.hysys.processes; the harness's pin, the web block list
and the launcher's figures are read in child processes of their own; the lines of a card
block are read from the text of the handbook tool's module with ast, and the card files
with csv, so nothing of them runs), and it reads no bench file: the bench list comes from
STRUCTURE.md itself.
"""

from __future__ import annotations

import argparse
import ast
import contextlib
import csv
import datetime as dt
import errno
import hashlib
import io
import json
import math
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import time
import traceback
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NamedTuple

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:  # the process table of this checkout, not of another one
    sys.path.insert(0, str(REPO))

from sketch2sim.optim.hysys import processes  # noqa: E402

KINDS = ("development", "test")
STAGES = ("checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run", "search", "audit")
HYSYS_STAGES = ("fork", "d0", "loop", "accept", "search")
OWN_DEADLINE = ("fork", "d0", "loop", "accept", "search")
RUN_ID_STAGES = ("basis", "d0", "loop", "accept", "search")
LIVE_CHILDREN = ("basis", "loop", "reviewer", "search")
AGENT_CHILDREN = ("loop", "search")
"""Live only with --agents on: without it they have no agent, and spec_loop refuses
--live-llm (B-S1's note, 2 December)."""
LIVE_ENV = "S2S_OPTIM_LIVE_LLM"


def sets_client_timeout(args: argparse.Namespace, child: str) -> bool:
    """Whether the chain sets the child's model client limit from the harness's pin: basis
    and the reviewer always (22.4, item 16), search only when it runs live with the agents
    on (way (a) of C-R's request 4; amendment 52, 52.7)."""
    if child not in CLIENT_TIMEOUT_AGENTS:
        return False
    return child not in AGENT_CHILDREN or runs_live(args, child)


def runs_live(args: argparse.Namespace, child: str) -> bool:
    """Whether a child gets --live-llm and the live switch."""
    if not args.live_llm or child not in LIVE_CHILDREN:
        return False
    return child not in AGENT_CHILDREN or args.agents == "on"


CARD_AGENTS: tuple[str, ...] = ("basis", "a1", "reviewer", "builder")
"""The names of the switch --cards, in its order, wherever names are listed: the agents whose
handbook cards are on (briefs/HANDBOOK_RAG_2026-12-04.md, section 1, item 3, and section 4,
item 1; amendment 121, 121.4, item 4). A2 to A4 and the drawing reader get no cards."""
CARDS_CHILD: dict[str, str] = {"basis": "basis", "a1": "search", "reviewer": "reviewer"}
"""The names of the switch that the chain forwards, each to the one child that takes it, as
--cards with that child's own names only (amendment 121, 121.4, item 8; 122.2): basis and the
reviewer by B-S2's flags on sketch2sim/optim/agents/basis_agent.py and reviewer.py, a1 by
A-S1's on run_search.py, all three in build de072c6. A name of CARD_AGENTS that is not here is
refused (exit 2; check_cards) until a build holds its child's flag: today builder, whose child
is stage loop (B-S1's flag on python -m sketch2sim.optim.spec_loop). The push that forwards it
adds the one entry "builder": "loop"; child_command already asks card_flag for the loop child.
A child's flag is not its agent's step (the page, section 5): a name is given only once that
step is in the build. Before step 3 the reviewer refuses its own name (exit 2), so the chain
records reviewer_exit 2 on accept's line, no review.json is written, and the run may still end
0 at dry_run; before step 2 A1's call site ignores the switch; before step 1 the basis agent
refuses its own name (exit 2), and the chain stops at basis."""


def card_list(text: str) -> tuple[str, ...]:
    """The value of --cards as parse() keeps it: the comma-separated names, each without the
    spaces around it, in the switch's order (CARD_AGENTS; any other name after them, as given).
    So two lines that give one switch compare alike, as a retry's line is compared with the
    stopped search command's (retry_line_refusal; amendment 117, 117.6, item 2 (b)). Nothing is
    refused here: an empty name, an unknown one or one given twice stays in the tuple, and
    check_cards refuses it with the chain's Refused (exit 2) before anything is written."""
    names = [name.strip() for name in str(text).split(",")]
    order = {name: at for at, name in enumerate(CARD_AGENTS)}
    return tuple(sorted(names, key=lambda name: order.get(name, len(order))))


def check_cards(args: argparse.Namespace) -> None:
    """The switch --cards (the page, section 4, item 1; amendment 121, 121.4, item 8; 122.2),
    checked with the other flags, before anything is written; left out, there is nothing to
    check. Refused: an empty list or an empty name; a name that is not one of CARD_AGENTS; a
    name given twice; a name that the chain does not forward yet (not in CARDS_CHILD: builder);
    and the switch without --agents on --live-llm, as the open-book switches are refused
    without --agents on."""
    names = args.cards
    if names is None:
        return
    if not all(names):
        raise Refused(
            f"--cards holds an empty name: give a comma-separated list of {', '.join(CARD_AGENTS)}, each once "
            "(briefs/HANDBOOK_RAG_2026-12-04.md, section 4, item 1)"
        )
    unknown = [name for name in names if name not in CARD_AGENTS]
    if unknown:
        raise Refused(
            f"--cards names no agent of the switch: {', '.join(unknown)}; it takes {', '.join(CARD_AGENTS)}, "
            "each once (briefs/HANDBOOK_RAG_2026-12-04.md, section 4, item 1)"
        )
    twice = [name for name in CARD_AGENTS if names.count(name) > 1]
    if twice:
        raise Refused(f"--cards names {', '.join(twice)} twice: each agent once (briefs/HANDBOOK_RAG_2026-12-04.md, section 4, item 1)")
    waiting = [name for name in names if name not in CARDS_CHILD]
    if waiting:
        raise Refused(
            f"--cards {', '.join(waiting)}: the chain does not forward this name yet, since its child takes --cards in no "
            "build so far (builder: stage loop, by B-S1's flag on python -m sketch2sim.optim.spec_loop); until a build "
            "holds that flag the chain refuses the name and passes nothing to the child "
            "(briefs/HANDBOOK_RAG_2026-12-04.md, section 4, item 1; amendment 121, 121.4, item 8; 122.2)"
        )
    if args.agents != "on" or not args.live_llm:
        raise Refused(
            "--cards needs --agents on --live-llm: the cards go to the agents' live calls, and the chain refuses the "
            "switch without them as it refuses the open-book switches (briefs/HANDBOOK_RAG_2026-12-04.md, section 4, "
            "item 1)"
        )


def check_search_nets(args: argparse.Namespace) -> None:
    """The switch --search-nets (amendment 217, 217.2, item 9 (c)), checked with the other flags,
    before anything is written; kind, the default, has nothing to check. test is refused with
    --kind test, whose search line carries the nets by its kind, and on a line without --agents
    on --live-llm, since the launcher refuses A4's caps without A4's observer (TEST_A4_CAPS)."""
    if getattr(args, "search_nets", SEARCH_NETS[0]) != "test":
        return
    if args.kind == "test":
        raise Refused(
            "--search-nets test is for a development case only: a test's search line carries A4's caps and the "
            "restart pair by its kind (amendment 217, 217.2, item 9 (c))"
        )
    if args.agents != "on" or not args.live_llm:
        raise Refused(
            "--search-nets test needs --agents on --live-llm: the launcher refuses A4's caps without A4's observer "
            "(amendment 217, 217.2, item 9 (c))"
        )


def card_flag(args: argparse.Namespace, child: str) -> list[str]:
    """--cards for one child (the page, section 4, item 1; amendment 121, 121.4, item 8): the
    names of the switch that CARDS_CHILD gives to ``child``, in the switch's order; nothing
    when the switch is left out or names none of them, so that no child gets --cards without
    one of its own names."""
    given = getattr(args, "cards", None) or ()
    own = [name for name in CARD_AGENTS if name in given and CARDS_CHILD.get(name) == child]
    return ["--cards", ",".join(own)] if own else []


REFUSED_BEFORE_HYSYS = (2, 3)
"""The exit codes with which a HYSYS stage refuses before it starts HYSYS: a process new
after such a stage is not its own. An interrupted child's own exit code counts too: on
Windows the interrupt reaches the chain only after its child has exited."""
INTERRUPT_NOTICE = (
    "Ctrl+C: the chain ends what still runs of its child {child} and that child's tree, then "
    "writes its records and its last line; do not close this window"
)
INTERRUPT_REPEATS = 3
"""How many further Ctrl+C the ending of an interrupted child takes as the same request."""
TEST_STOP_AFTER: tuple[str, ...] = ("dry_run",)
"""The --stop-after values a test may take (a base-case attempt): "dry_run", by Haochen's
answer to C-R's question 3 (2 December, about 16:50 UTC; amendment 10, 10.12, point 1;
FREEZE.md, "Search profile, order and commands", which leaves the value to Haochen). A
base-case attempt ends with an accepted, exported and checked base; no search."""
DEVELOPMENT_END = "dry_run"
STOP_AFTER = STAGES[:-1]
STAGE_CAP_MIN = {
    "checks": 5.0,
    "fork": 95.0,  # amendment 22, 22.4, item 1 (Haochen's word of 2 December, point 6): every case
    "basis": 30.0,
    "d0": 50.0,  # amendment 22, 22.4, item 3: above D0's own bounds of about 45 min; every case
    "loop": 180.0,  # amendment 201, 201.1, item 2: twice 90, the loop's budget doubled with its calls (200.1)
    "accept": 30.0,
    "export": 10.0,
    "dry_run": 10.0,
    # amendment 100, 100.2, item 2: Haochen's word on the set of 98.5, item 1 (with the agents'
    # waits at their caps, at least three times the need: a search 243, its verification 85,
    # the trade-off agent 31); amendment 177, 177.1, item 2 (Haochen's "deadlines yes"): a provisional
    # number, at least three times the measured need at T = 261 minutes (the search's time up to F1's
    # start), rising by 3 minutes for each minute of T above 261; amendment 179, 179.8, item 5: that rule
    # applied to the longer T of the two whole-case searches from ced449f, 396.5 minutes by A-S1's count,
    # so 1665 in place of 1260 (1080 before amendment 177); amendment 181, 181.2, item 11: F 125, so
    # 3 x (36 + 396.5 + 125 + 37) = 1783.5, rounded up to 1785, in place of 1665; a test's search line
    # takes --deadline-min 1800, this and the reserve
    "search": 1785.0,
    "audit": 15.0,
}
REVIEWER_CAP_MIN = 15.0
RESERVE_MIN = 15.0
GRACE_S = 300.0
"""A child that keeps its own --deadline-min gets this much more before the chain ends it; the
search child gets it after its wait for the launcher's cold verification (Chain.search_wait;
amendment 117, 117.6, item 2 (a))."""
TEST_SEARCH_DEADLINE_MIN = STAGE_CAP_MIN["search"] + RESERVE_MIN
"""The --deadline-min of a test's --search-only line, 1800: the search stage's cap of 1785
and the audit's reserve of 15 (amendment 100, 100.2, item 2; the numbers of amendment 181,
181.2, item 11, in place of 1680 and 1665, which amendment 179, 179.8, item 5, set in place of
1275 and 1260, which amendment 177, 177.1, item 2, set in place of 1095 and 1080; a4f8129
names the number in its texts only). A test's search line with any other is refused, a retry
included (amendment 117, 117.6, item 2 (c))."""
CLIENT_TIMEOUT_ENV = "S2S_LLM_TIMEOUT"
PIN_LONGEST = "*"
"""The pin reader's name for the longest deadline per try over every entry of the
harness's pin (AGENT_PIN): the bound to which the launcher holds a live run's client
limit (run_search.py refuses a longer one with exit 2)."""
CLIENT_TIMEOUT_AGENTS = {"basis": "basis", "reviewer": "reviewer", "search": PIN_LONGEST}
"""The children whose model client's limit the chain sets from the harness's pin
(amendment 22, 22.4, item 16), and the name it asks the pin for: basis and the reviewer
their agent's deadline per try; search the longest of the whole pin, and only when it runs
live with the agents on (way (a) of C-R's request 4; amendment 52, 52.7)."""
PIN_SCRIPT = (
    "import json, sys\n"
    "try:\n"
    "    from sketch2sim.optim.agents._harness import pin_entry_for\n"
    "    def deadline(agent):\n"
    "        if agent == '*':\n"
    "            from sketch2sim.optim.agents._harness import AGENT_PIN\n"
    "            return max(float(entry.deadline_s) for entry in AGENT_PIN.values())\n"
    "        return pin_entry_for(agent).deadline_s\n"
    "    answer = {agent: deadline(agent) for agent in sys.argv[1:]}\n"
    "except Exception as error:\n"
    "    print(json.dumps({'error': type(error).__name__}))\n"
    "    sys.exit(1)\n"
    "print(json.dumps({'pin': answer}))\n"
)
"""Run in a child process of its own (read_agent_pin): importing the harness loads the
pipeline's configuration, which the chain's own process never loads."""
WEB_BLOCK_GENERAL = Path("sketch2sim") / "optim" / "web_block_general.txt"
"""The general part of the web block list (amendment 22, 22.6, sentence 1), in this checkout."""
WEB_BLOCK_KINDS = ("general", "case")
BLOCK_SCRIPT = (
    "import json, sys\n"
    "try:\n"
    "    from sketch2sim.optim.web_wrapper import read_block_part\n"
    "    parts = [read_block_part(path, kind) for kind, path in zip(('general', 'case'), sys.argv[1:3])]\n"
    "except Exception as error:\n"
    "    print(json.dumps({'error': type(error).__name__, 'part': getattr(error, 'part', None),\n"
    "                      'line': getattr(error, 'line', None)}))\n"
    "    sys.exit(1)\n"
    "print(json.dumps({'parts': {part.kind: part.sha256 for part in parts}}))\n"
)
"""Run in a child process of its own (read_block_parts): the web wrapper's own reader of the
two parts of the web block list, which the chain does not import."""
LAUNCHER_SCRIPT = (
    "import json, sys\n"
    "try:\n"
    "    from sketch2sim.optim.run_search import WATCH_F1_MIN, overrun_s, session_restart_defaults\n"
    "    timeout_s = float(sys.argv[1])\n"
    "    takes, limit, step, most = session_restart_defaults()\n"
    "    if len(sys.argv) > 2:  # the restart limit and wait step that the search's line passes\n"
    "        limit, step = int(sys.argv[2]), float(sys.argv[3])\n"
    "    answer = {'watch_f1_min': WATCH_F1_MIN, 'overrun_min': overrun_s(timeout_s, limit, step, most) / 60.0,\n"
    "              'eval_timeout_s': timeout_s, 'restart': [limit, step, most], 'takes_restarts': takes}\n"
    "    text = json.dumps({'launcher': answer})\n"
    "except Exception as error:\n"
    "    print(json.dumps({'error': type(error).__name__}))\n"
    "    sys.exit(1)\n"
    "print(text)\n"
)
"""Run in a child process of its own (read_launcher_wait; amendment 117, 117.6, item 2 (a)):
the launcher's own figures for the chain's wait for the search child, read from its code in
this checkout: the overrun at the restart limit and wait step given after the limit of one
evaluation (those that the search's line passes, SEARCH_RESTART on a test's line and on a
development line with --search-nets test, amendment 217, 217.2, item 9 (b)), else at
the session's restart defaults, with the session's longest wait in either case (amendment
180, 180.5, item 4). The chain does not import the launcher: that loads the pipeline (about 500
modules, numpy among them; measured at b19600a), which the chain's own process never loads."""
SHA256_HEX = re.compile(r"[0-9a-f]{64}")
SEARCH_FIXED: tuple[str, ...] = (
    "--optimizer", "stopping.hv_window=1000",
    "--optimizer", "eval_timeout_s=120",
)
"""The fixed flags of every search command. The first pair (amendment 19, 19.4, point 3,
RULED): the launcher's own override that keeps its plateau rule from firing, so that a
search of record ends only on its budget (amendment 16B, 16B.7, point 2). The second
(amendment 100, 100.2, item 2; 98.5, item 2): the limit of one evaluation, 120 s in place
of the placeholder 60 s, a fixed flag of the profile for the tests' search line and the
run of record alike. The launcher takes --optimizer more than once (each one setting).
The other numbers of the profile stay open for the tag (amendment 18, 18.3, N1, point 4)."""
SEARCH_RESTART_LIMIT = 42
SEARCH_RESTART_WAIT_STEP_S = 30.0
SEARCH_RESTART: tuple[str, ...] = (
    "--restart-limit", str(SEARCH_RESTART_LIMIT),
    "--restart-wait-step-s", f"{SEARCH_RESTART_WAIT_STEP_S:g}",
)
"""The restart pair of a test's search line (amendment 180, 180.5, item 4; 180.3, items 3 and
4): the HYSYS restarts in a row before the session stops, and the wait before each restart
after the first in a row (SEARCH_RESTART_WAIT_STEP_S times (n - 1) s, at most the session's
longest wait). Without them a test's search runs at the session's own defaults, 3 and no
wait, and its F1 ends at the third point in a row that times out at both tries (a verify
solve that times out ends its HYSYS, so k such points use 2k - 1 restarts; 180.3, item 3).
One pair: the line passes it, and the chain's wait for the search child counts the
launcher's overrun at it (search_restart, Chain.search_wait). Its numbers are Haochen's
answer to the stop time's page, point 6 (amendment 181, 181.2, item 6): 42 restarts in a row
and a wait step of 30 s for every test's search. A test's line carries the pair, and so does
a development case's line with --search-nets test (amendment 217, 217.2, item 9 (b):
search_nets), exactly as a test's line does, so that the chain's wait is counted at it as for
a test. Without the switch a development rehearsal's line carries neither flag, as with
TEST_A4_CAPS, and its search runs at the session's defaults."""
TEST_A4_CAPS: tuple[str, ...] = ("--a4-max-calls", "30", "--a4-wall-cap-s", "1000")
"""A4's caps on a test's search line (amendment 130, 130.3, item 2; Haochen's word of about
21:11 UTC on 4 December; RULES.md section 9 and rule 24): the search of every held-out test
takes 30 calls and 1000 s of A4's time per run. A test's line carries them, and so does a
development case's line with --search-nets test (amendment 217, 217.2, item 9 (b):
search_nets), exactly as a test's line does, at the same place. Without the switch a development
rehearsal's line carries neither flag, and A4 keeps its own cap of 6 calls per run (130.3,
item 2). A test runs only with --agents on --live-llm (check_arguments), and the chain refuses
--search-nets test without them (check_search_nets), so A4's observer is there, which the
launcher needs for these two flags: without it the launcher refuses them (exit 2)."""
SEARCH_NETS: tuple[str, ...] = ("kind", "test")
"""The values of the switch --search-nets (amendment 217, 217.2, item 9; Haochen's word of about
03:51 UTC on 7 December, choice C). kind, the default: every line is built as before the
switch, so a test's search line carries TEST_A4_CAPS and SEARCH_RESTART and a development
case's line neither. test: a development case's search line carries both, exactly as a test's
line does (search_nets, search_restart), so that the searches of the case studies carry the
tests' four numbers. Refused (exit 2) before anything is written: test with --kind test, and
test without --agents on --live-llm (check_search_nets). On a line that never reaches the search
the switch is recorded (run_case_command.json, key "search_nets") and changes nothing there; the
attempt's --search-only line must carry the same value (check_search_only; amendment 220, 220.7)."""
SEARCH_RECORD = "run_case_command_search.json"
RETRY_FREE = ("deadline_min",)
"""The flags in which a retry's line may differ from the stopped search command's own
(amendment 117, 117.6, item 2 (b)): --deadline-min alone."""
LOCK_AT = 1 << 30
"""Where a command's lock on its run folder's run_case_log.jsonl lies (amendment 117, 117.6,
item 2 (d)): one byte 1 GiB into the file, far beyond its end, so that the lock, which
Windows enforces on reads and writes of the bytes it covers, covers no byte of the log."""
BEFORE_CHILD = ("deadline", "marker_present", "hysys_running", "census_failed", "child_not_started")
"""The classes of a stage's stop record that run_stage writes before the stage's child
started: no time left, a marker, the census, a child that could not start ("deadline" also
names a child ended at its deadline, so a retry also needs a stop record without a child's
result). A --search-only command whose search stopped so may be followed by a retry of it
in the same folder (amendment 96, 96.6, item 2; search_retry_refusal)."""
STOPPED_SEARCH = "search_stopped_"
"""The prefix of the folders search_stopped_1, search_stopped_2, ... that keep the records
of each --search-only command whose search a retry followed (96.6, item 2)."""
USE_FILE = "use_beside_limits.json"
"""Each child's minutes beside its cap (amendment 23, 23.1, point 6, and 23.8, item 8;
Haochen's point 6; rule 24): a list of {"what", "use", "limit", "unit", "given"}, the form
of A-S1's key in paper_summary.json, read by P-S1's table "use beside limits"."""
KEPT_AS = {
    "audit/no_cs4_audit.json": "audit/attempt_no_cs4_audit.json",
    "prompt_audit.txt": "attempt_prompt_audit.txt",
    "level.json": "attempt_level.json",
    USE_FILE: "attempt_" + USE_FILE,
}
"""--search-only: the attempt's records that the search's own command writes again, and the
names they are kept under first."""
STOPPED_SEARCH_FILES = (
    "stop_record.json",
    "stop_record_public.json",
    "level.json",
    USE_FILE,
    "prompt_audit.txt",
    "audit/no_cs4_audit.json",
    "stage_search.out.txt",
    "stage_search.err.txt",
    "stage_audit.out.txt",
    "stage_audit.err.txt",
    SEARCH_RECORD,
)
"""A retry's move (96.6, item 2): the stopped search command's records that the retry would
write again, moved into its search_stopped_<n> folder under their own names; its command
record last, so that a move cut short leaves a folder that refuses every retry."""
ATTEMPT_MARK = "attempt "
"""--search-only: the mark before "what" of each of the attempt's entries in USE_FILE, so that
no "what" stands twice in one run folder's record (P-S1's request of 3 December, about 08:28
UTC: its table "use beside limits" shows "what" as written). attempt_use_beside_limits.json
keeps the attempt's entries as the attempt wrote them. A retry marks each stopped search
command's own entries with its folder's name instead (stopped_uses; 96.6, item 2)."""
HYSYS_LEFT_NOTE = "An AspenHysys.exe may be left: check Task Manager. "
"""The first words of a last line's note when a census left a new AspenHysys.exe (after
one Ctrl+C, or a --search-only command that did not end with exit 0)."""
RUN_CASE = "tools/sprint/run_case.py"

FREEZE_MD = Path("docs") / "optimization" / "sprint" / "FREEZE.md"
STRUCTURE_MD = Path("docs") / "optimization" / "sprint" / "STRUCTURE.md"
SPRINT_REF = "origin/sprint/dec7"
FREEZE_TAG = "test-freeze"
DEV_TABLE_HEADING = re.compile(r"^##\s+Development cases\b", re.MULTILINE)
BENCH_HEADING = re.compile(r"^##\s+10\b.*bench", re.MULTILINE | re.IGNORECASE)
HYSYS_EXE_GLOB = ("Program Files/AspenTech", "Aspen HYSYS V*/AspenHysys.exe")
HYSYS_PROG_ID = "HYSYS.Application"
"""The COM name of HYSYS: its LocalServer32 names the executable on whichever drive it is."""
AUDIT_TOOL = Path("tools") / "paper" / "audit_no_cs4.py"
AUDIT_OPEN_BOOK = Path("tools") / "paper" / "audit_open_book.py"
DEFAULT_TABLES = ("defaults.csv", "step_defaults.csv")
HASH_TEXT = re.compile(r"[0-9a-fA-F]{32,}")
"""A string of a logged record that is only a hash: never searched by the prompt audit."""

EXIT = {
    "done": 0,
    "refused": 2,
    "checks": 3,
    "stopped": 4,
    "hysys_start": 5,
    "hysys_left": 6,
    "audit": 7,
    "error": 8,
}

SPEC_LOOP_EXITS = {
    2: "refused",
    3: "start_refused",
    4: "session",
    5: "hash_after",
    6: "named_stop",
    7: "stop_b",
    8: "error_exit",
    9: "hysys_left",
    10: "not_built",
    11: "wall_deadline",
    12: "limit_reached",
}
BASIS_EXITS = {2: "refused", 6: "named_stop", 8: "error_exit"}
ACCEPT_EXITS = {
    2: "refused",
    3: "start_refused",
    4: "session",
    5: "hash_after",
    8: "error_exit",
    9: "hysys_left",
    11: "wall_deadline",
    13: "not_accepted",
    14: "not_searchable",
}
VERDICTS = (13, 14)
RUN_SEARCH_EXITS = {
    2: "inputs_refused",
    3: "blank_rows",
    4: "run_folder",
    5: "error_exit",
    6: "wall_deadline",
    7: "base_refused",
    8: "too_many_uncosted",
    9: "f1_f2_failed",
    10: "a4_stop",
    11: "not_of_record",
}
PLAIN_BASE_EXITS = {2: "refused", 7: "base_refused"}
LOADER_MODULE = "sketch2sim.optim.spec_loop.answers"
LOADER_REFUSED = 3
"""B-S1's check of an answer sheet (amendment 26, 26.8, item 7): ``python -m LOADER_MODULE
check PATH`` loads the sheet with B-S1's loader and the path alone; exit 0 when it loads,
LOADER_REFUSED when it does not, with one JSON line {"code", "where"} per problem on its
output and never a value of the sheet. Any other end is a failed check of its own."""
LOADER_LABEL = "format (loader)"
LOADER_ASK = ("check", "--help")
"""Amendment 31, 31.3, item 3: before the check, stage checks asks the module for the
command (``python -m LOADER_MODULE check --help``). The check runs, and its exit 0 counts
as "the sheet loads", only when the ask ended with exit 0 and printed argparse's usage
line naming ``check`` (:func:`check_command_shown`; B-S1's eb83f5d). A tree whose module
holds B-S1's loader and not its command (a build before eb83f5d) ends both with exit 0 and
prints nothing, so a check's exit 0 alone does not show that it ran."""
ASK_ENV = {"NO_COLOR": "1", "PYTHON_COLORS": "0"}
"""Amendment 33, 33.4, item 3 (b): the ask's child runs with argparse's colour off (Python
3.14 on colours a terminal, or anywhere under FORCE_COLOR or PYTHON_COLORS=1; 3.13, machine
C's, writes none). The child also gets no ASK_ENV_DROP, and :func:`check_command_shown` takes
out ANSI escape sequences before it reads a line."""
ASK_ENV_DROP = ("FORCE_COLOR",)
ANSI_ESCAPE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
SETTINGS_EXITS = {2: "workbook_refused", 3: "blank_rows", 4: "run_folder"}
EXIT_NAMES = {
    "checks": SETTINGS_EXITS,
    "fork": SPEC_LOOP_EXITS,
    "basis": BASIS_EXITS,
    "d0": SPEC_LOOP_EXITS,
    "loop": SPEC_LOOP_EXITS,
    "accept": ACCEPT_EXITS,
    "export": PLAIN_BASE_EXITS,
    "dry_run": PLAIN_BASE_EXITS,
    "search": RUN_SEARCH_EXITS,
}
CHILD_MODULE = {
    "checks": "sketch2sim/optim/settings/__main__.py",
    "loader": "sketch2sim/optim/spec_loop/answers.py",
    "loader_ask": "sketch2sim/optim/spec_loop/answers.py",
    "fork": "sketch2sim/optim/spec_loop/__main__.py",
    "basis": "sketch2sim/optim/agents/basis_agent.py",
    "d0": "sketch2sim/optim/spec_loop/__main__.py",
    "loop": "sketch2sim/optim/spec_loop/__main__.py",
    "accept": "sketch2sim/optim/acceptance.py",
    "reviewer": "sketch2sim/optim/agents/reviewer.py",
    "export": "sketch2sim/optim/plain_base.py",
    "dry_run": "sketch2sim/optim/plain_base.py",
    "search": "sketch2sim/optim/run_search.py",
    "audit": "tools/paper/audit_no_cs4.py",
    "audit_open_book": "tools/paper/audit_open_book.py",
}

# ANSWERS_FORMAT.md
SPEC_QUANTITIES = (
    "temperature",
    "pressure",
    "pressure_drop",
    "flow",
    "composition",
    "purity",
    "stage_count",
    "feed_stage",
    "condenser_type",
    "property_package",
    "component_name",
)
COMPARISON_QUANTITIES = ("duty", "power", "reflux", "boil_up", "other")
UNITS = {
    "flow": ("kmol/h", "kg/h", "t/h"),
    "temperature": ("C",),
    "pressure": ("kPa", "bar", "MPa"),
    "pressure_drop": ("kPa", "bar", "MPa"),
    "composition": ("fraction",),
    "purity": ("fraction",),
    "stage_count": ("",),
    "feed_stage": ("",),
    "condenser_type": ("",),
    "property_package": ("",),
    "component_name": ("",),
}
BASES = ("mole", "mass")
PRESSURE_BASES = ("absolute", "gauge")
STAGE_BASES = ("trays", "theoretical")
"""The values of `stage_basis` on an answer entry (amendment 23, point 10; ANSWERS_FORMAT.md,
check 6); an entry without the key is read as trays."""
STAGE_BASIS_QUANTITIES = ("stage_count", "feed_stage")
"""The only quantities whose entries may carry `stage_basis` (amendment 24, 24.4)."""
NOT_GIVEN = "not given"
AUDITED_CLASSES = ("comparison only", "production target")
TEXT_KEYS = ("provenance", "citation")
"""Keys of the sheet files whose texts never enter a prompt (STRUCTURE.md 4.1, point 4)."""
SEARCH_PHASE_ORIGINS = ("screening", "init", "backbone", "densify")
OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
MARKER_NAME = re.compile(r"HYSYS_IN_USE_([A-Za-z0-9][A-Za-z0-9_.-]*)\.md")
CASE_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
RUN_ID = re.compile(r"\d{8}T\d{6}")


class Refused(ValueError):
    """The command is refused before any stage."""


class ChainError(RuntimeError):
    """An error of the chain itself."""


UTC_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime(UTC_FORMAT)


def attempt_use(use: Any) -> Any:
    """One of the attempt's entries in the search's USE_FILE: its "what" with ATTEMPT_MARK
    before it, the rest as it stands."""
    if isinstance(use, Mapping) and isinstance(use.get("what"), str):
        return {**use, "what": ATTEMPT_MARK + use["what"]}
    return use


def stopped_uses(kept: Path) -> list[Any]:
    """A retry's entries of USE_FILE for one stopped search command (amendment 96, 96.6,
    item 2): that command's own entries in its folder search_stopped_<n> (not the
    attempt's, marked ATTEMPT_MARK, nor those of an earlier stopped command, marked with
    its folder's name), each "what" marked with the folder's name, as "search_stopped_1
    search", so that no "what" stands twice in one run folder's record."""
    uses = _json(kept / USE_FILE)
    if not isinstance(uses, list):
        return []
    mark = kept.name + " "
    return [
        {**use, "what": mark + use["what"]}
        for use in uses
        if isinstance(use, Mapping) and isinstance(use.get("what"), str) and not use["what"].startswith((ATTEMPT_MARK, STOPPED_SEARCH))
    ]


def use_entry(what: str, start: str, end: str, cap_s: float | None, given_s: float | None) -> dict[str, Any]:
    """One entry of USE_FILE: the minutes from a child's start to its end (two time stamps
    of utc(), to 0.01 min) beside its cap, and the deadline it was given, in minutes; null
    where none applies (a copied fork)."""
    seconds = (dt.datetime.strptime(end, UTC_FORMAT) - dt.datetime.strptime(start, UTC_FORMAT)).total_seconds()
    return {
        "what": what,
        "use": round(max(seconds, 0.0) / 60.0, 2),
        "limit": None if cap_s is None else round(cap_s / 60.0, 4),
        "unit": "min",
        "given": None if given_s is None else round(max(given_s, 0.0) / 60.0, 4),
    }


def new_run_id() -> str:
    """A run id: a UTC time stamp and a short random suffix."""
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + secrets.token_hex(3)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def write_text(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path: Path, data: Any) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False, default=str) + "\n")


def append_jsonl(path: Path, data: Mapping[str, Any]) -> None:
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(dict(data), ensure_ascii=False, default=str) + "\n")


def _norm(text: Any) -> str:
    return re.sub(r"[^0-9a-z]+", "", str(text).lower())


# --------------------------------------------------------------------------- hooks


@dataclass
class Hooks:
    """What a stand-in test hands the chain (``main(argv, hooks=...)``).

    ``child_command(child, argv)`` turns the real command line of a child (a stage name,
    or "reviewer" or "audit_open_book") into the stand-in's; ``table`` is the process
    table of the census; ``stage_caps_s`` overrides a stage's deadline in seconds;
    ``grace_s`` the grace of a child with its own deadline; ``after_child(child)`` runs
    after a child ended (also one that could not start) and before the second census;
    ``git`` replaces the git commands; ``structure_md`` replaces the page that holds the
    bench list, and ``freeze_md`` the freeze page of a test's check (as if at the tag);
    ``pin_reader(agents, timeout_s)`` replaces the reading of the harness's pin.
    ``verify_wait_s`` stands in for the search child's wait for the launcher's cold
    verification (WATCH_F1_MIN and the overrun; amendment 117, 117.6, item 2 (a)), as
    ``grace_s`` for the grace; with None the chain reads the launcher's figures, through
    ``launcher_reader(eval_timeout_s, timeout_s, restart=...)`` when given, else
    read_launcher_wait (``restart`` the line's pair, search_restart).
    """

    child_command: Callable[[str, list[str]], list[str]]
    table: Any
    stage_caps_s: Mapping[str, float] = field(default_factory=dict)
    grace_s: float = 1.0
    after_child: Callable[[str], None] = lambda child: None
    git: Callable[[Sequence[str]], str] | None = None
    structure_md: Path | None = None
    freeze_md: Path | None = None
    pin_reader: Callable[[Sequence[str], float], Mapping[str, Any]] | None = None
    verify_wait_s: float | None = 1.0
    launcher_reader: Callable[..., Mapping[str, Any]] | None = None


# --------------------------------------------------------------------------- the machine


def run_git(args: Sequence[str], hooks: Hooks | None = None) -> tuple[bool, str]:
    """A git command in this checkout: whether it worked, and its output (or the error)."""
    if hooks is not None and hooks.git is not None:
        return True, hooks.git(args)
    try:
        done = subprocess.run(["git", *args], cwd=REPO, capture_output=True, timeout=60, check=False)
    except (OSError, subprocess.SubprocessError) as error:
        return False, f"git {' '.join(args)} failed: {type(error).__name__}"
    if done.returncode != 0:
        return False, f"git {' '.join(args)} exit {done.returncode}: {done.stderr.decode('utf-8', 'replace').strip()}"
    return True, done.stdout.decode("utf-8", "replace").strip()


def git(args: Sequence[str], hooks: Hooks | None = None) -> str:
    return run_git(args, hooks)[1]


def registry_default(key: str) -> str | None:
    """The default value of a key under HKEY_CLASSES_ROOT (in the 64-bit view, then the
    32-bit one), or None; read only, Windows only."""
    try:
        import winreg  # noqa: PLC0415 - Windows only
    except ImportError:
        return None
    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, key, 0, winreg.KEY_READ | view) as handle:
                value, _kind = winreg.QueryValueEx(handle, "")
        except OSError:
            continue
        if isinstance(value, str) and value.strip():
            return value
    return None


def server_executable(command: str) -> str:
    """The program of a LocalServer32 command line: its quoted part, else the text up to and
    with ".exe" (in any letter case), else the text before its first switch."""
    text = os.path.expandvars(command.strip())
    if text.startswith('"'):
        end = text.find('"', 1)
        return text[1:end] if end > 0 else text[1:]
    match = re.search(r"\.exe(?=\s|$)", text, flags=re.IGNORECASE)
    return text[: match.end()] if match else text.split(" /")[0].strip()


def hysys_executable(registry: Callable[[str], str | None] = registry_default, drive: Path | None = None) -> Path | None:
    """HYSYS's executable, found without starting it: first the program that the COM name
    HYSYS.Application is registered with, on any drive (on machine C it is on D:); else the
    newest under Program Files\\AspenTech of the system drive; else None."""
    clsid = registry(f"{HYSYS_PROG_ID}\\CLSID")
    if not clsid:
        current = registry(f"{HYSYS_PROG_ID}\\CurVer")
        clsid = registry(f"{current.strip()}\\CLSID") if current else None
    command = registry(f"CLSID\\{clsid.strip()}\\LocalServer32") if clsid else None
    if command:
        registered = Path(server_executable(command))
        if registered.is_file():
            return registered
    root = drive if drive is not None else Path(os.environ.get("SystemDrive", "C:") + "/")
    found = sorted((root / HYSYS_EXE_GLOB[0]).glob(HYSYS_EXE_GLOB[1]))
    return found[-1] if found else None


def hysys_build(skip: bool, find: Callable[[], Path | None] = hysys_executable) -> str:
    """The file version of HYSYS's executable and its folder, read without starting it
    (best effort)."""
    if skip:
        return "not read (stand-in run)"
    exe = find()
    if exe is None:
        return "not found"
    try:
        import win32api  # noqa: PLC0415 - Windows only

        info = win32api.GetFileVersionInfo(str(exe), "\\")
        ms, ls = info["FileVersionMS"], info["FileVersionLS"]
        return f"{exe.name} {ms >> 16}.{ms & 0xFFFF}.{ls >> 16}.{ls & 0xFFFF}, in {exe.parent}"
    except Exception as error:  # noqa: BLE001 - recorded, never fatal
        return f"{exe.name}, version not read ({type(error).__name__}), in {exe.parent}"


def checkout_roots(hooks: Hooks | None = None) -> list[Path]:
    """This checkout and, when it is a worktree, the main checkout (the parent of the git
    common folder)."""
    roots = [REPO.resolve()]
    ok, common = run_git(["rev-parse", "--path-format=absolute", "--git-common-dir"], hooks)
    if ok and common:
        main = Path(common.strip()).resolve().parent
        if main.is_dir() and main not in roots:
            roots.append(main)
    return roots


def sprint_page(rel: Path, hooks: Hooks | None = None) -> tuple[str, str]:
    """A sprint page: this checkout's copy, else its copy at origin/sprint/dec7."""
    path = REPO / rel
    if path.is_file():
        return path.read_text(encoding="utf-8"), rel.as_posix()
    ok, text = run_git(["show", f"{SPRINT_REF}:{rel.as_posix()}"], hooks)
    if ok:
        return text, f"{SPRINT_REF}:{rel.as_posix()}"
    raise Refused(f"the bench list cannot be read: {rel.as_posix()} is missing here and at {SPRINT_REF}")


def bench_tables(text: str, name: str) -> list[list[str]]:
    """The tables of the page's section 10, each as its rows (header and rule dropped)."""
    heading = BENCH_HEADING.search(text)
    if heading is None:
        raise Refused(f"the bench list cannot be read: {name} has no section 10 on the bench")
    rest = text[heading.end():]
    end = re.search(r"^##\s", rest, re.MULTILINE)
    section = rest[: end.start()] if end else rest
    tables: list[list[str]] = []
    current: list[str] = []
    for line in section.splitlines():
        if line.lstrip().startswith("|"):
            current.append(line.strip())
        elif current:
            tables.append(current[2:])
            current = []
    if current:
        tables.append(current[2:])
    return tables


_BENCH_TOKEN = re.compile(r"`([^`]+)`")
_BENCH_MARK = re.compile(r"\bwith\b|[();]")


def bench_list(text: str, name: str, roots: Sequence[Path] | None = None) -> list[Path]:
    """The paths of the first table of the bench list, read from the tokens in back quotes
    in its first column (STRUCTURE.md section 10: its forms at cbbfdaa, R19, and at ad08096,
    amendment 23, with the rows of R37). A token that
    holds a "/" is a path from the checkout root, and the folder of the cell's next names
    (the path itself if it ends in "/", else its file's folder). After "with", or inside
    parentheses, a token is a name inside that folder, until the next ")" or ";" (before
    any path of its cell, a token with a "/" is a path from the root); a bare file name
    stands there too. A token that is only an extension (`.json`) names the file
    of that extension beside each file named before it in the cell. A token right after
    "on" names a branch, not a path. Each path under each checkout root."""
    tables = bench_tables(text, name)
    found: list[Path] = []
    for row in tables[0] if tables else []:
        cells = row.split("|")
        first = cells[1] if len(cells) > 2 else ""
        base: str | None = None
        inside = False
        files: list[str] = []
        at = 0
        for match in _BENCH_TOKEN.finditer(first):
            gap, at = first[at:match.start()], match.end()
            for mark in _BENCH_MARK.findall(gap):
                inside = mark in ("with", "(")
            token = match.group(1).strip()
            if re.search(r"\bon\s*$", gap):
                continue  # a branch
            if re.fullmatch(r"\.[A-Za-z0-9]+", token):
                rels = [f"{file.rsplit('.', 1)[0]}{token}" for file in files]
            else:
                if "/" in token and (not inside or base is None):
                    rel = token.rstrip("/")
                    base = rel if token.endswith("/") else rel.rsplit("/", 1)[0]
                elif base is not None and ("/" in token or "." in token):
                    rel = f"{base}/{token.rstrip('/')}"
                else:
                    continue
                if not token.endswith("/") and "." in rel.rsplit("/", 1)[-1]:
                    files.append(rel)
                rels = [rel]
            for rel in rels:
                for root in roots or (REPO,):
                    found.append((Path(root) / rel).resolve())
    if not found:
        raise Refused(f"the bench list cannot be read: no path in the first table of {name}")
    return found


def bench_paths(page: Path, roots: Sequence[Path] | None = None) -> list[Path]:
    """The bench list of a page file (STRUCTURE.md, section 10, first table)."""
    try:
        text = Path(page).read_text(encoding="utf-8")
    except OSError:
        raise Refused(f"the bench list cannot be read: {page} is missing") from None
    return bench_list(text, str(page), roots)


def under(path: Path, bases: Iterable[Path]) -> bool:
    path = Path(path).resolve()
    return any(path == base or path.is_relative_to(base) for base in bases)


# --------------------------------------------------------------------------- the checks


def _load_json(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise Refused(f"{path} is not a readable JSON file ({type(error).__name__})") from None


def _strings(data: Any) -> Iterable[str]:
    if isinstance(data, str):
        yield data
    elif isinstance(data, Mapping):
        for value in data.values():
            yield from _strings(value)
    elif isinstance(data, (list, tuple)):
        for value in data:
            yield from _strings(value)


def input_files(args: argparse.Namespace) -> dict[str, Path]:
    """Every file a flag names: the drawing and the user-sheet files."""
    files = {
        "image": args.image,
        "workbook": args.workbook,
        "answers": args.answers,
        "source sheet": args.source_sheet,
    }
    if args.reactions is not None:
        files["reactions"] = args.reactions
    if args.variables is not None:
        files["variables"] = args.variables
    if getattr(args, "web_block_case", None) is not None:
        files["web block case"] = args.web_block_case
    return files


def freeze_page(hooks: Hooks | None) -> tuple[str | None, str]:
    """FREEZE.md as it stands at the tag test-freeze, or this checkout's page while the tag
    does not exist (a stand-in page under the tests); None when it cannot be read."""
    if hooks is not None and hooks.freeze_md is not None:
        return Path(hooks.freeze_md).read_text(encoding="utf-8"), "a stand-in page"
    ok, _ = run_git(["rev-parse", "-q", "--verify", f"refs/tags/{FREEZE_TAG}"], hooks)
    if ok:
        ok, text = run_git(["show", f"{FREEZE_TAG}:{FREEZE_MD.as_posix()}"], hooks)
        return (text if ok else None), f"its copy at the tag {FREEZE_TAG}"
    try:
        return (REPO / FREEZE_MD).read_text(encoding="utf-8"), f"this checkout's page (the tag {FREEZE_TAG} does not exist)"
    except OSError:
        return None, f"this checkout's page (the tag {FREEZE_TAG} does not exist)"


def freeze_sections(text: str) -> tuple[str, dict[str, str]]:
    """The text above the table "Development cases", and its "## " sections by heading."""
    match = DEV_TABLE_HEADING.search(text)
    if match is None:
        return "", {}
    region = text[: match.start()]
    parts = re.split(r"^(##\s[^\n]*)$", region, flags=re.MULTILINE)
    return region, {parts[i].strip(): parts[i + 1] for i in range(1, len(parts) - 1, 2)}


def freeze_check(args: argparse.Namespace, hooks: Hooks | None) -> tuple[bool, list[str]]:
    """The lines of freeze_check.txt and whether every check passed."""
    lines: list[str] = [
        f"freeze check, kind {args.kind}, {utc()}",
        f"commit: {git(['rev-parse', 'HEAD'], hooks)}",
        "git status --porcelain:",
        *(("  " + line) for line in (git(["status", "--porcelain"], hooks).splitlines() or ["(clean)"])),
        f"machine: {platform.node()}",
        f"HYSYS build: {hysys_build(args.fake or hooks is not None)}",
    ]
    hashes = {name: sha256_file(path) for name, path in input_files(args).items()}
    ok = True
    if args.kind == "test":
        text, where_from = freeze_page(hooks)
        lines.append(f"FREEZE.md read: {where_from}")
        region, sections = freeze_sections(text or "")
        if not region:
            lines.append("FREEZE.md cannot be read or has no heading 'Development cases': FAILED")
            lines.append("result: FAILED")
            return False, lines
        word = re.compile(rf"(?<![A-Za-z0-9]){re.escape(args.case)}(?![A-Za-z0-9])", re.IGNORECASE)
        mine = [heading for heading in sections if word.search(heading)]
        if len(mine) != 1:
            lines.append(f"FREEZE.md: {len(mine)} sections above 'Development cases' name the case in their heading: FAILED")
            ok = False
        own = sections[mine[0]].lower() if len(mine) == 1 else ""
        for name, digest in hashes.items():
            if name in ("image", "workbook"):
                found, place = digest in own, "in the section of the case"
            else:
                found, place = digest in region.lower(), "above 'Development cases'"
            ok &= found
            lines.append(f"{name}: sha256 {digest}: {('found ' if found else 'NOT FOUND ') + place}")
    else:
        drawing = args.source_sheet.parent / "drawing.json"
        try:
            record = json.loads(drawing.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            record = None
        if not isinstance(record, Mapping):
            lines.append("drawing.json beside the source sheet: missing or not readable: FAILED")
            record, ok = {}, False
        images = set(_strings(record.get("images")))
        sheet = record.get("source_sheet")
        recorded = sheet.get("sha256") if isinstance(sheet, Mapping) else None
        for name, digest in hashes.items():
            if name == "image":
                found = digest in images
                where = "in drawing.json, images" if found else "NOT FOUND in drawing.json, images"
            elif name == "source sheet":
                found = digest == recorded
                where = "equal to drawing.json, source_sheet" if found else "NOT EQUAL to drawing.json, source_sheet"
            else:
                found, where = True, "development input"
            ok &= found
            lines.append(f"{name}: sha256 {digest}: {where}")
    lines.append(f"result: {'pass' if ok else 'FAILED'}")
    return ok, lines


def rule_exists(rule: Any) -> bool:
    """A DEFAULT row's rule exists in the code: "defaults.csv row <id>" or
    "step_defaults.csv row <id>" (a row of such a table under sketch2sim, by its column
    "id"), or "<module>.<function>" (a function of a module under sketch2sim/optim)."""
    if not isinstance(rule, str) or not rule.strip():
        return False
    rule = rule.strip()
    match = re.fullmatch(r"(defaults\.csv|step_defaults\.csv) row (\S+)", rule)
    if match:
        name, row_id = match.groups()
        for path in sorted((REPO / "sketch2sim").rglob(name)):
            try:
                with open(path, encoding="utf-8", newline="") as handle:
                    if any((row.get("id") or "").strip() == row_id for row in csv.DictReader(handle)):
                        return True
            except (OSError, UnicodeDecodeError, csv.Error):
                continue
        return False
    match = re.fullmatch(r"([A-Za-z_]\w*)\.([A-Za-z_]\w*)", rule)
    if match:
        module, function = match.groups()
        definition = re.compile(rf"^def {re.escape(function)}\(", re.MULTILINE)
        for path in sorted((REPO / "sketch2sim" / "optim").rglob(f"{module}.py")):
            try:
                if definition.search(path.read_text(encoding="utf-8")):
                    return True
            except (OSError, UnicodeDecodeError):
                continue
    return False


def iter_entries(sheet: Mapping[str, Any]) -> Iterable[tuple[str, Any]]:
    if sheet.get("property_package") not in (None, NOT_GIVEN):
        yield "property_package", sheet["property_package"]
    for i, entry in enumerate(sheet.get("components") or ()):
        yield f"components[{i}]", entry
    product = sheet.get("product")
    if isinstance(product, Mapping) and "purity" in product:
        yield "product.purity", product["purity"]
    for i, entry in enumerate(sheet.get("values") or ()):
        yield f"values[{i}]", entry
    for i, col in enumerate(sheet.get("columns") or ()):
        if isinstance(col, Mapping):
            for key in ("stages", "feed_stage", "condenser_type"):
                if col.get(key) not in (None, NOT_GIVEN):
                    yield f"columns[{i}].{key}", col[key]
    for i, item in enumerate(sheet.get("answers_to_questions") or ()):
        if isinstance(item, Mapping) and item.get("answer") not in (None, NOT_GIVEN):
            yield f"answers_to_questions[{i}]", item["answer"]


def answer_problems(sheet: Any, source: Any, source_sha256: str, case: str) -> list[str]:
    """Checks 1 to 6 and 8 of ANSWERS_FORMAT.md; check 7 is the workbook's own command. The
    package may be the literal "not given" (USER_SHEET.md, section 3). Every `stage_basis`
    is "trays" or "theoretical" (check 6, amendment 23) and stands on an entry of quantity
    `stage_count` or `feed_stage` (check 6, amendment 24, 24.4); the source sheet's lines
    carry none, so checks 2 and 4 do not compare it."""
    problems: list[str] = []
    if not isinstance(sheet, Mapping) or not isinstance(source, Mapping):
        return ["the answer sheet or the source sheet is not a JSON object"]
    if sheet.get("format") != "s2s-answers-1":
        problems.append("format: the answer sheet is not s2s-answers-1")
    if source.get("format") != "s2s-source-1":
        problems.append("format: the source sheet is not s2s-source-1")
    if not (sheet.get("case") == source.get("case") == case):
        problems.append("the case labels of --case, the answer sheet and the source sheet differ")
    if sheet.get("source_sheet_sha256") != source_sha256:
        problems.append("check 1: source_sheet_sha256 is not the SHA-256 of the source sheet")
    if "property_package" not in sheet:
        problems.append("format: property_package is missing (an entry or \"not given\")")
    product = sheet.get("product")
    purity = product.get("purity") if isinstance(product, Mapping) else None
    if not (isinstance(purity, Mapping) and purity.get("basis") == "mole"):
        problems.append("check 6: product.purity is not an entry with the basis mole")
    lines = {
        line.get("id"): line
        for line in source.get("values") or ()
        if isinstance(line, Mapping)
    }
    audited = [line for line in lines.values() if line.get("class") in AUDITED_CLASSES]
    for where, entry in iter_entries(sheet):
        if not isinstance(entry, Mapping):
            problems.append(f"{where}: not an entry")
            continue
        quantity = entry.get("quantity")
        label = f"{where} ({entry.get('id')})"
        if quantity in COMPARISON_QUANTITIES:
            problems.append(f"check 3: {label}: a quantity that is comparison only")
            continue
        if quantity not in SPEC_QUANTITIES:
            problems.append(f"check 6: {label}: not a quantity class")
            continue
        if entry.get("unit") not in UNITS[quantity]:
            problems.append(f"check 6: {label}: a unit outside the list")
        if quantity in ("composition", "purity") and entry.get("basis") not in BASES:
            problems.append(f"check 6: {label}: a basis outside the list")
        if quantity == "pressure" and entry.get("pressure_basis") not in PRESSURE_BASES:
            problems.append(f"check 6: {label}: a pressure basis outside the list")
        if "stage_basis" in entry:
            if quantity not in STAGE_BASIS_QUANTITIES:
                problems.append(f"check 6: {label}: a stage basis on a quantity other than stage_count or feed_stage")
            elif entry["stage_basis"] not in STAGE_BASES:
                problems.append(f"check 6: {label}: a stage basis outside the list")
        location = entry.get("location") if isinstance(entry.get("location"), Mapping) else {}
        if quantity in ("flow", "composition") and not (
            location.get("kind") == "stream" and location.get("role") == "feed"
        ):
            problems.append(f"check 3: {label}: a {quantity} that is not a feed's")
        for line in audited:
            if line.get("place") == location and line.get("quantity") == quantity and line.get("value") == entry.get("value"):
                problems.append(f"check 3: {label}: repeats a line classed {line.get('class')} ({line.get('id')})")
        source_kind = entry.get("source")
        if source_kind == "DEFAULT":
            if entry.get("value") is not None:
                problems.append(f"check 5: {label}: a DEFAULT row carries a value")
            if not rule_exists(entry.get("rule")):
                problems.append(f"check 5: {label}: its rule is not a rule of the code")
            continue
        if source_kind not in ("drawing", "answer"):
            problems.append(f"{label}: source is not drawing, answer or DEFAULT")
            continue
        ref = entry.get("source_ref")
        line = lines.get(ref)
        check = "check 2" if source_kind == "drawing" else "check 4"
        if line is None:
            problems.append(f"{check}: {label}: source_ref names no line")
            continue
        if line.get("class") != "specification":
            problems.append(f"check 3: {label}: line {ref} is classed {line.get('class')}")
            continue
        if source_kind == "drawing" and line.get("reading") == "user":
            problems.append(f"check 2: {label}: line {ref} is the user's reading, not printed")
        for key in ("quantity", "value", "unit", "basis", "pressure_basis"):
            if entry.get(key) != line.get(key):
                problems.append(f"{check}: {label}: {key} differs from line {ref}")
        if location != line.get("place"):
            problems.append(f"{check}: {label}: the location differs from line {ref}")
    return problems


# --------------------------------------------------------------------------- the children


@dataclass
class ChildResult:
    child: str
    exit_code: int | None
    started: str
    ended: str
    deadline_s: float
    timed_out: bool = False
    stdout_tail: str = ""
    stderr_tail: str = ""
    command: list[str] = field(default_factory=list)
    killed_tree: dict[str, Any] | None = None


class ChildInterrupted(KeyboardInterrupt):
    """One Ctrl+C while the chain waited for a child (amendment 81, 81.2, item 1): the
    child's tree is already ended, as at a deadline, and ``result`` is kept for the stage's
    records. It is a KeyboardInterrupt, so that a caller that does not record it lets it
    rise as any interrupt does. ``main`` raises a plain KeyboardInterrupt in its place at the
    end: Python ends a process as an interrupted one only for that exact type."""

    def __init__(self, result: ChildResult) -> None:
        super().__init__(f"interrupted while the chain waited for the child {result.child}")
        self.result = result


def end_child_tree(child: subprocess.Popen) -> dict[str, Any]:
    """End the child and every process it started after its own start (psutil; the
    child's process id is held open by this Popen, so it is still the child's). A process
    older than the child, which a reused parent id could show as its descendant, is kept;
    so is an AspenHysys.exe, which only the census ends, by its id and start time."""
    record: dict[str, Any] = {"pid": child.pid, "ended": [], "kept": []}
    try:
        import psutil  # noqa: PLC0415 - only when a child passes its deadline

        parent = psutil.Process(child.pid)
        born = parent.create_time()
        for proc in parent.children(recursive=True):
            try:
                if proc.create_time() < born or proc.name().lower() == processes.IMAGE.lower():
                    record["kept"].append(proc.pid)
                    continue
                proc.kill()
                record["ended"].append(proc.pid)
            except psutil.Error:
                continue
    except Exception as error:  # noqa: BLE001 - the child itself is still ended below
        record["tree_error"] = type(error).__name__
    try:
        child.kill()
    except OSError:
        pass
    return record


def run_child(name: str, command: list[str], *, folder: Path, deadline_s: float, env: Mapping[str, str]) -> ChildResult:
    if not deadline_s > 0:
        raise ChainError(f"the child {name} would start with no time left")
    out_path, err_path = folder / f"stage_{name}.out.txt", folder / f"stage_{name}.err.txt"
    started = utc()
    timed_out, interrupted, killed = False, False, None
    code: int | None = None
    try:
        with open(out_path, "wb") as out, open(err_path, "wb") as err:
            try:
                child = subprocess.Popen(command, cwd=REPO, stdout=out, stderr=err, env=dict(env))
            except OSError as error:
                raise ChainError(f"the child {name} could not start: {type(error).__name__}") from None
            try:
                code = child.wait(timeout=deadline_s)
            except subprocess.TimeoutExpired:
                timed_out = True
                killed = end_child_tree(child)
                code = _wait_ended(child)
            except KeyboardInterrupt:  # one Ctrl+C (81.2, item 1): the tree is ended as at a deadline
                interrupted = True
                killed, code = _end_interrupted(child, name)
    except KeyboardInterrupt:
        if not interrupted:
            raise
        # a further Ctrl+C after the interrupted child's end, while its output files closed:
        # the same request (94.3, item 1), so the child's result is kept

    def child_result(tails: bool) -> ChildResult:
        return ChildResult(
            child=name,
            exit_code=code,
            started=started,
            ended=utc(),
            deadline_s=deadline_s,
            timed_out=timed_out,
            stdout_tail=_tail(out_path) if tails else "",
            stderr_tail=_tail(err_path) if tails else "",
            command=command,
            killed_tree=killed,
        )

    if not interrupted:
        return child_result(tails=True)
    try:
        result = child_result(tails=True)
    except KeyboardInterrupt:  # a further Ctrl+C while the output is read: the result without its tails (94.3, item 1)
        result = child_result(tails=False)
    raise ChildInterrupted(result)


def _wait_ended(child: subprocess.Popen) -> int | None:
    """The exit code of a child whose tree was ended, or None when it has not exited
    within 60 s."""
    try:
        return child.wait(timeout=60)
    except subprocess.TimeoutExpired:
        return None


def _end_interrupted(child: subprocess.Popen, name: str) -> tuple[dict[str, Any] | None, int | None]:
    """After one Ctrl+C: the notice, the child's tree ended as at a deadline, and its exit
    code. A further Ctrl+C meanwhile is the same request: the notice, the ending and the
    wait go on (up to INTERRUPT_REPEATS times more), so that the stage's records keep the
    child's result; after those, the exit code is the one the child has, if it has exited
    (a refusal before HYSYS still counts)."""
    killed: dict[str, Any] | None = None
    noticed = False
    for _ in range(1 + INTERRUPT_REPEATS):
        try:
            if not noticed:
                noticed = True
                print(INTERRUPT_NOTICE.format(child=name), file=sys.stderr, flush=True)
            if killed is None:
                killed = end_child_tree(child)
            return killed, _wait_ended(child)
        except KeyboardInterrupt:
            continue
    try:
        return killed, child.poll()
    except KeyboardInterrupt:
        return killed, child.returncode


def _tail(path: Path, limit: int = 20000, start: int = 0) -> str:
    """The last ``limit`` bytes of a file, from byte ``start`` on."""
    try:
        with open(path, "rb") as handle:
            handle.seek(start)
            data = handle.read()
    except OSError:
        return ""
    return data[-limit:].decode("utf-8", "replace")


_TRACE_FRAME = re.compile(r'File "([^"]+)", line (\d+)')
_TRACE_LAST = re.compile(r"^([A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Stop|Refused|Exit|Timeout|Warning)[A-Za-z0-9_]*)\b")


def _relative(path: str) -> str:
    try:
        return Path(path).resolve().relative_to(REPO).as_posix()
    except (ValueError, OSError):
        return Path(path).name


STOP_CODE = re.compile(r"[a-z]+(?:_[a-z]+)*")
"""A named stop's code as the public record may carry it: lower-case letters joined by
single underscores, so no digit and no number of the case (RULES.md rule 17)."""


def stop_code(value: Any) -> str | None:
    """``value`` when it may stand in the public record as a named stop's code (STOP_CODE,
    at most 64 characters), else None."""
    if isinstance(value, str) and len(value) <= 64 and STOP_CODE.fullmatch(value):
        return value
    return None


def error_class_and_code(stage: str, result: ChildResult, log_text: str = "", named: str | None = None) -> tuple[str, str]:
    """The error class and the code location (``file:line``, repository-relative) of a
    stopped stage: a deadline by its name; a verdict of accept (13, 14) by its exit code's
    name; a named stop (exit 6 of fork, basis, d0 or loop) as ``named_stop:<code>`` with
    the code ``named`` that the stage's record gives (R27; else ``named_stop``) and its
    command's module, whatever traceback the child logged before it; else the last Python
    traceback of the child's error output or of the log lines this child wrote, else the
    name of its exit code, with its command's module."""
    code = CHILD_MODULE.get(result.child, RUN_CASE)
    if result.timed_out:
        return "deadline", code
    if stage == "accept" and result.exit_code in VERDICTS:
        return ACCEPT_EXITS[result.exit_code], code
    if EXIT_NAMES.get(stage, {}).get(result.exit_code) == "named_stop":
        return (f"named_stop:{named}" if stop_code(named) else "named_stop"), code
    frame, klass = None, None
    for raw in (result.stderr_tail, log_text):
        # a traceback logged inside JSON has its quotes and backslashes escaped
        text = raw.replace("\\\\", "\x00").replace('\\"', '"').replace("\x00", "\\")
        frames = _TRACE_FRAME.findall(text)
        if frames:
            frame = frames[-1]
        for line in reversed(text.splitlines()):
            match = _TRACE_LAST.match(line.strip())
            if match:
                klass = match.group(1).rsplit(".", 1)[-1]
                break
        if frame:
            break
    if klass is None:
        klass = EXIT_NAMES.get(stage, {}).get(result.exit_code, "exit_unknown")
    if frame is not None:
        code = f"{_relative(frame[0])}:{frame[1]}"
    return klass, code


def public_record(stage: str, klass: str, location: str) -> dict[str, Any]:
    """stop_record_public.json: the stage, the error class, the code file and its line (a
    string of digits, or null): no message text and no JSON number."""
    match = re.fullmatch(r"(.+):(\d+)", location)
    code_file, line = (match.group(1), match.group(2)) if match else (location, None)
    return {"stage": stage, "error_class": klass, "code_file": code_file, "line": line}


def marker_label(path: Path) -> str:
    """A HYSYS marker as ``<folder>/<file>``, the form of the chain's log and stop notes."""
    return f"{path.parent.name}/{path.name}"


def _left_note(left_code: int | None) -> str:
    """The sentence of an interrupt's stop note when the stage's second census failed or
    did not end every new AspenHysys.exe."""
    return " An AspenHysys.exe may be left (exit 6 would apply): check Task Manager." if left_code else ""


# --------------------------------------------------------------------------- the audit


def _percent_unit(unit: str) -> bool:
    """A unit that prints a percentage: "%", "mol%", "wt %", "percent", "per cent"."""
    low = unit.lower()
    return "%" in low or "percent" in low or "per cent" in low


def _fraction_unit(unit: str) -> bool:
    """A unit that prints a fraction: "fraction", "mole fraction", ..., or none at all."""
    low = unit.strip().lower()
    return low in ("", "-") or "fraction" in low


def _number_forms(value: float, unit: str) -> set[str]:
    """Text forms of a printed number: the number, the same quantity in a unit of its
    family, and a percentage as a fraction or a fraction (of at most 1) as a percentage,
    since a sheet may print a value both ways (amendment 14, 14.4, point 2). A final zero
    that the JSON number drops is the pattern's (``_pattern``; 14.4, point 1)."""
    values = {float(value)}
    families = {
        "t/h": [1000.0],
        "kg/h": [0.001],
        "MW": [1000.0, 1e6],
        "kW": [0.001, 1000.0],
        "W": [0.001, 1e-6],
    }
    for factor in families.get(unit, []):
        values.add(float(value) * factor)
    if _percent_unit(unit):
        values.add(float(value) / 100.0)
    elif _fraction_unit(unit) and 0.0 < float(value) <= 1.0:
        values.add(float(value) * 100.0)
    forms: set[str] = set()
    for number in values:
        if not math.isfinite(number):
            continue
        text = f"{number:.10f}".rstrip("0").rstrip(".")
        forms.add(text)
        if number == int(number) and abs(number) >= 1000:
            forms.add(f"{int(number):,}")
    return forms


SHEET_MARK = "also a value of the sheet"
"""The mark of a hit whose text is also a form of a specification value (amendment 16A, 16A.8,
point 4): the user gives that value, so the prompt may hold it."""

PRINTED_MARK = "printed on the drawing"
"""The mark of a hit in the drawing reader's answer or in the fork's script whose text the
drawing prints, by the source sheet's drawing.printed (amendment 21A, 21A.6, item 8, from
REVIEW_C R12): the drawing gives that value, so the reader's answer and the fork's script may
hold it. A hit in a prompt is never so marked."""

READER_AGENT = "reader"
"""The drawing reader: the harness agent that lists the values printed on the drawing
(sketch2sim/optim/spec_loop/values_agent.py, READER). Its record is
agents/reader_<call_id>.json; each of its tries is a line of agents/llm_calls.jsonl."""

ERROR_CAUSE = "error_cause"
"""The key of a try's line of llm_calls.jsonl that holds the class and the shortened text of
the cause of the error that ended the try, or null (amendment 146, 146.4, item 2: the harness's
wait after a connection error). The model never sees it, so the prompt audit reads its strings
apart from the prompts, as it reads the reader's validation_errors (146.4, item 4)."""

CAUSE_PART = ", the errors' causes"
"""The end of the name of the part that holds the strings of the errors' causes (ERROR_CAUSE) of
a llm_calls.jsonl (amendment 146, 146.4, item 4)."""

CAUSE_MARK = "in an error's cause"
"""The mark of a hit in an error's cause (CAUSE_PART). The cause is a record and no prompt
(amendment 148, 148.2, item 6), so its hit is listed under a heading of its own and does not
count toward the result (amendment 150, 150.4, item 1 (a))."""

VECTOR_CACHE = "handbook_vectors.json"
"""The handbook's vector cache in the folder agents/ of a run: its strings are the card file's
SHA-256, the embedding model's name and the label of the text form, its queries stand as keys,
and it holds no prompt (amendment 151, 151.1)."""

VECTOR_PART = ", the vector cache"
"""The end of the name of the part that holds the strings of VECTOR_CACHE."""

VECTOR_MARK = "in the vector cache"
"""The mark of a hit in the vector cache (VECTOR_PART): listed under a heading of its own, it
does not count toward the result, as a hit in an error's cause does not (amendment 151, 151.1)."""

RECORD_PARTS = ((CAUSE_PART, CAUSE_MARK), (VECTOR_PART, VECTOR_MARK))
"""The parts that are records and no prompt, by the end of their name, with the mark of their
hits."""

CARD_FOLDER = Path("sketch2sim") / "optim" / "agents"
"""Where the handbook tool's module and the card files lie in the chain's tree (the page
briefs/HANDBOOK_RAG_2026-12-04.md, sections 2 and 3)."""
HANDBOOK_MODULE = CARD_FOLDER / "handbook.py"
"""K-S1's tool (the page, section 3, item 11): its constants of CARD_BLOCK_LINES mark a card
block in a logged prompt (section 6, item 5; amendment 121, 121.4, item 5)."""
CARD_BLOCK_LINES = ("BLOCK_HEADING", "RELATED_HEADING", "BLOCK_END")
"""The first line of a card block (either heading: RELATED_HEADING heads A1's block of related
cards) and its last line, as K-S1's module names them."""
CARD_FILES = ("handbook_sources.csv", "handbook_cards.csv", "handbook_left_out.csv", "handbook_heuristics.csv")
"""The card files under CARD_FOLDER whose book titles and locators the prompt audit searches
(the page, section 2, items 1 to 3, and section 6, item 5): the fixed list (K-S2), the cards
(K-S2; it may not exist yet), the rules left out (K-S2) and A1's handbook rows. A file that
is missing is said in a line and skipped."""
CARD_TEXT_COLUMNS = ("source", "locator", "locator_prefix")
"""The columns of a card file whose texts are searched: a book title (source) and a locator."""
CARD_ROW_KEYS = ("card_id", "row_id")
"""The columns that name a row of a card file, where the file has one; else its number."""
CARD_ROW_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
"""A row's id as a hit names it; a cell that is no such id (a text in the wrong column) gives
the row's number instead, so that a hit is never named by a text."""


def card_block_lines(root: Path = REPO) -> tuple[dict[str, str] | None, str]:
    """The lines that mark a card block (the page, section 6, item 5; amendment 121, 121.4,
    item 5): BLOCK_HEADING, RELATED_HEADING and BLOCK_END of HANDBOOK_MODULE in the tree at
    ``root``, read with ast from the module's text as literal strings, each assigned at the
    module's top level; nothing of the module runs (the chain imports nothing of the
    pipeline). Returns them by name and None, or None and why they could not be read: the
    module is not in the tree or does not parse, or a constant is not a literal string that is
    not empty."""
    rel = HANDBOOK_MODULE.as_posix()
    path = Path(root) / HANDBOOK_MODULE
    if not path.is_file():
        return None, f"{rel} is not in this tree"
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
    except (OSError, SyntaxError, ValueError) as error:
        return None, f"{rel} cannot be read ({type(error).__name__})"
    nodes: dict[str, ast.expr] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            pairs = [(target, node.value) for target in node.targets]
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            pairs = [(node.target, node.value)]
        else:
            continue
        nodes.update({target.id: value for target, value in pairs if isinstance(target, ast.Name) and target.id in CARD_BLOCK_LINES})
    lines: dict[str, str] = {}
    for name, node in nodes.items():
        try:
            value = ast.literal_eval(node)
        except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
            continue
        if isinstance(value, str) and value.strip():
            lines[name] = value
    missing = [name for name in CARD_BLOCK_LINES if name not in lines]
    if missing:
        return None, f"{', '.join(missing)} of {rel}: no literal string that is not empty at the module's top level"
    return lines, ""


def card_block_pattern(root: Path = REPO) -> tuple[re.Pattern[str] | None, str]:
    """The pattern of a card block in the tree at ``root`` (card_block_lines): from a first
    line to the next last line; None and why, where the lines cannot be read."""
    marked, unread = card_block_lines(root)
    if marked is None:
        return None, unread
    heads = "|".join(re.escape(marked[name]) for name in CARD_BLOCK_LINES[:2])
    return re.compile(f"(?:{heads}).*?{re.escape(marked['BLOCK_END'])}", re.DOTALL), ""


def card_blocks(text: str, block: re.Pattern[str] | None) -> list[tuple[int, int]]:
    """The card blocks of a searched part, as (start, end): each from a first line to the end
    of the next last line (``block``, made of card_block_lines); a first line with no last line
    after it starts no block. None for ``block`` takes no block."""
    return [] if block is None else [match.span() for match in block.finditer(text)]


def _inside(at: int, blocks: Sequence[tuple[int, int]]) -> bool:
    """Whether the place ``at`` of a part lies inside one of its card blocks."""
    return any(start <= at < end for start, end in blocks)


def _starts(body: str, text: str) -> list[int]:
    """Where ``text`` begins in ``body``, each place as str.count counts it (none overlaps)."""
    found: list[int] = []
    at = body.find(text) if text else -1
    while at >= 0:
        found.append(at)
        at = body.find(text, at + len(text))
    return found


def _book_pattern(text: str) -> re.Pattern[str]:
    """A book title or a locator of the card files as the prompt audit finds it: as plain
    text; one that ends in a digit only where no digit, and no dot or comma before a digit,
    follows it (the tail of _pattern), so that a table's number is never found inside a
    longer number (the review of the cards' build, L3)."""
    return re.compile(re.escape(text) + (r"(?!\d|[.,]\d)" if text[-1:].isdigit() else ""))


def book_places(body: str, patterns: Sequence[tuple[str, re.Pattern[str]]]) -> dict[str, list[int]]:
    """Where each book title or locator of ``patterns`` (its name and _book_pattern) begins in
    ``body``, as the prompt audit counts it: at one place only the longest of the listed
    texts that begin there, so that a whole locator does not count again as its table's
    prefix (the review of the cards' build, L3); the places of one text do not overlap."""
    longest: dict[int, tuple[int, str]] = {}
    for name, pattern in patterns:
        for match in pattern.finditer(body):
            size = match.end() - match.start()
            if size > longest.get(match.start(), (0, ""))[0]:
                longest[match.start()] = (size, name)
    places: dict[str, list[int]] = {}
    for at, (_, name) in sorted(longest.items()):
        places.setdefault(name, []).append(at)
    return places


def card_file_texts(root: Path = REPO) -> tuple[list[tuple[str, str]], list[str]]:
    """``(name, text)`` for each distinct book title and locator of the card files (CARD_FILES
    under CARD_FOLDER in the tree at ``root``; the page, section 6, item 5): the non-empty texts
    of the columns CARD_TEXT_COLUMNS, read with csv, each named by the file, the column and
    the row where it stands first (its card_id or row_id where the file has one, else "row N",
    the Nth row under the header line), never by its text; and one line per file for the
    audit: what it holds, or that it is missing (or cannot be read) and is skipped."""
    first: dict[str, str] = {}
    notes: list[str] = []
    for file_name in CARD_FILES:
        path = Path(root) / CARD_FOLDER / file_name
        if not path.is_file():
            notes.append(f"  {file_name}: not in this tree, skipped")
            continue
        try:
            with open(path, encoding="utf-8-sig", newline="") as handle:
                rows = list(csv.DictReader(handle))
        except (OSError, ValueError, csv.Error) as error:
            notes.append(f"  {file_name}: cannot be read ({type(error).__name__}), skipped")
            continue
        found: dict[str, set[str]] = {"title": set(), "locator": set()}
        for number, row in enumerate(rows, start=1):
            key = next((k for k in CARD_ROW_KEYS if CARD_ROW_ID.fullmatch(str(row.get(k) or "").strip())), None)
            where = f"{key} {str(row[key]).strip()}" if key else f"row {number}"
            for column in CARD_TEXT_COLUMNS:
                text = str(row.get(column) or "").strip()
                if text:
                    found["title" if column == "source" else "locator"].add(text)
                    first.setdefault(text, f"{file_name}:{column} of {where}")
        notes.append(f"  {file_name}: rows {len(rows)}, book titles {len(found['title'])}, locators {len(found['locator'])}")
    return [(name, text) for text, name in first.items()], notes


_PRINTED_NUMBER = re.compile(
    r"(?<![\w.,])(?<!\w-)(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)(?!\d|[.,]\d)"
    r"(?:\s*([^\s\d,;()\[\]{}][^\s,;()\[\]{}]*))?"
)
"""A number of a printed text, and the unit printed after it: "Q 1.2 MW" gives 1.2 and MW. A
number inside a word or a label (S10, E-103) is none."""


def _numbers(value: Any) -> list[float]:
    """The numbers of a line's value: the value, or each value of a mapping (a composition);
    never a bool, a text or a number that is not finite."""
    values = list(value.values()) if isinstance(value, Mapping) else [value]
    return [float(n) for n in values if isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n)]


def _zero_or_one(number: float, unit: str) -> bool:
    """0 or 1 in any printed form: 0, 1, 1.0, 1.00, and as a percentage 0 % or 100 %."""
    return number in (0.0, 1.0) or (_percent_unit(unit) and number in (0.0, 100.0))


def _searched_forms(number: float, unit: str) -> set[str]:
    """The forms that the audit searches for one number: those of ``_number_forms``, except
    the text 0 or 1 that another number takes in another unit of its family, which cannot
    show a leak (the reason of amendment 16A, 16A.8, point 4)."""
    forms = _number_forms(number, unit)
    return forms if _zero_or_one(number, unit) else forms - {"0", "1"}


def _not_searched(line: Mapping[str, Any]) -> bool:
    """A comparison-only line whose every number is 0 or 1 (amendment 16A, 16A.8, point 4)."""
    numbers = _numbers(line.get("value"))
    unit = str(line.get("unit", ""))
    return line.get("class") == "comparison only" and bool(numbers) and all(_zero_or_one(n, unit) for n in numbers)


def _sheet_forms(source: Mapping[str, Any]) -> set[str]:
    """Every form of every number of the source sheet's specification lines."""
    forms: set[str] = set()
    for line in source.get("values") or ():
        if isinstance(line, Mapping) and line.get("class") == "specification":
            for number in _numbers(line.get("value")):
                forms |= _number_forms(number, str(line.get("unit", "")))
    return forms


def printed_texts(source: Mapping[str, Any]) -> list[str]:
    """Every text under the source sheet's drawing.printed; none when the sheet has none."""
    drawing = source.get("drawing")
    printed = drawing.get("printed") if isinstance(drawing, Mapping) else None
    return [text for text in _strings(printed) if text.strip()]


def printed_forms(texts: Iterable[str]) -> set[str]:
    """Every form (``_number_forms``) of each number of the printed texts, in the unit printed
    after it: "Q 1.2 MW" gives 1.2, 1200 and 1200000 (and 1,200 and 1,200,000)."""
    forms: set[str] = set()
    for text in texts:
        for match in _PRINTED_NUMBER.finditer(text):
            number = float(match.group(1).replace(",", ""))
            forms |= _number_forms(number, (match.group(2) or "").rstrip(".:"))
    return forms


def _pattern(form: str) -> re.Pattern[str]:
    """The number as a whole token: no digit, and no dot or comma that belongs to a
    longer number, on either side ("2718," and "(2718)" match; "12718", "2718.5" and
    "2,718.5" do not); trailing zeros of a decimal are allowed."""
    escaped = re.escape(form)
    head = r"(?<![\d.])(?<!\d,)"
    tail = r"(?!\d|[.,]\d)"
    if "." in form:
        return re.compile(rf"{head}{escaped}0*{tail}")
    return re.compile(rf"{head}{escaped}(?:\.0+)?{tail}")


def sheet_texts(files: Mapping[str, Path]) -> list[tuple[str, str]]:
    """``(file:key, text)`` for every provenance text and citation of the JSON sheet files."""
    found: list[tuple[str, str]] = []

    def walk(data: Any, where: str, name: str) -> None:
        if isinstance(data, Mapping):
            for key, value in data.items():
                here = f"{where}.{key}" if where else str(key)
                if key in TEXT_KEYS and isinstance(value, str) and len(value.strip()) >= 6:
                    found.append((f"{name}:{here}", value))
                walk(value, here, name)
        elif isinstance(data, (list, tuple)):
            for i, value in enumerate(data):
                walk(value, f"{where}[{i}]", name)

    for label, path in files.items():
        if path is None or Path(path).suffix.lower() != ".json":
            continue
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        walk(data, "", label)
    return found


def _not_hashes(strings: Iterable[str]) -> list[str]:
    """The strings, without one that is only a hash."""
    return [s for s in strings if not HASH_TEXT.fullmatch(s.strip())]


def _logged_strings(data: Any) -> list[str]:
    """The strings of a logged call: of a harness record (agents/<agent>_<call_id>.json)
    its transcript (the system prompt, and each try's prompt and answer), of any other
    record all its strings; never a string that is only a hash, never a JSON number."""
    if isinstance(data, Mapping) and isinstance(data.get("transcript"), Mapping):
        data = data["transcript"]
    return _not_hashes(_strings(data))


def _reader_strings(transcript: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    """``(prompts, answer)``: the strings of the transcript of a record of the drawing reader.
    Its answer: each try's answer and the problems that the checks in code found in it, and
    what a later try's prompt adds to the first try's prompt (the harness quotes the rejected
    answer and its problems there). Its prompts: the system prompt, the first try's prompt, a
    later prompt that does not begin with the first, and every other string."""
    prompts: list[str] = []
    answer: list[str] = []
    first: str | None = None
    for key, value in transcript.items():
        if key != "tries" or not isinstance(value, (list, tuple)):
            prompts.extend(_strings(value))
            continue
        for one in value:
            if not isinstance(one, Mapping):
                prompts.extend(_strings(one))
                continue
            for name, item in one.items():
                if name == "user_prompt" and isinstance(item, str):
                    if first is None:
                        first = item
                        prompts.append(item)
                    elif first and item.startswith(first):
                        answer.append(item[len(first):])
                    else:
                        prompts.append(item)
                elif name in ("answer_text", "problems"):
                    answer.extend(_strings(item))
                else:
                    prompts.extend(_strings(item))
    return prompts, answer


def searched_parts(folder: Path, path: Path) -> list[tuple[str, str, bool]]:
    """A searched file as ``(name, text, apart)`` parts, named by its path in the run folder.
    The fork's script is one part as it is, apart. A JSON or JSON lines file is searched by
    the strings it logs, decoded (a part that is not JSON, as it is), never a string that is
    only a hash; the drawing reader's answer is a part of its own, apart (amendment 21A,
    21A.6, item 8, from REVIEW_C R12): of its record agents/reader_<call_id>.json the answer
    of ``_reader_strings`` ("<file>, answer"; the rest is "<file>, prompts"), of a
    llm_calls.jsonl the problems of the reader's tries, key validation_errors ("<file>, the
    reader's problems"). The cause of an error that a line of a llm_calls.jsonl names, key
    error_cause, which the model never sees, is a part of its own, apart, for every agent
    ("<file>, the errors' causes"; amendment 146, 146.4, item 4), and so are the strings of
    the handbook's vector cache agents/handbook_vectors.json ("<file>, the vector cache";
    amendment 151, 151.1): both are records and no prompt (RECORD_PARTS). Every other string
    is a prompt."""
    rel = path.relative_to(folder).as_posix()
    text = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix not in (".json", ".jsonl"):
        return [(rel, text, path.suffix == ".py" and path.parent == folder / "fork" / "outputs")]
    if path.suffix == ".json" and path.parent.name == "agents" and path.name == VECTOR_CACHE:
        try:
            strings = _not_hashes(_strings(json.loads(text)))
        except ValueError:
            strings = [text]
        return [(f"{rel}{VECTOR_PART}", "\n".join(strings), True)]
    record = path.suffix == ".json" and path.parent.name == "agents" and path.name.startswith(f"{READER_AGENT}_")
    split = False
    prompts: list[str] = []
    answer: list[str] = []
    causes: list[str] = []
    for chunk in text.splitlines() if path.suffix == ".jsonl" else [text]:
        try:
            data = json.loads(chunk)
        except ValueError:
            prompts.append(chunk)
            continue
        reader = isinstance(data, Mapping) and data.get("agent") == READER_AGENT
        if path.suffix == ".jsonl" and isinstance(data, Mapping) and ERROR_CAUSE in data:
            causes += _not_hashes(_strings(data[ERROR_CAUSE]))
            data = {key: value for key, value in data.items() if key != ERROR_CAUSE}
        if reader and record and isinstance(data.get("transcript"), Mapping):
            split = True
            asked, answered = _reader_strings(data["transcript"])
        elif reader and path.suffix == ".jsonl":
            asked = list(_strings({key: value for key, value in data.items() if key != "validation_errors"}))
            answered = list(_strings(data.get("validation_errors")))
        else:
            asked, answered = _logged_strings(data), []
        prompts += _not_hashes(asked)
        answer += _not_hashes(answered)
    if split:
        return [(f"{rel}, prompts", "\n".join(prompts), False), (f"{rel}, answer", "\n".join(answer), True)]
    parts = [(rel, "\n".join(prompts), False)]
    if answer:
        parts.append((f"{rel}, the reader's problems", "\n".join(answer), True))
    if causes:
        parts.append((f"{rel}{CAUSE_PART}", "\n".join(causes), True))
    return parts


def outside_transcript_parts(folder: Path, path: Path) -> list[tuple[str, str, bool]]:
    """The strings of each harness record of a searched file outside its transcript (its
    retrievals, value, errors and other keys), as one part ``("<file>, outside the
    transcript", text, apart)``, never a string that is only a hash; none where the file
    holds no harness record. searched_parts gives a harness record's transcript alone; only
    the search for the card files' book titles and locators reads these parts as well
    (amendment 121, 121.4, item 5: Retrieval.record holds no book and no locator because the
    prompt audit reads every agents/*.json; the review of the cards' build, M1). The part of
    the drawing reader's record agents/reader_<call_id>.json is apart, as its answer and
    value stand there too (amendment 21A, 21A.6, item 8)."""
    if path.suffix not in (".json", ".jsonl"):
        return []
    rel = path.relative_to(folder).as_posix()
    text = path.read_text(encoding="utf-8", errors="replace")
    record = path.suffix == ".json" and path.parent.name == "agents" and path.name.startswith(f"{READER_AGENT}_")
    rest: list[str] = []
    apart = False
    for chunk in text.splitlines() if path.suffix == ".jsonl" else [text]:
        try:
            data = json.loads(chunk)
        except ValueError:
            continue
        if isinstance(data, Mapping) and isinstance(data.get("transcript"), Mapping):
            rest += _not_hashes(_strings({key: value for key, value in data.items() if key != "transcript"}))
            apart = apart or (record and data.get("agent") == READER_AGENT)
    return [(f"{rel}, outside the transcript", "\n".join(rest), apart)] if rest else []


def logged_prompt_files(folder: Path) -> list[Path]:
    """Each llm_calls.jsonl and each agents/*.json under the run folder, and the fork's
    script."""
    files = sorted(p for p in folder.rglob("llm_calls.jsonl") if p.is_file())
    files += sorted(p for p in folder.rglob("*.json") if p.is_file() and p.parent.name == "agents")
    files += sorted(p for p in (folder / "fork" / "outputs").glob("*.py") if p.is_file())
    return files


def _record_mark(where: str) -> str | None:
    """The mark of the hits of a part that is a record and no prompt (RECORD_PARTS), by the
    part's name; None for any other part."""
    return next((mark for end, mark in RECORD_PARTS if where.endswith(end)), None)


class AuditMatch(NamedTuple):
    """One match as the prompt audit counts it, for a tool that lists the matches one by one
    (tools/sprint/prompt_audit_aid.py; amendment 150, 150.3, items 1 and 2): the name of its hit
    (a line's id, a sheet file's key, or a card file's row), the part where it stands and that
    part's text, its place ("prompt", "card block", "apart", "cause" or "vector"), its mark
    (None: it counts toward the result), what matched ("number", with the form that matched;
    "text", a provenance text or citation of the sheet files; "book", a book title or locator
    of the card files) and where in the part's text it begins and ends."""

    name: str
    where: str
    body: str
    place: str
    mark: str | None
    kind: str
    form: str | None
    start: int
    end: int


JUDGED_PLACES = ("prompt", "card block", "apart")
"""The places whose hits the lines "hits: " and "hits not ..." and the result's count rest on;
the hits in an error's cause or in the vector cache are listed under headings of their own and
never count (amendment 150, 150.4, item 1 (a); amendment 151, 151.1)."""


def prompt_audit(
    source: Mapping[str, Any],
    folder: Path,
    sheet_files: Mapping[str, Path],
    *,
    root: Path = REPO,
    on_match: Callable[[AuditMatch], None] | None = None,
) -> list[str]:
    """The lines of prompt_audit.txt. ``root`` is the tree whose handbook tool module and card
    files give the card blocks and the book titles and locators (the chain's own; a stand-in
    test's made-up tree). ``on_match``, when given, is called with every match that the audit
    finds, as an AuditMatch, in the order in which it finds them (a reading tool's; the chain
    gives none)."""
    files = logged_prompt_files(folder)
    audited = [
        line
        for line in source.get("values") or ()
        if isinstance(line, Mapping) and line.get("class") in AUDITED_CLASSES
    ]
    left_out = [line for line in audited if _not_searched(line)]
    targets = [line for line in audited if not _not_searched(line)]
    # the forms searched for each line, and the two kinds of left-out form that amendment 19,
    # 19.4, point 2 (b) allows only when each is counted on a line of its own
    searched: list[tuple[Mapping[str, Any], set[str]]] = []
    beside: dict[str, int] = {}
    in_family: dict[str, int] = {}
    for target in targets:
        unit, name = str(target.get("unit", "")), str(target.get("id"))
        forms: set[str] = set()
        for number in _numbers(target.get("value")):
            if target.get("class") == "comparison only" and _zero_or_one(number, unit):
                beside[name] = beside.get(name, 0) + 1
                continue
            kept = _searched_forms(number, unit)
            dropped = len(_number_forms(number, unit) - kept)
            if dropped:
                in_family[name] = in_family.get(name, 0) + dropped
            forms |= kept
        searched.append((target, forms))
    sheet_forms = _sheet_forms(source)
    texts_out = sheet_texts(sheet_files)
    lines = [
        "prompt audit (FREEZE.md rule 18; STRUCTURE.md 4.1, point 4): every logged prompt (the strings of each",
        "llm_calls.jsonl, and the transcript of each agents/*.json record) and the fork's script, searched for each",
        "value of the source sheet classed comparison only or production target, and for each provenance text and",
        "citation of the sheet files. A hit is named by the line's id, or by the file and key, never by its value. A",
        "number hit is a match of the number's text; it may be another quantity with the same number. A number is",
        "searched with or without final zeros, in the other units of its family, and a fraction also as a percentage",
        "and a percentage as a fraction.",
        "Amendment 16A, 16A.8, point 4: a hit whose text is also a form of a number of a specification line of the",
        f"same source sheet is marked \"{SHEET_MARK}\" (the user gives that value, so a prompt may hold it), and",
        "the result rests on the hits not so marked. A comparison-only line whose number is 0 or 1 (also 0 or 100",
        "with a percentage unit) is listed and counted, and not searched, since such a number cannot show a leak; for",
        "the same reason a 0 or 1 beside other numbers of a line is not searched, nor the text 0 or 1 that a number",
        "takes in another unit of its family; each of these two is counted on a line of its own (amendment 19, 19.4,",
        "point 2).",
        "Amendment 21A, 21A.6, item 8 (REVIEW_C R12): hits in the drawing reader's answer and in the fork's script",
        "are reported apart from hits in a prompt. The reader's answer is, in its record agents/reader_<call_id>.json,",
        "each try's answer and the problems that the checks in code found in it, and what a later try's prompt adds",
        "to the first try's prompt (the harness quotes the rejected answer and its problems there); in",
        "llm_calls.jsonl, the problems of the reader's tries. A hit reported apart whose text the drawing prints is",
        f"marked \"{PRINTED_MARK}\": a number in a form that a number of a text under the source sheet's",
        "drawing.printed takes in the unit printed after it, or a text inside such a text. A hit in a prompt is",
        "never so marked, also in the reader's own prompt. The result rests on the hits that bear no mark.",
        "Amendment 146, 146.4, item 4, and amendment 150, 150.4, item 1 (a): the cause of an error that a line of",
        "llm_calls.jsonl names (key error_cause, the class and the shortened text of the cause) is never sent to the",
        "model; it is a record and no prompt, so its strings are read apart from the prompts, as a part of their own",
        f"(\"<file>{CAUSE_PART}\"), and each of their hits is marked \"{CAUSE_MARK}\", listed under a heading of its",
        "own and not counted toward the result. Amendment 151, 151.1: so are the strings of the handbook's vector cache",
        f"agents/{VECTOR_CACHE} (the card file's SHA-256, the embedding model's name, the label of the text form), a",
        f"part of their own (\"<file>{VECTOR_PART}\"), each hit marked \"{VECTOR_MARK}\". The lines \"hits: \" and",
        "\"hits not ...\" and the result's count rest on the hits in a prompt, inside a card block and in the drawing",
        "reader's answer or the fork's script; where every hit bears a mark, also a mark of those two records, the",
        "result is \"no hit that is not ...\".",
        "The handbook page (briefs/HANDBOOK_RAG_2026-12-04.md), section 6, item 5, and amendment 121, 121.4, item 5:",
        "a card block is the text of a searched part from a first line (BLOCK_HEADING or RELATED_HEADING) to the next",
        f"last line (BLOCK_END), as {HANDBOOK_MODULE.as_posix()} of the chain's tree names these lines; they are read",
        "from the module's text, which never runs, and where they cannot be read a line says so and no part is taken",
        "as a card block. Hits inside a card block of a prompt are listed apart from the prompt's other hits, under a",
        "heading of their own; they keep their marks and count toward the result as the others do. In the drawing",
        "reader's answer and in the fork's script a hit stays with the hits reported apart, inside a card block too.",
        "Each book title (column source) and each locator (columns locator and locator_prefix) of the card files",
        f"under {CARD_FOLDER.as_posix()}/ is searched as plain text in every part, and in the strings of each harness",
        "record outside its transcript (\"<file>, outside the transcript\", a part that no other search reads: 121.4,",
        "item 5 rests on this audit reading every agents/*.json); found, it is a hit, named by the file, the column",
        "and the row where the text stands first (its card_id or row_id, else row N, the Nth row under the header",
        "line), never by its text. A text that ends in a digit is found only where no digit, and no dot or comma",
        "before a digit, follows it; where several of the listed texts begin at one place, only the longest counts",
        "there. Such a hit takes neither mark and counts, except in an error's cause or in the vector cache, where",
        "it takes that record's mark, is listed under that record's heading and does not count, as every hit there;",
        "inside a card block of a prompt it is listed with that block's hits. A card file that is not in the tree, or",
        "cannot be read, is said so in a line and skipped.",
        f"written: {utc()}",
        f"files searched: {len(files)}",
    ]
    for path in files:
        lines.append(f"  {path.relative_to(folder).as_posix()} sha256 {sha256_file(path)}")
    lines.append(f"lines searched: {', '.join(str(t.get('id')) for t in targets) or '(none)'}")
    named = f" ({', '.join(str(t.get('id')) for t in left_out)})" if left_out else ""
    lines.append(f"comparison-only lines not searched because the number is 0 or 1: {len(left_out)}{named}")
    for label, counts in (
        ("numbers 0 or 1 beside other numbers of a comparison-only line, not searched", beside),
        ("texts 0 or 1 that a number takes in another unit of its family, not searched", in_family),
    ):
        ids = f" ({', '.join(counts)})" if counts else ""
        lines.append(f"{label}: {sum(counts.values())}{ids}")
    lines.append(f"texts searched: {', '.join(name for name, _ in texts_out) or '(none)'}")
    printed = printed_texts(source)
    on_drawing = printed_forms(printed)
    lines.append(f"texts printed on the drawing (drawing.printed of the source sheet): {len(printed)}")
    parts = [part for path in files for part in searched_parts(folder, path)]
    # the handbook's cards (the page, section 6, item 5; 121.4, item 5): the card blocks of each part,
    # and the book titles and locators of the card files
    block, unread = card_block_pattern(root)
    blocks = [card_blocks(text, block) for _, text, _ in parts]
    if block is None:
        lines.append(f"card blocks: not read ({unread}), so no part is taken as a card block")
    else:
        lines.append(f"card blocks: {sum(map(len, blocks))}, each from {' or '.join(CARD_BLOCK_LINES[:2])} to the next BLOCK_END of {HANDBOOK_MODULE.as_posix()}")
    book, book_notes = card_file_texts(root)
    lines.append(f"book titles and locators of the card files under {CARD_FOLDER.as_posix()}/, searched as plain text: {len(book)}")
    lines += book_notes
    # a card block splits a prompt's hits only: in the drawing reader's answer and the fork's script
    # a hit stays with the hits reported apart, on one line, inside a card block too (amendment 21A,
    # 21A.6, item 8; the review of the cards' build, L2)
    listed_blocks = [[] if apart else spans for (_, _, apart), spans in zip(parts, blocks)]
    hits: list[tuple[str, str | None, str]] = []  # the hit's line, its mark, where it is listed

    def hit(name: str, where: str, count: int, mark: str | None, listed: str) -> None:
        if count:
            hits.append((f"  {name}: {where}: {count}" + (f" ({mark})" if mark else ""), mark, listed))

    def place(where: str, apart: bool, inside: bool) -> str:
        record = _record_mark(where)
        if record is not None:
            return "cause" if record == CAUSE_MARK else "vector"
        return "apart" if apart else "card block" if inside else "prompt"

    def found(
        name: str,
        where: str,
        body: str,
        apart: bool,
        spans: Sequence[tuple[int, int]],
        mark: str | None,
        kind: str,
        form: str | None,
        span: tuple[int, int],
    ) -> None:
        if on_match is not None:
            inside = _inside(span[0], spans)
            on_match(AuditMatch(name, where, body, place(where, apart, inside), mark, kind, form, *span))

    every_mark = (None, SHEET_MARK, PRINTED_MARK, CAUSE_MARK, VECTOR_MARK)
    for target, forms in searched:
        name = str(target.get("id"))
        patterns = [(form, _pattern(form), form in sheet_forms, form in on_drawing) for form in sorted(forms)]
        for (where, text, apart), spans in zip(parts, listed_blocks):
            record = _record_mark(where)
            counts: dict[tuple[bool, str | None], int] = {}
            for form, pattern, of_sheet, of_drawing in patterns:
                mark = record or (SHEET_MARK if of_sheet else PRINTED_MARK if apart and of_drawing else None)
                for match in pattern.finditer(text):
                    key = (_inside(match.start(), spans), mark)
                    counts[key] = counts.get(key, 0) + 1
                    found(name, where, text, apart, spans, mark, "number", form, match.span())
            for inside in (False, True):
                for mark in every_mark:
                    hit(name, where, counts.get((inside, mark), 0), mark, place(where, apart, inside))
    for name, text in texts_out:
        for (where, body, apart), spans in zip(parts, listed_blocks):
            # a sheet's text that the drawing prints is marked where hits are reported apart
            mark = _record_mark(where) or (PRINTED_MARK if apart and any(text in shown for shown in printed) else None)
            starts = _starts(body, text)
            inside = sum(1 for at in starts if _inside(at, spans))
            hit(name, where, len(starts) - inside, mark, place(where, apart, False))
            hit(name, where, inside, mark, place(where, apart, True))
            for at in starts:
                found(name, where, body, apart, spans, mark, "text", None, (at, at + len(text)))
    # the book titles and locators, with no mark but a record's: in every part, and in the strings
    # of each harness record outside its transcript, which no other search reads (121.4, item 5;
    # the review's M1)
    outside = [part for path in files for part in outside_transcript_parts(folder, path)] if book else []
    book_parts = [*zip(parts, listed_blocks), *((part, []) for part in outside)]
    book_patterns = [(name, _book_pattern(text)) for name, text in book]
    book_found = [book_places(body, book_patterns) for (_, body, _), _ in book_parts]
    for name, text in book:
        for ((where, body, apart), spans), places in zip(book_parts, book_found):
            mark = _record_mark(where)
            starts = places.get(name, [])
            inside = sum(1 for at in starts if _inside(at, spans))
            hit(name, where, len(starts) - inside, mark, place(where, apart, False))
            hit(name, where, inside, mark, place(where, apart, True))
            for at in starts:
                found(name, where, body, apart, spans, mark, "book", None, (at, at + len(text)))
    judged = [mark for _, mark, listed in hits if listed in JUDGED_PLACES]
    in_prompts = [line for line, _, listed in hits if listed == "prompt"]
    in_blocks = [line for line, _, listed in hits if listed == "card block"]
    in_apart = [line for line, _, listed in hits if listed == "apart"]
    in_causes = [line for line, _, listed in hits if listed == "cause"]
    in_vector = [line for line, _, listed in hits if listed == "vector"]
    marks = [mark for mark in every_mark[1:] if any(borne == mark for _, borne, _ in hits)]
    counted = sum(1 for mark in judged if mark is None)
    lines.append(f"hits: {len(judged)}")
    lines.append(f"hits in a prompt: {len(in_prompts)}")
    lines += in_prompts
    lines.append(f"hits inside a card block, listed apart: {len(in_blocks)}")
    lines += in_blocks
    lines.append(f"hits in the drawing reader's answer or the fork's script, reported apart: {len(in_apart)}")
    lines += in_apart
    lines.append(f"hits in the errors' causes, which are no prompt, listed apart and not counted: {len(in_causes)}")
    lines += in_causes
    lines.append(f"hits in the vector cache, which is no prompt, listed apart and not counted: {len(in_vector)}")
    lines += in_vector
    lines.append(f"hits not {SHEET_MARK}: {sum(1 for mark in judged if mark != SHEET_MARK)}")
    lines.append(f"hits not {SHEET_MARK} and not {PRINTED_MARK}: {counted}")
    if counted:
        lines.append("result: HITS, listed above")
    elif hits:
        lines.append(f"result: no hit that is not {' or '.join(marks)}")
    else:
        lines.append("result: no hit")
    return lines


# --------------------------------------------------------------------------- the level


def _jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    try:
        for raw in path.read_text(encoding="utf-8").splitlines():
            try:
                item = json.loads(raw)
            except ValueError:
                continue
            if isinstance(item, dict):
                rows.append(item)
    except OSError:
        pass
    return rows


def _json(path: Path | None) -> Any:
    if path is None:
        return None
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def prompt_audit_result(folder: Path) -> str | None:
    """The result line of the run folder's prompt_audit.txt, its last line that begins with
    "result: "; None when the file is missing or holds none (amendment 21A, 21A.6, item 8)."""
    try:
        text = (folder / "prompt_audit.txt").read_text(encoding="utf-8")
    except OSError:
        return None
    found = [line for line in text.splitlines() if line.startswith("result: ")]
    return found[-1] if found else None


def kept_search_commands(folder: Path) -> list[Path]:
    """The folders search_stopped_<n> of a run folder that keep a stopped search command
    (its run_case_command_search.json), in the order of n (96.6, item 2)."""
    found = []
    for path in folder.glob(STOPPED_SEARCH + "*"):
        number = path.name[len(STOPPED_SEARCH):]
        if path.is_dir() and number.isdigit() and (path / SEARCH_RECORD).is_file():
            found.append((int(number), path))
    return [path for _, path in sorted(found)]


def full_stop_record_stands(folder: Path) -> bool:
    """Whether stop_record.json stands whole: a file that parses as an object. A further
    Ctrl+C in its write may leave it empty or cut (amendment 94, 94.3, item 1)."""
    return isinstance(_json(folder / "stop_record.json"), Mapping)


def stop_recorded(folder: Path) -> bool:
    """Whether a stop record stands: either of its two files (the public one is written
    first; amendment 94, 94.3, item 2)."""
    return (folder / "stop_record_public.json").exists() or (folder / "stop_record.json").exists()


def search_retry_refusal(folder: Path) -> str | None:
    """Why the search command of a run folder may not be followed by a retry of its search,
    or None when it may (amendment 96, 96.6, item 2: a search that stopped before its child
    process started may be started again in the same folder). It may when:
      - the last command ended with its records: the last start line of run_case_log.jsonl
        has an end line after it (else it may still run, or it ended from outside);
      - its stop record is the search's, of a class of BEFORE_CHILD, and holds no child's
        result (no start time, no exit code);
      - every line of search in status.jsonl has "child_started" false (an interrupt is
        no such stop: its line has null, or true), and there is one line for each search
        command, the kept ones (search_stopped_<n>) and the last one."""
    events = [line.get("event") for line in _jsonl(folder / "run_case_log.jsonl") if isinstance(line, Mapping)]
    starts = [index for index, event in enumerate(events) if event == "start"]
    if not starts or "end" not in events[starts[-1] + 1:]:
        return "the last command in the run folder has no end line after its start line in run_case_log.jsonl"
    public, full = _json(folder / "stop_record_public.json"), _json(folder / "stop_record.json")
    if not (isinstance(public, Mapping) and isinstance(full, Mapping)):
        return "the search command left no stop record (so its search ran), or one that cannot be read"
    if public.get("stage") != "search" or public.get("error_class") not in BEFORE_CHILD:
        return f"its stop record (stage {public.get('stage')}, class {public.get('error_class')}) is no stop of the search before its child"
    if full.get("started") is not None or full.get("exit_code") is not None:
        return "its stop record holds a child's result"
    searches = [line for line in _jsonl(folder / "status.jsonl") if isinstance(line, Mapping) and line.get("stage") == "search"]
    if any(line.get("child_started") is not False or line.get("interrupted") for line in searches):
        return "a line of search in status.jsonl does not say that its child did not start"
    commands = 1 + len(kept_search_commands(folder))
    if len(searches) != commands:
        return f"status.jsonl holds {len(searches)} lines of search for {commands} search commands"
    return None


def start_line(args: argparse.Namespace) -> dict[str, Any]:
    """The first line that a command writes into its run folder's run_case_log.jsonl, right
    after the command has taken the folder (claim_run_folder, hold_run_folder; amendment 117,
    117.6, item 2 (d)) and before anything that can fail with exit 1 (amendment 96,
    96.6, item 1): so no folder stays empty after the argument checks, and a command that
    ends without its records (an exit 1, or ended from outside) leaves a start line with no
    end line after it."""
    return {
        "utc": utc(),
        "event": "start",
        "pid": os.getpid(),
        "kind": args.kind,
        "case": args.case,
        "search_only": bool(args.search_only),
    }


def hysys_stages_started(folder: Path) -> list[str]:
    """The HYSYS stages whose child ran, in the order of status.jsonl (amendment 96, 96.6,
    item 1): a stage line whose child timed out, or exited with any code but a refusal
    before HYSYS (REFUSED_BEFORE_HYSYS). A copied fork, and a stage that stopped before its
    child started (no exit code: no time left, a marker, the census, a child not started),
    are not among them. The list is approximate: a search that refused before HYSYS by the
    launcher's own codes is in it, and a child that an interrupt left with no result, or
    that had not exited within 60 s of the end of its tree, is not. Only an exit 2 asks it."""
    started: list[str] = []
    for line in _jsonl(folder / "status.jsonl"):
        stage = line.get("stage") if isinstance(line, Mapping) else None
        if stage not in HYSYS_STAGES or line.get("mode") == "copied" or stage in started:
            continue
        code = line.get("exit_code")
        if line.get("timed_out") or (code is not None and code not in REFUSED_BEFORE_HYSYS):
            started.append(str(stage))
    return started


def attempt_verdict(folder: Path, exit_code: int | None, interrupted_at: str | None, search_only: bool) -> dict[str, Any]:
    """Whether the run folder is an attempt, by amendment 96, 96.6, item 1 (an exit 1, an
    interrupt and a refusal that comes after HYSYS stages each count) with F12's rule for the
    rest (amendment 70, 70.3, item 8: exit 2 no attempt, exit 3 and later an attempt), as
    C-R's note reads them: every run of the command that passed its argument checks is an
    attempt, except one that the chain refused (exit 2) before any HYSYS stage had started
    HYSYS. A --search-only command is the second command of its attempt (amendment 18, K6),
    or a retry of that command's search (96.6, item 2), whose folder stays that attempt's:
    the folder counts as one attempt, as the verdict says (a search command adds none:
    111.5, item 1; worded so by 117.6, item 3). An exit 1 writes no level.json; status.py
    tells it by a start line with no end line after it. run_command writes the verdict into
    level.json and again, from the final state, into the end line. The exceptions of PLAN.md
    rule 10 (a licence refusal, a HYSYS crash before the first solve, a machine restart)
    stay Haochen's."""
    hysys = hysys_stages_started(folder)
    counts: bool | None = True
    if search_only:
        why = (
            "the search of a base-case attempt, its second command or a retry of that command's search "
            "(amendment 18, K6; 96.6, item 2): the folder is that attempt's, and the folder counts as one "
            "attempt (a search command adds none: 111.5, item 1; 117.6, item 3)"
        )
    elif interrupted_at is not None:
        why = f"an interrupt (Ctrl+C) at {interrupted_at} (96.6, item 1)"
    elif exit_code is None:
        counts, why = None, "no exit code was given to this record"
    elif exit_code in (EXIT["refused"], EXIT["hysys_start"]) and hysys:
        why = f"a refusal (exit {exit_code}) after the HYSYS stages {', '.join(hysys)} (96.6, item 1)"
    elif exit_code == EXIT["refused"]:
        counts, why = False, "a refusal (exit 2) before any HYSYS stage had started HYSYS (F12)"
    elif exit_code == EXIT["hysys_start"]:
        why = "a refusal (exit 5) before any HYSYS stage had started HYSYS (F12: exit 3 and later)"
    elif exit_code == EXIT["done"]:
        why = "exit 0: the run ended"
    else:
        why = f"exit {exit_code}, after the argument checks (F12: exit 3 and later)"
    return {"counts": counts, "why": why, "exit": exit_code, "interrupted": interrupted_at, "hysys_stages": hysys}


def level_record(
    folder: Path,
    codes: Mapping[str, int | None],
    checks_ok: bool,
    *,
    exit_code: int | None = None,
    interrupted_at: str | None = None,
    search_only: bool = False,
) -> dict[str, Any]:
    """The highest level of RULES.md section 2.1 that the evidence files show; each
    stage's evidence is read from the run id that status.jsonl gives for it. The key
    prompt_audit_result holds the result line of prompt_audit.txt, and the key attempt
    whether the folder is an attempt (attempt_verdict)."""
    run_ids = {line.get("stage"): line.get("run_id") for line in _jsonl(folder / "status.jsonl")}
    evidence: dict[str, Any] = {"run_ids": {stage: run_ids.get(stage) for stage in RUN_ID_STAGES}}
    audit_result = prompt_audit_result(folder)
    attempt = attempt_verdict(folder, exit_code, interrupted_at, search_only)

    def done(level: str | None) -> dict[str, Any]:
        return {
            "format": "c-r-level-1",
            "level": level,
            "evidence": evidence,
            "prompt_audit_result": audit_result,
            "attempt": attempt,
            "written": utc(),
        }

    def result(stage: str, name: str) -> Path | None:
        run_id = run_ids.get(stage)
        return folder / stage / run_id / name if isinstance(run_id, str) and RUN_ID.match(run_id) else None

    # L0: the complete command with matching hashes, stopped at a named stage or further
    evidence["L0"] = {"checks": checks_ok, "command": (folder / "run_case_command.json").is_file()}
    if not (checks_ok and evidence["L0"]["command"]):
        return done(None)
    # L1: the fork built the case; D0 completed it with the basis block's components and
    # package, as read back from HYSYS
    builds = [p.name for p in (folder / "fork" / "outputs").glob("*.hsc") if "_attempt" not in p.stem]
    block = _json(result("basis", "basis_block.json"))
    record = _json(result("d0", "d0_record.json"))
    read_back = False
    if isinstance(block, Mapping) and isinstance(record, Mapping):
        basis = record.get("basis_change") or {}
        after = {_norm(name) for name in basis.get("components_after") or ()}
        want = {_norm(name) for name in block.get("required") or ()}
        package, wanted = _norm(basis.get("package_after")), _norm(block.get("package"))
        read_back = bool(want) and after == want and bool(package) and (package == wanted or package.startswith(wanted))
    evidence["L1"] = {
        "fork_hsc": builds,
        "d0_read_back_matches_the_basis_block": read_back,
        "exit": {stage: codes.get(stage) for stage in ("fork", "basis", "d0")},
    }
    if not (builds and read_back and all(codes.get(s) == 0 for s in ("fork", "basis", "d0"))):
        return done("L0")
    # L2: accepted and searchable, and the folder check accepts base/
    acceptance = _json(result("accept", "acceptance.json"))
    accepted = isinstance(acceptance, Mapping) and acceptance.get("accepted") is True
    searchable = isinstance(acceptance, Mapping) and acceptance.get("searchable") is True
    evidence["L2"] = {
        "accepted": accepted,
        "searchable": searchable,
        "base": (folder / "base" / "plain_base.json").is_file(),
        "exit": {stage: codes.get(stage) for stage in ("loop", "accept", "export", "dry_run")},
    }
    if not (accepted and searchable and evidence["L2"]["base"] and codes.get("dry_run") == 0):
        return done("L1")
    # L3 and L4: the search in search/<run_id>/
    reached = "L2"
    search_run = result("search", "search")
    for path in sorted(search_run.glob("*/paper_summary.json")) if search_run is not None else []:
        search_dir = path.parent
        summary = _json(path)
        if not isinstance(summary, Mapping):
            continue
        lines = _jsonl(search_dir / "paper_ledger.jsonl")
        origins = {line.get("origin") for line in lines}
        phases = all(origin in origins for origin in SEARCH_PHASE_ORIGINS)
        full = sum(1 for line in lines if line.get("converged") and all(line.get(k) is not None for k in OBJECTIVES))
        ended = summary.get("exit") in (0, 6) or summary.get("stop_rule") is not None
        a3 = _json(search_dir / "a3_tradeoff.json")
        a3_source = a3.get("source") if isinstance(a3, Mapping) else None
        front = summary.get("front") or {}
        f2 = (search_dir / "pareto_front.json").is_file()
        evidence["L3"] = {
            "search": search_dir.relative_to(folder).as_posix(),
            "phases_with_rows": sorted(o for o in origins if o in SEARCH_PHASE_ORIGINS),
            "converged_rows_with_three_objectives": full,
            "stop_rule": summary.get("stop_rule"),
            "exit": summary.get("exit"),
        }
        evidence["L4"] = {
            "front_verification": front.get("verification"),
            "verified_points": front.get("verified_points"),
            "pareto_front.json": f2,
            "a3_source": a3_source,
        }
        if phases and full >= 10 and ended:
            reached = "L3"
            if front.get("verification") == "verified_front" and f2 and a3_source in ("llm", "fallback"):
                reached = "L4"
    return done(reached)


# --------------------------------------------------------------------------- the chain


def parse(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python tools/sprint/run_case.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--kind", choices=KINDS, required=True)
    parser.add_argument("--case", required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--answers", type=Path, required=True)
    parser.add_argument("--source-sheet", type=Path, required=True)
    parser.add_argument("--reactions", type=Path, default=None)
    parser.add_argument("--run-folder", type=Path, required=True)
    parser.add_argument("--marker", type=Path, required=True)
    parser.add_argument("--deadline-min", type=float, required=True)
    parser.add_argument("--agents", choices=("off", "on"), default="off")
    parser.add_argument("--live-llm", action="store_true")
    parser.add_argument("--cards", type=card_list, default=None, metavar="AGENTS")
    parser.add_argument("--fork-from", type=Path, default=None)
    parser.add_argument("--remark", default=None)
    parser.add_argument("--account", default=None)
    parser.add_argument("--free-rounds", choices=("on", "off"), default=None)
    parser.add_argument("--drawing-to-builder", action="store_true")
    parser.add_argument("--web", action="store_true")
    parser.add_argument("--web-block-case", type=Path, default=None)
    parser.add_argument("--stop-after", choices=STOP_AFTER, default=None)
    parser.add_argument("--search-only", action="store_true")
    parser.add_argument("--search-nets", choices=SEARCH_NETS, default=SEARCH_NETS[0])  # amendment 217, 217.2, item 9
    parser.add_argument("--solve-budget", type=int, default=None)
    parser.add_argument("--morris-r", type=int, default=None)
    parser.add_argument("--backbone-evals", type=int, default=None)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--variables", type=Path, default=None)
    parser.add_argument("--fake", action="store_true")
    return parser.parse_args(argv)


def check_arguments(args: argparse.Namespace, hooks: Hooks | None) -> None:
    if args.fake and hooks is None:
        raise Refused("--fake runs only under the stand-in tests, which hand the chain its stand-ins")
    if not CASE_LABEL.fullmatch(args.case):
        raise Refused("--case is not a label (letters, digits, '.', '_', '-')")
    if args.account is not None and not CASE_LABEL.fullmatch(args.account):
        # the marker holds it on a line of its own (RULES.md section 5); never an address
        raise Refused("--account is not a label (letters, digits, '.', '_', '-')")
    if not MARKER_NAME.fullmatch(args.marker.name):
        raise Refused("--marker is not named HYSYS_IN_USE_<stream>.md")
    if not (math.isfinite(args.deadline_min) and args.deadline_min > RESERVE_MIN):
        raise Refused(f"--deadline-min must be a number above the audit's reserve of {RESERVE_MIN:g}")
    args.book = "open" if (args.web or args.drawing_to_builder) else "closed"
    if args.search_only and args.stop_after is not None:  # before the rule of a test's --stop-after
        raise Refused("--search-only takes no --stop-after: it runs the search of a finished base-case attempt")
    least = least_deadline_min(args)
    if least is not None and args.deadline_min < least:
        raise Refused(
            f"--deadline-min {args.deadline_min:g} is below {least:g}, the least deadline of this development command: "
            f"the caps of the stages it runs, the reviewer's {REVIEWER_CAP_MIN:g} when accept runs, the audit's reserve "
            f"of {RESERVE_MIN:g} and a grace of {GRACE_S / 60:g} for each stage whose child keeps its own deadline "
            "(amendment 22, 22.4, item 13)"
        )
    if args.kind == "test":
        if args.search_only and args.deadline_min != TEST_SEARCH_DEADLINE_MIN:
            # amendment 117, 117.6, item 2 (c): a retry too; else the stage's cap of 1785 never reaches the line
            raise Refused(
                f"a test's --search-only line takes --deadline-min {TEST_SEARCH_DEADLINE_MIN:g} (the search stage's cap of "
                f"{STAGE_CAP_MIN['search']:g} and the audit's reserve of {RESERVE_MIN:g}; amendment 100, 100.2, item 2), "
                f"a retry included, not {args.deadline_min:g} (amendment 117, 117.6, item 2 (c))"
            )
        if args.stop_after not in (None, *TEST_STOP_AFTER):
            raise Refused(f"with --kind test, --stop-after may only be one of {', '.join(TEST_STOP_AFTER)}")
        for flag, value in (
            ("--variables", args.variables),
            ("--fork-from", args.fork_from),
            ("--fake", args.fake or None),
            ("--web", args.web or None),
            ("--web-block-case", args.web_block_case),
            ("--drawing-to-builder", args.drawing_to_builder or None),
        ):
            if value is not None:
                raise Refused(f"{flag} is for a development case only")
        if args.agents != "on" or not args.live_llm:
            raise Refused("a test runs with its four agents on: give --agents on --live-llm")
    if args.agents == "on" and not args.live_llm:
        # without --live-llm no child gets the harness's switch (runs_live), every agent call
        # ends in llm_disabled and the run is no run of record (STRUCTURE.md 3.3, step 4)
        raise Refused("--agents on needs --live-llm: without it every agent call ends in llm_disabled (amendment 27, 27.2, item 5)")
    if args.drawing_to_builder and args.agents != "on":
        # stage loop refuses it too (B-S1's 2eafb5f), but only after the fork, basis and d0
        raise Refused("--drawing-to-builder needs --agents on (the builder)")
    if args.web and args.web_block_case is None:
        raise Refused("--web needs --web-block-case PATH, the case part of the web block list (amendment 22, 22.6)")
    if args.web_block_case is not None and not args.web:
        raise Refused("--web-block-case is the case part of the web block list: it goes with --web only")
    if args.web and args.agents != "on":
        # stage loop refuses it too (B-S1's 41e88dd, row WEB), but only after the fork, basis
        # and d0; its other refusal, --web outside stage loop, cannot be met: --web goes to the
        # loop child only, which runs with --stage loop
        raise Refused("--web needs --agents on (the builder's plan and values calls)")
    check_search_nets(args)  # the switch of the case studies' search line (amendment 217, 217.2, item 9 (c))
    check_cards(args)  # the handbook's switch, as the open-book switches (the page, section 4, item 1)
    for name in ("image", "workbook", "answers", "source_sheet", "reactions", "variables", "web_block_case"):
        path = getattr(args, name)
        if path is None:
            continue
        path = path.resolve()
        setattr(args, name, path)
        if not path.is_file():
            raise Refused(f"--{name.replace('_', '-')} is not a file")
    for path in (args.answers, args.source_sheet):
        if not isinstance(_load_json(path), Mapping):
            raise Refused(f"{path.name} is not a JSON object")
    if args.reactions is not None:
        reactions = _load_json(args.reactions)
        if not isinstance(reactions, Mapping) or reactions.get("format") != "s2s-reactions-1":
            raise Refused("--reactions is not an s2s-reactions-1 file")
    args.marker = args.marker.resolve()
    args.run_folder = args.run_folder.resolve()
    if args.search_only:
        check_search_only(args, hooks)
    elif args.run_folder.exists() and (not args.run_folder.is_dir() or any(args.run_folder.iterdir())):
        raise Refused("the run folder exists and is not empty: give a new --run-folder")
    roots = checkout_roots(hooks)
    if hooks is not None and hooks.structure_md is not None:
        bench, args.bench_page = bench_paths(hooks.structure_md, roots), "a stand-in page"
    else:
        text, args.bench_page = sprint_page(STRUCTURE_MD, hooks)
        bench = bench_list(text, args.bench_page, roots)
    if under(args.run_folder, bench):
        raise Refused("the run folder lies under a path of the bench list (STRUCTURE.md, section 10)")
    for name, path in input_files(args).items():
        flag = "--" + name.replace(" ", "-")
        if path.is_relative_to(args.run_folder):
            raise Refused(f"{flag} lies inside the run folder")
        if under(path, bench):
            raise Refused(f"{flag} lies under a path of the bench list (STRUCTURE.md, section 10)")
    if args.fork_from is not None:
        check_fork_from(args, bench)
    args.web_block = None
    if args.web:  # the last check: it starts a child process
        args.web_block = read_block_parts(REPO / WEB_BLOCK_GENERAL, args.web_block_case, STAGE_CAP_MIN["checks"] * 60.0)


def check_search_only(args: argparse.Namespace, hooks: Hooks | None) -> None:
    """--search-only: the run folder holds a finished base-case attempt of the same command
    (amendment 18, K6; ruled by the advising session on 2 December, about 18:50), and no
    search command, unless its search stopped before its child started (the retry of
    amendment 96, 96.6, item 2: search_retry_refusal) and the retry's line is that command's
    own (117.6, item 2 (b): retry_line_refusal). The line's --search-nets must be the
    attempt's, as the attempt's own command line gives it (parse_quietly; a line that does not
    parse is refused too): a case study's search line carries the nets that its line 1 named
    (amendment 217, 217.2, item 9 (d) and (e); amendment 220, 220.7). Before it reads the folder's
    records it takes the folder's lock (hold_run_folder; 117.6, item 2 (d)). Its rules on
    --stop-after and on a test's --deadline-min come first, in check_arguments."""
    if args.fork_from is not None:
        raise Refused("--search-only takes no --fork-from")
    if args.book == "open":
        raise Refused("--search-only is built for a closed book only")
    folder = args.run_folder
    if not (folder / "run_case_command.json").is_file():
        raise Refused("--search-only: the run folder holds no base-case attempt (no run_case_command.json)")
    hold_run_folder(args)  # one command per folder at a time: before the records are read (117.6, item 2 (d))
    record = _load_json(folder / "run_case_command.json")
    if not isinstance(record, Mapping):
        raise Refused("--search-only: the attempt's run_case_command.json is not a JSON object")
    retry = (folder / SEARCH_RECORD).exists()
    if retry:
        why = search_retry_refusal(folder)
        if why is not None:
            raise Refused(
                f"--search-only: the run folder already holds a search command, and its search may not "
                f"start again: {why} (amendment 96, 96.6, item 2)"
            )
        why = retry_line_refusal(args, _json(folder / SEARCH_RECORD), hooks)
        if why is not None:
            raise Refused(f"--search-only: {why} (amendment 117, 117.6, item 2 (b))")
    for key in ("kind", "case"):
        if record.get(key) != getattr(args, key):
            raise Refused(f"--search-only: the attempt's {key} differs from --{key}")
    stages = record.get("stages")
    if not (isinstance(stages, list) and len(stages) >= 2 and stages[-2] == "dry_run"):
        raise Refused("--search-only: the run folder holds no base-case attempt (its last stage before audit is not dry_run)")
    if record.get("commit") != git(["rev-parse", "HEAD"], hooks):
        raise Refused("--search-only: the attempt ran at another commit")
    # the attempt's --search-nets, as its own line gives it, after the commit: a folder of another commit is
    # refused for that first (amendment 217, 217.2, item 9 (d) and (e); amendment 220, 220.7)
    argv = record.get("argv")
    first = parse_quietly(argv) if isinstance(argv, list) and all(isinstance(item, str) for item in argv) else None
    if first is None:
        raise Refused(
            "--search-only: the attempt's command line (run_case_command.json) does not parse, so its --search-nets "
            "cannot be held against this line's (amendment 217, 217.2, item 9; amendment 220, 220.7)"
        )
    nets = (getattr(first, "search_nets", SEARCH_NETS[0]), getattr(args, "search_nets", SEARCH_NETS[0]))
    if nets[0] != nets[1]:
        raise Refused(
            f"--search-only: --search-nets {nets[1]} differs from the attempt's line (run_case_command.json: "
            f"--search-nets {nets[0]}); give the same value (amendment 217, 217.2, item 9; amendment 220, 220.7)"
        )
    inputs = record.get("inputs") if isinstance(record.get("inputs"), Mapping) else {}
    recorded = {name: entry.get("sha256") for name, entry in inputs.items() if name != "fork_from" and isinstance(entry, Mapping)}
    if recorded != {name: sha256_file(path) for name, path in input_files(args).items()}:
        raise Refused("--search-only: the files that the flags name differ from the attempt's (by name or SHA-256)")
    lines = [line for line in _jsonl(folder / "status.jsonl") if isinstance(line, Mapping)]
    if not any(line.get("stage") == "dry_run" and line.get("exit_code") == 0 for line in lines):
        raise Refused("--search-only: the attempt did not end stage dry_run with exit 0")
    if retry:  # the stopped search's line and stop record are the retry's ground (above)
        return
    if any(line.get("stage") == "search" for line in lines):
        raise Refused("--search-only: the run folder already holds a search")
    if stop_recorded(folder):
        raise Refused("--search-only: the attempt holds a stop record")


def line_value(value: Any) -> Any:
    """A flag's value as two command lines are compared (amendment 117, 117.6, item 2 (b)): a
    path as resolved, its case folded as the platform folds it; any other value as parsed."""
    if isinstance(value, Path):
        return os.path.normcase(str(value.resolve()))
    return value


def parse_quietly(argv: Sequence[str]) -> argparse.Namespace | None:
    """A recorded command line as parse() reads it, without parse's output; None where it does
    not parse."""
    try:
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            return parse(list(argv))
    except SystemExit:
        return None


def retry_line_refusal(args: argparse.Namespace, record: Any, hooks: Hooks | None) -> str | None:
    """Why a retry's line is not the stopped search command's own (amendment 117, 117.6, item
    2 (b)), or None when it is: every flag but --deadline-min (RETRY_FREE), and git status, as
    that command's record holds them (run_case_command_search.json, which the retry then
    moves into search_stopped_<n>). Like is compared with like: the record's command line is
    parsed by this parser and each flag compared as parsed (line_value), so that the order of
    the flags, "--flag=value" or a default given do not count; git status is the output of
    the record's own command, git status --porcelain. The record does not hold its command's
    working folder: a relative path in it is read against the retry's."""
    argv = record.get("argv") if isinstance(record, Mapping) else None
    if not (isinstance(argv, list) and all(isinstance(item, str) for item in argv)):
        return f"the stopped search command's record ({SEARCH_RECORD}) holds no command line that can be read"
    before = parse_quietly(argv)
    if before is None:
        return f"the command line in the stopped search command's record ({SEARCH_RECORD}) does not parse"
    differ = [
        "--" + key.replace("_", "-")
        for key, value in vars(before).items()
        if key not in RETRY_FREE and line_value(value) != line_value(getattr(args, key, None))
    ]
    if record.get("git_status") != git(["status", "--porcelain"], hooks):
        differ.append("git_status")
    if not differ:
        return None
    return (
        f"the retry's line differs from the stopped search command's record ({SEARCH_RECORD}) in "
        f"{', '.join(differ)}: only --deadline-min may differ"
    )


def _lock(fd: int) -> bool | None:
    """A lock on the file of ``fd``, taken without waiting (amendment 117, 117.6, item 2 (d)):
    True when taken; False when another holder has it (another process, or another open of
    the file in this one); None when the file system takes no such lock. On Windows one byte
    at LOCK_AT (msvcrt.locking), elsewhere the whole file (fcntl.flock). The operating
    system lets the lock go when its file is closed or its process ends, a crash included:
    no lock outlives its command, so none blocks a later retry."""
    try:
        if os.name == "nt":
            import msvcrt  # noqa: PLC0415 - Windows only

            os.lseek(fd, LOCK_AT, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl  # noqa: PLC0415 - POSIX only

            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as error:
        return False if error.errno in (errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK, errno.EDEADLK) else None
    return True


def claim_run_folder(args: argparse.Namespace) -> None:
    """One command per run folder (amendment 117, 117.6, item 2 (d)): a command that takes a
    new run folder (its argument checks found it new or empty) creates its
    run_case_log.jsonl, which may not exist yet, in one step of the file system (O_CREAT |
    O_EXCL). Of two commands started into one new folder at the same moment, which both
    passed those checks, exactly one creates it and goes on; the other is refused (exit 2)
    before it writes anything. The file stays open with its lock (_lock) while the command
    runs, so that no --search-only line of the folder starts meanwhile (hold_run_folder).
    A --search-only line took its folder's lock in check_search_only."""
    if args.search_only:
        return
    folder = args.run_folder
    folder.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(folder / "run_case_log.jsonl", os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o666)
    except FileExistsError:
        raise Refused(
            "another command took this run folder first (it created run_case_log.jsonl after this command's "
            "checks): one command per run folder, give a new --run-folder (amendment 117, 117.6, item 2 (d))"
        ) from None
    args.folder_hold = fd
    if _lock(fd) is None:  # the file system takes no such lock: the command goes on, and its log says so
        args.folder_lock_unavailable = True


def hold_run_folder(args: argparse.Namespace) -> None:
    """--search-only (amendment 117, 117.6, item 2 (d)): the lock on the run folder's
    run_case_log.jsonl, taken before the folder's records are read and held while the command
    runs. While another command of the folder still runs (it holds the lock) the line is
    refused (exit 2) before it writes anything: so of two --search-only lines started into
    one folder at the same moment exactly one goes on, and a line that comes after the
    other's end meets its records (a search command, a stop record) as before. The lock is
    the operating system's and goes with its process, a crash included, so it never blocks
    a later retry. Where the file system takes no such lock the line goes on without one."""
    try:
        fd = os.open(args.run_folder / "run_case_log.jsonl", os.O_RDONLY | getattr(os, "O_BINARY", 0))
    except FileNotFoundError:
        raise Refused("--search-only: the run folder holds no run_case_log.jsonl, so no base-case attempt of this chain") from None
    except OSError as error:
        raise Refused(f"--search-only: the run folder's run_case_log.jsonl cannot be opened ({type(error).__name__})") from None
    held = _lock(fd)
    if held:
        args.folder_hold = fd
        return
    os.close(fd)
    if held is None:  # the file system takes no such lock: the line goes on, and its log says so
        args.folder_lock_unavailable = True
    if held is False:
        raise Refused(
            "--search-only: another command of this run folder still runs (it holds the folder's lock on "
            "run_case_log.jsonl): one command per run folder at a time (amendment 117, 117.6, item 2 (d))"
        )


def release_run_folder(args: argparse.Namespace) -> None:
    """The end of a command's hold on its run folder (117.6, item 2 (d)): its lock goes, then
    its file is closed (the end of the process does both, a crash included)."""
    fd = getattr(args, "folder_hold", None)
    args.folder_hold = None
    if fd is None:
        return
    try:
        if os.name == "nt":  # Windows asks a holder to let a lock go before the file is closed
            import msvcrt  # noqa: PLC0415 - Windows only

            os.lseek(fd, LOCK_AT, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    except OSError:
        pass
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def check_fork_from(args: argparse.Namespace, bench: Sequence[Path]) -> None:
    """--fork-from: a folder with its fork_input.json, of this drawing, under no path of the
    bench list."""
    source = args.fork_from.resolve()
    args.fork_from = source
    if not source.is_dir():
        raise Refused("--fork-from is not a folder")
    if under(source, bench):
        raise Refused("--fork-from lies under a path of the bench list (STRUCTURE.md, section 10)")
    if source == args.run_folder or source.is_relative_to(args.run_folder):
        raise Refused("--fork-from lies inside the run folder")
    fork_input = source / "fork_input.json"
    if not fork_input.is_file():
        raise Refused("--fork-from holds no fork_input.json")
    record = _load_json(fork_input)
    recorded = (record.get("image") or {}).get("sha256") if isinstance(record, Mapping) else None
    if recorded != sha256_file(args.image):
        raise Refused("--fork-from was built from another drawing: its image.sha256 differs from --image")
    args.fork_input_sha256 = sha256_file(fork_input)


def child_command(args: argparse.Namespace, child: str, deadline_min: float, search_run: Path | None = None) -> list[str]:
    """The real command line of a child (STRUCTURE.md 3.1, point 7). --cards goes to a child
    with its own names only (card_flag; the page, section 4, item 1)."""
    python = sys.executable
    folder = str(args.run_folder)
    live = ["--live-llm"] if runs_live(args, child) else []
    reactions = ["--reactions", str(args.reactions)] if args.reactions is not None else []
    cards = card_flag(args, child)
    if child == "checks":
        return [python, "-m", "sketch2sim.optim.settings", "check", str(args.workbook)]
    if child == "loader":
        return [python, "-m", LOADER_MODULE, "check", str(args.answers)]
    if child == "loader_ask":
        return [python, "-m", LOADER_MODULE, *LOADER_ASK]
    if child in ("fork", "d0", "loop"):
        command = [
            python, "-m", "sketch2sim.optim.spec_loop",
            "--case", args.case,
            "--image", str(args.image),
            "--answers", str(args.answers),
            "--settings", str(args.workbook),
            "--run-folder", folder,
            "--marker", str(args.marker),
            "--deadline-min", f"{deadline_min:g}",
            "--stage", child,
        ]
        if args.account is not None:  # B-S1's answer to request 2: into the marker
            command += ["--account", args.account]
        if child == "loop":
            command += [*reactions, "--agents", args.agents, *live, *cards]  # cards: none until CARDS_CHILD holds builder
            if args.free_rounds is not None:
                command += ["--free-rounds", args.free_rounds]
            if args.drawing_to_builder:
                command.append("--drawing-to-builder")
            if args.web:
                command += ["--web", "--web-block-case", str(args.web_block_case)]
        return command
    if child == "basis":
        return [python, "-m", "sketch2sim.optim.agents.basis_agent", "--run-folder", folder, "--answers", str(args.answers), *reactions, *live, *cards]
    if child == "accept":
        return [
            python, "-m", "sketch2sim.optim.acceptance",
            "--run-folder", folder,
            "--answers", str(args.answers),
            "--marker", str(args.marker),
            "--deadline-min", f"{deadline_min:g}",
        ]
    if child == "reviewer":
        return [python, "-m", "sketch2sim.optim.agents.reviewer", "--run-folder", folder, *live, *cards]
    if child == "export":
        return [
            python, "-m", "sketch2sim.optim.plain_base", "export-chain",
            "--run-folder", folder,
            "--case", args.case,
            "--kind", args.kind,
            "--image", str(args.image),
            "--answers", str(args.answers),
            "--workbook", str(args.workbook),
            *reactions,
        ]
    if child == "dry_run":
        return [python, "-m", "sketch2sim.optim.plain_base", "check", str(args.run_folder / "base")]
    if child == "search":
        stream = MARKER_NAME.fullmatch(args.marker.name).group(1)
        command = [
            python, "-m", "sketch2sim.optim.run_search",
            "--base", str(args.run_folder / "base"),
            "--workbook", str(args.workbook),
            *reactions,  # the sheet's limits as the search's entries, when the case has a reactions sheet (121.3, item 3)
            "--run-folder", str(search_run),
            "--arm", "engine",
            "--seed", str(args.seed),
            "--deadline-min", f"{deadline_min:g}",
            "--verify-front",
            "--marker", str(args.marker),
            "--stream", stream,
            "--agents", args.agents,
            *live,
            *cards,
            *SEARCH_FIXED,
            *(TEST_A4_CAPS if search_nets(args) else ()),  # A4's caps, on a test's search line (130.3, item 2) and with --search-nets test (217.2, item 9)
            *(SEARCH_RESTART if search_restart(args) else ()),  # the restart pair, on the same lines (180.5, item 4; Haochen's answer, 181.2, item 6)
        ]
        for flag, value in (
            ("--solve-budget", args.solve_budget),
            ("--morris-r", args.morris_r),
            ("--backbone-evals", args.backbone_evals),
            ("--variables", args.variables),
        ):
            if value is not None:
                command += [flag, str(value)]
        return command
    if child == "audit":
        return [python, str(REPO / AUDIT_TOOL), "--run-folder", folder]
    if child == "audit_open_book":
        command = [python, str(REPO / AUDIT_OPEN_BOOK), "--run-folder", folder]
        if args.web:  # check (f): the two parts that the run used (amendment 22, 22.6, sentence 9)
            command += ["--block-list", str(REPO / WEB_BLOCK_GENERAL), "--block-list", str(args.web_block_case)]
        return command
    raise ChainError(f"no command for the child {child}")


def planned_stages(args: argparse.Namespace) -> list[str]:
    """The stages after checks and before audit that this command runs."""
    if getattr(args, "search_only", False):
        return ["search"]
    if args.kind == "test":
        last = args.stop_after or "search"
    else:
        last = args.stop_after or DEVELOPMENT_END
    run = list(STAGES[1:-1])
    if last != "search":
        run.remove("search")
    if last in run:
        run = run[: run.index(last) + 1]
    elif last == "checks":
        run = []
    return run


def least_deadline_min(args: argparse.Namespace) -> float | None:
    """The least --deadline-min of a development command (amendment 22, 22.4, item 13, as
    C-R's note of 2 December, about 23:25, reads it): the cap of checks, the caps of the
    stages that the command runs after it, the reviewer's cap when accept runs, the audit's
    reserve, and GRACE_S for each of those stages whose child keeps its own deadline (the
    chain ends every other stage at its cap, so a grace there buys no time). A fork copied
    with --fork-from runs no child and counts nothing. None for a test, whose deadline is
    Haochen's word at the tag, and for --search-only, whose search gets all of
    --deadline-min but the reserve. The search child's wait for the launcher's cold
    verification (Chain.search_wait) adds nothing: it follows the last stage before the
    audit, which keeps its own 15, and shortens no stage's cap (amendment 117, 117.6, item
    2 (a))."""
    if args.kind != "development" or getattr(args, "search_only", False):
        return None
    stages = [stage for stage in planned_stages(args) if not (stage == "fork" and args.fork_from is not None)]
    least = STAGE_CAP_MIN["checks"] + sum(STAGE_CAP_MIN[stage] for stage in stages) + RESERVE_MIN
    if "accept" in stages:
        least += REVIEWER_CAP_MIN
    return least + GRACE_S / 60.0 * sum(1 for stage in stages if stage in OWN_DEADLINE)


def pin_deadline_s(values: Any, agent: str) -> float:
    """The agent's deadline per try as the harness's pin gives it: a number above 0."""
    value = values.get(agent) if isinstance(values, Mapping) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ChainError(f"the harness's pin gives no deadline per try for {agent}")
    return float(value)


def child_answer(script: str, argv: Sequence[str], timeout_s: float, *, root: Path = REPO) -> tuple[int, Any]:
    """Runs ``script`` with ``python -c`` in a child process of the checkout at ``root``
    (PYTHONPATH set to it, no live switch) within ``timeout_s``: its exit code and the JSON
    value of its last line of output (None when there is none). The child's error output is
    never read. Raises subprocess.TimeoutExpired."""
    env = {key: value for key, value in os.environ.items() if key.upper() != LIVE_ENV}
    env.update({"PYTHONPATH": str(root), "PYTHONIOENCODING": "utf-8"})
    done = subprocess.run([sys.executable, "-c", script, *argv], cwd=root, env=env, capture_output=True, timeout=timeout_s, check=False)
    lines = [line for line in done.stdout.decode("utf-8", "replace").splitlines() if line.strip()]
    try:
        answer = json.loads(lines[-1]) if lines else None
    except json.JSONDecodeError:
        answer = None
    return done.returncode, answer


def answer_error(answer: Any) -> str:
    """The class of the error that a child's answer names, when it reads as a class name;
    else "no answer"."""
    klass = answer.get("error") if isinstance(answer, Mapping) else None
    return klass if isinstance(klass, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]{0,99}", klass) else "no answer"


def read_agent_pin(agents: Sequence[str], timeout_s: float, *, root: Path = REPO) -> dict[str, Any]:
    """The deadline per try of each agent in the harness's pin of the checkout at ``root``
    (pin_entry_for(agent).deadline_s; B-S2's line of 2 December, c0c4b15), read by
    PIN_SCRIPT in a child process within ``timeout_s``. The child's error output is never
    read into the chain's records: a failure names only the exit code and the class of the
    error."""
    try:
        code, answer = child_answer(PIN_SCRIPT, agents, timeout_s, root=root)
    except subprocess.TimeoutExpired:
        raise ChainError(f"the harness's pin could not be read (not within {timeout_s:g} s)") from None
    if code == 0 and isinstance(answer, Mapping) and isinstance(answer.get("pin"), Mapping):
        return dict(answer["pin"])
    raise ChainError(f"the harness's pin could not be read (exit {code}, {answer_error(answer)})")


def read_block_parts(general: Path, case: Path, timeout_s: float, *, root: Path = REPO) -> dict[str, str]:
    """The SHA-256 of each part of the web block list (amendment 22, 22.6): the general part
    of the checkout and the case part of --web-block-case, read by the web wrapper's own
    reader (read_block_part) in a child process (BLOCK_SCRIPT) within ``timeout_s``, before
    any stage. A part that is not a file, cannot be read, holds no entry or is not well
    formed refuses the command; the reason names the part and the line number, never an
    entry, and nothing of the child's output but its exit code and the class of its error."""
    try:
        code, answer = child_answer(BLOCK_SCRIPT, [str(general), str(case)], timeout_s, root=root)
    except subprocess.TimeoutExpired:
        raise Refused(f"the web block list could not be read (not within {timeout_s:g} s)") from None
    parts = answer.get("parts") if isinstance(answer, Mapping) else None
    if (
        code == 0
        and isinstance(parts, Mapping)
        and set(parts) == set(WEB_BLOCK_KINDS)
        and all(isinstance(value, str) and SHA256_HEX.fullmatch(value) for value in parts.values())
    ):
        return {kind: parts[kind] for kind in WEB_BLOCK_KINDS}
    part = answer.get("part") if isinstance(answer, Mapping) else None
    line = answer.get("line") if isinstance(answer, Mapping) else None
    where = f"the {part} part" if part in WEB_BLOCK_KINDS else "a part"
    at = f", line {line}" if isinstance(line, int) and not isinstance(line, bool) and line > 0 else ""
    raise Refused(
        f"{where} of the web block list (amendment 22, 22.6) is missing, cannot be read or is not well formed{at} "
        f"(exit {code}, {answer_error(answer)})"
    )


def fixed_eval_timeout_s() -> float:
    """The limit of one evaluation that every search command fixes, from SEARCH_FIXED
    (--optimizer eval_timeout_s=120; amendment 100, 100.2, item 2): the launcher's overrun
    figure is read at it (amendment 117, 117.6, item 2 (a)), never at a number of the
    chain's own."""
    for flag, value in zip(SEARCH_FIXED[::2], SEARCH_FIXED[1::2]):
        key, _, number = value.partition("=")
        if flag == "--optimizer" and key == "eval_timeout_s":
            return float(number)
    raise ChainError("the fixed flags of the search name no eval_timeout_s")


def search_nets(args: argparse.Namespace) -> bool:
    """Whether the search's line carries a test's two nets, TEST_A4_CAPS and SEARCH_RESTART: a
    test's line by its kind (amendment 130, 130.3, item 2; 180.5, item 4), and a development
    case's line with --search-nets test (amendment 217, 217.2, item 9 (b)); no other line."""
    return args.kind == "test" or getattr(args, "search_nets", SEARCH_NETS[0]) == "test"


def search_restart(args: argparse.Namespace) -> tuple[int, float] | None:
    """The restart limit and wait step that the search's line passes: SEARCH_RESTART's pair on
    a test's line (amendment 180, 180.5, item 4) and on a development line with
    --search-nets test, which carries it as a test's line does (amendment 217, 217.2, item 9
    (b): search_nets), so that the chain's wait for the search child is counted at it
    (Chain.search_wait); None on a development line without the switch, whose search runs at
    the session's restart defaults."""
    return (SEARCH_RESTART_LIMIT, SEARCH_RESTART_WAIT_STEP_S) if search_nets(args) else None


def launcher_minutes(figures: Any, key: str) -> float:
    """One of the launcher's figures, in minutes: a number of at least 0."""
    value = figures.get(key) if isinstance(figures, Mapping) else None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ChainError(f"the launcher's figures give no {key}")
    return float(value)


def read_launcher_wait(
    eval_timeout_s: float, timeout_s: float, *, restart: tuple[int, float] | None = None, root: Path = REPO
) -> dict[str, Any]:
    """The launcher's own figures for the chain's wait for the search child (amendment 117,
    117.6, item 2 (a)), from sketch2sim/optim/run_search.py of the checkout at ``root``:
    WATCH_F1_MIN, the limit of its cold verification F1 from F1's start, and one
    evaluation's overrun of its wall deadline, overrun_s at ``eval_timeout_s``, at the
    restart limit and wait step ``restart`` that the search's line passes (a test's line, and a
    development line with --search-nets test: SEARCH_RESTART; amendment 180, 180.5, item 4;
    amendment 217, 217.2, item 9 (b)), else at the restart limit and wait step of
    session_restart_defaults() (the launcher's own defaults, which a search without the
    flags runs at), and at the session's longest wait in either case, in minutes
    ("watch_f1_min", "overrun_min"; "restart" the three numbers counted). Read by
    LAUNCHER_SCRIPT in a child process within ``timeout_s``; the child's error output is
    never read, and a failure names only the exit code and the class of the error."""
    given = [] if restart is None else [f"{int(restart[0])}", f"{float(restart[1]):g}"]
    try:
        code, answer = child_answer(LAUNCHER_SCRIPT, [f"{eval_timeout_s:g}", *given], timeout_s, root=root)
    except subprocess.TimeoutExpired:
        raise ChainError(f"the launcher's figures could not be read (not within {timeout_s:g} s)") from None
    if code == 0 and isinstance(answer, Mapping) and isinstance(answer.get("launcher"), Mapping):
        return dict(answer["launcher"])
    raise ChainError(f"the launcher's figures could not be read (exit {code}, {answer_error(answer)})")


class Chain:
    def __init__(self, args: argparse.Namespace, hooks: Hooks | None):
        self.args, self.hooks = args, hooks
        self.folder: Path = args.run_folder
        self.start = time.monotonic()
        self.total_s = args.deadline_min * 60.0
        self.codes: dict[str, int | None] = {}
        self.limits: dict[str, tuple[float, float]] = {}
        """Per stage or child: its cap and the deadline it was given, in seconds."""
        self.waits: dict[str, float] = {}
        """Per child: its wait beyond its deadline and before the grace, in seconds (the
        search's for the launcher's cold verification; amendment 117, 117.6, item 2 (a))."""
        self.uses: list[dict[str, Any]] = []
        self.later_uses: list[dict[str, Any]] = []
        """The reviewer's or the open-book audit's entry, written after its stage's own."""
        self.attempt_uses: list[Any] = []
        self.interrupted_at: str | None = None
        """Where one Ctrl+C was recorded (a stage, "chain", "audit" or "records"; 81.2,
        item 1)."""
        self.hysys_left = False
        """Whether a stage's second census failed or did not end a new AspenHysys.exe (an
        interrupt's last line says so, wherever the interrupt came)."""
        self.table = hooks.table if hooks is not None else processes.WindowsProcessTable()
        self.env = {
            **{key: value for key, value in os.environ.items() if key.upper() != LIVE_ENV},
            "S2S_HYSYS_KEEP_OPEN": "0",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONPATH": str(REPO),
        }

    def log(self, event: str, record: Mapping[str, Any] | None = None) -> None:
        append_jsonl(self.folder / "run_case_log.jsonl", {"utc": utc(), "event": event, **dict(record or {})})

    def left_s(self) -> float:
        return self.total_s - (time.monotonic() - self.start)

    def stage_deadline_s(self, stage: str, cap_min: float | None = None, *, what: str | None = None) -> tuple[float, str]:
        """A stage's deadline in seconds and the rule that set it. The cap and the deadline
        are kept for USE_FILE, under ``what`` (the stage, unless another child is meant)."""
        cap_s = (STAGE_CAP_MIN[stage] if cap_min is None else cap_min) * 60.0
        stand_in = self.hooks is not None and stage in self.hooks.stage_caps_s
        if stand_in:
            cap_s = float(self.hooks.stage_caps_s[stage])
        if stage == "audit":
            deadline_s, rule = cap_s, f"the audit's own deadline ({cap_s / 60:g} min), always"
        else:
            room = self.left_s() - RESERVE_MIN * 60.0
            if stand_in:
                room = max(room, cap_s)
            if cap_s <= room:
                deadline_s, rule = cap_s, f"the stage's own deadline ({cap_s / 60:g} min)"
            else:
                deadline_s, rule = room, f"what is left of --deadline-min after the audit's reserve ({room / 60:.2f} min)"
        self.limits[what or stage] = (cap_s, deadline_s)
        return deadline_s, rule

    def census(self, when: str, stage: str) -> processes.Census:
        found = processes.census(self.table)
        self.log(
            "census",
            {
                "when": when,
                "stage": stage,
                "listed": sorted(found.listed),
                "running": sorted(found.running),
                "ended": sorted(found.ended),
                "unreadable": sorted(found.unreadable),
                "started": {str(k): v for k, v in found.started.items()},
                "error": found.error,
                "may_start": found.may_start,
            },
        )
        return found

    def marker_folders(self) -> list[Path]:
        """The folders that the search child's light gate reads (amendment 81, 81.2, item
        2; run_search.LightGate.foreign_markers): the marker's own folder and its
        ``notes_*`` siblings."""
        folder = self.args.marker.parent
        folders = {folder}
        if folder.parent.is_dir():
            folders |= {p for p in folder.parent.glob("notes_*") if p.is_dir()}
        return sorted(folders)

    def markers(self) -> list[Path]:
        """Every HYSYS marker in those folders, the chain's own among them."""
        return sorted({p for f in self.marker_folders() if f.is_dir() for p in f.glob("HYSYS_IN_USE_*.md")})

    def foreign_markers(self) -> list[str]:
        """The markers that are not the chain's own, as ``<folder>/<file>``. The chain's
        own marker is one path: its name in another folder is another stream's marker."""
        own = os.path.normcase(os.path.abspath(self.args.marker))
        return [marker_label(p) for p in self.markers() if os.path.normcase(os.path.abspath(p)) != own]

    def status(
        self,
        stage: str,
        result: ChildResult | None,
        *,
        run_id: str | None = None,
        mode: str = "run",
        exit_code: int | None = None,
        deadline_s: float = 0.0,
        **extra: Any,
    ) -> None:
        """One line of status.jsonl; without a child's result, ``exit_code`` and
        ``deadline_s`` stand for it."""
        line = {
            "stage": stage,
            "start": result.started if result else utc(),
            "end": result.ended if result else utc(),
            "exit_code": result.exit_code if result else exit_code,
            "deadline_s": round(result.deadline_s, 3) if result else round(deadline_s, 3),
            "timed_out": result.timed_out if result else False,
            "run_id": run_id,
            "mode": mode,
            "child_started": result is not None,  # 96.6, item 2; record_interrupt gives null without a result
            **({"verify_wait_s": round(self.waits[stage], 3)} if stage in self.waits else {}),  # 117.6, item 2 (a)
            **extra,
        }
        self.codes[stage] = line["exit_code"]
        append_jsonl(self.folder / "status.jsonl", line)
        cap_s, given_s = (None, None) if mode == "copied" else self.limits.get(stage, (None, None))
        self.uses.append(use_entry(stage, line["start"], line["end"], cap_s, given_s))
        self.uses.extend(self.later_uses)
        self.later_uses.clear()

    def later_use(self, what: str, result: ChildResult) -> None:
        """The entry of a second child of a stage (the loader, the reviewer, the open-book
        audit)."""
        cap_s, given_s = self.limits.get(what, (None, None))
        self.later_uses.append(use_entry(what, result.started, result.ended, cap_s, given_s))

    def use_record(self) -> list[Any]:
        """USE_FILE: the attempt's entries (with --search-only, each "what" marked
        ATTEMPT_MARK; in a retry then each stopped search command's own, stopped_uses), this
        command's, then the command's own minutes beside --deadline-min."""
        what = "chain_search_only" if self.args.search_only else "chain"
        total = {
            "what": what,
            "use": round((time.monotonic() - self.start) / 60.0, 2),
            "limit": self.args.deadline_min,
            "unit": "min",
            "given": self.args.deadline_min,
        }
        return [*self.attempt_uses, *self.uses, *self.later_uses, total]

    def command(self, child: str, deadline_min: float, search_run: Path | None = None) -> list[str]:
        command = child_command(self.args, child, deadline_min, search_run)
        if str(self.args.source_sheet) in command:
            raise ChainError("the source sheet would be passed to a child")
        if self.hooks is not None:
            command = self.hooks.child_command(child, command)
        return command

    def child(
        self, child: str, deadline_s: float, own: bool, search_run: Path | None = None, wait: dict[str, Any] | None = None
    ) -> ChildResult:
        """Run one child with its deadline (and the grace of a child that keeps its own; the
        search child's wait also covers the launcher's cold verification: search_wait, which
        run_stage reads before the marker check and hands in as ``wait``)."""
        grace_s = (self.hooks.grace_s if self.hooks else GRACE_S) if own else 0.0
        outer = deadline_s + grace_s
        env = dict(self.env)
        if runs_live(self.args, child):
            env[LIVE_ENV] = "1"
        if child == "loader_ask":  # argparse's colour off (33.4, item 3 (b))
            env = {key: value for key, value in env.items() if key.upper() not in ASK_ENV_DROP}
            env.update(ASK_ENV)
        try:
            if sets_client_timeout(self.args, child):
                env[CLIENT_TIMEOUT_ENV] = str(self.client_timeout_s(child, deadline_s))
            if own and child == "search":  # amendment 117, 117.6, item 2 (a): the deadline, F1's wait, the grace
                if wait is None:
                    wait = self.search_wait(deadline_s)
                outer = deadline_s + wait["verify_s"] + grace_s
                self.waits[child] = wait["verify_s"]
                self.log("search_wait", {"deadline_s": deadline_s, **wait, "grace_s": grace_s, "wait_s": outer})
            return run_child(child, self.command(child, deadline_s / 60.0, search_run), folder=self.folder, deadline_s=outer, env=env)
        finally:
            if self.hooks is not None:
                self.hooks.after_child(child)

    def search_wait(self, deadline_s: float) -> dict[str, Any]:
        """The search child's wait beyond its deadline, before the grace (amendment 117, 117.6,
        item 2 (a); rule 24), in seconds ("verify_s"), with the figures it rests on. The
        launcher may start its cold verification F1 at any time before its own deadline (it
        refuses to start F1 only once its wall deadline is reached), and arms F1 from F1's
        start for WATCH_F1_MIN plus one evaluation's overrun at the run's restart limit and
        wait (run_search.py: watch.arm(60.0 * (WATCH_F1_MIN + overrun_min), ...)); so the
        chain waits that much more. The figures are the launcher's own (read_launcher_wait,
        in a child process, within the stage's deadline and at most the cap of checks), at
        the limit of one evaluation that SEARCH_FIXED fixes (fixed_eval_timeout_s) and at the
        restart pair that the line passes (search_restart; 180.5, item 4); a
        stand-in test hands its own (Hooks.verify_wait_s, Hooks.launcher_reader). A figure
        that cannot be read is a ChainError: the child is not started (exit 4)."""
        if self.hooks is not None and self.hooks.verify_wait_s is not None:
            return {"verify_s": float(self.hooks.verify_wait_s), "source": "a stand-in (Hooks.verify_wait_s)"}
        eval_timeout_s = fixed_eval_timeout_s()
        reader = self.hooks.launcher_reader if self.hooks is not None and self.hooks.launcher_reader is not None else read_launcher_wait
        restart = search_restart(self.args)
        figures = reader(eval_timeout_s, min(deadline_s, STAGE_CAP_MIN["checks"] * 60.0), restart=restart)
        f1_min, overrun_min = launcher_minutes(figures, "watch_f1_min"), launcher_minutes(figures, "overrun_min")
        return {
            "verify_s": 60.0 * (f1_min + overrun_min),
            "watch_f1_min": f1_min,
            "overrun_min": overrun_min,
            "eval_timeout_s": eval_timeout_s,
            "restart": figures.get("restart"),
            "source": "sketch2sim/optim/run_search.py: WATCH_F1_MIN + overrun_s(eval_timeout_s, "
            + ("the line's restart pair (SEARCH_RESTART), the session's longest wait" if restart is not None
               else "*session_restart_defaults()[1:]")
            + ") / 60",
        }

    def client_timeout_s(self, child: str, timeout_s: float) -> float:
        """The model client's limit of a child: its agent's deadline per try from the
        harness's pin (amendment 22, 22.4, item 16), read within the stage's deadline;
        never a number of the chain's own. A pin that cannot be read is a ChainError: the
        child is not started."""
        agent = CLIENT_TIMEOUT_AGENTS[child]
        reader = self.hooks.pin_reader if self.hooks is not None and self.hooks.pin_reader is not None else read_agent_pin
        value = pin_deadline_s(reader([agent], timeout_s), agent)
        source = "max(AGENT_PIN[*].deadline_s)" if agent == PIN_LONGEST else "pin_entry_for(agent).deadline_s"
        self.log(
            "client_timeout",
            {"child": child, "agent": agent, "env": CLIENT_TIMEOUT_ENV, "value_s": value, "source": source},
        )
        return value

    def run_ids(self, stage: str) -> set[str]:
        """The run-id folders under <stage>/ (only the stages that make them)."""
        root = self.folder / stage
        if stage not in RUN_ID_STAGES or not root.is_dir():
            return set()
        return {p.name for p in root.iterdir() if p.is_dir() and RUN_ID.match(p.name)}

    def named_stop_code(self, stage: str, log_text: str, run_id: str | None) -> str | None:
        """The code of a named stop, read from the stage's record (R27): for basis,
        basis/<run_id>/questions.json (B-S2); for fork, d0 and loop, the questions file in
        the run folder that the last "named_stop" line of this child's spec_loop_log.jsonl
        names (B-S1's write_questions), else that line's "stop". None when there is none,
        or when it may not stand in the public record (stop_code)."""
        if stage == "basis":
            record = _json(self.folder / "basis" / run_id / "questions.json") if run_id else None
            return stop_code(record.get("stop")) if isinstance(record, Mapping) else None
        line: Mapping[str, Any] | None = None
        for raw in log_text.splitlines():
            try:
                entry = json.loads(raw)
            except ValueError:
                continue
            if isinstance(entry, Mapping) and entry.get("event") == "named_stop":
                line = entry
        if line is None:
            return None
        named = line.get("questions")
        record = None
        if isinstance(named, str) and named:
            path = Path(named) if Path(named).is_absolute() else REPO / named  # a child runs in REPO
            if under(path, [self.folder]):
                record = _json(path)
        if isinstance(record, Mapping) and "stop" in record:
            return stop_code(record.get("stop"))
        return stop_code(line.get("stop"))

    def run_stage(self, stage: str) -> tuple[int, dict[str, Any] | None]:
        """Run one stage; returns the chain's exit code (0 to go on) and a stop record."""
        if stage == "fork" and self.args.fork_from is not None:
            return self.copy_fork()
        # the search of a finished attempt, as its own command, is not cut to the stage's cap
        whole = self.args.deadline_min if (stage == "search" and self.args.search_only) else None
        deadline_s, rule = self.stage_deadline_s(stage, whole)
        self.log("stage_deadline", {"stage": stage, "deadline_s": deadline_s, "rule": rule})
        if deadline_s <= 0:
            self.status(stage, None, exit_code=None, deadline_s=0.0)
            return EXIT["stopped"], self.stop(stage, None, "deadline", RUN_CASE, "no time left before the stage: not started")
        wait: dict[str, Any] | None = None
        if stage == "search" and stage in OWN_DEADLINE:
            # the launcher's figures for the chain's wait (117.6, item 2 (a)) are read before the
            # marker check and the first census, so that the read (a child process) does not
            # widen the time between the census and the launcher's start (the review's finding 1)
            try:
                wait = self.search_wait(deadline_s)
            except ChainError as error:  # a figure that cannot be read: the child is not started
                self.status(stage, None, exit_code=None, deadline_s=deadline_s)
                return EXIT["stopped"], self.stop(stage, None, "child_not_started", RUN_CASE, str(error))
            except KeyboardInterrupt:  # one Ctrl+C in the read: as one outside the child's wait, before any census
                self.interrupted_at = stage  # named at once (94.3, item 1)
                self.record_interrupt(stage, None, None, None, hysys=False, waited=False, deadline_s=deadline_s)
                raise
        before = None
        if stage in HYSYS_STAGES:
            present = self.markers()
            if present:
                self.status(stage, None, exit_code=None, deadline_s=deadline_s)
                note = f"a HYSYS marker is present: {', '.join(marker_label(p) for p in present)}"
                return EXIT["hysys_start"], self.stop(stage, None, "marker_present", RUN_CASE, note)
            before = self.census("before", stage)
            if not before.may_start:
                self.status(stage, None, exit_code=None, deadline_s=deadline_s)
                klass = "census_failed" if before.error else "hysys_running"
                return EXIT["hysys_start"], self.stop(stage, None, klass, "sketch2sim/optim/hysys/processes.py", before.refusal())
        known = self.run_ids(stage)
        search_run = None
        if stage == "search":
            search_run = self.folder / "search" / new_run_id()
            search_run.parent.mkdir(parents=True, exist_ok=True)
        log_path = self.folder / "spec_loop_log.jsonl"
        log_mark = log_path.stat().st_size if log_path.is_file() else 0
        result: ChildResult | None = None
        not_started = ""
        left_code: int | None = None
        interrupt: KeyboardInterrupt | None = None
        try:
            result = self.child(stage, deadline_s, stage in OWN_DEADLINE, search_run, wait)
        except ChainError as error:
            not_started = str(error)
        except ChildInterrupted as error:  # one Ctrl+C in the wait (81.2, item 1): the child's tree is ended
            # the stage is named at once, in one step with the result (94.3, item 1)
            interrupt, result, self.interrupted_at = error, error.result, stage
        except KeyboardInterrupt as error:  # one Ctrl+C outside the wait: no result, so nothing is ended as the stage's own
            interrupt, self.interrupted_at = error, stage
        finally:
            if before is not None:
                # the second census, right after the HYSYS child and before anything else. An
                # interrupted child's own exit code counts too: on Windows the interrupt
                # surfaces only after the child has exited, maybe with its refusal before HYSYS
                child_exit = result.exit_code if result is not None else None
                try:
                    left_code = self.end_new_hysys(stage, before, child_exit, result is not None)
                except KeyboardInterrupt as error:  # in the census or its ending: taken as a failed census
                    # first what a further Ctrl+C must not lose: a HYSYS may be left, and the place (94.3, item 1)
                    left_code, self.hysys_left, self.interrupted_at = EXIT["hysys_left"], True, stage
                    if interrupt is None:
                        interrupt = error
                    self.log("census_after_interrupted", {"stage": stage})
                if left_code is not None:
                    self.hysys_left = True
        if interrupt is not None:
            self.interrupted_at = stage  # named at once: a further Ctrl+C from here on is the same request (94.3, item 1)
            waited = isinstance(interrupt, ChildInterrupted)
            run_id = search_run.name if search_run is not None else None
            try:
                if search_run is None:
                    made = sorted(self.run_ids(stage) - known)
                    run_id = made[-1] if made else None
            except KeyboardInterrupt:
                self.log("record_interrupted", {"stage": stage, "record": "run_id"})
            self.record_interrupt(stage, result, left_code, run_id, hysys=before is not None, waited=waited, deadline_s=deadline_s)
            raise interrupt
        if result is not None and result.timed_out and before is not None:
            self.marker_after_deadline(stage, left_code, exited=result.exit_code is not None)
        if result is None:
            self.status(stage, None, exit_code=None, deadline_s=deadline_s)
            return left_code or EXIT["stopped"], self.stop(stage, None, "child_not_started", RUN_CASE, not_started)
        made = sorted(self.run_ids(stage) - known)
        run_id = search_run.name if search_run is not None else (made[-1] if made else None)
        extra: dict[str, Any] = {}
        if stage == "accept" and run_id is not None and (self.folder / "accept" / run_id / "acceptance.json").is_file():
            try:
                extra["reviewer_exit"] = self.reviewer()
            except KeyboardInterrupt as error:  # one Ctrl+C in the reviewer: accept's own line and its census stand
                self.record_reviewer_interrupt(result, run_id, left_code, error)
                raise
        self.status(stage, result, run_id=run_id, **extra)
        if result.timed_out or result.exit_code != 0:
            log_text = _tail(log_path, 200000, log_mark) if stage in ("fork", "d0", "loop") else ""
            named = None
            if not result.timed_out and EXIT_NAMES.get(stage, {}).get(result.exit_code) == "named_stop":
                named = self.named_stop_code(stage, log_text, run_id)
            klass, location = error_class_and_code(stage, result, log_text, named)
            return left_code or EXIT["stopped"], self.stop(stage, result, klass, location, "")
        if stage == "fork":
            builds = [p for p in (self.folder / "fork" / "outputs").glob("*.hsc") if "_attempt" not in p.stem]
            if not builds:
                return left_code or EXIT["stopped"], self.stop(stage, result, "no_hsc", RUN_CASE, "the fork stage exited 0 without an .hsc")
        if left_code:
            return left_code, self.stop(stage, result, "hysys_left", RUN_CASE, "a new AspenHysys.exe was not ended")
        return EXIT["done"], None

    def keep_stopped_search(self) -> dict[str, Any] | None:
        """A retry (amendment 96, 96.6, item 2; check_search_only allowed it): the stopped
        search command's records move into a new folder search_stopped_<n>, under their own
        names, before KEPT_AS runs: else KEPT_AS would put them in the place of the attempt's
        own (the stopped command's level.json over attempt_level.json, and the others), and
        this command's records would replace them. None when the run folder holds no search
        command. It runs before run_command's try, so a move that fails ends the command with
        exit 1; its start line without an end line then refuses every later retry (the folder
        is spent)."""
        if not (self.folder / SEARCH_RECORD).is_file():
            return None
        number = 1
        while (self.folder / f"{STOPPED_SEARCH}{number}").exists():
            number += 1
        target = self.folder / f"{STOPPED_SEARCH}{number}"
        target.mkdir()
        moved = []
        for name in STOPPED_SEARCH_FILES:
            if (self.folder / name).is_file():
                (target / name).parent.mkdir(parents=True, exist_ok=True)
                (self.folder / name).replace(target / name)
                moved.append(name)
        return {"folder": target.name, "moved": moved}

    def resume_attempt(self) -> None:
        """--search-only: the attempt's exit codes (its lines of status.jsonl before the first
        line of search) stand for its stages in level.json, and its records that this command
        writes again are first kept under other names (KEPT_AS). In a retry the stopped search
        command's records are moved first (keep_stopped_search), so that its level.json and
        the others do not take the attempt's place, and each stopped command's own entries
        of USE_FILE follow the attempt's (stopped_uses)."""
        stopped = self.keep_stopped_search()
        if stopped is not None:
            self.log("search_retry", stopped)
        for line in _jsonl(self.folder / "status.jsonl"):
            if not isinstance(line, Mapping):
                continue
            if line.get("stage") == "search":  # the lines of a stopped search command are not the attempt's
                break
            if line.get("stage") in STAGES:
                self.codes[str(line["stage"])] = line.get("exit_code")
        kept: dict[str, str] = {}
        for name, other in KEPT_AS.items():
            if (self.folder / name).is_file():
                (self.folder / name).replace(self.folder / other)
                kept[name] = other
        attempt_uses = _json(self.folder / KEPT_AS[USE_FILE])
        self.attempt_uses = [attempt_use(use) for use in attempt_uses] if isinstance(attempt_uses, list) else []
        for kept_folder in kept_search_commands(self.folder):  # a retry: each stopped command's own entries
            self.attempt_uses.extend(stopped_uses(kept_folder))
        self.log("search_only", {"attempt_exit_codes": dict(self.codes), "kept": kept})

    def loader(self, deadline_s: float) -> tuple[bool, int | None, list[str]]:
        """Stage checks' second child (amendment 26, 26.8): B-S1's loader on the answer
        sheet, with what is left of the deadline of checks. The module is first asked for
        the command (LOADER_ASK; amendment 31, 31.3, item 3): the check runs, and its exit 0
        counts, only when that answer showed it. Whether the sheet loads, the check's exit
        code (None when it did not start) and the problems for answer_check.txt. One entry
        "loader" of USE_FILE runs from the ask's start to the check's end."""
        cap_s = self.limits.get("checks", (STAGE_CAP_MIN["checks"] * 60.0, 0.0))[0]
        given_s = max(deadline_s, 0.0)
        self.limits["loader"] = (cap_s, given_s)
        self.log("stage_deadline", {"stage": "loader", "deadline_s": given_s, "rule": "what is left of the deadline of checks (amendment 26, 26.8)"})
        if given_s <= 0:
            self.log("child_not_started", {"stage": "loader", "reason": "no time left"})
            return False, None, [f"{LOADER_LABEL}: not run, no time was left of the deadline of checks"]
        began = time.monotonic()
        try:
            ask = self.child("loader_ask", given_s, False)
        except ChainError as error:
            self.log("child_not_started", {"stage": "loader_ask", "reason": str(error)})
            return False, None, [f"{LOADER_LABEL}: not run ({error})"]
        shown = not ask.timed_out and ask.exit_code == 0 and check_command_shown(ask.stdout_tail)
        self.log("loader_ask", {"exit_code": ask.exit_code, "timed_out": ask.timed_out, "command_shown": shown})
        if not shown:
            self.later_uses.append(use_entry("loader", ask.started, ask.ended, cap_s, given_s))
            return False, None, [loader_ask_problem(ask)]
        try:
            result = self.child("loader", given_s - (time.monotonic() - began), False)
        except ChainError as error:
            self.later_uses.append(use_entry("loader", ask.started, ask.ended, cap_s, given_s))
            self.log("child_not_started", {"stage": "loader", "reason": str(error)})
            return False, None, [f"{LOADER_LABEL}: not run ({error})"]
        self.later_uses.append(use_entry("loader", ask.started, result.ended, cap_s, given_s))
        loads, lines = loader_outcome(result, self.folder / "stage_loader.out.txt")
        return loads, result.exit_code, lines

    def reviewer(self) -> int | None:
        """The reviewer after the checker, with what is left (up to 15 minutes); skipped
        when no time is left."""
        deadline_s, rule = self.stage_deadline_s("accept", REVIEWER_CAP_MIN, what="reviewer")
        self.log("stage_deadline", {"stage": "reviewer", "deadline_s": deadline_s, "rule": rule})
        if deadline_s <= 0:
            self.log("reviewer_not_started", {"reason": "no time left"})
            return None
        try:
            result = self.child("reviewer", deadline_s, False)
        except ChainError as error:
            self.log("reviewer_not_started", {"reason": str(error)})
            return None
        self.later_use("reviewer", result)
        return result.exit_code

    def copy_fork(self) -> tuple[int, dict[str, Any] | None]:
        started = utc()
        target = self.folder / "fork"
        if target.exists():
            raise ChainError("the run folder holds a fork folder already")
        shutil.copytree(self.args.fork_from, target)
        same = sha256_file(target / "fork_input.json") == self.args.fork_input_sha256
        self.log("fork_copied", {"source": str(self.args.fork_from), "fork_input_sha256": self.args.fork_input_sha256, "copy_equal": same})
        result = ChildResult("fork", 0 if same else None, started, utc(), 0.0)
        self.status("fork", result, mode="copied", source=str(self.args.fork_from), child_started=False)  # a copy: no child
        if not same:
            return EXIT["stopped"], self.stop("fork", result, "copy_differs", RUN_CASE, "the copied fork_input.json differs")
        return EXIT["done"], None

    def end_new_hysys(self, stage: str, before: processes.Census, child_exit: int | None, started: bool) -> int | None:
        """The second census: end every AspenHysys.exe new in it, by its id and recorded
        start time. Ends nothing when the census fails, when another stream's marker is
        present, or when the stage refused before starting HYSYS (or never started): a new
        process may then be another run's. Returns the code hysys_left when a new process
        was not ended."""
        after = self.census("after", stage)
        if after.error is not None:
            self.log("census_after_failed", {"stage": stage, "error": after.error})
            return EXIT["hysys_left"]
        new = sorted((after.running | after.unreadable) - before.listed)
        if not new:
            return None
        foreign = self.foreign_markers()
        if foreign:
            reason = f"another stream's HYSYS marker is present ({', '.join(foreign)}): a new process may be its own"
        elif not started:
            reason = "the stage's child never started: a new process is not its own"
        elif child_exit in REFUSED_BEFORE_HYSYS:
            reason = f"the stage refused before starting HYSYS (exit {child_exit}): a new process is not its own"
        else:
            reason = ""
        if reason:
            self.log("not_ended", {"stage": stage, "pids": new, "reason": reason})
            return EXIT["hysys_left"]
        failed = []
        for pid in new:
            started_at = after.started.get(pid)
            if started_at is None:
                self.log("not_ended", {"stage": stage, "pid": pid, "reason": "no start time: the identity cannot be checked"})
                failed.append(pid)
                continue
            ok = self.table.kill(pid, started_at)
            self.log("ended" if ok else "not_ended", {"stage": stage, "pid": pid, "started": started_at, **({} if ok else {"reason": "the kill failed"})})
            if not ok:
                failed.append(pid)
        return EXIT["hysys_left"] if failed else None

    def marker_after_deadline(self, stage: str, left_code: int | None, *, exited: bool, why: str = "at its deadline") -> None:
        """The marker of a HYSYS stage whose child the chain ended at its deadline (or after
        one Ctrl+C, ``why``): that child can no longer remove it. The chain removes the
        marker that it passed only when the child has exited (``exited``), its second census
        left no HYSYS of the stage (``left_code`` None) and no other stream's marker lies in
        the folders of the light gate; otherwise the marker stays (RULES.md section 5: a
        HYSYS left behind keeps the marker). Before the stage no marker lay in those folders,
        so the file is the stage's own. Either way the log says what was done and why."""
        marker = self.args.marker
        if not marker.exists():
            return
        foreign = self.foreign_markers()
        if not exited:
            reason = "the child has not exited within 60 s of the end of its tree"
        elif left_code is not None:
            reason = "a HYSYS of the stage may be left: its second census did not end every new process"
        elif foreign:
            reason = f"another stream's HYSYS marker is present ({', '.join(foreign)})"
        else:
            try:
                marker.unlink()
            except OSError as error:
                reason = f"it could not be removed: {error}"
            else:
                self.log("marker_removed", {"stage": stage, "marker": str(marker), "reason": f"the chain ended the stage's child {why}, and its second census left no HYSYS of the stage"})
                return
        self.log("marker_kept", {"stage": stage, "marker": str(marker), "reason": reason})

    def folder_note(self, *, stopped: bool) -> str:
        """What the run folder still takes after one Ctrl+C (81.2, item 1: nothing else tells
        the person whether the attempt is spent). The spend rule is check_search_only's: a
        search command, or a stop record, refuses every --search-only line, except the retry
        of a search that stopped before its child started (96.6, item 2); an audit that
        did not end with 0 writes no stop record, and neither does an interrupted one."""
        if (self.folder / SEARCH_RECORD).exists():
            if search_retry_refusal(self.folder) is None:
                return (
                    "The search stopped before its child process started, so a --search-only retry of it may "
                    "follow in this run folder (amendment 96, 96.6, item 2; its own checks decide)."
                )
            return "The run folder holds a search command: every --search-only retry of it is refused, so this attempt's search is spent."
        if stopped:
            return (
                "A stop record stands, so the same line and a --search-only of it are refused in this run "
                "folder: this attempt is spent, and a new attempt needs a new --run-folder."
            )
        if planned_stages(self.args)[-1:] == ["dry_run"] and self.codes.get("dry_run") == 0:
            return (
                "No stop record stands and stage dry_run ended with exit 0, so this attempt's "
                "--search-only line may still follow in this run folder (its own checks decide)."
            )
        return "The run folder is not empty: the same line is refused there, and a new attempt needs a new --run-folder."

    def spent_note(self, stage: str) -> str:
        """folder_note(stopped=True) for a stop record after one Ctrl+C; a further Ctrl+C
        while it reads the folder is the same request (94.3, item 1): logged, and a short
        note that says the attempt is spent takes its place."""
        try:
            return self.folder_note(stopped=True)
        except KeyboardInterrupt:
            self.log("record_interrupted", {"stage": stage, "record": "note"})
            return "A stop record stands: this attempt is spent, and a new attempt needs a new --run-folder."

    def record_interrupt(
        self,
        stage: str,
        result: ChildResult | None,
        left_code: int | None,
        run_id: str | None,
        *,
        hysys: bool,
        waited: bool,
        deadline_s: float,
    ) -> None:
        """One Ctrl+C in a stage (amendment 81, 81.2, item 1). The second census has run (it
        ends the stage's new HYSYS as at a deadline, unless the child refused before HYSYS);
        then a stop record of class interrupted, the marker as at a deadline, and the stage's
        line (records_after_interrupt). ``waited``: the interrupt came in the chain's wait
        for the stage's child, whose tree was then ended. Otherwise, with a result, it came
        in the second census after the child had exited on its own; without one, outside the
        wait, so the chain ended no process as the stage's own and keeps the marker. The
        caller raises the interrupt again."""
        self.interrupted_at = stage
        if waited:
            how = (
                "while the chain waited for the stage's child; the chain ended what still ran of its "
                "tree as at a deadline (killed_tree says what). On Windows the interrupt reaches the "
                "chain only once the child has exited, so the child may have ended by itself; its own "
                "exit code is in the stage's line."
            )
        elif result is not None:
            how = (
                f"in the stage's second census, after its child had exited on its own (exit "
                f"{result.exit_code}), so the chain did not end the child's tree."
            )
        else:
            how = "in the stage, outside the chain's wait for its child, so the chain ended no process as the stage's own."
        note = f"Interrupted (Ctrl+C) {how}{_left_note(left_code)} {self.spent_note(stage)}"
        exited = result is not None and result.exit_code is not None
        writes: list[tuple[str, Callable[[], object]]] = [("stop_record", lambda: self.stop(stage, result, "interrupted", RUN_CASE, note))]
        if hysys:
            writes.append(("marker", lambda: self.marker_after_deadline(stage, left_code, exited=exited, why="after one Ctrl+C")))
        # without a result the chain cannot tell a start of the child from none (96.6, item 2)
        unknown = {} if result is not None else {"child_started": None}
        writes.append(("status", lambda: self.status(stage, result, run_id=run_id, deadline_s=deadline_s, interrupted=True, **unknown)))
        self.records_after_interrupt(stage, writes)

    def record_reviewer_interrupt(self, result: ChildResult, run_id: str | None, left_code: int | None, error: KeyboardInterrupt) -> None:
        """One Ctrl+C in the reviewer after the checker: a stop record of stage accept, of
        class interrupted, the reviewer's use, and the line of stage accept (its own child
        ended, its second census has run), so that the use file has the reviewer's entry
        right after accept's, as without an interrupt (records_after_interrupt). The caller
        raises the interrupt again."""
        self.interrupted_at = "accept"
        reviewed = error.result if isinstance(error, ChildInterrupted) else None
        how = (
            "; the chain ended what still ran of its tree (killed_tree says what; on Windows the "
            "interrupt reaches the chain only once the reviewer has exited, so it may have ended by itself)."
            if reviewed is not None
            else "."
        )
        note = (
            f"Interrupted (Ctrl+C) while the chain waited for the reviewer after the checker{how}"
            f"{_left_note(left_code)} {self.spent_note('accept')}"
        )
        writes: list[tuple[str, Callable[[], object]]] = [("stop_record", lambda: self.stop("accept", reviewed, "interrupted", RUN_CASE, note))]
        if reviewed is not None:
            writes.append(("reviewer_use", lambda: self.later_use("reviewer", reviewed)))
        reviewer_exit = reviewed.exit_code if reviewed is not None else None
        writes.append(("status", lambda: self.status("accept", result, run_id=run_id, reviewer_exit=reviewer_exit, reviewer_interrupted=True)))
        self.records_after_interrupt("accept", writes)

    def records_after_interrupt(self, stage: str, writes: Sequence[tuple[str, Callable[[], object]]]) -> None:
        """A stage's records after one Ctrl+C, in order: the stage is named first and its stop
        record written first, so that the attempt is spent and the stop the stage's whatever
        follows. A further Ctrl+C in one of them is the same request: it is logged
        ("record_interrupted") and the next record follows; one that stopped the stop record
        leaves it to note_interrupt."""
        for what, write in writes:
            try:
                write()
            except KeyboardInterrupt:
                self.log("record_interrupted", {"stage": stage, "record": what})

    def note_interrupt(self, error: KeyboardInterrupt) -> None:
        """One Ctrl+C that no stage recorded (in a child of the checks, the reviewer, or
        between children): a stop record of the chain, of class interrupted. When a stage
        had named itself after one Ctrl+C but a further one came before its stop record
        stood, the stop record is written here, as that stage's."""
        stage = self.interrupted_at
        if stage is not None and full_stop_record_stands(self.folder):
            return
        public = public_record(stage or "chain", "interrupted", RUN_CASE)
        if stage is not None:
            note = f"Interrupted (Ctrl+C) in stage {stage}; a further Ctrl+C came before its stop record was written. {self.spent_note(stage)}"
        else:
            where = f"the child {error.result.child}" if isinstance(error, ChildInterrupted) else "no child"
            note = f"Interrupted (Ctrl+C) while the chain waited for {where}, outside a stage's own child. {self.spent_note('chain')}"
        record = {**public, "note": note}
        if isinstance(error, ChildInterrupted):
            record["killed_tree"] = error.result.killed_tree
        write_json(self.folder / "stop_record_public.json", public)  # the public record first (94.3, item 2)
        write_json(self.folder / "stop_record.json", record)
        self.interrupted_at = stage or "chain"

    def interrupt_line(self, code: int) -> dict[str, Any]:
        """The chain's last line after one Ctrl+C: where, and what the folder still takes;
        when the interrupt came in the audit or the records, the exit code that the stages
        had reached (``exit_before``); and whether a HYSYS may be left (``hysys_left``),
        wherever the interrupt came."""
        stopped = stop_recorded(self.folder)
        left = HYSYS_LEFT_NOTE if self.hysys_left else ""
        try:
            note = self.folder_note(stopped=stopped)
        except KeyboardInterrupt:  # a further Ctrl+C while it reads the folder: the same request (94.3, item 1)
            note = (
                "A stop record stands: this attempt is spent, and a new attempt needs a new --run-folder."
                if stopped
                else "The folder's note could not be made; status.py --run shows the folder."
            )
            self.log("record_interrupted", {"stage": self.interrupted_at or "chain", "record": "last_line_note"})
        line: dict[str, Any] = {
            "exit": None,
            "interrupted": self.interrupted_at or "chain",
            "run_folder": str(self.folder),
            "note": left + note,
        }
        if self.interrupted_at in ("audit", "records"):
            line["exit_before"] = code
        if self.hysys_left:
            line["hysys_left"] = True
        return line

    def stop(self, stage: str, result: ChildResult | None, klass: str, location: str, note: str) -> dict[str, Any]:
        public = public_record(stage, klass, location)
        full = {
            **public,
            "exit_code": result.exit_code if result else None,
            "timed_out": result.timed_out if result else False,
            "deadline_s": result.deadline_s if result else None,
            "started": result.started if result else None,
            "ended": result.ended if result else None,
            "command": result.command if result else None,
            "killed_tree": result.killed_tree if result else None,
            "note": note,
            "stdout_tail": result.stdout_tail if result else "",
            "stderr_tail": result.stderr_tail if result else "",
        }
        write_json(self.folder / "stop_record_public.json", public)  # the public record first (94.3, item 2)
        write_json(self.folder / "stop_record.json", full)
        return full

    def audit(self) -> int | None:
        """Stage audit: the audit of STRUCTURE.md section 10 always, the open-book audit
        when the book is open; each with the audit's own deadline."""
        deadline_s, rule = self.stage_deadline_s("audit")
        self.log("stage_deadline", {"stage": "audit", "deadline_s": deadline_s, "rule": rule})
        result = self.child("audit", deadline_s, False)
        extra: dict[str, Any] = {}
        code = result.exit_code
        if self.args.book == "open":
            second = self.child("audit_open_book", deadline_s, False)
            extra["open_book_audit_exit"] = second.exit_code
            self.limits["audit_open_book"] = self.limits["audit"]
            self.later_use("audit_open_book", second)
            if second.exit_code != 0 and code == 0:
                code = second.exit_code
        self.status("audit", result, **extra)
        self.codes["audit"] = code
        return code


def command_record(args: argparse.Namespace, argv: Sequence[str] | None, hooks: Hooks | None) -> dict[str, Any]:
    inputs = {name: {"path": str(path), "sha256": sha256_file(path)} for name, path in input_files(args).items()}
    if args.fork_from is not None:
        inputs["fork_from"] = {"path": str(args.fork_from), "sha256": args.fork_input_sha256, "file": "fork_input.json"}
    package = sys.modules.get("sketch2sim")
    return {
        "argv": list(argv if argv is not None else sys.argv[1:]),
        "kind": args.kind,
        "case": args.case,
        "book": args.book,
        "remark": args.remark,
        "account": args.account,
        "fork_from": str(args.fork_from) if args.fork_from is not None else None,
        "agents": args.agents,
        "live_llm": bool(args.live_llm),
        # the switch, its names in its order; null when left out (the page, section 4, item 2; 121.4, items 1 and 4)
        "cards": list(args.cards) if args.cards is not None else None,
        "search_nets": getattr(args, "search_nets", SEARCH_NETS[0]),  # recorded on every line (amendment 217, 217.2, item 9 (d) and (e))
        "free_rounds": args.free_rounds,
        "drawing_to_builder": bool(args.drawing_to_builder),
        "web": bool(args.web),
        "web_block": getattr(args, "web_block", None),
        "inputs": inputs,
        "bench_page": args.bench_page,
        "commit": git(["rev-parse", "HEAD"], hooks),
        "git_status": git(["status", "--porcelain"], hooks),
        "machine": platform.node(),
        "python": sys.executable,
        "sketch2sim_file": getattr(package, "__file__", None),
        "started": utc(),
        "deadline_min": args.deadline_min,
        "stop_after": args.stop_after,
        "search_only": bool(args.search_only),
        "stages": [*(() if args.search_only else ("checks",)), *planned_stages(args), "audit"],
        "fake": bool(args.fake),
    }


def chain_error_location(error: BaseException) -> str:
    """Where the chain's own error was raised: the last frame in this file, else the last
    frame, as a repository-relative file and line."""
    frames = traceback.extract_tb(error.__traceback__)
    here = Path(__file__).resolve()
    for frame in reversed(frames):
        try:
            if Path(frame.filename).resolve() == here:
                return f"{RUN_CASE}:{frame.lineno}"
        except OSError:
            continue
    return f"{_relative(frames[-1].filename)}:{frames[-1].lineno}" if frames else RUN_CASE


def check_command_shown(text: str) -> bool:
    """Whether a module's answer to ``check --help`` shows the command check (amendment 31,
    31.3, item 3): a line that begins with argparse's "usage:" and names ``check`` as a
    word, read without its ANSI escape sequences (33.4, item 3 (b))."""
    lines = (ANSI_ESCAPE.sub("", line) for line in text.splitlines())
    return any(
        line.strip().lower().startswith("usage:") and re.search(r"\bcheck\b", line) is not None
        for line in lines
    )


def loader_ask_problem(ask: ChildResult) -> str:
    """The problem for answer_check.txt when the ask did not show the command check; the
    child's error output is not copied."""
    if ask.timed_out:
        how = "no answer within the deadline of checks"
    elif ask.exit_code != 0:
        how = f"exit {ask.exit_code}"
    else:
        how = "exit 0, no usage line naming check"
    return f"{LOADER_LABEL}: not run, the module shows no command check (asked with check --help: {how})"


def loader_problems(path: Path) -> list[tuple[str, str]]:
    """The problems that B-S1's loader printed: each line of its output that is a JSON
    object with a text "code" and a text "where", those two only (never another key, so
    never a value of the sheet)."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    found = []
    for line in lines:
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict) and isinstance(item.get("code"), str) and isinstance(item.get("where"), str):
            found.append((item["code"], item["where"]))
    return found


def loader_outcome(result: ChildResult, out_path: Path) -> tuple[bool, list[str]]:
    """Whether B-S1's loader passed the sheet, and the problems for answer_check.txt: exit
    0 loads; LOADER_REFUSED names each problem "format (loader): <code>, <where>"; any
    other end is one problem of its own."""
    if result.timed_out:
        return False, [f"{LOADER_LABEL}: the check did not end within its deadline"]
    if result.exit_code == 0:
        return True, []
    if result.exit_code == LOADER_REFUSED:
        found = loader_problems(out_path)
        if not found:
            return False, [f"{LOADER_LABEL}: the loader refuses the sheet and names no problem"]
        return False, [f"{LOADER_LABEL}: {code}, {where}" for code, where in found]
    return False, [f"{LOADER_LABEL}: the check ended with exit {result.exit_code}, neither 0 nor {LOADER_REFUSED}"]


def run_checks(args: argparse.Namespace, chain: Chain, hooks: Hooks | None) -> tuple[bool, Mapping[str, Any]]:
    """Stage checks: freeze_check.txt and answer_check.txt; returns whether both passed,
    and the source sheet. Its children: the workbook's check, then B-S1's loader on the
    answer sheet with what is left of the stage's deadline (amendment 26, 26.8), after
    the module has shown the command (amendment 31, 31.3, item 3)."""
    folder = args.run_folder
    frozen_ok, freeze_lines = freeze_check(args, hooks)
    write_text(folder / "freeze_check.txt", "\n".join(freeze_lines) + "\n")
    sheet = _load_json(args.answers)
    source = _load_json(args.source_sheet)
    problems = answer_problems(sheet, source, sha256_file(args.source_sheet), args.case)
    deadline_s, rule = chain.stage_deadline_s("checks")
    chain.log("stage_deadline", {"stage": "checks", "deadline_s": deadline_s, "rule": rule})
    began = time.monotonic()
    workbook = None
    if deadline_s > 0:
        try:
            workbook = chain.child("checks", deadline_s, False)
        except ChainError as error:
            chain.log("child_not_started", {"stage": "checks", "reason": str(error)})
    sheet_loads, loader_exit, loader_lines = chain.loader(deadline_s - (time.monotonic() - began))
    chain.status("checks", workbook, loader_exit=loader_exit)
    loads = workbook is not None and workbook.exit_code == 0
    if not loads:
        problems.append("check 7: the settings workbook does not load (its check command's exit code is not 0, or no time was left)")
    problems.extend(loader_lines)
    answer_lines = [
        f"answer check (ANSWERS_FORMAT.md, checks 1 to 8), {utc()}",
        f"answer sheet sha256 {sha256_file(args.answers)}; source sheet sha256 {sha256_file(args.source_sheet)}",
        f"check 7, the workbook loads: {'yes' if loads else 'NO'}",
        f"B-S1's loader, the answer sheet loads: {'yes' if sheet_loads else 'NO'}",
        *(f"problem: {p}" for p in problems),
        f"result: {'pass' if not problems else 'FAILED'}",
    ]
    write_text(folder / "answer_check.txt", "\n".join(answer_lines) + "\n")
    ok = frozen_ok and not problems
    if not ok:
        chain.stop("checks", workbook, "check_failed", RUN_CASE, "freeze_check.txt or answer_check.txt failed")
    return ok, source


def main(argv: Sequence[str] | None = None, *, hooks: Hooks | None = None) -> int:
    args = parse(argv)
    try:
        try:
            check_arguments(args, hooks)
            claim_run_folder(args)  # one command per run folder (amendment 117, 117.6, item 2 (d))
        except Refused as error:
            print(f"refused: {error}", file=sys.stderr)
            return EXIT["refused"]
        return run_command(args, argv, hooks)
    finally:
        try:
            release_run_folder(args)  # its lock goes; the end of the process would let it go too
        except KeyboardInterrupt:  # after the last line: the exit code stands, and the process's end lets the lock go
            pass


def run_command(args: argparse.Namespace, argv: Sequence[str] | None, hooks: Hooks | None) -> int:
    """The command after its argument checks, in the run folder that it holds (main;
    claim_run_folder made it, or check_search_only found it)."""
    folder = args.run_folder
    append_jsonl(folder / "run_case_log.jsonl", start_line(args))  # 96.6, item 1: before anything that exits 1
    chain = Chain(args, hooks)
    if getattr(args, "folder_lock_unavailable", False):  # 117.6, item 2 (d) without its lock, said so (the review's finding 4)
        chain.log(
            "folder_lock_unavailable",
            {"file": "run_case_log.jsonl", "note": "the file system took no lock, so this command does not keep another of its folder out"},
        )
    if args.search_only:
        chain.resume_attempt()
        write_json(folder / SEARCH_RECORD, command_record(args, argv, hooks))
    else:
        write_json(folder / "run_case_command.json", command_record(args, argv, hooks))
    code = EXIT["done"]
    checks_ok = False
    source: Mapping[str, Any] = {}
    interrupt: KeyboardInterrupt | None = None
    try:
        if args.search_only:  # the attempt's checks passed (check_search_only)
            checks_ok, source = True, _load_json(args.source_sheet)
        else:
            checks_ok, source = run_checks(args, chain, hooks)
        if not checks_ok:
            code = EXIT["checks"]
        else:
            for stage in planned_stages(args):
                code, _ = chain.run_stage(stage)
                if code != EXIT["done"]:
                    break
    except Refused as error:
        code = EXIT["refused"]
        chain.log("refused", {"error": str(error)})
        print(f"refused: {error}", file=sys.stderr)
    except Exception as error:  # noqa: BLE001 - the chain's own error, recorded
        code = EXIT["error"]
        public = public_record("chain", type(error).__name__, chain_error_location(error))
        write_json(folder / "stop_record_public.json", public)  # the public record first (94.3, item 2)
        write_json(folder / "stop_record.json", {**public, "message": str(error), "traceback": traceback.format_exc()})
    except KeyboardInterrupt as error:  # one Ctrl+C (81.2, item 1): recorded, then raised again
        interrupt = caught = error
        audit_min = STAGE_CAP_MIN["audit"] * (2 if args.book == "open" else 1)  # the open book's second audit
        # a further Ctrl+C in these is the same request (94.3, item 1); the stop record is
        # tried twice, so that one further Ctrl+C does not leave the attempt without it (the
        # second time unless stop_record.json stands whole); where no place was named yet,
        # the place is the chain
        chain.records_after_interrupt(
            chain.interrupted_at or "chain",
            [
                ("stop_record", lambda: chain.note_interrupt(caught)),
                ("stop_record", lambda: full_stop_record_stands(folder) or chain.note_interrupt(caught)),
                ("log", lambda: chain.log("interrupted", {"at": chain.interrupted_at or "chain"})),
                (
                    "notice",
                    lambda: print(
                        f"interrupted at {chain.interrupted_at or 'chain'}: the chain now runs its audit (at most {audit_min:g} "
                        "minutes) and writes its records, then its last line; do not close this window",
                        file=sys.stderr,
                        flush=True,
                    ),
                ),
            ],
        )
    finally:
        try:
            audit_code = chain.audit()
            if code == EXIT["done"] and audit_code != 0:
                code = EXIT["audit"]
        except Exception as error:  # noqa: BLE001 - recorded in the log
            chain.log("audit_failed", {"error": type(error).__name__})
            if code == EXIT["done"]:
                code = EXIT["audit"]
        except KeyboardInterrupt as error:  # a Ctrl+C in the audit: the records below still follow
            chain.log("audit_interrupted", {})
            if interrupt is None:
                interrupt, chain.interrupted_at = error, "audit"
        # a Ctrl+C in the records is recorded as well, so that the last line still follows
        try:
            if source:
                sheet_files = {"answers.json": args.answers, "source.json": args.source_sheet}
                if args.reactions is not None:
                    sheet_files["reactions.json"] = args.reactions
                write_text(folder / "prompt_audit.txt", "\n".join(prompt_audit(source, folder, sheet_files)) + "\n")
        except (Exception, KeyboardInterrupt) as error:  # noqa: BLE001 - recorded in the log
            chain.log("prompt_audit_failed", {"error": type(error).__name__})
            if isinstance(error, KeyboardInterrupt) and interrupt is None:
                interrupt, chain.interrupted_at = error, "records"
        try:
            write_json(folder / "level.json", level_record(
                folder,
                chain.codes,
                checks_ok,
                exit_code=None if interrupt is not None else code,
                interrupted_at=(chain.interrupted_at or "chain") if interrupt is not None else None,
                search_only=bool(args.search_only),
            ))
        except (Exception, KeyboardInterrupt) as error:  # noqa: BLE001 - recorded in the log
            chain.log("level_failed", {"error": type(error).__name__})
            if isinstance(error, KeyboardInterrupt) and interrupt is None:
                interrupt, chain.interrupted_at = error, "records"
        try:
            write_json(folder / USE_FILE, chain.use_record())
        except (Exception, KeyboardInterrupt) as error:  # noqa: BLE001 - recorded in the log
            chain.log("use_record_failed", {"error": type(error).__name__})
            if isinstance(error, KeyboardInterrupt) and interrupt is None:
                interrupt, chain.interrupted_at = error, "records"
        try:
            # the verdict again, from the final state (96.6, item 1): it stands in the end line
            # also where level.json could not be written, or an interrupt came after it
            where = (chain.interrupted_at or "chain") if interrupt is not None else None
            try:
                attempt = attempt_verdict(folder, None if interrupt is not None else code, where, bool(args.search_only))
            except Exception as error:  # noqa: BLE001 - recorded in the end line
                attempt = {"counts": None, "why": f"the verdict could not be made ({type(error).__name__})"}
            if interrupt is None:
                chain.log("end", {"exit": code, "attempt": attempt})
            else:
                chain.log("end", {"exit": None, "interrupted": where, "attempt": attempt})
        except KeyboardInterrupt as error:
            if interrupt is None:
                interrupt, chain.interrupted_at = error, "records"
    if interrupt is not None:
        try:
            line = chain.interrupt_line(code)
        except KeyboardInterrupt:  # a further Ctrl+C: the same request; the line without the folder's note (94.3, item 1)
            line = {"exit": None, "interrupted": chain.interrupted_at or "chain", "run_folder": str(folder)}
            if chain.interrupted_at in ("audit", "records"):
                line["exit_before"] = code
            if chain.hysys_left:
                line["note"] = HYSYS_LEFT_NOTE.strip()
                line["hysys_left"] = True
        try:
            text = json.dumps(line)
        except KeyboardInterrupt:  # once more, as the same request
            text = json.dumps(line)
        # print writes in C: a further Ctrl+C during it is raised only once the line is out
        print(text, flush=True)
        if type(interrupt) is KeyboardInterrupt:
            raise interrupt
        # exactly a KeyboardInterrupt: Python ends a process as an interrupted one only for that type
        raise KeyboardInterrupt(str(interrupt)) from interrupt
    last: dict[str, Any] = {"exit": code, "run_folder": str(folder)}
    if args.search_only and code != EXIT["done"]:  # whether a retry may follow (96.6, item 2)
        left = HYSYS_LEFT_NOTE if chain.hysys_left else ""
        last["note"] = left + chain.folder_note(stopped=stop_recorded(folder))
    print(json.dumps(last))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
