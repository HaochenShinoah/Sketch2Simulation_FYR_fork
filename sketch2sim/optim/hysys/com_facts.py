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
_PROBE = re.compile(r"P(?:[1-9]|[1-9][0-9])|R[23456]|E1|TLB")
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
    pass


class UnverifiedMember(LookupError):
    pass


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
        found = self.find(object_kind, member, access)
        verified = [m for m in found if m.status == "verified"]
        if verified:
            return verified
        others = "; ".join(f"{m.status}: {m.result}" for m in found) or "not recorded"
        raise UnverifiedMember(
            f"{object_kind}.{member} ({access}) is not verified: {others}"
        )

    def check(self, uses: Iterable[tuple[str, str, str]]) -> list[str]:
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
        if isinstance(entry["id"], str):
            if entry["id"] in seen:
                problems.append(f"{where}: duplicate id")
            seen.add(entry["id"])
    return problems


def load_registry(path: str | Path = REGISTRY_PATH) -> Registry:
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
    return _LINE_END.sub(" ", text).replace("|", "\\|").strip()


def render_markdown(registry: Registry) -> str:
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
    text = text.replace("\r\n", "\n")
    start = text.find(BEGIN)
    end = text.find(END, start) if start >= 0 else -1
    if end < 0:
        return None
    return text[start : end + len(END)]


def write_into_facts_file(registry: Registry, path: str | Path) -> bool:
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
