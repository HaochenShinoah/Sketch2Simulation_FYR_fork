# Design panel of 4 December: the bed search in the closed loop (part `reaction_closed`)

Written by the advising session's design panel (two mappers, three designers, two judges, one synthesis; read only; the code at build 69fe5de, B-S1's note at 3558c592). It is advice. What is ordered is what `briefs/AMENDMENTS.md` orders (amendments 108 and 109); where this page and an amendment differ, the amendment wins. Line numbers written RS... refer to `sketch2sim/optim/reaction_step.py` at that build.

The evidence labels used below are those of the panel's brief (facts of the sixth try on the bench, from B-S1's note):
- E1: in three of the four calls of `reaction` on the closed loop (rounds 12, 22 and 24, the same start state) the first bed starts short of its band; its first trial is a full doubling, which takes the exit past the limit; two steps back find a met volume half a doubling above the start.
- E2: the second bed is met short of its band at its start volume (its base component is converted), yet its search climbs on with a flat exit, because a trial that is closer by any amount sets the count of trials that came no closer back to 0.
- E3: nothing reads the column or a Recycle between a call's first write and its end, so the records do not say at which trial the column fell. A hint only: the door's settle seconds per release.
- E4: in the fourth call (round 30) the first bed's first read, made before any write, was short of its band by more than eight band widths at a volume that an earlier call had read inside the band; between the two calls the column had been brought to the same purity with another specification pair held.
- E5: the early end of amendment 98, 98.4, does not fire in these cases.

The rule ids: N = for the seventh try, X = for the try after it, L = later. An id is a label of this page only.

## 1 Recommendation

FRAME. Take judge_builder's two pieces for the seventh try as the frame. Add the guard and the hand-offs from design_loop_feedback and design_sequence_fixed_point for the try after it. Add judge_breaker's probe, run beside the try. Leave the loosen-and-ramp sequence for later.

WHY. reaction_closed passes only when the reaction record comes last and the loop around it is whole. So the last reaction call must either (a) write nothing, because every bed reads met at its first read, or (b) make writes that the column and every Recycle follow. Today neither can be counted on:
- The step makes needless writes. Bed 2 climbs up to about 16 times its volume (4 to 5 releases per call in the sixth try; the 9 doublings were the fifth try). Bed 1's first move is a full doubling.
- The step is blind to a fall, so a bed is "met" on a feed that is not the closed loop's.
- The spec loop circles: repeated calls from the same checkpoint, then repairs that change the column's pair, which moves bed 1 by 8 band widths (E4).

Two facts remain unproven, and every design rests on them:
1. Does the fall come from the size of a move or from the met state itself? The hint is mixed. Rounds 12, 22 and 24 fell at the first write, a doubling past the limit. In round 30 the loop followed the 2x write and the 4x write (the 4x past the limit) and fell only on the moves back down.
2. Does writing a length back restore a fallen column?
So build now what is cheap, general and valid on either answer, and measure both facts.

NOW (seventh try).
R-S1, in mode closed_loop only (mode build unchanged), mostly as amendment 108 already orders:
- The first step is a fraction of a doubling (the ruled row). After it, bounded secant steps in ln(length) aim at the band. There is no quadratic guard and no soft cap across passes.
- Nothing is written at or beyond the shortest length that read past the limit in the same call.
- A trial in the band stops the search on either side of the band centre.
- A converted bed ends through the existing _why_short as soon as it names base_component_converted. This is the fallback that fires whatever the start conversion is.
- A bed whose start read shows every law's base converted (or at a trace), with the exit and the inlet short of the band, ends with no write. This needs a new helper, because _conversion reads laws[0] only.
- The away count compares with the best trial, not the previous one, and counts only full-doubling steps. Its threshold is no bench reading; I advise tol itself, the measure that _why_short already uses.
- The loop read that the release returns is copied into each trial row.

B-S1: a reads-only loop reader on the door (column_state and recycle_reads, the pass test's own functions). LoggedBlock.release calls it after the settle and returns it under "loop". It is logged and decides nothing.

Probe on the bench (B-S1, beside the try): from the RCY-2 checkpoint, each arm from a fresh reopen:
- a release with no write;
- bed 1 +1 doubling, then a write-back of the start length;
- bed 1 +0.5 doubling in one write;
- bed 1 +0.5 doubling in four steps of 1/8;
- bed 2 x2 alone.
Read the loop after every release. About 10 releases. The probe decides between move size, path and end state, and whether a write-back restores the loop.

NEXT (try eight, once the reads and the probe say a fall is path-made and recoverable):
- The guard. Only trials made on a whole loop count. On a fall, the step writes back the last whole length once and reads again. If the loop is restored, the move ceiling halves and the search goes on with clipped moves. If it is not restored, or on the bed's second fall, the call ends loop_fell: no more writes, met false, error None.
- Stage-only hand-offs: volume_reference_m3 per bed; the halved ceiling carried to the next call; the previous record, for a no-write hold of a bed met short.
- In reaction_closed, B-S1 refuses at 0 releases a reaction call on a loop that is not whole, and a repeat of a fallen call from the same state.
- After loop_fell: a column repair on the SAME pair, the beds at their last whole lengths, then a reaction call last, which should write nothing.
- The part stops loop_bound when the carried ceiling reaches its floor.

If the probe says END STATE (+0.5 doubling fells the column however it is reached), no change to the reaction step passes the part. The cure then lies in the column's pair and goal (B-S1), and the guard only stops false mets.

LATER: the loosen-and-ramp continuation with a reaction call between ramp steps, and its test for contraction. It applies only where the column's start pair lacks the purity. On cs4 it is empty (N = 0), and the ramps there are fragile. Also later: a checkpoint save after a whole-loop reaction call, so a reset does not lose the met volumes, and a time_left on the door.

Bound after NOW: bed 1 about 2 to 4 releases per call, never past the limit. Bed 2 takes 0 releases, or 2 plus 1 write-back (longest trial about 2^0.4 of its start, against about 2^4 today).

## 2 Rules

### N1-closed-loop-step (owner R-S1, priority now)

Mode closed_loop only; _search stays as it is for mode build.
- Work in u = ln(length) with f as today (RS1634).
- The direction d comes from f0, as at RS1714.
- The first move is |du| = ln(row BED-CLOSED-FIRST-STEP), the ruled fraction of a doubling, a placeholder until it is measured.
- After each known same-side trial with |f| > tol, the radius tau grows to min(2*tau, ln 2).
- Once two known same-side trials exist: du = (f_aim - f_lo)/m, with m the secant over the last two and f_aim inside the band.
- The secant step is used only when its sign equals d and d*m*|du_prev| > 0. Otherwise du = d*tau.
- The step is clipped to |du| <= tau.
- The unknown-read cap (RS1719-1720) and the volume cap (RS1721-1722) are unchanged.
- After a sign change, today's Illinois runs (RS1747-1770).
- No quadratic guard.

Test: A fake with an S-curve in ln(V), whose exit is past the limit at one doubling: no write past the limit, and the end is in_band within 4 trials. A min bound with the exit falling with volume ends in_band. Every mode-build test passes unchanged. The budget is respected.

### N2-no-write-past-a-past-limit-length (owner R-S1, priority now)

Per bed per call, U = the shortest length that read known and past the limit (sign*(T - limit) > 0), from a trial longer than some trial that read short. Before each write x with d = +1: if x >= U*(1 - READ_BACK_REL_TOL), then x = sqrt(lo*U). No soft cap across passes (it is dropped).

Test: A fake whose first trial overshoots: no later write lies at or above U, and the Illinois points stay inside [lo, U].

### N3-in-band-either-side (owner R-S1, priority now)

Mode closed_loop: after every known trial in the stepping phase, |f| <= tol returns in_band at once, also when f > 0. Only f > tol opens a bracket.

Test: A trial that lands in the band's upper half ends in_band with no Illinois trial and no write-back.

### N4-converted-end-via-why_short (owner R-S1, priority now)

Mode closed_loop: after EVERY known same-side trial (not only when away == 0 and step > 1, as at RS1733), evaluate _why_short(inside, best, end, ...) on the trials so far. If it returns base_component_converted, the search ends with that reason. The kept length is today's: the smallest within tol of the best (RS1652-1666). The met-short branch (RS1677-1680) then applies. No new row.

Test: A flat converted bed with a jitter of 0.5*tol ends after 2 trials longer than the start, plus 1 write-back, and is met short. A slowly rising bed (gain > tol per step) whose conversion is below full is not ended.

### N5-converted-at-start-no-write (owner R-S1, priority now)

Mode closed_loop. All of the following must hold on the start read trials[0]:
- it is known;
- sign*(T0 - limit) <= 0 and _short(T0);
- _short(T_inlet);
- for EVERY distinct law base (a new helper, not _conversion's laws[0]): the inlet holds at most the trace, or the conversion is >= BED-CONV-FULL;
- no conversion of a base above the trace is None.
Then search_end = converted_at_start, why = base_component_converted, levelled = T0, no write, and the bed is met short by the existing test. Otherwise N1 runs.

Test: Two laws, the second's base not converted: the search runs. All bases converted and the exit short: 0 writes, met short. The exit inside the band: in_band as today. A bed at light-off (conversion below full): it searches.

### N6-away-against-best (owner R-S1, priority now)

Mode closed_loop: away counts only on steps whose |du| equals ln 2 (a full doubling) and on a known same-side trial. Such a trial is closer iff d*(f - f_best) > the ruled threshold row. Advice for that row: tol (BED-SIZE-TOL-K), the measure _why_short uses for 'no closer', not the bench's printed 0.01 K. A closer trial sets away = 0, otherwise away += 1; away >= 2 ends two_steps_no_closer. Smaller steps never count.

Test: A healthy slope with small first steps is never ended early. A flat unconverted bed ends after 2 full doublings past its last real gain. Under jitter below the threshold, there is no reset.

### N7-loop-read-returned-by-release (owner B-S1, priority now)

In the closed_loop parts (reaction_resize, reaction_closed), the stage sets door.loop_read to a closure:
- column: column_step.column_state(lookup, case) reduced to {converged: True|False|None, active_pair};
- recycles: {id: state or None} from recycle_reads(lookup, plan.places, STATES).
Reads only: no write and no run. LoggedBlock.release, after _settle and when door.loop_read exists, calls it and returns {seconds, settle_reads, loop}. It also logs loop in block_release. A read error gives None for that member, never an exception. Absent elsewhere.

Test: A fake door: release returns the loop key with a column and N Recycles. A raising read gives None. No door.loop_read: the return is identical to today's. The read makes no put and no release.

### N8-trial-record-fields (owner R-S1, priority now)

Each closed_loop trial row adds:
- rule (start | first | step | secant | middle_below_U | illinois | write_back);
- f_K;
- move_doublings, from the previous whole read;
- settle_s and loop, copied from io.release()'s return, which trial() discards today at RS1619.
The result adds:
- loop_at_start, from getattr(io.block.door, 'loop_read', None)() before the first write;
- loop_at_end;
- past_limit_trials and writes per bed.
No decision is taken on loop.

Test: With a fake loop reader, every trial row carries loop, and the result carries loop_at_start and loop_at_end. Without one, the rows equal today's apart from rule, f_K and move_doublings.

### N9-bench-probe (owner B-S1, priority now)

On cs4, from the recycle:RCY-2 checkpoint, each arm from a fresh reopen, with the N7 loop read after every release:
(0) a release with no write;
(A) bed 1 x2, then a write-back of the start length (is the loop restored?);
(B) bed 1 x2^0.5 in one write;
(C) bed 1 to x2^0.5 in four writes of 1/8 doubling;
(D) bed 2 x2 alone.
About 10 releases. Reading:
- A falls and B holds: move size.
- B falls and C holds: path.
- B and C both fall: end state.
- D falls: bed 2's trials matter.
Case values stay outside the repository's tests.

Test: Its own record: one line per release with the arm, the write, settle_s and the loop.

### X1-guard-on-whole-loop (owner R-S1, priority next)

With the stage-only key loop_guard true, G = the members reading converged in loop_at_start.
- A trial counts only if every member of G reads converged after its release; None counts as fallen.
- A fallen trial never enters f, best, inside or _why_short, but it costs budget.
On a bed's first fall:
- write back its last whole length (1 release) and read the loop;
- if restored: ceiling c = |move that fell|/2 doublings; every later move from the anchor is clipped to c, and c never grows in the call;
- if not restored, or on the bed's second fall: end loop_fell. No more writes for any bed, met false for every bed, error None. The record carries fell_at {bed, pass, trial, length, move_doublings}, restored, last_whole_length_m and move_ceiling_doublings.

Test: A fake loop that falls above a move size and recovers on the write-back: continues clipped, ends met on a whole loop. A fake that does not recover: loop_fell after 1 write-back with no further write. No key: today's behaviour. Bound: at most 2 extra releases per bed per call.

### X2-stage-only-handoffs (owner B-S1, priority next)

Every reaction call in a closed_loop part, by rule, fixed menu or builder, gets keys the builder neither sees nor gives:
- volume_reference_m3 = {bed: volume_m3} from the record on which part reaction passed;
- move_ceiling_doublings = {bed: c} from the last record of this part that holds one;
- previous = the beds of the last record of this part whose loop_at_end was whole and whose column held the same active pair and goals (K);
- loop_guard = true.
R-S1 adds the last three to CLOSED_LOOP_KEYS with type checks: c in [2^-H, 1], H a new row BED-LOOP-HALVINGS-MAX (a placeholder).

Test: The builder's form cannot carry these keys. A flat volume_reference_m3 is refused as today. The cap counts from the reference across calls. The ceiling is carried and only halves.

### X3-held-no-write (owner R-S1, priority next)

Mode closed_loop with previous given. A bed is held (no trial, search_end held_short:<reason>, met short) iff all of these hold:
- previous met it short for a reason r not in (None, used_up);
- its first read now has the same length within READ_BACK_REL_TOL;
- its exit is within tol of previous;
- its conversion is >= previous - (1 - BED-CONV-FULL);
- the exit and the inlet are short.
These are the conditions of the snapshot rule at RS1282-1288.

Test: Same state: 0 writes. Exit moved more than tol: it searches. No previous: it searches.

### X4-reaction_closed-order (owner B-S1, priority next)

In reaction_closed, B-S1's rules around the reaction call:
- Refuse a reaction call before any write when the stage's read shows the column unconverged or any Recycle not converged (reaction_on_fallen_loop, 0 releases).
- Refuse one whose start digest (bed lengths, active pair and goals, loop states) equals that of an earlier call of the part that ended loop_fell (repeat_of_fallen_call).
- After loop_fell: repair the column on the pair held at the call's start, without a case reset, the beds standing at last_whole_length_m; then a reaction call. A reaction call is always the last action.
- When the carried ceiling is at its floor and a call falls, stop with loop_bound.
- The fixed menu's reset_and_run is replaced by this order.

Test: Fake stage: the refusals cost 0 releases. After loop_fell the next actions are a same-pair column call, then reaction. A repeat is refused. The part ends with a reaction record or a named stop.

### L1-loosen-ramp-continuation (owner B-S1, priority later)

Only where the held final pair lacks the purity in its start pair (a ramp start exists): column on the same pair at the ramp's start goal, then a guarded reaction call, then after each of the COLUMN-PURITY-STEPS ramp steps a guarded reaction call, so the last is a reaction call. Stop sequence_not_contracting when the largest bed move does not shrink between calls at the same goal. Skipped where N = 0 (cs4).

Test: A fake whose returned feed depends on the goal: it converges in at most N+2 calls; the named stops fire.

### L2-whole-loop-save (owner B-S1, priority later)

After a reaction call whose loop_at_end is whole and whose beds are met, save the case as a checkpoint inside the part, so that a reset does not lose the met volumes.

Test: A reset after such a call restores those bed lengths.

### L3-door-time-left (owner B-S1, priority later)

Give the door a time_left callable in the closed_loop parts, so that BED-PASS-TIME-MARGIN acts (RS622-626).

Test: Under a short deadline a further pass is held back with passes_end time_left.

## 3 Interface

NOW, reads only. The stage sets door.loop_read in the closed_loop parts. It returns:
{"column": {"converged": True|False|None, "active_pair": [..]} or None, "recycles": {recycle_id: state or None}}
- It is built from column_step.column_state and stage.recycle_reads, the pass test's own functions.
- No write and no run.
- A failed read gives None for that member.

LoggedBlock.release() returns {"seconds", "settle_reads", "loop"}. The "loop" key is present only when door.loop_read exists, and the block_release log line carries it too.

The reaction step:
- copies settle_s and loop into each closed_loop trial row, together with rule, f_K and move_doublings;
- adds to its result loop_at_start (read by getattr(io.block.door, 'loop_read', None) before the first write), loop_at_end, past_limit_trials and writes per bed;
- returns the new search ends converted_at_start and base_component_converted (early).
No params change now.

NEXT. Stage-only params, which the builder neither sees nor gives:
- volume_reference_m3: {bed: m3}, from the record on which part reaction passed;
- move_ceiling_doublings: {bed: c in [2^-H, 1]};
- previous: {bed: {volume_m3, outlet_temperature_C, conversion, short_of_band}} from the last record of the part with a whole loop under the same pair and goals (K);
- loop_guard: true.
Result additions: loop {guard, at_start, at_end, end: kept | loop_fell | no_guard, falls, go_backs}. Per bed: fell_at, restored, last_whole_length_m, move_ceiling_doublings. The new ends held_short:<reason> and loop_fell. After loop_fell the step writes nothing more and returns with error None.

## 4 What the next try's records must show

- For each release inside each reaction call: the bed, the trial index, the rule that chose the write, move_doublings, f_K, settle_s, and the column's converged flag and active pair plus each Recycle's state, from the N7 reads.
- For each reaction_closed call: the index of the first release after which the column or RCY-2 reads unconverged, its move in doublings, and whether that trial was past the limit. Is it bed 1's first write, a later bed-1 write, or a bed-2 write?
- past_limit_trials per call. Expected 0.
- For bed 2 in each call: the start conversion of every law's base against BED-CONV-FULL, the search_end (converted_at_start or base_component_converted), the writes (expected 0, or at most 2 plus 1 write-back) and the longest trial relative to its start.
- Releases per call (expected about 2 to 4) and how many calls wrote nothing.
- Whether loop_at_end inside the step equals the stage's pass-test read after the call, which tests whether a read taken after IsSolving goes False is stale.
- The seconds that one loop read costs after a release.
- Settle seconds beside the loop reads, to replace the settle-time hint of E3 with a reading.
- Whether the fixed action's first reaction_closed call now leaves the column converged at the sheet's purity with every Recycle converged. If so, the part passes there.
- After any same-pair column repair: bed 1's first read in the next reaction call, in band widths from its band. This is the fixed-point test.
- The probe (N9), arm by arm: the loop after each release, and whether the write-back in arm A restores the column and RCY-2. This decides between path and end state, and whether X1's write-back can work.
- Model calls used in reaction_closed, and how many were refused or repeated calls.

## 5 Open risks

- End state: if the column cannot hold the sheet's purity on its pair at bed 1's met feed, however the feed is reached, no reaction-step rule passes the part. The cure then lies in the column's pair and goal (B-S1), and this is not designed here.
- Repairing a fallen column on the same pair is fragile on the bench: in the sixth try, start halves failed 9 of 20 times and ramps on purity with reflux ratio stopped at step 1 every time. 'final' is refused on an unconverged column, and 'both' clears its estimates.
- Whether writing a length back restores a fallen column is unmeasured until the probe runs.
- N5 may not fire on the bench: the start conversion is not shown to be at or above full. N4 is the fallback and costs 2 small trials plus a write-back.
- N2 within the call can hold bed 1 below a volume that a later pass needs, after bed 2 moved its feed. It is rare while bed 2 writes nothing, and it shows as not met with the reason recorded.
- Light-off in mode closed_loop: N6 can end a bed that only lights off further up. This is limited to full-doubling steps and a threshold of tol.
- The value of the first step is a placeholder. A step too small spends releases on a bed that needs 1.3 doublings (E4).
- Pair dependence: a builder call that changes the column's pair moves the fixed point by many band widths, and X2 drops previous when it does.
- A reset loses met volumes until L2 is built. The volume cap compounds from call to call until X2's volume_reference_m3 is handed.
- The test fakes are memoryless (LoopFake). Nothing pins behaviour on a fallen loop until a fake with falls and path dependence is added.
- The CALL_LIMIT of 40 model calls was the binding limit in the sixth try.
- BED-PASS-TIME-MARGIN stays inert until L3.

## 6 Where the panel disagreed

- First move size: design_loop_feedback starts at a full doubling (c = 1); design_step_alone at 1/4; design_sequence_fixed_point at 1/2; amendment 108 rules 1/8. I keep the ruled fraction as a placeholder row and reject c = 1. A full first move is the very write that preceded the fall in rounds 12, 22 and 24.
- What the fall is: design_step_alone treats a write past the limit as the cause. judge_breaker points out that in round 30 the loop followed the 4x write past the limit and fell only on the moves back. I side with the breaker: N2 is kept as cheap hygiene, not as the cure, and N9 decides.
- Bed 2's release count: the maps and designs use the fifth try's 9 doublings plus a write-back. judge_builder's correction stands: 23 releases over rounds 12, 22 and 24, so about 4 to 5 per call for bed 2, up to about 16x.
- N5 (converted at start, no write): judge_builder favours it; judge_breaker doubts it fires on the bench, because _conversion reads laws[0] only and the converted reason can come from a long trial. I build it with every law's base checked, and add N4 (design_sequence_fixed_point's SQ3(b) through _why_short) as the fallback that does not depend on it.
- The noise row of design_step_alone (0.03 K, three times a printed 0.01 K) is rejected by both judges as a bench number. I keep the ruled threshold row but advise tol as its value, and keep design_step_alone's limit to full-doubling steps, without which a small first step would be counted as 'no closer'.
- Guard timing: judge_breaker wants the loop read built first and the guard soon after; judge_builder wants reads now and the guard after the try. I take reads now, returned from release and recorded in each trial row, with the guard next, because its write-back step is unmeasured until the probe.
- The guard's form: design_loop_feedback allows H+1 falls with go-backs; design_sequence_fixed_point ends at the second fall. I take the second fall as the end, plus the ceiling carried between calls from design_loop_feedback, which judge_breaker found missing in design_sequence_fixed_point.
- A loop not whole at the call's start: design_loop_feedback leaves those members out of the guard; design_sequence_fixed_point refuses the call. In reaction_closed I refuse, by the stage, at 0 releases. Leaving members out stays only for reaction_resize, where the column may start unconverged.
- Loosen-and-ramp (design_sequence_fixed_point Q2-Q4, and B-S1's planned item 2): both judges find it empty on cs4 (N = 0) and fragile. I defer it to later. From B-S1's plan I keep for next only these: one pair held, the met volumes surviving the repair, and a reaction call last.
- design_step_alone's soft cap across passes and its quadratic guard are dropped, as judge_builder advises.
