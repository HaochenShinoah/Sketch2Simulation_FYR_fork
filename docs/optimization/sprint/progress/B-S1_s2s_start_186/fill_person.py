"""B-S1, amendment 186, 186.3, item 5 (b): the person's scripts of the whole case, written from their
templates (the folder tpl beside this file) with their places filled. @@BUILD@@: the full commit that the
amendment naming the tag gives; @@C7@@: its first seven characters; @@AMEND@@: that amendment's number;
@@DEADLINE@@: the build's RECORD_DEADLINE_MIN; @@P11@@ and @@P16@@: the pinned SHA-256 of the two protected
cases. The last three are read from the build's own code by git show in the repository named. The fork's
table and effort are no place: 187.2, item 2 gives them, and the chain's template holds them. It refuses a
place left unfilled, a script that exists already, and a build whose RECORD_DEADLINE_MIN differs from the
--deadline-min that line A spells in the dry run's template. The bytes of each template are kept otherwise.
Each refusal ends with SystemExit and its text, never with assert, so that python -O skips no check (amendment 189,
189.2, item 4).
Usage: python -I fill_person.py <tpl folder> <out folder> <full commit> <amendment> <repository>"""
import pathlib
import re
import subprocess
import sys

NAMES = ("1_worktree", "2_chain", "3_lineA_dry", "4_lineA_start", "5_record_check", "6_lineA_resume")
LINE_A_DEADLINE = "1190"
PROTECTED = ("probe11_cs4_oracle.hsc", "probe16_cs4_oracle.hsc")
HEX64 = "[0-9a-f]{64}"


def git(repo, *args):
    out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=True)
    return out.stdout.decode("utf-8")


def main():
    tpl, out, build, amend, repo = sys.argv[1:6]
    tpl, out, repo = pathlib.Path(tpl), pathlib.Path(out), pathlib.Path(repo)
    if not re.fullmatch("[0-9a-f]{40}", build):
        raise SystemExit("the commit must be full: 40 hex characters")
    if not re.fullmatch("[0-9]{3}", amend):
        raise SystemExit("the amendment's number has three digits")
    if git(repo, "cat-file", "-t", build).strip() != "commit":
        raise SystemExit(build)
    rc = git(repo, "show", build + ":sketch2sim/optim/record_check.py")
    found = re.findall("(?m)^RECORD_DEADLINE_MIN = ([0-9]+)[.]0[ ]*$", rc)
    if len(found) != 1:
        raise SystemExit("RECORD_DEADLINE_MIN is not found once in the build's record_check.py")
    deadline = found[0]
    if deadline != LINE_A_DEADLINE:
        raise SystemExit(
            "the build's RECORD_DEADLINE_MIN " + deadline + " differs from line A's " + LINE_A_DEADLINE
            + " in the dry run's template: B-S1 asks the advising session"
        )
    rs = git(repo, "show", build + ":sketch2sim/optim/run_search.py")
    names = re.findall('(?m)^PROTECTED_NAMES: [^=]+= [(]"([^"]+)", "([^"]+)"[)]$', rs)
    if names != [PROTECTED]:
        raise SystemExit(str(names))
    pins = []
    for i in range(len(PROTECTED)):
        hit = re.findall('(?m)^    PROTECTED_NAMES.' + str(i) + '.: "(' + HEX64 + ')",$', rs)
        if len(hit) != 1:
            raise SystemExit(str((PROTECTED[i], hit)))
        pins.append(hit[0])
    dry = (tpl / "3_lineA_dry.tpl.ps1").read_bytes().decode("ascii")
    if dry.count("'--deadline-min', '" + LINE_A_DEADLINE + "')") != 1:
        raise SystemExit("line A's spelled --deadline-min")
    places = {
        "@@BUILD@@": build,
        "@@C7@@": build[:7],
        "@@AMEND@@": amend,
        "@@DEADLINE@@": deadline,
        "@@P11@@": pins[0],
        "@@P16@@": pins[1],
    }
    texts = {}
    for name in NAMES:
        dst = out / (name + ".ps1")
        if dst.exists():
            raise SystemExit(str(dst) + " exists already")
        text = (tpl / (name + ".tpl.ps1")).read_bytes().decode("ascii")
        for key, value in places.items():
            text = text.replace(key, value)
        if "@@" in text:
            raise SystemExit(str((name, text[max(0, text.index("@@") - 60): text.index("@@") + 60])))
        texts[dst] = text
    out.mkdir(parents=True, exist_ok=True)
    for dst, text in texts.items():
        dst.write_bytes(text.encode("ascii"))
    print(
        "filled", len(texts), "scripts in", str(out), "for", build, "(amendment " + amend
        + ", RECORD_DEADLINE_MIN " + deadline + ", the pins " + pins[0][:12] + " and " + pins[1][:12] + ")"
    )


if __name__ == "__main__":
    main()
