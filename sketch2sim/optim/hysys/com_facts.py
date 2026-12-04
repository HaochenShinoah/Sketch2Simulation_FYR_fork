"""The registry of HYSYS COM members (``hysys_com_facts.json``; plan section 8, the M1 cell).

The machine-readable form of what ``docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md``
records member by member: each entry names an object kind, a member, an access
(``get``, ``put`` or ``call``), its status (``verified``: executed live with the stated
result; ``negative``: executed and failed, or accepted with no effect; ``tlb``: in the
type library only), the condition under which the result holds, a short result, the
probes and the sections of the facts file. It is written for the validator, which is to
import it so that a handle of a manifest or of ``variables.json`` that names a member
no probe has verified is found before HYSYS runs; the validator is not built yet, and
no module of the layer imports this one so far. The facts file holds a section
rendered from it (:func:`render_markdown`) between the markers :data:`BEGIN` and
:data:`END`, which must already be there: ``python -m sketch2sim.optim.hysys.com_facts
render --facts PATH`` rewrites the section of the facts file ``PATH``, ``render --facts
PATH --check`` reports whether it is current, and a test checks that the two agree. The
module names no path of the facts file, a bench file (``STRUCTURE.md`` section 10;
P-S1's count, amendment 28, 28.2): the command's caller names it.

The registry records what the probes did on HYSYS V11 (build 110395) on this laptop; a
member verified there is not thereby verified on another version.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

REGISTRY_PATH = Path(__file__).with_name("hysys_com_facts.json")
STATUSES = ("verified", "negative", "tlb")
ACCESSES = ("get", "put", "call")
BEGIN = "<!-- BEGIN generated from sketch2sim/optim/hysys/hysys_com_facts.json; do not edit by hand -->"
END = "<!-- END generated from sketch2sim/optim/hysys/hysys_com_facts.json -->"
# matched with fullmatch: a "$" would also accept a probe with a trailing line end
_PROBE = re.compile(r"P(?:[1-9]|[1-9][0-9])|R[23456]|E1|TLB")
# a line end as CommonMark and universal newlines read it: CRLF, CR or LF
_LINE_END = re.compile(r"\r\n?|\n")
_ENTRY_KEYS = {
    "id",
    "object",
    "member",
    "access",
    "status",
    "condition",
    "result",
    "probes",
    "sections",
}


class RegistryError(ValueError):
    """The registry file breaks its own rules (the message lists every problem), or a
    facts file has no generated block to write the rendering into."""


class UnverifiedMember(LookupError):
    """A handle names a member that no probe verified for that kind of object."""


@dataclass(frozen=True)
class Member:
    id: str
    object: str
    member: str
    access: str
    status: str
    condition: str
    result: str
    probes: tuple[str, ...]
    sections: tuple[int, ...]


@dataclass(frozen=True)
class Registry:
    hysys: str
    members: tuple[Member, ...]

    def find(
        self, object_kind: str, member: str, access: str | None = None
    ) -> list[Member]:
        return [
            m
            for m in self.members
            if m.object == object_kind
            and m.member == member
            and (access is None or m.access == access)
        ]

    def is_verified(self, object_kind: str, member: str, access: str) -> bool:
        return any(
            m.status == "verified" for m in self.find(object_kind, member, access)
        )

    def require_verified(
        self, object_kind: str, member: str, access: str
    ) -> list[Member]:
        """The verified entries of that member; raises :class:`UnverifiedMember` (naming any
        negative or type-library entry) when there is none."""
        found = self.find(object_kind, member, access)
        verified = [m for m in found if m.status == "verified"]
        if verified:
            return verified
        others = "; ".join(f"{m.status}: {m.result}" for m in found) or "not recorded"
        raise UnverifiedMember(
            f"{object_kind}.{member} ({access}) is not verified: {others}"
        )

    def check(self, uses: Iterable[tuple[str, str, str]]) -> list[str]:
        """The problems of a list of (object kind, member, access) uses: one line for each
        use that no verified entry covers (what a validator reports)."""
        problems = []
        for object_kind, member, access in uses:
            try:
                self.require_verified(object_kind, member, access)
            except UnverifiedMember as error:
                problems.append(str(error))
        return problems

    @property
    def kinds(self) -> tuple[str, ...]:
        return tuple(sorted({m.object for m in self.members}))


def _validate(data: object) -> list[str]:
    problems = []
    if not isinstance(data, dict) or set(data) != {"hysys", "members"}:
        return ["the registry is an object with exactly the keys 'hysys' and 'members'"]
    if not isinstance(data["hysys"], str) or not data["hysys"]:
        problems.append("'hysys' names the HYSYS version the entries were verified on")
    members = data["members"]
    if not isinstance(members, list) or not members:
        return problems + ["'members' is a non-empty list"]
    seen = set()
    for i, entry in enumerate(members):
        where = f"members[{i}]"
        if not isinstance(entry, dict) or set(entry) != _ENTRY_KEYS:
            problems.append(
                f"{where}: an entry has exactly the keys {sorted(_ENTRY_KEYS)}"
            )
            continue
        where = f"{where} ({entry['id']!r})"
        for key in ("id", "object", "member", "access", "status", "result"):
            if not isinstance(entry[key], str) or not entry[key].strip():
                problems.append(f"{where}: {key} is a non-empty string")
        if not isinstance(entry["condition"], str):
            problems.append(f"{where}: condition is a string ('' when there is none)")
        if entry["access"] not in ACCESSES:
            problems.append(f"{where}: access is one of {ACCESSES}")
        if entry["status"] not in STATUSES:
            problems.append(f"{where}: status is one of {STATUSES}")
        probes = entry["probes"]
        if not (
            isinstance(probes, list)
            and probes
            and all(isinstance(p, str) and _PROBE.fullmatch(p) for p in probes)
        ):
            problems.append(
                f"{where}: probes is a non-empty list of P1 ... P99, R2, R3, R4, R5, R6, E1 or TLB"
            )
        elif entry["status"] == "tlb" and probes != ["TLB"] and "TLB" not in probes:
            problems.append(f"{where}: a tlb entry cites the type library (TLB)")
        sections = entry["sections"]
        if not (
            isinstance(sections, list)
            and sections
            and all(
                isinstance(s, int) and not isinstance(s, bool) and 1 <= s <= 60
                for s in sections
            )
        ):
            problems.append(f"{where}: sections is a non-empty list of section numbers")
        if isinstance(entry["id"], str):  # a list or object id is reported above
            if entry["id"] in seen:
                problems.append(f"{where}: duplicate id")
            seen.add(entry["id"])
    return problems


def load_registry(path: str | Path = REGISTRY_PATH) -> Registry:
    """Read and check the registry; raises :class:`RegistryError` listing every problem."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    problems = _validate(data)
    if problems:
        raise RegistryError("\n".join(problems))
    members = tuple(
        Member(
            id=e["id"],
            object=e["object"],
            member=e["member"],
            access=e["access"],
            status=e["status"],
            condition=e["condition"],
            result=e["result"],
            probes=tuple(e["probes"]),
            sections=tuple(e["sections"]),
        )
        for e in data["members"]
    )
    return Registry(hysys=data["hysys"], members=members)


def _cell(text: str) -> str:
    """A table cell: each ``|`` escaped and each line end (CRLF, CR or LF) folded to a
    space, so that the row stays one line in Markdown and in the text that ``render
    --check`` reads back."""
    return _LINE_END.sub(" ", text).replace("|", "\\|").strip()


def render_markdown(registry: Registry) -> str:
    """The generated block of the facts file: one table per object kind."""
    counts = {s: sum(1 for m in registry.members if m.status == s) for s in STATUSES}
    lines = [
        BEGIN,
        "",
        f"{len(registry.members)} entries on {registry.hysys}: {counts['verified']} verified, "
        f"{counts['negative']} negative, {counts['tlb']} from the type library only. "
        "Statuses as in the legend at the top of this file; the sections are those of this file.",
    ]
    for kind in registry.kinds:
        lines += [
            "",
            f"**{kind}**",
            "",
            "| member | access | status | condition | result | probes | sections |",
            "|---|---|---|---|---|---|---|",
        ]
        for m in sorted(
            (m for m in registry.members if m.object == kind),
            key=lambda m: (
                m.member,
                ACCESSES.index(m.access),
                STATUSES.index(m.status),
                m.id,
            ),
        ):
            lines.append(
                f"| `{_cell(m.member)}` | {m.access} | {m.status} | {_cell(m.condition) or '-'} | "
                f"{_cell(m.result)} | {', '.join(m.probes)} | {', '.join(map(str, m.sections))} |"
            )
    lines += ["", END]
    return "\n".join(lines)


def rendered_block(text: str) -> str | None:
    """The generated block of a facts-file text (line ends as LF), from the first BEGIN
    marker to the first END marker after it, or None if it has none (no BEGIN marker,
    or no END marker after it)."""
    text = text.replace("\r\n", "\n")
    start = text.find(BEGIN)
    end = text.find(END, start) if start >= 0 else -1
    if end < 0:
        return None
    return text[start : end + len(END)]


def write_into_facts_file(registry: Registry, path: str | Path) -> bool:
    """Replace the generated block of the facts file by a fresh rendering, keeping the
    file's line ends; returns whether the file changed. The block must exist."""
    raw = Path(path).read_bytes().decode("utf-8")
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")
    old = rendered_block(text)
    if old is None:
        raise RegistryError(f"{path} has no generated block ({BEGIN!r} ... {END!r})")
    new_text = text.replace(old, render_markdown(registry), 1)
    if new_text == text:
        return False
    out = new_text.replace("\n", "\r\n") if crlf else new_text
    Path(path).write_bytes(out.encode("utf-8"))
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m sketch2sim.optim.hysys.com_facts")
    sub = parser.add_subparsers(dest="command", required=True)
    render = sub.add_parser("render", help="write the registry into the facts file")
    render.add_argument(
        "--facts",
        required=True,
        help="the facts file whose generated block is written or checked",
    )
    render.add_argument(
        "--check", action="store_true", help="only report whether it is current"
    )
    args = parser.parse_args(argv)
    registry = load_registry()
    if args.check:
        block = rendered_block(Path(args.facts).read_text(encoding="utf-8"))
        current = block == render_markdown(registry)
        print("current" if current else "stale: run render")
        return 0 if current else 1
    changed = write_into_facts_file(registry, args.facts)
    print("written" if changed else "unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
