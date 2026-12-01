# The plain base folder (binding for every stream)

Owner: stream A-S1 (`sketch2sim\optim\plain_base.py`). Copied verbatim from `docs/optimization/sprint/briefs/BRIEF_A-S1_launcher.md`, section 7.1 (sprint/dec7 at 075121c). B-S1 writes this format through `plain_base.write_plain_base`; every stream checks a folder with `plain_base.check_folder` (or `python -m sketch2sim.optim.plain_base check <folder>`, exit 0 or 7).

---

### 7.1 The plain base folder (B-S1 writes the same format through `write_plain_base`)

One folder, never edited after writing. Files:

- `base.hsc`: the gated, saved base case.
- `plain_base.json`, the index:
  - `format`: `"s2s-plain-base-1"`
  - `case_name`: str. `kind`: `"development"` or `"test"`.
  - `producer`: `{"stage": "d1" | "spec_loop", "run_id": str, "code_commit": str}`
  - `image`: `{"path": str, "sha256": str}`; the path is relative to FORK for development cases and absolute for a test case (test files stay where they are, FREEZE.md rule 1)
  - `base`: `{"file": "base.hsc", "sha256": str, "size": int}`
  - `manifest_sha256`: str. For D1 bases, the manifest's own field. For spec-loop bases, the SHA-256 of the canonical JSON of `spec_manifest.json` without that key.
  - `gate_status`: `"ok"` (anything else is refused).
  - `product`: `{"stream_id": str, "stream": HYSYS name, "component": str}`
  - `files`: `{"gate_inputs": "gate_inputs.json", "lookup": "lookup.json", "physical": "physical.json", "manifest": "spec_manifest.json", "d0_record": "d0_record.json", "gate_record": "gate_record.json"}`
  - `sha256`: `{file name: SHA-256}` for each of those six files, and for `base_reads.json` when present.
  - `optional`: `{"base_reads": "base_reads.json"}` or `{}`.
  - `notes`: list of str (for example the plan source, and DEFAULT values used).
- `gate_inputs.json`: `gate.GateInputs.model_dump(mode="json")`. Keys: `columns`, `recycles`, `feeds`, `products`, `energy_streams`, `product`, `pin`, `component_order`, `molecular_weights`, `extra_reads`.
- `lookup.json`: `{"names": {"stream": [...], "energy_stream": [...], "column_energy_stream": [...], "column_flowsheet": [...], "recycle": [...], "operation": [...]}, "column": HYSYS column name or null}`. One column at most in this sprint.
- `physical.json`:
  - `search_settings` and `reporting_settings`: lists of `[kind, name, member, value]`, with the same `(kind, name, member)` set in both;
  - `beds`: `[{"hysys_name", "outlet", "area_m2", "void_fraction"}]`, which may be empty;
  - `reference_flows_kgmole_h`: `{variable id: value}`, which may be empty (only for `ratio_flow` variables);
  - `feed_materials`: `{manifest stream id: material id}` (all streams with `molar_flow`);
  - `credited_stream_ids`: list or null;
  - `sources`: `{key: text}`, where each value came from; values that are handbook constants start with `DEFAULT:`.
- `spec_manifest.json`: at least the keys `plan_from_manifest` reads (section 3) plus `manifest_sha256`.
- `d0_record.json`: D0's record (A-S2's class cost table reads it).
- `gate_record.json`: the stage-1 gate record with `status` ok.
- `base_reads.json` (optional): `{"<object>|<name>|<member>|<unit>": value}`, values read from the gated base by the producer (A1 uses them offline). No other file belongs in the folder; producer-side records (proposals, rounds, inputs) stay in the producer's run folder.

The launcher maps bed areas and void fractions to the variable ids whose `hysys_handle.name` is the bed. It never takes case numbers from code.

---

## Additions made by A-S1 in step 1 (additive; the format above is unchanged)

- `write_plain_base` also takes three optional keywords: `base_reads` (a mapping; written as `base_reads.json` and named in `optional` and `sha256`), `base_sha256` (the expected SHA-256 of the source `base.hsc`; refused on a mismatch) and `fork_root` (the folder a development image path is relative to; default: the repository the code runs from).
- `manifest`, `d0_record` and `gate_record` may each be given as a path instead of a mapping: the file is then copied byte for byte (after a check that it holds one JSON object). A mapping is written as UTF-8 JSON with `indent=1`.
- A `spec_loop` manifest without `manifest_sha256` gets it filled by the rule above (SHA-256 of the canonical JSON, sorted keys and no whitespace, of the manifest without that key). A D1 manifest must already hold its own `manifest_sha256`, equal to `spec_manifest.manifest_sha256` of it.
- The writer works in a temporary folder beside `dest`, runs `check_folder` on it and only then renames it; on any refusal nothing is left. `dest` must not exist.
- `check_folder` refuses, besides a changed hash or a missing key: an unknown key, a file that does not belong, a gate status other than `ok` (in the index or in `gate_record.json`), a search and a reporting settings set that name different members or a member that is no settings member (`evaluator.SETTING_MEMBERS`), the name `cs4_full_study` (as the folder name, the `case_name` or the D0 record's `run_name`), more than one column, a lookup that does not serve every object the gate inputs name, a bed or a settings row that names an object the lookup does not serve, and a product that is not `gate_inputs.json`'s product.
- `PlainBase.lookup_plan()` returns `LookupPlan(lookup_names, column)`, which `specification_exec.case_lookup(session, plan)` accepts (call it with no log). `PlainBase.bed_areas_m2(variables)`, `bed_void_fractions(variables)` and `reference_flows_kgmole_h(variables)` give the Evaluator's inputs keyed by variable id.
