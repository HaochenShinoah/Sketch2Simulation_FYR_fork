the README given: 61be8ae3
== c1 the four copies stand, the README is that of 3942931a: written: exit 0, as meant; the README afterwards d946fa5d
   scripts of the person's folder running: 1_worktree.ps1 0, 2_chain.ps1 0, 3_lineA_dry.ps1 0, 4_lineA_start.ps1 0, 5_record_check.ps1 0, 6_lineA_resume.ps1 0, 3_lineA_dry_try2.ps1 0, 4_lineA_start_try2.ps1 0, 6_lineA_resume_try2.ps1 0, 5_record_check_try2.ps1 0; AspenHysys.exe: 0; python.exe processes in all: 2
   the four copies of the second try stand in the folder, each equal to its copy in 8d9237a5
   README.txt of 8d9237a5 copied at 14:28:48 UTC; SHA-256 d946 fa5d 2eec 94e1 89e0 6245 888b 3871 3742 fdf5 0cb9 7d22 8b43 196f 6deb a956; before: 61be 8ae3 23da 2774 4f51 786c 8bd4 96f9 c57f e24f b733 b235 10a8 42bb a4ef bf9b
== c2 the same folder again: refused, its README is no longer that of 3942931a: exit 1, as meant; the README afterwards d946fa5d
   REFUSED: the folder's README is not that of 3942931a
== c3 one byte of the README changed: refused: exit 1, as meant; the README afterwards b1c4a516
   REFUSED: the folder's README is not that of 3942931a
== c4 the count names a running copy of step 5: refused, nothing in the folder read: exit 1, as meant; the README afterwards 61be8ae3
   REFUSED: a script of the person's folder runs, or the listing found no python.exe; nothing in the folder was read: scripts of the person's folder running: 1_worktree.ps1 0, 2_chain.ps1 0, 3_lineA_dry.ps1 0, 4_lineA_start.ps1 0, 5_record_check.ps1 0, 6_lineA_resume.ps1 0, 3_lineA_dry_try2.ps1 0, 4_lineA_start_try2.ps1 1, 6_lineA_resume_try2.ps1 0, 5_record_check_try2.ps1 0; AspenHysys.exe: 0; python.exe processes in all: 2
== c5 the count names the first try's step 4 running: refused: exit 1, as meant; the README afterwards 61be8ae3
   REFUSED: a script of the person's folder runs, or the listing found no python.exe; nothing in the folder was read: scripts of the person's folder running: 1_worktree.ps1 0, 2_chain.ps1 0, 3_lineA_dry.ps1 1, 4_lineA_start.ps1 0, 5_record_check.ps1 0, 6_lineA_resume.ps1 0, 3_lineA_dry_try2.ps1 0, 4_lineA_start_try2.ps1 0, 6_lineA_resume_try2.ps1 0, 5_record_check_try2.ps1 0; AspenHysys.exe: 0; python.exe processes in all: 2
== c6 the count finds no python.exe: refused: exit 1, as meant; the README afterwards 61be8ae3
   REFUSED: a script of the person's folder runs, or the listing found no python.exe; nothing in the folder was read: scripts of the person's folder running: 1_worktree.ps1 0, 2_chain.ps1 0, 3_lineA_dry.ps1 0, 4_lineA_start.ps1 0, 5_record_check.ps1 0, 6_lineA_resume.ps1 0, 3_lineA_dry_try2.ps1 0, 4_lineA_start_try2.ps1 0, 6_lineA_resume_try2.ps1 0, 5_record_check_try2.ps1 0; AspenHysys.exe: 0; python.exe processes in all: 0
== c7 the count did not run: refused: exit 1, as meant; the README afterwards 61be8ae3
   REFUSED: the process count did not run: nothing here
== c8 a temporary file stands: refused: exit 1, as meant; the README afterwards 61be8ae3
   REFUSED: a temporary file stands
== c9 the copy of step 5b does not stand: refused: exit 1, as meant; the README afterwards 61be8ae3
   REFUSED: 6_lineA_resume_try2.ps1 does not stand in the folder; make_try2.py apply comes first
== c10 the copy of step 5 differs by one byte: refused: exit 1, as meant; the README afterwards 61be8ae3
   REFUSED: 4_lineA_start_try2.ps1 in the folder differs from its copy in 8d9237a5
== c11 a test path outside the temporary folder: refused before anything: exit 1, as meant; the README afterwards none
   REFUSED: a test path must lie in the temporary folder, outside the person's folder
== c12 the commit given by 8 hex digits: refused: exit 1, as meant; the README afterwards 61be8ae3
   REFUSED: the commit must be given by its 40 hex digits
== c13 an older commit, whose README is not the pinned one: refused: exit 1, as meant; the README afterwards 61be8ae3
   REFUSED: the commit's README is not the one pinned here (3e49 3ef5 649e 0988 9c7e 58fd a8dc e750 a92b ad6e 0fc1 e033 d4b3 6a06 ba64 eab1)
== c14 a test path in a sibling of the temporary folder whose name begins as its name: refused before anything: exit 1, as meant; the README afterwards none
   REFUSED: a test path must lie in the temporary folder, outside the person's folder
afterwards: c8 holds 6 files, c9 4, c10 5
14 cases, 0 not as meant
