"""Formal, layered SVG companion for the interactive architecture guide.

The layout follows the original paper figure's circles, layer boundaries and
restrained flow colours. Repeated D1.3 nodes are invocations of one component.
Only selected control paths are drawn; the source plan remains authoritative.
"""

from html import escape

WIDTH = 1800
HEIGHT = 1060
FIGURE_NODE_IDS = (
    "U1",
    "U2",
    "U3",
    "A",
    "HSC",
    "C0",
    "C1",
    "C11",
    "C2",
    "KB",
    "D0",
    "D1",
    "D11",
    "D13",
    "C3",
    "BASE",
    "E3",
    "E1",
    "E2",
    "HY",
    "E4",
    "LED",
    "F1",
    "F2",
    "OUT",
    "K1",
    "MB",
    "D12",
    "G1",
    "G2",
    "G3",
    "Q",
)
DISPLAY_IDS = {"C11": "C1.1", "D11": "D1.1", "D12": "D1.2", "D13": "D1.3"}


def render_figure(cards, interactive=False):
    """Return the same formal figure for standalone and interactive use."""
    by_id = {card["id"]: card for card in cards}
    missing = set(FIGURE_NODE_IDS) - by_id.keys()
    if missing:
        raise ValueError(f"Missing architecture cards: {sorted(missing)}")
    role = "group" if interactive else "img"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
        f'viewBox="0 0 {WIDTH} {HEIGHT}" role="{role}" '
        'aria-labelledby="diagramTitle diagramDesc">',
        '<title id="diagramTitle">Multi-agent architecture for simulation-in-the-loop process design</title>',
        '<desc id="diagramDesc">Formal layered architecture. The first row constructs a numerical model and '
        "assesses its base. The second row assesses its actual search domain, optimizes it, verifies the "
        "numerical front and assesses recommendations before reporting. D1.3 appears at three checkpoints "
        "but is one deterministic component. A lower lane separates evidence checks from numerical repair. "
        "Selected data and control paths are drawn; the canonical plan provides the complete topology.</desc>",
        '<defs><marker id="figArrow" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M0 0L10 5L0 10Z" fill="#233e64"/></marker>'
        '<marker id="figFeedback" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M0 0L10 5L0 10Z" fill="#813e47"/></marker>'
        '<marker id="figCom" viewBox="0 0 10 10" refX="9" refY="5" '
        'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M0 0L10 5L0 10Z" fill="#178875"/></marker></defs>',
        "<style>"
        ".af-text{font-family:Arial,Helvetica,sans-serif;fill:#203b61}"
        ".af-heading{font-size:21px;font-weight:500}"
        ".af-label{font-size:18px}"
        ".af-note{font-size:16px;fill:#536373}"
        ".af-id{font-size:18px;font-weight:600}"
        ".af-edge{fill:none;stroke:#233e64;stroke-width:2;marker-end:url(#figArrow)}"
        ".af-feedback{fill:none;stroke:#813e47;stroke-width:2;stroke-dasharray:8 6;marker-end:url(#figFeedback)}"
        ".af-com{fill:none;stroke:#178875;stroke-width:2;stroke-dasharray:7 5;marker-end:url(#figCom)}"
        ".af-edge-label{font-size:15px;fill:#536373;paint-order:stroke;stroke:white;stroke-width:5;stroke-linejoin:round}"
        ".node{cursor:pointer;outline:none}.node:hover .af-shape{stroke-width:3}"
        ".node:focus-visible .af-shape{stroke:#996414;stroke-width:4}"
        "</style>",
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="white"/>',
    ]

    def text(x, y, label, css="af-label", anchor="start", fill=None):
        color = f' style="fill:{fill}"' if fill else ""
        parts.append(
            f'<text x="{x}" y="{y}" class="af-text {css}" text-anchor="{anchor}"{color}>'
            f"{escape(label)}</text>"
        )

    def panel(x, y, w, h, title, tint="#ffffff", stroke="#aebed1"):
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{tint}" '
            f'stroke="{stroke}" stroke-width="1.3"/>'
        )
        text(x + 12, y + 29, title, "af-heading")

    def opening(id_, suffix=""):
        card = by_id[id_]
        attrs = ""
        if interactive:
            title = escape(
                f"{DISPLAY_IDS.get(id_, id_)}: {card['title']}{suffix}. Open details",
                quote=True,
            )
            attrs = f' class="node" data-card="{id_}" role="button" tabindex="0" aria-label="{title}"'
        parts.append(f"<g{attrs}>")

    def node(id_, x, y, lines, kind=None, sub=None):
        card = by_id[id_]
        kind = kind or card["kind"]
        palette = {
            "llm": ("#dce6f4", "#6f89ab"),
            "rules": ("#edf3f1", "#629082"),
            "numeric": ("#dcece7", "#467b6e"),
            "simulator": ("#e1f0eb", "#178875"),
        }
        fill, stroke = palette.get(kind, ("#f5f6f7", "#8090a3"))
        opening(id_, f" ({sub})" if sub else "")
        parts.append(
            f'<circle class="af-shape" cx="{x}" cy="{y}" r="28" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.8"/>'
        )
        text(x, y + 6, DISPLAY_IDS.get(id_, id_), "af-id", "middle")
        for i, line in enumerate(lines):
            text(x, y + 52 + 22 * i, line, anchor="middle")
        if sub:
            text(x, y + 55 + 22 * len(lines), sub, "af-note", "middle")
        parts.append("</g>")

    def box(id_, x, y, w, h, lines, kind="store", small=False):
        fill, stroke = (
            ("#fcfaf3", "#c1af7c") if kind == "store" else ("#ffffff", "#9aafc4")
        )
        opening(id_)
        parts.append(
            f'<rect class="af-shape" x="{x}" y="{y}" width="{w}" height="{h}" rx="3" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="1.3"/>'
        )
        line_height = 21
        start = y + h / 2 - (len(lines) - 1) * line_height / 2 + 6
        for i, line in enumerate(lines):
            text(
                x + w / 2,
                start + i * line_height,
                line,
                "af-note" if small else "af-label",
                "middle",
            )
        parts.append("</g>")

    def edge(path, kind="flow", label=None, at=None, both=False):
        css = {"flow": "af-edge", "feedback": "af-feedback", "com": "af-com"}[kind]
        marker = {"flow": "figArrow", "feedback": "figFeedback", "com": "figCom"}[kind]
        start = f' marker-start="url(#{marker})"' if both else ""
        parts.append(f'<path d="{path}" class="{css}"{start}/>')
        if label:
            text(*at, label, "af-edge-label", "middle")

    # Header: the same restrained title strip used in the paper-style reference.
    parts.append('<rect x="20" y="20" width="1760" height="38" fill="#dce5f1"/>')
    text(34, 46, "Workflow", "af-heading")
    text(
        1770,
        45,
        "Simulation-in-the-loop multi-agent process design · plan v0.7",
        "af-note",
        "end",
    )

    # (a) Numerical model preparation and the first assurance checkpoint.
    panel(20, 80, 160, 280, "Inputs", stroke="#88b3a6")
    panel(200, 80, 200, 280, "Sketch2Simulation")
    panel(420, 80, 510, 280, "C · Design basis and specification")
    panel(950, 80, 830, 280, "D · Model construction and base assessment")
    box("U1", 32, 131, 136, 64, ["Process", "diagram"], "input")
    box("U2", 32, 213, 136, 48, ["Settings .xlsx"], "input", True)
    box("U3", 32, 281, 136, 48, ["Typed answers"], "input", True)
    node("A", 300, 165, ["Existing pipeline"], "llm")
    text(300, 246, "A1–A3 · B1–B4.1", "af-note", "middle")
    text(300, 266, "Case → C1, C2 and D0", "af-note", "middle")
    box("HSC", 217, 279, 166, 55, ["Built .hsc", "+ IR / topology"], small=True)
    for id_, x, lines, kind in [
        ("C0", 482, ["Settings", "loader"], "rules"),
        ("C1", 611, ["Design-basis", "extractor"], "llm"),
        ("C11", 740, ["Knowledge", "agent"], "llm"),
        ("C2", 869, ["Specification", "synthesizer"], "llm"),
    ]:
        node(id_, x, 165, lines, kind)
    box(
        "KB",
        442,
        285,
        466,
        43,
        ["Curated knowledge · sources · reaction data"],
        small=True,
    )
    for id_, x, lines, kind, sub in [
        ("D0", 1012, ["Case", "completion"], "rules", None),
        ("D1", 1140, ["Specification", "writer"], "rules", None),
        ("D11", 1268, ["Numerical", "gate"], "rules", None),
        ("D13", 1430, ["Model adequacy", "gate"], "rules", "① Base"),
        ("C3", 1640, ["Variables", "and bounds"], "llm", None),
    ]:
        node(id_, x, 165, lines, kind, sub)
    box("BASE", 972, 285, 360, 43, ["Base .hsc · numerical gate record"], small=True)
    text(1546, 300, "The base alone does not qualify", "af-note", "middle")
    text(1546, 323, "the later search domain.", "af-note", "middle")
    edge("M32 237 H26 V121 H482 V137")
    edge("M328 165 H389 V306 H383")
    for start, end in [
        (168, 272),
        (510, 583),
        (639, 712),
        (768, 841),
        (897, 984),
        (1040, 1112),
        (1168, 1240),
        (1296, 1402),
        (1458, 1612),
    ]:
        edge(f"M{start} 165 H{end}")
    edge(
        "M1668 165 H1757 V387 H115 V477",
        label="Actual bounds, structure and production scaling",
        at=(1045, 380),
    )

    # (b) Search-domain checkpoint, sequential numerical loop and delivery.
    panel(20, 420, 190, 300, "Domain check")
    panel(235, 420, 785, 300, "E · Numerical optimization")
    panel(1040, 420, 210, 300, "Simulator", stroke="#88b3a6")
    panel(1270, 420, 510, 300, "F · Verification and reporting")
    node("D13", 115, 505, ["Model adequacy", "gate"], "rules", "② Search domain")
    node("E3", 330, 505, ["Optimizer"], "numeric")
    node("E1", 530, 505, ["Evaluator"], "rules")
    node("E2", 755, 505, ["Metrics engine"], "rules")
    node("HY", 1145, 505, ["Aspen HYSYS", "V11"], "simulator", "One HysysSession")
    node("E4", 330, 640, ["Search strategist"], "llm")
    text(330, 709, "After Morris screening", "af-note", "middle")
    box(
        "LED",
        520,
        630,
        360,
        57,
        ["Nominal evaluation ledger", "Training data · evaluator lookup"],
        small=True,
    )
    node("F1", 1340, 505, ["Archive and", "verifier"], "rules")
    node("D13", 1510, 505, ["Model adequacy", "gate"], "rules", "③ Recommendation")
    node("F2", 1680, 505, ["Trade-off", "reporter"], "llm")
    box(
        "OUT",
        1291,
        631,
        468,
        56,
        ["Verified front · scoped recommendation", "Saved cases and results report"],
        "input",
        True,
    )
    edge("M143 505 H302")
    edge("M358 505 H502", label="candidate x", at=(430, 494))
    edge("M558 505 H727", both=True)
    edge(
        "M530 477 V466 H1145 V477",
        "com",
        "COM API · solve / read",
        (845, 459),
        both=True,
    )
    edge("M520 657 H430 V640 H358", "feedback")
    text(460, 625, "Screening rows", "af-edge-label", "middle")
    edge("M330 612 V580 H263 V505 H302", "feedback")
    text(420, 589, "Subset / log flags", "af-edge-label", "middle")
    edge("M558 505 H600 V630")
    edge("M880 657 H1229 V505 H1312", label="Numerical front", at=(1084, 650))
    edge("M1368 505 H1482")
    edge("M1538 505 H1652")
    edge("M1708 505 H1764 V613 H1740 V631")

    # (c) Supporting lanes: uncertainty evidence is distinct from numerical repair.
    panel(
        20,
        770,
        550,
        196,
        "Model evidence and independent checks",
        tint="#f8faf9",
        stroke="#a7bbb2",
    )
    panel(
        590,
        770,
        890,
        196,
        "Numerical validation and recovery",
        tint="#fcf7f7",
        stroke="#d5b8bc",
    )
    panel(1500, 770, 280, 196, "Question stops", tint="#faf9fb", stroke="#c7becd")
    text(36, 819, "Evidence for all D1.3 checkpoints", "af-note")
    node("K1", 132, 861, ["Python reactor", "checker"], "rules")
    box("MB", 298, 835, 250, 58, ["Model basis", "and evidence records"], small=True)
    edge("M298 864 H160", "feedback", both=True)
    text(306, 925, "Separate from nominal metrics", "af-note")
    node("D12", 690, 855, ["Base-spec fixer"], "llm")
    text(690, 929, "≤3 rounds → D1", "af-note", "middle")
    node("G1", 905, 855, ["Run monitor"], "rules")
    node("G2", 1120, 855, ["Recovery ladder"], "rules")
    node("G3", 1340, 855, ["Convergence", "diagnoser"], "llm")
    edge("M933 855 H1092", "feedback", "Retry", (1012, 842))
    edge("M1148 855 H1312", "feedback", "Repeated failures", (1230, 842))
    text(905, 929, "E1 → G1", "af-note", "middle")
    text(1120, 929, "G2 → E1", "af-note", "middle")
    text(1340, 951, "Edits → re-gate / reassess", "af-note", "middle")
    box(
        "Q",
        1518,
        832,
        244,
        59,
        ["questions.json", "+ diagnostic report"],
        "input",
        True,
    )
    text(1640, 919, "Missing essential evidence", "af-note", "middle")
    text(1640, 942, "or exhausted repair menu", "af-note", "middle")

    # A concise legend and precise scope statements replace dense tiny footnotes.
    legend = [
        (36, "#dce6f4", "LLM / hybrid"),
        (250, "#edf3f1", "Deterministic rules"),
        (515, "#dcece7", "Numerical optimizer"),
    ]
    for x, color, label in legend:
        parts.append(
            f'<circle cx="{x}" cy="997" r="8" fill="{color}" stroke="#657c95"/>'
        )
        text(x + 18, 1003, label, "af-note")
    edge("M820 997 H866")
    text(882, 1003, "Main data / control flow", "af-note")
    edge("M1160 997 H1206", "feedback")
    text(1222, 1003, "Feedback / checks", "af-note")
    edge("M1505 997 H1551", "com")
    text(1567, 1003, "Simulator interface", "af-note")
    text(
        20,
        1038,
        "Planned architecture. D1.3 is one gate invoked at three stages. Selected paths shown; F1 verifies via E1, and G3 edits require renewed qualification.",
        "af-note",
    )
    parts.append("</svg>")
    return "".join(parts)
