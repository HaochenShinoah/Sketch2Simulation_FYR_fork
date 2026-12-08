# PROPOSAL: the version to upload to GitHub

Tuesday 8 December 2026. For Haochen's decision.

STATE at about 06:00 UTC of that day. The sections 1 to 5 were written before his word, and they stand as they were. At about 04:43 UTC he answered my question "May a build session prepare the branch release tonight by my recommendations?" with "Yes, prepare it". Since then a build session prepares the branch `release` of the private repository (amendment 245). Nothing is uploaded, and nothing is merged. Section 6 says where the order differs from this page.

Written by the advising session (amendment 234, 234.6, item 4). Five readers held the build head `1ccfea7f` and the plan head against one question: what does a stranger, and what does a strong reviewer, find in the repository as it would be uploaded? Their names in this page: stranger, prefed, docs, audits, history. Piece 9 came after the round (head `b7fbab26`); it changes shown words alone. What I checked myself is marked "checked"; the rest is the readers' finding at the place that they name.

## 1. In short

1. Upload ONE new first commit, not the old history. The old history keeps lines with values printed on test drawings; they were taken out of the working files on 1 and 2 December, and a public history cannot be taken back.
2. The tree of that commit is made on a branch `release` of the present (private) repository, so that the public commit has the same tree as one private commit.
3. A stranger must be able to run after a plain clone. Today he cannot: every HYSYS stage needs a file that git does not hold. I recommend to commit that file for this upload, with a plain label.
4. Upload a middle set of documents: what the code and the tests read, what a user needs, and three new short pages. The progress notes, the start pages and the amendments stay in the private repository.
5. The first page (the top `README.md`) is rewritten: today it shows the layer as unfinished, at milestone M1, and names neither the workbook form nor the results page.
6. You decide five things (section 2). Then a build session needs about half a day, the full suite needs a machine without a run, and two steps are yours alone (section 3, steps 5 and 6).

## 2. Your five decisions

### D1. The history: one new first commit (my recommendation), or the whole history

The facts.

1. The branch has about 3,500 commits: 15 of the upstream project, 17 that adapt the fork, and the rest of the optimization layer (history).
2. The whole history would publish three things. (a) Old lines that were redacted: `FACTS.md` as first committed held a reader's notes "with values printed on test drawings", and `PLAN.md` held the unit lists of two tests; both pages say that the git history keeps the old lines, and `FREEZE.md` records it under Disclosures (checked in `FACTS.md` and `PLAN.md` at the plan head). (b) A private mail address on about 3,470 commits. (c) About 3,500 commit messages, of which about 250 quote your words.
3. A rewrite of the history changes every commit id, also `9f6b2e6e`, which the seven run records cite. So a cleaned old history is no third way.

My recommendation: ONE NEW FIRST COMMIT, made from the git objects of the final commit (`git archive`), with a noreply address of GitHub. The present repository stays private and is the archive. A short page (section 3, step 3 (d)) says where the code comes from: the upstream project and the fork point `764b0dc9`; the commit of the seven runs, `9f6b2e6e`; the dates that a reviewer will ask for; and that the full history and the design log are shown to an examiner on request.

What it costs: the seven run records name a commit that the public repository does not hold. The public proof is then that page, the archive, and the final run from the fresh clone.

The other way: the whole history of one branch. It keeps the proof of the order in git itself (the freeze page from 1 December, the test folders added once on 7 December and never changed). It publishes (a), (b) and (c). I advise against it because of (a).

### D2. The protected file `probe16_cs4_oracle.hsc`: commit it (my recommendation for this upload), or change the gate

The facts.

1. Every HYSYS stage of every case refuses without this file: the run script, the launcher's gate and the spec loop (checked: the experiment sessions of this night had to copy it by hand before a dry run passed). Git does not hold it; the case README says "from the authors". A stranger cannot run one case (stranger, prefed, docs, audits: each names it as the first blocker).
2. No stage reads the file. The gate hashes it before and after a run, so that no run can change the two HYSYS cases of the development bench. The other of the two, `probe11_cs4_oracle.hsc`, is in git already.

The three ways. (a) Commit the file. No code changes. The data page says in one line what it is: a HYSYS case of the development bench, which the gate hashes and no stage reads. (b) Change the gate and the run script, so that a clone without the file runs: four or five files of tested code and their tests, checked by the full suite and by the final run. (c) Say that only the authors can run.

My recommendation: (a) for this upload, and (b) after the paper. (c) breaks "clone and run". (b) touches the guard that the seven runs tested, two days before the paper. (a) adds a second file of a kind that the repository already holds.

What a strong reviewer may ask with (a): "two solved HYSYS cases of cs4 lie in the repository, and cs4 is one of the shown cases." The answer is the data page and the audit that every run writes (`audit_no_cs4`: no stage reads a bench file). Whether that answer is enough is your call; if it is not, take (b).

### D3. The documents: a middle set (my recommendation)

The facts (docs). `docs/` holds about 826 files and 35 MB at the plan head. About 612 files and 24 MB are progress notes with copies of runs. Between 15 and 21 files hold a Windows user-folder path; none of them is code, a test or a README. The notes name machines, accounts and sessions; the amendments quote your words.

The code and the tests open these, so they must go up unchanged in their parsed parts: `STRUCTURE.md` (section 10, read on every run), `RULES.md` (section 5), `FREEZE.md`, `MANIFEST_SCHEMAS.md`, `HYSYS_COM_OPTIMIZATION_FACTS.md`, `dev_cases/`, `oracle2/`, and `setup/requirements_machine_A.txt` (the install line of the case README).

My recommendation, THE MIDDLE SET: those files; `USER_SHEET.md` and `ANSWERS_FORMAT.md` (what a case sheet may hold and never holds); `PARTS.md`; the two case READMEs; guide 19 on reading a run, rewritten for a stranger; and the three new pages of section 3. NOT uploaded: `progress/`, `startup/`, `briefs/` with the amendments, `START_PROMPTS.md`, `setup/MACHINE_SETUP.md`, the archives of the old plans and the log of the auto mode. They stay in the private repository.

What it costs: about 1,870 comment lines of the code cite "amendment N". One sentence of the README says that this is the project's design log, kept by the authors and shown on request.

The other ways: everything (it publishes the private paths, the start pages and the working talk), or the needed files alone (a reviewer then finds no account of the design).

### D4. The check on GitHub and its badge

The facts (stranger, audits; neither ran it). The workflow installs on Ubuntu with Python 3.12 and without scipy, and one test imports scipy at its top, so the tests job very likely stops at collection. Its format check uses 88 columns, and the code has longer lines. A red badge would stand on the first page.

My recommendation: for this upload keep the lint job alone if `ruff check` passes on the final tree; if it does not, remove the workflow and the badge. A tests job on Windows with the pinned set comes after the paper.

### D5. The name of the branch, and the tags

The facts (audits, docs, history). `record_check` accepts a run of record only if its commit lies on `origin/sprint/dec7`. `run_case.py` falls back to `origin/sprint/dec7` for `STRUCTURE.md`. The tag `test-freeze` is read by `start_test` and by `record_check`, not by the run script of the case studies.

My recommendation: push the one commit under two names, `main` and `sprint/dec7`. No code changes, and the record check of the final run works in a fresh clone. No tags: they belong to the old history.

## 3. Before the upload, in this order

1. YOUR FIVE DECISIONS (section 2).
2. A branch `release` in the present repository, from the build head with the plan's documents merged in (the merge is clean: no file changed on both sides; docs, audits, history). Everything below happens on it. Its last commit IS the public tree.
3. ON THAT BRANCH, by a build session with an order of its own (the pages under `docs/optimization/sprint/` are mine to write):
   (a) The top `README.md` as the entry page: what the layer is; the two forms of a case (JSON files, one workbook); clone, install, key, HYSYS, run, the results page; what a case may hold (the scope); how long a run takes and what it costs; links to the two case READMEs. ONE install recipe with Python 3.13 (today the README's own recipe lacks what a run needs). The old run history of the layer moves out of the first page.
   (b) The two case READMEs: what `answers.json`, `source.json` and `drawing.json` are, and what no stage ever sees (`source.json` holds the publication's printed results for comparison; the chain refuses to pass it to a stage, and the prompt audit checks every prompt). A contact in the place of "tell the authors". The internal words out.
   (c) A new page on the data: every group of data files sorted and named: the case inputs; the development cases and their oracles; the bench files that the chain never reads (`STRUCTURE.md`, section 10); the probe records; the fixtures of the tests; the handbook tables with their sources.
   (d) A new page on the origin: the upstream project and the fork point; the commit of the seven runs; the three times of 7 December that a reviewer will see (the test folders 04:06, one general change of the layer 06:18, the build of the runs 06:52) with the reason of that change; which fixes followed which test runs, said plainly; how the test sets were kept from the build sessions.
   (e) `STRUCTURE.md`: rows for the case-study scripts, the converter and the results page; one dated line under the stale paragraph of section 10. Its first table and the sentences that the run parses do not change.
   (f) The audit gap for the two new packages: a token test for `case_sheet`, as `results_page` has one. The audited tool itself does not change.
   (g) The block list of the web gets the new repository's address, so that an agent with web search cannot read the published test folders.
   (h) The links and the badge of the README, the description in `pyproject.toml`, and a copyright line for the layer's authors in `LICENSE` beside the upstream's.
   (i) The documents that do not go up are removed (D3). Then a search for a user-folder path finds nothing in the tree.
   (j) The lint by D4.
4. THE FULL SUITE on the release tree (RULES.md, section 6). It needs a machine with no run at that time; all three machines run experiments until your word.
5. YOUR STEP: the audit of forbidden values over the whole release tree, with the custodian's list: `tools/paper/audit_forbidden.py` in its `--ref` mode with `--exclude 'Test[1-6]'`. Never `Test*`: on Windows it also skips `tests/`. I never see the list.
6. YOUR WORD, THEN THE UPLOAD, from git objects alone: `git archive` of the release commit into a new folder; one commit there with a noreply address; push it as `main` and as `sprint/dec7` to the new repository. Never from the working checkout: it holds files that git does not track.
7. A FRESH CLONE by the README alone: the print-only start, then the start that stops after the checks, then the one full run.

## 4. Later, after the paper

The gate without the protected file (D2 (b)). A tests job on Windows. An example of the key file. A guide for a new case in the JSON form. A neutral name for the pinned requirements file. The package data for an install that is not editable. The comments that explain a general rule by cs4, and "ask Haochen" in two refusal texts. The last rows of `PARTS.md`. The README's old text on the optimizer and the docstring of the engine's package (236.7, item 2). The small points on piece 9 (244.6). The rows for the new package in the tool of the no-cs4 audit (234.6, item 2).

## 5. What I need from you

Five answers, D1 to D5; "yes to all" is one of them. With them I write the order for the build session, and the pages (c), (d) and (e) of step 3.

## 6. After his yes: where the order differs from this page, and what its readers found

Haochen's word of about 04:43 UTC ("Yes, prepare it") covers a branch `release` in the private repository, for his review. The order for the build session REL-S1 is amendment 245. Three readers held the order against the tree, and REL-S1 gave a list of its own (19 points). This section says where the order does a thing in another way than the sections 1 to 5 say, and what was found for his eye. Each point is a working assumption until his review.

1. NO MERGE COMMIT (section 3, step 2 said "with the plan's documents merged in"). `release` is cut from the build head `b7fbab26`, and five pages of the plan are taken file by file from one plan commit. For the pages that stay, the tree is the one that a merge would give (245.2, item 2).
2. THE DOCUMENTS (D3). The list of what stays was too short here. Five more pages stay: `ACCEPTANCE.md`, `BASE_FOLDER.md`, `KNOWLEDGE_FLOW.md`, `PROMPT_READING.md` and `A-S2_hand_check.md`; and two that this page did not name: `docs/HYSYS_COM_FACTS.md` and `docs/optimization/REFERENCE_LIST.md`. In all 45 files stay under `docs/`. What goes is removed in four commits, and one `git revert` brings a group back: group 1 is the list "NOT uploaded" of D3 (668 files); group 2 is the pages that steered the build (`PLAN.md`, `TIMELINE.md`, `REHEARSALS.md`, `FACTS.md` and one list of hashes); group 3 is the side pages of the plan before the sprint, with the desk checks (105 files); group 4 is the plan page of before the sprint, `AGENT_STRUCTURE_PLAN.md`, with its figure. D3 did not name the groups 2, 3 and 4.
3. D3 COSTS MORE than its one line says (245.4, item 6). The settings workbooks give "plan section N" as the source of their defaults in about 130 cells each; one module writes the plan's name into a run's output; the pages that stay cite pages that go (`STRUCTURE.md` on 42 lines, `PARTS.md` on 59); and the figure of group 4 is the only figure of the agent structure.
4. THE FIRST PAGE (section 3, step 3 (a)). It says nothing on how long a run takes or what it costs, until he gives that sentence: no session may read the runs of record. The Python badge is out (`pyproject.toml` says 3.10 and later; the one recipe needs Python 3.13). The title line and the old address wait for the name of the new repository.
5. WHAT IS NOT IN THE ORDER. The steps 3 (c), (d) and (e) and the guide to reading a run are mine, and come to the branch later. Step 3 (g) (the block list of the web) and step 3 (h) (`pyproject.toml`, `LICENSE`) wait for him.
6. MACHINE A. REL-S1 runs a few named tests beside the experiment (245.5). The full suite on the tree of `release` waits for a machine without a run (section 3, step 4).
7. D1 AND D3 GET ONE MORE FACT. Section 3, step 3 (i) said that after the removals a search for a user-folder path finds nothing. That is not so: nine probe scripts under `tools/hysys_probes/` hold paths into the user folder of his Windows account. They are frozen records (RULES.md, section 3, rule 8), and no session changes them without his word.
8. MORE FOR HIS EYE, which no step of the order mends (245.7, item 4). `RULES.md` goes up word for word, because one test reads its section 5: it names the sessions, the accounts and the machines. `FREEZE.md` goes up as it is, and no session searched it. `RULES.md` names eight tests, and the tree holds six test folders: the page on the origin must say how the two sets of names meet. The drawings of the test cases come from publications, five more images have no stated source, and the handbook tables of the agents carry text and numbers from design handbooks: whether each may be published is his judgement. Both HYSYS cases of cs4 then lie in the tree, and the first page names both.
9. HOW HE LOOKS AT THE BRANCH. With `git show` and `git diff` on `origin/release`, or in a new worktree folder. Never by a switch of the main checkout or of his clean clone to `release`: when such a folder leaves `release` again, git deletes the protected file there, and every HYSYS stage of that machine needs it.
