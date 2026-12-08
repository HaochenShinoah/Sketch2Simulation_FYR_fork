"""The sections of ``report.md`` that the results page copies, as HTML.

``report.md`` is written by ``chain_report``: its cells hold ``<``, ``>`` and ``&`` as HTML
entities and the characters of markdown behind a backslash (``chain_report._cell``). This
module reads the forms that ``report.md`` uses: headings, paragraphs, tables, bullet lists,
code spans, links and bold. Outside code spans it takes back what the escape of ``_cell``
wrote, once (:func:`unescape_cell`: the three references ``&lt;``, ``&gt;`` and ``&amp;`` and
no other), and escapes the text once. A link is kept only where its target is one that
:func:`kept_target` keeps (letters, digits, ``_``, ``-``, ``.`` and ``/`` alone, no part ``..``,
no leading ``/``) and a relative path leads from the page to the search folder; it then points
there from the page, its ``href`` escaped once with quotes. Every other link shows its label
alone: no ``href``, and no text of its target. The module imports the standard library alone.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable, Sequence

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
ESCAPED = re.compile(r"\\([\\`*_{}\[\]()#+\-.!|>~])")
LINK = re.compile(r"\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)")
"""A link: its label and its target, which may hold one level of balanced parentheses."""
TARGET = re.compile(r"[A-Za-z0-9_./-]+")
"""The characters of a target that is kept: ASCII letters and digits, ``_``, ``-``, ``.`` and ``/``."""
CELL_REFERENCES = (("&lt;", "<"), ("&gt;", ">"), ("&amp;", "&"))
"""The three references that the escape of ``chain_report._cell`` writes, in the order in which
they are taken back: ``&amp;`` last, so that each is taken back once."""
BULLET = re.compile(r"^\s*-\s+")
MARKS = ("\x00", "\x01")
"""The marks of :func:`md_inline`: a kept escape and a code span."""
KEPT = re.compile("\x00(\\d+)\x00")
CODE = re.compile("\x01(\\d+)\x01")


def unescape_cell(text: str) -> str:
    """``text`` with the escape of ``chain_report._cell`` taken back once: ``&lt;``, ``&gt;`` and
    ``&amp;``, in this order, and no other reference (no name without a semicolon, no number)."""
    for reference, char in CELL_REFERENCES:
        text = text.replace(reference, char)
    return text


def kept_target(target: str) -> bool:
    """Whether a link's raw target is kept: it holds ASCII letters and digits, ``_``, ``-``, ``.``
    and ``/`` alone, has no part ``..`` and does not begin with ``/``. So a target with a scheme,
    a drive, a backslash, a ``#``, a ``%``, a query, a quote, angle brackets or a mark of
    :data:`MARKS` (a code span or an escape) is never kept, and no kept link leads out of the
    search folder."""
    return TARGET.fullmatch(target) is not None and not target.startswith("/") and ".." not in target.split("/")


def md_inline(text: str, link_base: str | None = "") -> str:
    """The inline markdown that report.md uses: escapes, code, links, bold. The two marks of
    :data:`MARKS` are removed from the text first, so that each mark below is one of this
    function. Outside code spans the escape of ``chain_report._cell`` is then taken back once
    (:func:`unescape_cell`) and the text is escaped once; a code span stays as it is. A link is
    kept where ``link_base`` is not None (a relative path leads from the page to the search
    folder) and :func:`kept_target` keeps its raw target, the matched target with the escape of
    the text taken back once: it points to ``link_base`` and the target, its ``href`` escaped
    once with quotes. Every other link shows its label alone."""
    kept: list[str] = []
    codes: list[str] = []

    def keep(match: re.Match[str]) -> str:
        kept.append(match.group(1))
        return f"\x00{len(kept) - 1}\x00"

    def code(match: re.Match[str]) -> str:
        codes.append(match.group(1))
        return f"\x01{len(codes) - 1}\x01"

    def link(match: re.Match[str]) -> str:
        label, target = match.group(1), unescape_cell(match.group(2))
        if link_base is None or not kept_target(target):
            return label  # not kept: the label alone, no href and no text of the target
        return f'<a href="{html.escape(link_base + target, quote=True)}">{label}</a>'

    for mark in MARKS:
        text = text.replace(mark, "")
    text = ESCAPED.sub(keep, text)
    text = re.sub(r"`([^`]+)`", code, text)
    text = html.escape(unescape_cell(text), quote=False)
    text = LINK.sub(link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = CODE.sub(lambda m: "<code>" + html.escape(codes[int(m.group(1))]) + "</code>", text)
    return KEPT.sub(lambda m: html.escape(kept[int(m.group(1))]), text)


def md_cells(row: str) -> list[str]:
    body = row.strip()
    body = body[1:] if body.startswith("|") else body
    body = body[:-1] if body.endswith("|") and not body.endswith("\\|") else body
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", body)]


def md_table(block: Sequence[str], link_base: str | None) -> str:
    rows = [md_cells(row) for row in block]
    head, body = rows[0], rows[1:]
    if body and all(re.fullmatch(r":?-{3,}:?", cell) for cell in body[0]):
        body = body[1:]
    th = "".join(f"<th>{md_inline(c, link_base)}</th>" for c in head)
    tr = "".join("<tr>" + "".join(f"<td>{md_inline(c, link_base)}</td>" for c in row) + "</tr>" for row in body)
    return f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def md_to_html(text: str, link_base: str | None = "", shift: int = 2) -> str:
    """Headings (moved ``shift`` levels down), paragraphs, tables and bullet lists."""
    out: list[str] = []
    para: list[str] = []
    lines = text.splitlines()

    def flush() -> None:
        if para:
            out.append("<p>" + md_inline(" ".join(para), link_base) + "</p>")
            para.clear()

    i = 0
    while i < len(lines):
        line = lines[i]
        heading = HEADING.match(line)
        if not line.strip():
            flush()
            i += 1
        elif heading:
            flush()
            level = min(6, len(heading.group(1)) + shift)
            out.append(f"<h{level}>{md_inline(heading.group(2), link_base)}</h{level}>")
            i += 1
        elif line.lstrip().startswith("|"):
            flush()
            block = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                block.append(lines[i])
                i += 1
            out.append(md_table(block, link_base))
        elif BULLET.match(line):
            flush()
            items = []
            while i < len(lines) and BULLET.match(lines[i]):
                items.append(BULLET.sub("", lines[i]))
                i += 1
            out.append("<ul>" + "".join(f"<li>{md_inline(t, link_base)}</li>" for t in items) + "</ul>")
        else:
            para.append(line.strip())
            i += 1
    flush()
    return "\n".join(out)


def md_section(text: str, title: str) -> str | None:
    """The body under the heading ``title`` up to the next heading of the same or a higher level;
    None where report.md has no such heading."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        heading = HEADING.match(line)
        if heading and heading.group(2) == title:
            level, body = len(heading.group(1)), []
            for later in lines[i + 1 :]:
                nxt = HEADING.match(later)
                if nxt and len(nxt.group(1)) <= level:
                    break
                body.append(later)
            return "\n".join(body).strip("\n")
    return None


def md_opening(body: str) -> str:
    """The paragraphs of a section before its first table or sub-heading."""
    out = []
    for line in body.splitlines():
        if line.lstrip().startswith("|") or HEADING.match(line):
            break
        out.append(line)
    return "\n".join(out).strip()


def md_through_first_table(body: str) -> str:
    out, seen = [], False
    for line in body.splitlines():
        in_table = line.lstrip().startswith("|")
        if seen and not in_table:
            break
        seen = seen or in_table
        out.append(line)
    return "\n".join(out).strip()


def md_lines(text: str, prefixes: Iterable[str]) -> str:
    wanted = tuple(prefixes)
    return "\n\n".join(line for line in text.splitlines() if line.startswith(wanted))


def md_headings(text: str, levels: Iterable[int] = (2, 3)) -> list[str]:
    wanted = set(levels)
    return [m.group(2) for m in map(HEADING.match, text.splitlines()) if m and len(m.group(1)) in wanted]
