# B-S1's helper session for H3 and H6 (machine B)

This is a helper session of B-S1 on machine B. It took H3 of `B-S1.md`, section "Tasks a second or third session on machine B could take, with their interfaces": the builder's web path for open-book runs, the flag `--web`.

Since amendment 20 it takes H6: the start rule for a product at the bottom (20.3, R1 (b); 20.8, item 3; `RULES.md` section 4, the row of B-S1's helper sessions; all read on `sprint/dec7` at `4c2bd19`, its head when read). It builds to the interface that B-S1 wrote in `B-S1.md`, section "H6" (at `d39f08b`). Its files: `sketch2sim/optim/spec_loop/start_rule.py` and `tests/optim/test_spec_loop_start_rule.py`.

It is the third build session on machine B's account. That rests on Haochen's word: Haochen started its card (`B-S1.md`, "Decisions received", about 16:00 UTC; `RULES.md` section 8).

It works in B-S1's folder `C:\work\Sketch2Simulation_FYR_fork` on `sprint/b-s1-spec-loop`. It edits only its own files and this note, and commits them by path (rules 1 to 8 of that section). It makes no model call, sets no model variable (amendment 16), makes no web request (stand-ins only) and starts no HYSYS.

## Questions for B-S1

5. **H6: a column feed that holds only the two keys.** Open. Sent to B-S1 by message after this note's commit. Meanwhile I build the rest of H6 to the interface, but not this case.
   - **What the interface gives.** The bottoms take the heavy key's whole flow at the sheet's purity, B = F z_H / x_B. The rest of the bottoms, (1 - x_B) B, is light key. That is the two-key view of `case_basis`'s column rules: every x is the light key's fraction, and the heavy key's is 1 - x. The light key's balance then gives:
     - D x_D = F z_L - (1 - x_B) B = F (z_L + z_H - z_H / x_B), since (1 - x_B) B = F z_H / x_B - F z_H;
     - D = F - B = F (1 - z_H / x_B);
     - so x_D = 1 - (1 - z_L - z_H) / (1 - z_H / x_B).
   - **The misfit.** x_D is below 1 only when the feed holds a third component (z_L + z_H < 1).
     - Take a feed of only the two keys: the binary column of the first stand-in test of R1 (a). Its distillate is the light key alone: x_D = 1.
     - `case_basis.default_reflux` as it is refuses that. Its `_inner_fraction` raises `FractionError` at 1 ("the rule needs a value strictly between 0 and 1") and above 1 ("lies outside 0 to 1").
   - **Checked** with made-up numbers in a scratch script, on `case_basis.py` at `sprint/int-gen-1` `5da8789` (the file is not on this branch). It used the interface's form x_D = (F z_L - (1 - x_B) B) / D and α = 2.5:
     - F = 100, z_L = 0.6, z_H = 0.4, x_B = 0.95: x_D = 1.0, `FractionError`;
     - F = 100, z_L = 0.7, z_H = 0.3, x_B = 0.99: x_D = 1.0000000000000002, `FractionError`;
     - F = 100, z_L = 0.1, z_H = 0.9, x_B = 0.999: x_D = 0.9999999999999997, accepted, R = 8.667.
     - So, built as written, a binary column either stops (`light_fraction_out_of_range`) or starts. The last bit of its fractions decides which.
   - **Underwood's own limit is finite.** `default_reflux`'s simplified form is r_min = (x_D s - α x_F) / ((α - 1) x_F (1 - x_F)), with s = 1 + (α - 1) x_F.
     - At x_D = 1 it gives (1 - x_F) / ((α - 1) x_F (1 - x_F)) = 1 / ((α - 1) x_F).
     - For α = 2.5 and z_L = 0.6 that is 1 / (1.5 × 0.6) = 1.111, so R = 1.3 × 1.111 = 1.444.
     - The same script's `default_reflux` at x_D = 1 - 1e-12 gives 1.44444444444.
   - **Ways.** Each needs a word:
     - (a) A feed of only the two keys is a named stop of its own (proposed code `feed_only_keys`). Its question asks for the start goals, as `product_not_overhead` does. H6 then serves a bottom product only when the feed holds a third component. No new constant.
     - (b) The rule takes Underwood's limit itself in that case: R = `case_basis.REFLUX_FACTOR` / ((α - 1) z_L). No new constant. But it is a second copy of the formula, outside `default_reflux`, and 20.3's "as it is" excludes that without the advising session's word.
     - (c) `default_reflux` accepts x_D = 1. Its simplified form holds there and gives the same number. But that edits C-CB's `case_basis.py`, which 20.3 excludes, so the advising session would have to reopen C-CB (`RULES.md` section 4).
     - (d) A new DEFAULT row: a start value of x_D, or of the light key's recovery. 20.3 excludes it unless the advising session takes the request.
   - **One interface change, proposed in every way.** `bottom_start` takes `z_other`: the sum of the feed's fractions of the present components other than the two keys.
     - `bottom_keys` could return it, or the stage could sum it from z.
     - Then x_D = 1 - z_other / (1 - z_H / x_B).
     - This decides the case from the feed (`z_other == 0`), not from rounding. It also takes no difference of two close numbers near 1.
   - **A smaller point.** No answer is needed unless you object.
     - With only z_L and z_H, the balance counts every other component in the distillate.
     - In a real column, and in a full sharp split, a component heavier than the product goes to the bottoms.
     - So for such a feed the rule's x_D is low, and `default_reflux` may refuse it (x_D not above z_L: `SeparationError`).
     - I keep the interface's balance and state this as a limit.

Questions 1 to 4 are H3's and are settled. B-S1 answered questions 1 to 3 in `B-S1.md`, "Answers to the helpers' questions" (at `efc796b`). The code already does what the answers say, so nothing changed for them. Question 4 stands only if B-S1 objects.

1. **`call_id` of `plan` and `values`.** I read it as your counter of the run's harness calls: a list, to which the call's id is appended; a callable, called with the id; or None. Anything else raises `TypeError` before any call. Each result also carries the id and the source as `.call_id` and `.source`; it is a `CallResult`, which is a list.
   - **Answer:** a list, to which each call's id is appended: the stage passes its `calls_made`. Keep the callable and `None` forms.
2. **The percentage form is off by default (`percent_forms=False`).**
   - The interface keeps "a fraction and its percentage".
   - P-S1's open-book audit, rule (b), holds a `web` line only when the written value itself stands in the saved page's text (`tools/paper/audit_open_book.py` at `sprint/int-gen-1` `0172814`).
   - So a fraction 0.995 kept from "99.5 mol%" fails that audit. The test `test_the_audit_does_not_hold_a_percentage_so_percent_forms_stay_off` shows it.
   - For that reason `values()` keeps the percentage form only when the stage passes `percent_forms=True`.
   - **Answer:** keep it off by default. It goes on only after P-S1's open-book audit accepts the percentage form (a request to P-S1 then, not now).
3. **The quote check is on (`quote_check=True`). This goes beyond the interface.**
   - The values call also answers `quote`: a few words of the page around the number, copied exactly.
   - Code keeps a value only when those words stand in the page's text and the value stands inside them.
   - Without the check, a small number such as 1, 2 or 10 stands in nearly every page by chance.
   - `quote_check=False` gives the interface's own rule.
   - **Answer:** keep it on. The stage calls with the default. `quote_check=False` stays only for a test of the interface's own rule.
4. **Beyond the interface. These need no answer unless you object.**
   - A kept dict carries `quote` and `reason` besides the interface's five keys. `reason` fits `DoorItem.reason`.
   - A refused dict has the same keys plus `refused`, the reason it was refused.
   - Optional keywords:
     - `plan(..., ctx=None, context=None, max_searches=5, instructions=None)`;
     - `gather(..., call_id=None, log=..., deadline_at=None, clock=time.monotonic)`. The asking call defaults to `searches.call_id`, so the interface's form `gather(wrapper, searches, web_folder)` works;
     - `values(..., ctx=None, context=None, page_chars=15000, percent_forms=False, quote_check=True, log=...)`.
   - `ctx` is passed on to `run_agent`, as `values_agent.fill` passes it.
   - `context` is shown to both calls: other facts of the run that the stage wants the builder to see.
   - `page_chars` cuts each page at a space in the values prompt, so page text is at most about 10 × 15 000 characters.

## State (19:23 UTC, Wed 2 Dec)

- H6: in progress. Amendment 20 and B-S1's interface are read.
  - Next action: build `bottom_keys` and `bottom_start` to the interface on stand-ins, with tests whose expected numbers are worked by hand in their comments.
  - Waits on: B-S1's answer to question 5, for the case of a feed of only the two keys.
  - B-S1 writes by Fri 4 Dec, 10:00, whether H6 enters the build of Fri 12:00.
- H3: done (row H3 below) at `c25ca2a`. Due NG2 (Fri 12:00).
  - Next action: B-S1 wires `--web` with task 9 (section "How B-S1 wires `--web`" below). Nothing is left for this session unless B-S1 asks for a change.
  - A live open-book run also waits on the block list, the custodian's file. C-R's note expects it from the advising session by Thu 22:00 (amendment 12, 12.3, C-R's item 6).

## Done

| Piece | What | Tests | Commit |
|---|---|---|---|
| H3 | **The builder's web path for open-book runs.** It lives in `sketch2sim/optim/spec_loop/web_values.py` and `instructions/web_search.md`. It follows H3's interface: three calls that the stage makes, in this order, before the door. **`plan(run_agent, open_slots, *, call_id)`**: one `builder` call (strict schema `web_searches`; system prompt `web_search.md`) that answers `[{"query", "slots"}]`, at most 5. `validate_plan` refuses an answer with too many searches; an empty or repeated query; a query over 200 characters or holding a web address; a search that names no open slot or names a slot that is not open. The harness then falls back to `[]`. No call is made without an open slot. **`gather(wrapper, searches, web_folder, *, max_searches=5, max_pages=10)`**: it runs the searches through `wrapper.search`, then fetches their hits in turn through `wrapper.fetch`, each address once, with the plan's call id. The wrapper saves each page (`<run>/web/pages/<sha256><suffix>`); this module saves nothing. It returns a `Page(url, path, sha256, text)` only for a page that meets all of these: its file lies in the web folder, is named by its SHA-256 and hashes to it; it is HTML or plain text; no earlier page has the same bytes; its text holds a number. A cap ends requests of that kind. Another error of the wrapper is logged and the next request is made. Any other error is raised. **`values(run_agent, open_slots, pages, *, call_id) -> (kept, refused)`**: one `builder` call over the pages' texts, read again from the saved files. Its strict schema is `web_values`: `slot_id`, `value` or `values`, `unit`, `ref`, `quote` and `reason`, with the slot ids, units and page hashes as enums. An answer is kept only when its value stands in the text of the page it names, inside the quoted words. It is kept as `{"slot", "value", "unit", "source": "web", "ref": <SHA-256>, "quote", "reason"}`, at most one per slot. Every other answer is refused, with its reason. **What "stands in" means**: the audit's page text and number tokens, compared as decimals with their sign. The page must print at least the digits written: 2.5 stands in "2.50", 40 in "40.0", 1500 in "1,500". A value never matches part of a longer number or a name: 2.5 is not in "12.5", "2.55" or "2.5.1"; 718 is not in "2,718.5"; 101 is not in "ZX101". It never matches a rounding (37 and 37.3 do not stand for "37.25") or a changed sign. **Logs**: the events `web_search`, `web_fetch`, `web_deadline` and `web_values`. **The prompt** is plain English, with no digit, case name, unit tag or citation. **Imports**: the wrapper is a protocol with `web_wrapper.py`'s names (its errors are taken by class name). The module imports only the standard library. | **The test file.** `tests/optim/test_spec_loop_web_values.py` has 37 tests (68 cases) on stand-ins: a wrapper that saves pages as C-R's does and raises its four error classes by name, and a harness that validates and falls back as B-S2's does. **Failed first.** The file was written before the module. It failed at collection (no module `web_values`), so every test failed first. After the module was written, two tests failed and were fixed in the tests: a quote that did not stand in its own page, and the prompt guard counting the digits of "SHA-256". The token test came after the module. It failed first on the int-gen-1 export, on the module's own docstring: its example of a name holding digits was a token of the list (list line 69). That name is now "ZX101" in the module and the tests. The guard's self-check example, also a token (list line 54), is now "ZX-101". **What they cover**: the audit's page text; the printed forms and the refused ones; the percentage form only on request; the quoted words; the plan's checks, schema, prompt and fallback; the counter; gather's order, limits, caps, failed requests and raised errors; its required call id and folder; its checks of a saved page and its deadline; each kept and each refused form of values; a changed saved file; the cut at `page_chars`; a list slot; the audit's rule (b) holding every kept value but not a percentage; the prompts' plain English; no token of P-S1's list (`tools/paper/no_cs4_tokens.txt`, matched by `audit_no_cs4.py`'s own word pattern) in the two prompts or the module; and no import of `web_wrapper`. Four tests use, where the tree holds them, P-S1's real open-book audit and its token list, C-R's real wrapper and B-S2's strict schemas; they skip here. **Results**: here, 64 passed and 4 skipped. On `sprint/int-gen-1` `0172814` (a scratch export with these files), 68 passed. **End to end on that export** (a scratch script, not committed): plan, gather and values ran through B-S2's real `run_agent` (a fake `ctx.call`: no model, no network) and C-R's real `WebWrapper` (a stand-in transport). Then P-S1's real `audit()` passed: (a), (b), (d) and (e) true, (c) null. `agents/llm_calls.jsonl` held both call ids, and the web log held the plan's. **P-S1's `audit_no_cs4`** over that export found no import hit, no string hit and no comment mention in H3's files. For this run the export's `stage.py` imported `web_values`, in the scratch copy only, so that the audit's walk reaches the module. `web_search.md` is among the texts it searches. **The required selection**, `pytest tests/optim -q -k "spec_loop or hysys_com_facts or fake_hysys or crop_oracle2 or compare_oracle2"`: 590 passed, 9 skipped, 0 failed. The run was in this folder and started at 16:38:35, after `efc796b` (16:38:15). The tree was `efc796b` plus this commit's four files, with nothing else uncommitted but an untracked `.hsc` file that is not H3's. **Lint**: `ruff check` and `ruff format --check` are clean on the two Python files. | this commit |

## How B-S1 wires `--web`

1. **`__main__.py`.** The flag `--web` makes the run open-book.
   - C-R's `tools/sprint/run_case.py` (`origin/sprint/c-r-rehearsal`, `c056f8c`) already passes `--web` to the stage `loop`, after `--agents`. It also writes `"book": "open"` into `run_case_command.json`.
   - `agent_seam` gives `_harness.AgentContext(log_dir=..., live=..., book="open")`. The harness records the book in each call line.
   - The stage's deps get `web=True`.
   - Without `--web`, nothing below runs.
2. **`stage.py`, `run_stage`: the book.**
   - Use `Door(..., book="open" if deps.web else "closed")`.
   - The two records that write `"book": "closed"` today (lines 1279 and 1358) should write the run's book.
   - Once a value has origin web, P-S1's audit, rule (e), needs `"book": "open"` in each of these files that exists: `run_case_command.json`, `base/handover.json` and `loop/<id>/loop_result.json`.
3. **`stage.py`: the call.** It goes after `calls_made = list(first.call_ids)` and before the pre-round's `door.write`:

   ```python
   web_items: list[DoorItem] = []
   if deps.web:
       from ..web_wrapper import EndpointTransport, WebWrapper  # noqa: PLC0415

       named = {p.slot for p in first.proposals}
       open_slots = [i for i in instances if i.id not in named and <one number>]  # point 4
       searches = web_values.plan(
           deps.run_agent, open_slots, call_id=calls_made, ctx=deps.agent_ctx
       )
       wrapper = WebWrapper(
           folder.path,
           block_list=<the custodian's block list>,
           transport=EndpointTransport(model=<the run's pinned model>),
       )
       pages = web_values.gather(wrapper, searches, Path(folder.path) / "web", log=log)
       kept, refused = web_values.values(
           deps.run_agent, open_slots, pages, call_id=calls_made, ctx=deps.agent_ctx, log=log
       )
       by_id = {i.id: i for i in instances}
       for k in kept:
           p = by_id[k["slot"]].proposal(k["value"], "web", k["ref"])
           web_items.append(
               DoorItem(
                   p,
                   slot_for(p.object_kind, p.member, p.access, p.slot),
                   k["reason"],
                   by="builder",
                   call_id=kept.call_id,
               )
           )
       # each refused answer counts as a refused try: len(refused)
   ```

   - The pre-round then writes its own items plus `web_items`.
   - The door writes each web item under its own `by` and `call_id`: `writer.py` lines 611 to 612 and 761 to 762 take `item.by` and `item.call_id` when `item.by` is set.
   - The door already refuses `web` in a closed-book run and an empty `ref`.
4. **Which slots are open.**
   - In a fallback fill, `first.questions` holds them, each with `slot`, `object`, `quantity` and `unit`. `plan` and `values` take these mappings too.
   - In an LLM fill, `first.questions` is empty (`values_agent.py` line 709). Take the instances that no proposal names.
   - In both cases, leave out:
     - a slot of a group that is already filled;
     - a slot that the DEFAULT sheet leaves to HYSYS (`keep_hysys_default`);
     - a slot whose value is a code, such as `condenser_type`;
     - a list slot such as a composition. No page prints the case's own feed, and the call is not told the list's order.
5. **Calls.**
   - `plan` and `values` each append their call's id to `calls_made`, so `calls_used = len(calls_made)` counts them among the 40.
   - `plan` makes no call without an open slot. `values` makes no call without an open slot or a page.
   - `kept.call_id` is the values call's id, or None when no call was made.
6. **Deadline (optional).** Pass `deadline_at=time.monotonic() + <seconds>` to bound the searches and fetches within the stage's own deadline.
7. **Before a live run.**
   - Until amendment 17 and the block list, `EndpointTransport` refuses without the live switch, and `WebWrapper` without a block list raises `BlockListMissing`.
   - The stage's tests can use `StandInWrapper` and `StandInHarness` from `tests/optim/test_spec_loop_web_values.py`.

## Known limits

- **PDF pages are skipped.** A PDF, or any page that is not text, is skipped by its content type. P-S1's audit matches a saved page's bytes as text, and a PDF's text sits in compressed streams. Reading one would need a package, and nothing is installed.
- **No conversion.** A value is kept only as the page prints it: no unit conversion, arithmetic or rounding. A page that prints the value in another unit gives nothing.
- **Page length.** The values call sees at most 10 pages, each cut at 15 000 characters. A value printed further down a long page is not seen.

## Read, and not read

- **Read on this branch:**
  - `B-S1.md`: H3, the rules for a helper, "Decisions received" and "Answers to the helpers' questions";
  - `values_agent.py`, `proposals.py`, `templates.py`, `writer.py`, `stage.py` and `__main__.py`, all read only.
- **Read on `origin/sprint/dec7` at its head when read**, by `git show`:
  - `RULES.md`;
  - `briefs/AMENDMENTS.md`: amendments 13, 14 and 16;
  - `STRUCTURE.md`: sections 7 and 9.
- **Read on `sprint/int-gen-1` at `0172814`** (its head, the build of 15:57), by `git show` and a scratch export:
  - C-R's `web_wrapper.py`;
  - B-S2's `agents/_harness.py`;
  - P-S1's `tools/paper/audit_open_book.py`.
- **Read on `origin/sprint/c-r-rehearsal` at `c056f8c`:**
  - C-R's note `progress/C-R.md`;
  - `tools/sprint/run_case.py`, its flags.
- **Not read:** `FREEZE.md`; anything under `C:\work\test sets`; any test run folder; a publication of a test; a sprint file at an older commit; a folder `C:\work\S2S_handover_*`; a file of Claude's auto-memory; `.env`.
