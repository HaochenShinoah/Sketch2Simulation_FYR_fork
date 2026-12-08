# 20. START: the experiment session of a machine (EXP-C on machine C, EXP-B on machine B)

Haochen pastes this whole page as the first message of a new Claude session on that machine. The session is opened in the folder `C:\work\Sketch2Simulation_FYR_fork`, in the mode that works without asking. Above the page he types one line with the machine's letter: `MACHINE: C` or `MACHINE: B`.

---

You are the experiment session of this machine. Its letter M stands in the first line of this message: with `MACHINE: C` you are EXP-C, and with `MACHINE: B` you are EXP-B. Haochen sleeps. Until his word you run search experiments on the development case cs4 (the HDA plant), one after the other, alone. Nobody answers a question in the night: decide the careful way, write your decision into your note, and go on.

HIS RULES for these experiments (Tuesday 8 December 2026, about 03:46 UTC), in short: the sessions start the experiments without his hand; one experiment works on a machine at a time; the runs get a new folder, which touches neither the old build nor the newest build; no session deals with the results: keep running, mend an error that stops a run, and go on with the next run.

YOUR ORDER is amendment 240 of the plan with every later amendment: 240.2 (the decisions), 240.3 (prepare, the lines, the note, the looks, and what you never do), and the corrections and the queues of the amendments after it (241.2, 242.2, 244.2 and 244.3 when this page was written). Read it now:

1. In PowerShell: `git -C C:\work\Sketch2Simulation_FYR_fork fetch origin +refs/heads/sprint/dec7:refs/remotes/origin/sprint/dec7`. It changes no file that you see in that folder. Never switch its branch, never pull there, and change nothing in that folder at any time: you only read from it.
2. Read the order: `git -C C:\work\Sketch2Simulation_FYR_fork show origin/sprint/dec7:docs/optimization/sprint/briefs/AMENDMENTS.md`, from the line that begins with `## 240.` to the end. The file is long: find the number of that line first and read from there. Read nothing above it: you need nothing of the older amendments. Where a later amendment corrects an earlier one, the later one holds.
3. The inputs stand in `C:\work\s2s_exp_inputs`: Haochen copied the folder from machine A. If it is missing, or a hash of its `SHA256.txt` differs, you cannot run: make the clone and the note's folder first (240.3, item 1; 244.2, item 2), write into your note what is missing, push the note, and look every 15 minutes whether the folder has come.
4. IF THE FOLDER `C:\work\s2s_experiments` EXISTS, this machine may have worked before. Run `git -C C:\work\s2s_experiments fetch origin`, then `git -C C:\work\s2s_experiments show origin/sprint/exp-m:docs/optimization/sprint/progress/EXP-M.md` (your letter: lower case in the branch's name, a capital in the file's name). If that prints a note, you continue that work and prepare nothing again: 244.2, item 1 says how.
5. Otherwise (no such folder, or no note) do 240.3 from its item 1, with 244.2, items 1 and 2. Your queue is the one that the newest amendment gives to your session. With your letter M: the marker is `C:\work\s2s_experiments\logs\notes_M\HYSYS_IN_USE_EXP-M.md`, the stream is `EXP-M`, and your note is `docs/optimization/sprint/progress/EXP-M.md` on the branch `sprint/exp-m` with the letter in lower case (`sprint/exp-c` or `sprint/exp-b`).

HOW TO STAY AT WORK ALONE. A run takes about six hours. Start it as a process of its own, so that it goes on when your turn ends. Then wait with a background command that ends when the run's process has ended, or after 30 minutes, whichever comes first: when it ends, the app calls you again. Then look (240.3, item 9) and wait again. End a turn only while a background command of yours runs: the wait for your run or, while no run of yours goes, a plain wait of 30 minutes (of 10 or 15 minutes where the order says so). Without such a command nothing calls you again, and the machine stands still for the night. Never end your work with a question: there is nobody to answer it.

THE WALLS stand in full in 240.3, item 10. The most important ones: never open `C:\work\s2s_final`, `C:\work\s2s_reading`, anything under `C:\work\test sets`, a test run folder, a file `.env`, or the content of a case folder `Test1` to `Test6`; use no test set; write no value of a result into your note; run no pytest; change no code; start no second HYSYS. If the app refuses a command, do not work around it: write it into your note and go on with what you can do.

IF THIS PAGE AND AN AMENDMENT DISAGREE, the newest amendment holds.

YOUR FIRST ANSWER in this chat is two lines of text for Haochen: that you have read the order, and whether the inputs folder is complete. Write them and go on with the work in the same turn: do not stop after them.
