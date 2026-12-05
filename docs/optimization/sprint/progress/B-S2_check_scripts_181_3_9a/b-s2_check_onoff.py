"""The mechanical checks of B-S2's off and on calls (the page, section 6, items 2 and 4; amendment
128, 128.4; the advising session's message of 21:17, item 3; 129.5, item 3), read from the run folders after the
calls. Makes no call and writes nothing. Prints counts, hashes, times, lengths and card ids only:
never a card's text, never a prompt, never an answer's text.

Run with the code of the build that the calls ran from:
  $env:PYTHONPATH = 'C:\\work\\wt_b-s2_runs'; <venv python> -P -X utf8 check_onoff.py <run folder> [...]
"""
import hashlib
import json
import sys
from pathlib import Path

from sketch2sim.optim.agents import _harness as h
from sketch2sim.optim.agents import handbook as tool

CARD_KEYS = ("handbook_cards_sha256", "handbook_embedding_model")


def lines_of(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def rendered_block(ids: list[str], by_id: dict, heading: str, rows_shown: set[str] = frozenset()) -> tuple[str, int]:
    """The block that the call showed, rendered again from the record's ids in their order with the
    build's card file (A1: without the rows shown, as block_without), and its number of cards."""
    kept = [by_id[i].as_prompt() for i in ids if i in by_id and i not in rows_shown]
    return tool.render_block(kept, heading), len(kept)


def rows_shown_of(agents: Path) -> set[str]:
    path = agents / "a1_input.json"
    if not path.is_file():
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    shown = {r.get("row_id") for r in data.get("handbook_rows") or [] if isinstance(r, dict)}  # the rows that fit a slot
    shown |= {r for v in data.get("variables") or [] for r in v.get("handbook_rows") or [] if isinstance(r, str)}
    return {r for r in shown if isinstance(r, str)}


def cited(value, card_ids: set[str], path: str = "") -> list[tuple[str, list[str]]]:
    """Every list under a key ``cards`` in an answer or an output, with its path: card ids only
    (anything else in such a list is counted, never printed)."""
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            where = f"{path}.{key}" if path else key
            if key == "cards" and isinstance(item, list):
                ids = [i for i in item if isinstance(i, str) and i in card_ids]
                other = len(item) - len(ids)
                found.append((where, ids + ([f"<{other} not a card id>"] if other else [])))
            else:
                found.extend(cited(item, card_ids, where))
    elif isinstance(value, list):
        for n, item in enumerate(value):
            found.extend(cited(item, card_ids, f"{path}[{n}]"))
    return found


def enum_sizes(schema) -> list[int]:
    """The number of ids in each enum of a field ``cards`` in the schema that the call sent
    (amendment 129, 129.5, item 3: A1's on call states the size of its enum)."""
    found = []
    if isinstance(schema, dict):
        for key, item in schema.items():
            if key == "cards" and isinstance(item, dict):
                enum = (item.get("items") or {}).get("enum")
                if isinstance(enum, list):
                    found.append(len(enum))
            found.extend(enum_sizes(item))
    elif isinstance(schema, list):
        for item in schema:
            found.extend(enum_sizes(item))
    return found


def usage_of(call: dict) -> dict:
    u = call.get("usage") or {}
    return {
        "in": u.get("input_tokens"),
        "cached": (u.get("input_tokens_details") or {}).get("cached_tokens"),
        "out": u.get("output_tokens"),
        "reasoning": (u.get("output_tokens_details") or {}).get("reasoning_tokens"),
        "total": u.get("total_tokens"),
    }


def outputs_of(folder: Path, card_ids: set[str]) -> list[dict]:
    out = []
    for path in sorted([*folder.rglob("basis_block.json"), *folder.rglob("review.json")]):
        data = json.loads(path.read_text(encoding="utf-8"))
        inputs = data.get("inputs") if isinstance(data.get("inputs"), dict) else {}
        out.append({
            "file": path.relative_to(folder).as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()[:12],
            "inputs_card_keys": {k: (str(inputs[k])[:12] if k == CARD_KEYS[0] and inputs[k] else inputs[k]) for k in CARD_KEYS if k in inputs},
            "d0": {k: (str(inputs[k])[:12] if inputs.get(k) else inputs.get(k)) for k in ("d0_run_id", "d0_record_sha256") if k in inputs},
            "cited": cited(data, card_ids),
        })
    return out


def main(folders: list[str]) -> None:
    loaded = tool.load_cards()
    by_id = {c.card_id: c for c in loaded.cards}
    card_ids = set(by_id)
    print(json.dumps({"card_file_sha256": loaded.sha256, "cards": len(by_id)}))
    for folder in map(Path, folders):
        agents = folder / "agents"
        pin_path = agents / h.PIN_FILE
        pin = json.loads(pin_path.read_text(encoding="utf-8")) if pin_path.is_file() else None
        log = lines_of(agents / tool.LOG_FILE)
        calls = lines_of(agents / "llm_calls.jsonl")
        out = {
            "folder": folder.name,
            "pin_keys": list(pin) if isinstance(pin, dict) else None,
            "pin_embedding": (pin or {}).get(tool.PIN_KEY) if isinstance(pin, dict) else None,
            "handbook_log_lines": len(log),
            "embedding_calls": [
                {k: line.get(k) for k in ("seq", "mode", "embedded_texts", "deadline_s", "latency_s", "error")}
                for line in log if line.get("embedded_texts")
            ],
            "cards_for_call": sorted({line.get("cards_for_call") for line in log if line.get("cards_for_call") is not None}),
            "lines_over_cap": sum(1 for line in log if line.get("over_cap")),
            "records": [],
            "outputs": outputs_of(folder, card_ids),
        }
        for rec in h.read_records(agents):
            retrievals = rec.get("retrievals") if isinstance(rec.get("retrievals"), dict) else None
            tries = [c for c in calls if c.get("call_id") == rec.get("call_id")]
            transcript = rec.get("transcript") or {}
            prompts = [t.get("user_prompt") or "" for t in transcript.get("tries") or []]
            entry = {
                "agent": rec.get("agent"), "call_id": rec.get("call_id"), "mode": rec.get("mode"),
                "source": rec.get("source"), "fallback_reason": rec.get("fallback_reason"),
                "tries": rec.get("tries"), "try_outcomes": rec.get("try_outcomes"), "accepted_try": rec.get("accepted_try"),
                "inputs_sha256": (rec.get("inputs_sha256") or "")[:12],
                "schema_sha256": (rec.get("schema_sha256") or "")[:12],
                "system_prompt_sha256": (rec.get("system_prompt_sha256") or "")[:12],
                "user_prompt_sha256": (rec.get("user_prompt_sha256") or "")[:12],
                "keys": sorted(rec), "budget": rec.get("budget"), "cards": rec.get("cards"),
                "started_utc": rec.get("started_utc"), "finished_utc": rec.get("finished_utc"),
                "try_times_s": [(c.get("try"), c.get("duration_s"), c.get("llm_duration_s"), c.get("deadline_s"), c.get("outcome"), c.get("finish")) for c in tries],
                "try_errors": [(c.get("try"), c.get("error_class"), len(c.get("validation_errors") or [])) for c in tries],
                "schema_enum_ids": enum_sizes(rec.get("schema")),
                "usage": [usage_of(c) for c in tries],
                "system_prompt_chars": len(transcript.get("system_prompt") or ""),
                "user_prompt_chars": [len(p) for p in prompts],
                "cited": cited(rec.get("answer"), card_ids),
            }
            if retrievals is not None:
                ids = [i for i in retrievals.get("ids") or [] if isinstance(i, str)]
                if rec.get("agent") == "A1":
                    block, shown = rendered_block(ids, by_id, tool.RELATED_HEADING, rows_shown_of(agents))
                else:
                    block, shown = rendered_block(ids, by_id, tool.BLOCK_HEADING)
                entry["retrievals"] = {
                    "mode": retrievals.get("mode"), "ids": len(ids), "seqs": retrievals.get("seqs"),
                    "card_file_sha256": (retrievals.get("card_file_sha256") or "")[:12],
                    "embedding_model": retrievals.get("embedding_model"), "error_class": retrievals.get("error_class"),
                    "block_chars": len(block), "block_cards": shown,
                    "block_in_each_user_prompt": [bool(block) and block in p for p in prompts],
                }
            out["records"].append(entry)
        print(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1:])
