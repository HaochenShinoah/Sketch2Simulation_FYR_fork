"""The reaction step of the build stage (STRUCTURE.md, section 8).

Mode ``build``: one reaction set is built from the user's kinetics inside one basis
change, under a new name made from the reactor's unit id. It is attached to every
plug-flow bed of that reactor. Each bed's volume is written through its tube length.
After the release the beds are read, and each bed is sized by trial towards the bed-exit
temperature limit of the user sheet: one trial is hold, write the length, release, read.
Each bed's result says why its search ended (``search_end``, one of ``SEARCH_ENDS``), and the
trial budget its search had (``trial_budget``: the one given, else the row BED-TRIALS, raised
to the row BED-TRIALS-MIN where it is lower).
A temperature limit is one that no bed's exit passes; it is also the bed's sizing target
only where the exit can reach its band. A bed whose every known trial lies inside its limit
but short of its band, and whose exit cannot come closer at its present feed, is met short
of its band, and its result names why (``short_of_band``, one of ``SHORT_OF_BAND``): a trial
converted at least the row BED-CONV-FULL of the base component; its search ended
``two_steps_no_closer``; or the trial budget ended it while the exit still crept towards its
band, by no more at its last doubling than at the one before, over at least a fourfold
volume (in mode closed_loop also where the exit had already levelled where the call found
the bed: ``exit_levelled``, below). None counts unless the exit has levelled off: at least
two trials are longer than the shortest one whose exit lies within BED-SIZE-TOL-K of the
exit nearest the band, and every such trial lies within BED-SIZE-TOL-K of that exit too;
and, but where the base component is used up, the exit came closer at least once. Where it
never did, the bed is met short of its band only where, at its three longest trials, the
base component reacts measurably and each exit lies no further from the band than its inlet,
and either the conversion reached a plateau over at least a fourfold volume, its last step
no larger than the one before (both signed, give or take a tenth of 1 - BED-CONV-FULL) and
at most 1 - BED-CONV-FULL in size, up or down (``conversion_levelling_off``), or each exit
rose towards the band and the three exits, extrapolated to a full conversion of the base
component, agree and lie short of the band (``short_at_full_conversion``). So an exit that
fell back by more than BED-SIZE-TOL-K after rising (a response that is not monotonic may
peak between two trials), that moved away from the band as the bed grew (a reaction of the
opposite heat may lead), that only held or dipped with neither reason (a light-off may come
later), that still came closer by more than BED-SIZE-TOL-K at its last trials, or whose rise
grew at its last doubling is not met so; nor is a bed whose inlet, the exit at no volume,
lies in or past its band (the band then lies at a smaller volume than the trials). Such a
bed keeps the smallest volume tried whose exit lies within BED-SIZE-TOL-K of the exit
nearest the band, when its trial there reads within BED-SIZE-TOL-K of that exit again. These
are tests on the trials: the exit comes no closer within the volumes tried, which a peak
narrower than the gap between two trials, or a change beyond the longest trial, can escape.

A bed whose inlet holds at most a trace of every reaction's base component (each one's mole
fraction at most the row BED-BASE-TRACE) runs no search: no volume moves its exit. Where an
earlier bed of the same reactor reacted in the same pass (it converted at least 1 -
BED-CONV-FULL of the first reaction's base component), such a bed is met with no sizing target
when it solves and its exit does not pass its limit, and keeps its volume
(``used_up_by_an_earlier_bed``). Where none did, it is not met
(``no_base_component_reaches_the_reactor``): a reactor that no base component reaches is never
met, in either mode. The step reads a bed's conversion on the first reaction's base component,
and only where that lies above the trace; a bed where it does not, while another reaction's
base component does, runs no search and is not met either (``first_base_component_absent``).

Mode ``closed_loop`` ("size on the closed loop") builds nothing: on the set and the beds
that mode ``build`` made, it repeats the bed-by-bed sizing in passes until no bed is off
its band, at most ``max_passes`` passes (the row BED-PASSES-MAX of step_defaults.csv
unless the caller sets fewer). Sizing a later bed can move an earlier bed's outlet: that
is why the passes repeat. Each trial is a release with every loop closed, so the passes
count in the caller's clock: where the caller's door gives the seconds left (``time_left``),
a further pass starts only where they hold the row BED-PASS-TIME-MARGIN (rule 24) times the
longest pass so far; the result's ``passes_end`` says how the passes ended. A bed met
short of its band at its sizing is off its band at the
snapshot when its exit has since moved by more than BED-SIZE-TOL-K, when it no longer lies
short of its band inside its limit, or when its base component's conversion has fallen by
more than 1 - BED-CONV-FULL (a richer feed may let more volume bring the exit closer). A bed
met as used up by an earlier bed is judged again at the snapshot, by the rule above on what the
snapshot reads. A pass in which every bed ended ``no_base_component_reaches_the_reactor`` or
``first_base_component_absent`` is the last: it wrote nothing, so no later pass reads otherwise. So is
any other pass that made no release (``no_bed_moved``: the next pass would read the same), and a pass with a
release after which no bed stands at another length, where the loop reads whole after the step's last release and
either no bed off at the snapshot ran without a search in the pass (it made no release of its own, or its state in
any of the snapshot's three tests changed since its sizing in the pass: 118.2, item 3, and the word of 20:36 UTC on
4 Dec, item 3; a bed bound after a fall never counts so, as no later pass searches it: the advising session's word
of 19:40 UTC on 4 Dec, item 4), or the pass before stood too, with such a bed, and every bed ended its search as
there (``no_bed_moved``; amendment 121). The
result is read
from the end snapshot: ``met`` is true only when, at the end, every bed is within its band
or met short of it; each bed also carries its own ``met``
from its last sizing (``sizing_met``), which a caller with one pass reads, and that
sizing's ``search_end`` and ``short_of_band``.

With the caller's ``loop_guard`` (X1 of the panel's page of 4 Dec, as amended in
amendment 115, 115.4, and the advising session's word of 16:58 UTC on 4 Dec), mode
``closed_loop`` judges the loop after each trial's release (``block.loop_state()``): a
trial that reads it not whole enters no test, the bed's last whole length inside its limit
(else its last whole length), other than the length whose write fell, or, where none is
left, the length of the trial before the one that fell, is written back, and the bed ends
``loop_bound`` (the loop whole again: the bed stands there, not met, and writes nothing more
in the call) or ``loop_fell`` (not whole: nothing more is written for any bed, and no bed is
met). With the caller's ``previous`` (X3), a bed that reads as the last call of its part
left it, met short of its band, is met so again with no write (``held_short``); with its
``move_ceiling_doublings`` (X2), no step of a bed's search, nor of its walk back to the
length it keeps, is longer than the ceiling given. Each of the three acts on its own.

The step holds no write of its own: every COM call goes through the door's block,
``block.call(label, fn, record)``, with the registry id of the member as its label, and
the solver is held and released only through ``block.hold()`` and ``block.release()``.
It reads only what the caller passes: the D0 record, the reactions and limits of
``reactions.json`` (:func:`read_reactions`) and the parameters (:func:`check_params`).
A value the step cannot convert by a named rule is a named stop with a question.
"""

from __future__ import annotations

import csv
import json
import math
import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .design_basis import Reaction

SESSION_ERRORS = ("SessionError", "SessionTimeout", "StartRefused", "RestartLimit")
"""The session's errors (``sketch2sim.optim.hysys``), told by name so that the step
imports nothing of the session: after one of them the case is gone (``fatal``)."""

FORMAT = "s2s-reactions-1"
STEP = "reaction"
R_GAS = 8.314462618
"""The molar gas constant in kJ/(kmol K), which is also kPa m3/(kmol K) (CODATA 2018)."""
SENTINEL = -32767.0
PFR_TYPE = "pfreactorop"
DEFAULTS_PATH = Path(__file__).with_name("step_defaults.csv")
FIRST_VOLUME_RULE = "first_volume_inlet_rate"
BASIS_CODES: Mapping[str, int] = {"concentration": 3, "partial_pressure": 2}
BASIS_UNITS: Mapping[str, tuple[str, str]] = {
    "concentration": ("kgmole/m3", "kgmole/m3-s"),
    "partial_pressure": ("kPa", "kgmole/m3-s"),
}
VAPOUR_PHASE = 0
GAS_REGIMES = ("homogeneous_gas", "heterogeneous_catalytic")
RATE_VOLUMES = ("bed_volume", "reactor_volume")
BED_KEYS = ("volume_m3", "diameter_m", "pressure_drop_kPa", "segments")
PARAM_KEYS = ("beds", "trial_budget")
MODES = ("build", "closed_loop")
REFERENCE_KEY = "volume_reference_m3"
"""The parameter of mode ``closed_loop`` by which the caller gives, per bed name, the volume that the row
BED-VOLUME-MAX-RATIO multiplies for the bed's volume cap (:data:`VOLUME_RATIO_ROW`): the volume as mode build left
the bed, the same in every call, so that no call that starts where an earlier one grew a bed compounds the cap
(the review of the cap, finding 2). A bed that it does not name is capped at the row times its volume at the start
of the step."""
GUARD_KEY = "loop_guard"
"""The parameter of mode ``closed_loop`` by which the caller, never the builder, turns on the guard on a whole loop
(X1 of the panel's page of 4 Dec, as amended in amendment 115, 115.4, and the advising session's word of 16:58 UTC on
4 Dec): true or false (:data:`LOOP_BOUND`, :data:`LOOP_FELL`). With it true, the block must give its reads of the loop
(``loop_state()``), else the step stops before any write."""
CEILING_KEY = "move_ceiling_doublings"
"""The parameter of mode ``closed_loop`` by which the caller gives, per bed name, the move ceiling that an earlier call
of its part left (X2): no step of the bed's search moves its length by more than this many doublings, and where the
write of the kept length after the search would, the bed walks there in equal steps of at most the ceiling (way (a) of
the advising session's word of 19:40 UTC on 4 Dec, item 3, and amendment 132, 132.2, item 2 (f); :func:`_size`); a
number from 2**-H to 1, H the row BED-LOOP-HALVINGS-MAX (:data:`HALVINGS_ROW`), or None. It acts with or without the
guard (:data:`GUARD_KEY`)."""
PREVIOUS_KEY = "previous"
"""The parameter of mode ``closed_loop`` by which the caller gives, per bed name, the bed as the last call of its part
on a whole loop left it (X3): its ``volume_m3``, ``outlet_temperature_C``, ``conversion``, ``short_of_band`` and ``met``
(:data:`PREVIOUS_FIELDS`; a bed that call reported off is never held); other keys of the bed are not read
(:data:`HELD_SHORT`). It acts with or without the guard: that the loop was whole is the caller's to know."""
PREVIOUS_FIELDS = ("volume_m3", "outlet_temperature_C", "conversion", "short_of_band", "met")
"""The keys of each bed's object in :data:`PREVIOUS_KEY` that mode ``closed_loop`` reads (:func:`_guard_problems`,
:func:`_held`, :func:`_size`), the first three of them numbers; a tuple that a caller's test can pin against (amendment
133, 133.7, item 2 (b): B-S1's, 133.6, item 5)."""
CLOSED_LOOP_KEYS = ("trial_budget", REFERENCE_KEY, GUARD_KEY, CEILING_KEY, PREVIOUS_KEY)
"""Mode ``closed_loop`` keeps each bed's geometry and its set: the agent chooses only the trial budget; the caller
gives :data:`REFERENCE_KEY`, :data:`GUARD_KEY`, :data:`CEILING_KEY` and :data:`PREVIOUS_KEY`. Mode ``build`` takes
none of the caller's keys (:data:`PARAM_KEYS`)."""
CALLER_KEYS = (REFERENCE_KEY, GUARD_KEY, CEILING_KEY, PREVIOUS_KEY)
"""The keys of mode ``closed_loop`` that the stage gives and the builder never gives (the advising session's word of
19:40 UTC on 4 Dec, item 5; its readers' r_guard-3): the stage refuses them in a builder's parameters."""
PASSES_ROW = "BED-PASSES-MAX"
PASS_TIME_ROW = "BED-PASS-TIME-MARGIN"
"""The row of step_defaults.csv that gives how many times its longest pass so far the time left must hold before mode
``closed_loop`` starts a further pass: at least :data:`PASS_TIME_MIN` (rule 24)."""
PASS_TIME_MIN = 3.0
"""Rule 24: every budget, cap and deadline is a safety net of at least three times the measured need."""
VOLUME_RATIO_ROW = "BED-VOLUME-MAX-RATIO"
"""The row of step_defaults.csv that gives how many times its first volume a bed's sizing may try at most: in mode
``build`` the volume its sizing starts from; in mode ``closed_loop`` the volume that the caller gives for the bed
(:data:`REFERENCE_KEY`), else its volume at the start of the step (the passes of one call do not compound the cap;
a later call does, unless the caller gives the reference); a number above 1. The search tries doublings only and
ends ``volume_cap`` before the first doubling above the cap, so that its longest trials lie a doubling apart, as
the tests of a levelled exit read them: a search from the first volume reaches the largest power of two not above
the row, and a search from below the cap more than half of it."""
PASSES_ENDS = ("settled", "no_base_component", "max_passes", "time_left", "no_bed_moved", "loop_fell")
"""How the passes of mode ``closed_loop`` ended (the result's ``passes_end``): no bed off its band after a pass; a
pass in which every bed ended ``no_base_component_reaches_the_reactor`` or ``first_base_component_absent``; the cap of
passes reached with a bed off; the time left (the caller's door's ``time_left``) did not hold a further pass;
``no_bed_moved``: any other pass that made no release, on any block (amendment 121, item 2: nothing was written or
released in it, so the next pass would read the same), or a pass after which no bed stands at another length and the
loop reads whole after the step's last release (``block.loop_state()``, :func:`_loop_whole`), where no bed that is
off at the snapshot ran without a search in the pass, or where the pass before stood too, with such a bed, and
every bed ended its search as there (amendment 121, item 3: a third pass would repeat the second). A bed that ran a
search counts as one that ran none where its exit at the snapshot lies further than BED-SIZE-TOL-K from the exit
that its own sizing last read at the length it kept, or from the one that its search read there before the write of
that length, or a read is unknown or not solved (:func:`_moved_since`; 118.2, item 3: another bed's trials and
write-back, or the bed's own write, moved the loop's state after its search), or, by the snapshot's other two tests
(the advising session's word of 20:36 UTC on 4 Dec, item 3; the review of 7a691e4, low 1), where its exit lies short
of its band inside its limit at the snapshot but not at its sizing's end or the other way round, or its conversion
moved by more than 1 - BED-CONV-FULL since its sizing's end, up or down. A bed ran no search in a pass where its
sizing made no release of its own, whatever its end (amendment 121, item 4: the ends of ``NO_SEARCH``,
``unknown_at_start``, ``no_limit`` (which never counts: with no limit no bed is off; the review of f6db8a8, nit 3),
``converted_at_start``, ``held_short`` and an end reached before any trial), save a bed bound after a fall
(:data:`LOOP_BOUND`), which writes nothing more in the call, so that a further pass cannot search it (118.3, item 5;
the advising session's word of 19:40 UTC on 4 Dec, item 4); a bed whose outlet reads unknown at the snapshot is off
(item 4 of the advising session's word of 16:26 UTC on 4 Dec, item 6 of its word of 16:31, its word of 16:58 on
finding 7, and amendment 121). Or, with the guard on (:data:`GUARD_KEY`), a bed's search ended :data:`LOOP_FELL`,
after which nothing more is written. A block that gives no reads of the loop, as the helpers' stand-in block, never
reads it whole, nor do reads that name no member: there the passes go on until another end (``settled``,
``no_base_component``, the time left), a pass that makes no release, or the cap (the review of f6db8a8, nit 2). With
the guard on, such a block reads the loop not whole after the first trial: the bed falls there (amendment 121, item
1; the review's low 1)."""
CONV_ROW = "BED-CONV-FULL"
TRACE_ROW = "BED-BASE-TRACE"
BUDGET_MIN_ROW = "BED-TRIALS-MIN"
FIRST_STEP_ROW = "BED-FIRST-STEP-DOUBLINGS"
HALVINGS_ROW = "BED-LOOP-HALVINGS-MAX"
"""The row of step_defaults.csv that gives H, in mode ``closed_loop``, in two uses, both through 2**-H doublings (not
the finest move that the search makes: a secant or Illinois step may move a bed by less; the readers' h_r_end-5 on build
7b4d6b8). A bed's move ceiling (:data:`CEILING_KEY`, and the ceiling that a fall leaves, :data:`LOOP_BOUND`) is never
below 2**-H doublings of its length; and a search under U ends :data:`PAST_LIMIT_BOUND` where a step would reach U with
its longest short length within 2**-H doublings of U (the advising session's word of 20:05 UTC on 4 Dec, amendment 127,
127.4, item 1). A whole number from 0 to :data:`HALVINGS_MAX` (X2 of the panel's page of 4 Dec), a placeholder set from
no measurement (the advising session's word of 16:58 UTC on 4 Dec, item 4). ``check_params`` refuses a bad row in every
call of mode ``closed_loop``, as any such call may read a length past the limit and then search under U (a good row also
bounds a given ceiling from below)."""
HALVINGS_MAX = 29
"""The largest H that the row BED-LOOP-HALVINGS-MAX may hold: a move of 2**-29 of a doubling changes a length by about
1.3e-9 of it, more than :data:`READ_BACK_REL_TOL`; one of 2**-30 by about 6.5e-10, which a read-back cannot tell from
no move."""
USED_UP = "used_up_by_an_earlier_bed"
NO_BASE = "no_base_component_reaches_the_reactor"
FIRST_BASE_ABSENT = "first_base_component_absent"
NO_BED = "no_plug_flow_bed"
"""The named stop where the D0 record holds no plug-flow bed of a reactor: ``met`` is never true for an empty list
of beds (amendment 85, 85.4, item 5), so the step refuses or stops by this name instead of judging no bed."""
VOLUME_CAP = "volume_cap"
"""The search end where a bed's sizing reached its volume cap (the row BED-VOLUME-MAX-RATIO times its first volume) with
its exit still short of its band (amendment 85, 85.4, item 5): its next doubling would pass the cap, and no trial is
longer, so no bed is met in its band at an absurd volume. Also where the trial budget runs out at that point: a
larger budget would try no longer bed."""
EXIT_LEVELLED = "exit_levelled"
"""The search end, in mode ``closed_loop`` only, where a bed's exit had already levelled where the call found it
(amendment 98, 98.4; (b1) of the advising session's word of 15:00 UTC on 4 Dec, as amended at 15:23, 15:32 and 16:26). Where the rule of a levelled exit (:func:`_why_short`) names the base
component converted on the known trials so far, checked after every known trial on the start's side, the search ends
here where (A) the exit rose by at most BED-SIZE-TOL-K per doubling of the span from the first trial within
BED-SIZE-TOL-K of the best to the longest known trial, or (B) every reaction's base component reads converted on the
latest known trial ((ii) of the advising session's word of 16:26 UTC on 4 Dec), and the bed is kept, as where any search ends so, at the smallest length within BED-SIZE-TOL-K of the best.
Otherwise (``exit_levelling_off``) only after a doubling that came closer, where the shortest trial within
BED-SIZE-TOL-K of the best is the start, the last three steps are doublings that shrink, the shrink not slowing, and
the start lies within BED-SIZE-TOL-K of the level they point to (:func:`_levelled_at_start`). Equal steps, a steady
climb, never end a search so, nor do steps that shrink too slowly or whose shrink slows."""
PAST_LIMIT_BOUND = "past_limit_bound"
"""The search end, in mode ``closed_loop`` only, where the search tries no more lengths below the bound U ((a) of the
advising session's word of 15:00 UTC on 4 Dec, as amended at 15:23 and 15:32): U, the shortest length that the call read
past the limit, bounds every trial of the bed in the call, and a step that would reach it goes to the geometric middle
of the longest short length and U. The end comes where such a step finds the longest short length within 2**-H doublings
of U, or at or above it (log2 of U over that length at most 2**-H; H the row BED-LOOP-HALVINGS-MAX,
:data:`HALVINGS_ROW`): the advising session's word of 20:05 UTC on 4 Dec (amendment 127, 127.4, item 1), in place of the
1e-9 of before and of the secant and the gain per doubling of item 4 of its word of 16:31, neither of which remains. At
H = 29 the end comes also where the middle would lie within READ_BACK_REL_TOL of U (the review of 1f729a3, low 1). The
record names how close to U the search came (:data:`BOUND_GAP_KEY`). The stated limit: a band narrower than 2**-H
doublings directly below U may be taken for a jump (one that a secant step reaches short of U is not: the review of
1f729a3, nit 2).
Where the trial budget runs out at a step that the rule ends, the end is this one too, as at the volume cap: a larger
budget would try no length below U; where it runs out first, the end is ``trial_budget_used``, as before item 4. The
bed is then met only as any search's end meets it (in its band, or short of it where the rule of a levelled exit gives
a reason). Where the loop moved away since U was read, the bound may lapse at the pass's start (:func:`_bound_lapse`).
"""
BOUND_GAP_KEY = "bound_gap_doublings"
"""The key of a bed's sizing in mode ``closed_loop`` (each pass's record of the bed and the result's bed) that says how
close to U its search came where it ended :data:`PAST_LIMIT_BOUND` (the advising session's word of 20:05 UTC on 4 Dec,
item 1): log2 of U over the longest short length, in doublings of the bed's length, at most 2**-H, or at H = 29 alone up
to about 2.9e-9 where the middle would lie within READ_BACK_REL_TOL of U (the readers' h_r_end-3 on build 7b4d6b8; 0 or
below where the bed started at or above U); None where the search ended otherwise or none ran, and where the write of
the kept length after such a search fell (its ``fell_at`` then names the search's end; the review of 1f729a3, low 2)."""
CONVERTED_AT_START = "converted_at_start"
"""The search end, in mode ``closed_loop`` only, where the bed's start read shows every reaction's base component
converted (N5 of the panel's page; item 4 of the advising session's word of 15:23 UTC on 4 Dec): the bed converted
at least BED-CONV-FULL of each distinct base component, or its inlet and its outlet each hold at most a trace of it
(the row BED-BASE-TRACE; item 3 of the word of 16:26 UTC) (:func:`_all_converted`), with its exit and its inlet short
of the band. No length is written; the bed is met short of
its band, ``base_component_converted``, by the test that meets any bed so, at its start."""
LOOP_BOUND = "loop_bound"
"""The search end, in mode ``closed_loop`` with the guard on (:data:`GUARD_KEY`), where a trial of the bed read the loop
not whole and the write of the bed's last whole length inside its limit made it whole again (X1 as amended in amendment
115, 115.4; the advising session's word of 16:58 UTC on 4 Dec, item 2, and its word of 19:40 UTC, item 1): the bed
stands at that length, the last at which a trial of the bed's sizing read the loop whole, the bed known and its exit
inside the limit, other than the length whose write fell (the limit itself, not the band; where no such trial read
whole, the last whole one, which may lie past the limit; where no whole trial is left at all, the length of the trial
before the one that fell, which may have read unknown (:func:`_size`, ``fall_back``); ruling 2 after the advising
session's readers of build 7b4d6b8), and is not met. It writes nothing more in the call (a later pass reads it and holds
it, with this end again): its last release in the call is the write-back. Its move ceiling becomes half of the smaller
of the move that fell and the ceiling it was given (:data:`CEILING_KEY`, else one doubling), never less than 2**-H
(:data:`HALVINGS_ROW`; 118.3, item 6, as the advising session's word of 19:40 UTC on 4 Dec, item 2, has it); the
caller's part takes it to the next call."""
LOOP_FELL = "loop_fell"
"""The search end, in mode ``closed_loop`` with the guard on, where a trial of the bed read the loop not whole and the
write of the bed's last whole length inside its limit (else its last whole length), other than the length whose write
fell, or, where none is left, the length of the trial before the one that fell, did not make it whole again (X1 as
amended; the word of 16:58 UTC on 4 Dec, item 2): nothing more is written for any bed (a later bed of the pass is read
with no write and ends so too; no further pass runs: ``passes_end`` ``loop_fell``), and no bed is met. Its move ceiling
is set as at :data:`LOOP_BOUND`."""
HELD_SHORT = "held_short"
"""The search end, in mode ``closed_loop`` with :data:`PREVIOUS_KEY` given for the bed, where the bed's start read holds
it as the last call of its part left it, met short of its band (X3 of the panel's page of 4 Dec; the word of 16:58 UTC
on 4 Dec, item 3): the same volume, its exit within BED-SIZE-TOL-K of it, its conversion lower by at most
1 - BED-CONV-FULL, its exit and its inlet short of the band (:func:`_held`). Nothing is written; the bed is met short
of its band for the same reason (``short_of_band``)."""
NO_SEARCH = (USED_UP, NO_BASE, FIRST_BASE_ABSENT)
"""The search ends for which no search runs because no reaction can be read in the bed (each also a ``search_end``)."""
PREVIOUS_VOLUME_RULE = "first_volume_of_the_bed_before"
"""The ``ref`` of a later bed's volume in mode build where the builder agent gives none and no first volume follows
from a rate at the bed's inlet (it holds at most a trace of every base component): the volume that the step first
wrote for the bed before it (its step 3), which a later rewrite of that bed's volume does not change."""
SHORT_OF_BAND = ("base_component_converted", "exit_no_closer", "exit_levelling_off", USED_UP, "conversion_levelling_off",
                 "short_at_full_conversion")
"""Why a bed met short of its band cannot come closer at its present feed (each bed's ``short_of_band``, None for every
other bed), its exit having levelled off: a trial inside its limit converted at least the row BED-CONV-FULL of the
base component; its search ended ``two_steps_no_closer``; or the trial budget (or, in mode ``closed_loop``, an
exit that had already levelled at its start: :data:`EXIT_LEVELLED`) ended its search while the exit still crept closer,
by no more at its last doubling than at the one before. The first that holds is named. A bed whose
inlet holds at most a trace of every base component, after an earlier bed of its reactor reacted in the same pass, is
met with no sizing target (``used_up_by_an_earlier_bed``); its ``short_of_band`` names it where its exit lies short of
the band. A bed whose exit never came closer (its first trial lies nearest the band, every longer one within
BED-SIZE-TOL-K of it) and whose base component no trial converted so is met so only where the base component reacts
measurably at its three longest trials (at least 1 - BED-CONV-FULL of it at each) and their exits lie no further from
the band than their inlets, and then names one of two reasons: ``conversion_levelling_off`` where the conversion
reached a plateau over those trials, which span at least a fourfold volume: its last step no larger than the one
before (both signed, give or take a tenth of 1 - BED-CONV-FULL) and at most 1 - BED-CONV-FULL in size, up or down,
the least conversion read as a reaction (an equilibrium reached by the first volume; a conversion that still grows,
or falls, by a measurable step at each doubling has not levelled off); or
``short_at_full_conversion`` where each of their exits rose towards the band and, extrapolated to a full conversion
of the base component (the inlet plus the rise over the conversion), the three agree within BED-SIZE-TOL-K and lie
short of the band (a feed that holds little of the base component)."""
SEARCH_ENDS = ("in_band", "trial_budget_used", "two_steps_no_closer", "unknown_twice", "unknown_at_start", "no_limit",
               USED_UP, NO_BASE, FIRST_BASE_ABSENT, VOLUME_CAP, EXIT_LEVELLED, PAST_LIMIT_BOUND, CONVERTED_AT_START,
               LOOP_BOUND, LOOP_FELL, HELD_SHORT)
"""Each bed's ``search_end``, why its sizing by trial ended: a trial's exit lay inside the band next to the limit (the
search stopped on that trial, or the bed ends at it); the trial budget was used first; two trials in a row that read
known brought the exit no closer to its target; a trial inside the bracket and the trial halfway back towards its
known end both read unknown; and, with no search run, an outlet unknown at the start volume, or no limit. Also with
no search run, as no reaction can be read in the bed: its inlet holds at most a trace (the row BED-BASE-TRACE, a mole
fraction) of every reaction's base component, after an earlier bed of its reactor reacted in the same pass
(``used_up_by_an_earlier_bed``: met with no sizing target where it solves and its exit does not pass its limit) or
with no earlier bed that reacted (``no_base_component_reaches_the_reactor``: not met); or the first reaction's base
component, on which the step reads the conversion, lies at or below the trace while another reaction's base component
lies above it (``first_base_component_absent``: not met; which reaction a bed is judged by is a question of R-S1's
note). Each of these names holds whatever the bed's exit reads. The state
the sizing ends in is the bed's ``met`` in mode ``build`` and its ``sizing_met`` in mode ``closed_loop``. Last,
``volume_cap``: the search reached the bed's volume cap (:data:`VOLUME_RATIO_ROW`) with its exit still short of its
band; the bed is not met there, unless its exit levelled off as where the trial budget ends a search (its trials
are doublings, so the same tests read them). In mode ``closed_loop`` only, ``exit_levelled``: the bed's exit had
already levelled where the call found it (:data:`EXIT_LEVELLED`); ``past_limit_bound``: a length that the same call
read past the limit bounds the search, and it tries no more lengths below it: a step would reach it with the longest
short length within 2**-H doublings of it (:data:`PAST_LIMIT_BOUND`); and
``converted_at_start``: the start read shows every base component converted, and nothing is written
(:data:`CONVERTED_AT_START`). With the guard on a whole loop, ``loop_bound`` and ``loop_fell``: a trial read the loop
not whole, and the write of the bed's last whole length inside its limit (else its last whole length), other than the
length whose write fell, or, where none is left, the length of the trial before the one that fell, made it whole again
or did not (:data:`LOOP_BOUND`, :data:`LOOP_FELL`), also for a bed read with no write after such an end earlier in the
call (its own search's, or the fall of the loop); and, with the caller's ``previous``, ``held_short``: the bed reads as
the last call left it, met short of its band, and nothing is written (:data:`HELD_SHORT`)."""
LAW_MEMBERS = (
    "ReactantStoichCoefValue",
    "ComponentForwardOrderValue",
    "ComponentReverseOrderValue",
    "Basis",
    "ForwardFrequencyFactor",
    "ForwardActivationEnergy",
    "ForwardTemperatureExponent",
    "ReverseFrequencyFactor",
    "ReverseActivationEnergy",
    "ReverseTemperatureExponent",
    "ReactionPhase",
)
READ_BACK_REL_TOL = 1e-9
STEP_TIE_REL = 1e-9
"""The slack, as a share of BED-SIZE-TOL-K, with which the test of a slowing step (:func:`_why_short`, where the trial
budget, the volume cap or an exit already levelled at its start ended a search) reads a bed's last step towards its band
as no larger than the one before: a numerical tolerance on a comparison of two differences of floating-point readings,
which holds no process value (the review of amendment 98, 98.4, low 1; the advising session's yes, amendment 102).
Its measure: the steps between exits of some hundreds of degrees carry a rounding of about 1e-13 K (343.1, 343.4 and
343.7 C read steps of 0.29999999999995 and 0.30000000000001 K, so equal steps were met or not by the rounding); a
billionth of the tolerance (1e-9 K at the rows' 1 K) is some ten thousand times that. So a last step larger than the
one before by no more than that reads as no larger: a growth of at most STEP_TIE_REL times the tolerance per doubling
reads as none. The slack covers the rounding at such readings for any tolerance above about 1e-4 K. (The test of a
response that speeds up below U, which item 4 of the advising session's word of 16:31 UTC on 4 Dec added, used it too;
its word of 20:05 took that test out.)"""


class ReactionStepError(ValueError):
    """A named stop of the step: each problem says what is missing or cannot be
    converted, as a question for the user or the agent."""

    def __init__(self, problems: str | Sequence[str]) -> None:
        self.problems = (problems,) if isinstance(problems, str) else tuple(problems)
        super().__init__("; ".join(self.problems))


# -- the user sheet: reactions.json ---------------------------------------------------------


@dataclass(frozen=True)
class Limit:
    id: str
    quantity: str
    unit_label: str
    bound: str
    value: float
    unit: str


def read_reactions(path: str | Path) -> tuple[tuple[Reaction, ...], tuple[Limit, ...]]:
    """Read ``reactions.json`` (format ``s2s-reactions-1``, USER_SHEET.md 2.2): each entry
    of ``reactions`` checked with ``design_basis.Reaction``; the ``limits``."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    problems: list[str] = []
    if not isinstance(data, Mapping) or data.get("format") != FORMAT:
        raise ReactionStepError(f"{path}: not a reactions file of format {FORMAT!r}")
    reactions = []
    for i, entry in enumerate(data.get("reactions") or ()):
        try:
            reactions.append(Reaction.model_validate(entry))
        except ValidationError as error:
            problems.append(f"reactions[{i}]: {error.errors()[0].get('msg')}")
    if not reactions:
        problems.append("reactions: none")
    limits = []
    for i, entry in enumerate(data.get("limits") or ()):
        where = f"limits[{i}]"
        try:
            location = entry["location"]
            limit = Limit(
                str(entry["id"]),
                str(entry["quantity"]),
                str(location["label"]),
                str(entry["bound"]),
                float(entry["value"]),
                str(entry["unit"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            problems.append(f"{where}: {type(error).__name__}: {error}")
            continue
        if location.get("kind") != "unit":
            problems.append(f"{where}: a limit is placed at a unit")
        if limit.quantity not in ("temperature", "pressure"):
            problems.append(f"{where}: quantity {limit.quantity!r}")
        if limit.bound not in ("max", "min"):
            problems.append(f"{where}: bound {limit.bound!r}")
        limits.append(limit)
    if problems:
        raise ReactionStepError(problems)
    return tuple(reactions), tuple(limits)


# -- named unit rules -------------------------------------------------------------------------

_AMOUNT = {"kmol": 1.0, "kgmole": 1.0, "kgmol": 1.0, "mol": 1e-3, "gmol": 1e-3, "lbmol": 0.45359237}
_LENGTH = {"m": 1.0, "dm": 0.1, "cm": 0.01, "mm": 1e-3, "ft": 0.3048}
_LITRE = {"L": 1e-3, "l": 1e-3}
_TIME = {"s": 1.0, "min": 60.0, "h": 3600.0, "hr": 3600.0}
_PRESSURE = {"kPa": 1.0, "Pa": 1e-3, "MPa": 1e3, "bar": 100.0, "atm": 101.325}
_ENERGY_PER_AMOUNT = {
    "kJ/kmol": 1.0,
    "kJ/kgmole": 1.0,
    "J/mol": 1.0,
    "kJ/mol": 1e3,
    "cal/mol": 4.184,
    "kcal/mol": 4184.0,
    "kcal/kmol": 4.184,
}
"""Activation energy to kJ/kmol: the thermochemical calorie is 4.184 J exactly."""
_TOKEN = re.compile(r"^([A-Za-z]+)(?:\^|\*\*)?(-?\d+(?:\.\d+)?)?$")


def _dimensions(unit: str) -> tuple[tuple[float, float, float, float], float]:
    """A unit text as exponents of (amount, length, time, pressure) and the factor to
    (kmol, m, s, kPa). Raises ReactionStepError for a part no rule knows."""
    text = unit.replace("**", "^").replace("·", " ").replace("*", " ").replace("(", " ").replace(")", " ")
    text = text.replace(" ^", "^").replace("^ ", "^")
    num, _, den = text.partition("/")
    dims = [0.0, 0.0, 0.0, 0.0]
    factor = 1.0
    for part, sign in ((num, 1.0), (den, -1.0)):
        for token in part.split():
            if token == "1":
                continue
            match = _TOKEN.match(token)
            if not match:
                raise ReactionStepError(f"the unit {unit!r}: no rule reads {token!r}")
            name, power = match.group(1), float(match.group(2) or 1.0)
            if name in _LENGTH and match.group(2) is None and token[-1].isdigit():
                power = float(token[-1])
            power *= sign
            if name in _AMOUNT:
                dims[0] += power
                factor *= _AMOUNT[name] ** power
            elif name in _LITRE:
                dims[1] += 3 * power
                factor *= _LITRE[name] ** power
            elif name in _LENGTH:
                dims[1] += power
                factor *= _LENGTH[name] ** power
            elif name in _TIME:
                dims[2] += power
                factor *= _TIME[name] ** power
            elif name in _PRESSURE:
                dims[3] += power
                factor *= _PRESSURE[name] ** power
            else:
                raise ReactionStepError(f"the unit {unit!r}: no rule reads {name!r}")
    return (dims[0], dims[1], dims[2], dims[3]), factor


def frequency_factor(value: float, unit: str, order_sum: float) -> tuple[str, float]:
    """The basis that the unit of k0 implies and A in HYSYS's units: rate in kmol per m3
    per s; on the concentration basis concentrations in kmol/m3, on the partial-pressure
    basis pressures in kPa. A unit that fits neither basis is a named stop."""
    dims, factor = _dimensions(unit)
    n = order_sum
    wanted = {
        "concentration": (1.0 - n, 3.0 * n - 3.0, -1.0, 0.0),
        "partial_pressure": (1.0, -3.0, -1.0, -n),
    }
    for basis, target in wanted.items():
        if all(abs(a - b) < 1e-9 for a, b in zip(dims, target)):
            return basis, float(value) * factor
    raise ReactionStepError(
        f"k0's unit {unit!r} fits neither the concentration nor the partial-pressure "
        f"basis for an order sum of {n:g}: which basis and unit does the source give?"
    )


def activation_energy(value: float, unit: str) -> float:
    """E in kJ/kmol: from E/R in K (times R), or from an energy per amount."""
    if unit.strip() == "K":
        return float(value) * R_GAS
    key = unit.replace(" ", "")
    if key in _ENERGY_PER_AMOUNT:
        return float(value) * _ENERGY_PER_AMOUNT[key]
    raise ReactionStepError(f"the activation term's unit {unit!r}: no rule converts it")


# -- the law in HYSYS's values ------------------------------------------------------------------


@dataclass(frozen=True)
class Law:
    reaction: str
    base: str
    reactants: tuple[str, ...]
    stoichiometry: tuple[float, ...]
    forward_orders: tuple[float, ...]
    reverse_orders: tuple[float, ...]
    order_sum: float
    basis: str
    basis_code: int
    basis_units: str
    rate_units: str
    A: float
    E: float
    beta: float
    A_reverse: float
    E_reverse: float
    beta_reverse: float
    phase: int

    def arrhenius(self) -> tuple[tuple[str, float], ...]:
        return (
            ("ForwardFrequencyFactor", self.A),
            ("ForwardActivationEnergy", self.E),
            ("ForwardTemperatureExponent", self.beta),
            ("ReverseFrequencyFactor", self.A_reverse),
            ("ReverseActivationEnergy", self.E_reverse),
            ("ReverseTemperatureExponent", self.beta_reverse),
        )

    def written(self) -> dict[str, Any]:
        values = {
            "ReactantStoichCoefValue": self.stoichiometry,
            "ComponentForwardOrderValue": self.forward_orders,
            "ComponentReverseOrderValue": self.reverse_orders,
            "Basis": self.basis_code,
            "ReactionPhase": self.phase,
            **dict(self.arrhenius()),
        }
        return {member: values[member] for member in LAW_MEMBERS}

    def rate(self, T_K: float, P_kPa: float, fractions: Mapping[str, float], density: float | None) -> float:
        """The forward rate at a state, kmol per m3 per s (the law as HYSYS takes it)."""
        if self.basis == "concentration":
            if density is None:
                raise ReactionStepError("the concentration basis needs the molar density")
            scale = density
        else:
            scale = P_kPa
        r = self.A * math.exp(-self.E / (R_GAS * T_K)) * (T_K**self.beta if self.beta else 1.0)
        for name, order in zip(self.reactants, self.forward_orders):
            if order:
                r *= (max(fractions.get(name, 0.0), 0.0) * scale) ** order
        return r


def build_law(reaction: Reaction) -> Law:
    """The user's kinetic reaction as HYSYS's values, on the basis its k0 unit gives."""
    problems: list[str] = []
    kin = reaction.kinetics
    if reaction.type != "kinetic" or kin is None:
        raise ReactionStepError(f"{reaction.name}: the step builds kinetic reactions only")
    if kin.regime not in GAS_REGIMES:
        problems.append(f"{reaction.name}: regime {kin.regime!r}: is the reaction in the gas phase?")
    if kin.rate_basis not in RATE_VOLUMES:
        problems.append(
            f"{reaction.name}: rate per {kin.rate_basis!r}: no rule yet (the step takes a "
            "law per bed or reactor volume)"
        )
    sets = {p.id: p for p in kin.parameter_sets}
    nominal = sets.get(kin.nominal)
    if nominal is None:
        raise ReactionStepError(problems + [f"{reaction.name}: no parameter set {kin.nominal!r}"])
    orders = {str(k): float(v) for k, v in kin.orders.items()}
    order_sum = math.fsum(orders.values())
    activation = [k for k, c in nominal.constants.items() if c.unit.strip() == "K" or c.unit.replace(" ", "") in _ENERGY_PER_AMOUNT]
    exponent = [k for k, c in nominal.constants.items() if k == "beta" and c.unit.strip() in ("", "1")]
    others = [k for k in nominal.constants if k not in activation and k not in exponent]
    if len(activation) != 1 or len(others) != 1:
        problems.append(
            f"{reaction.name}: the set {nominal.id!r} must hold one frequency factor and one "
            f"activation term in K or an energy per amount (found {sorted((k, c.unit) for k, c in nominal.constants.items())}): which constant is which, in which unit?"
        )
    if any(name not in reaction.stoichiometry for name in orders):
        problems.append(f"{reaction.name}: an order names a species outside the reaction")
    if problems:
        raise ReactionStepError(problems)
    k0 = nominal.constants[others[0]]
    basis, a = frequency_factor(k0.value, k0.unit, order_sum)
    act = nominal.constants[activation[0]]
    energy = activation_energy(act.value, act.unit)
    beta = float(nominal.constants[exponent[0]].value) if exponent else 0.0
    base = reaction.base_component
    reactants = (base, *(n for n in reaction.stoichiometry if n != base))
    units = BASIS_UNITS[basis]
    return Law(
        reaction=reaction.name,
        base=base,
        reactants=reactants,
        stoichiometry=tuple(float(reaction.stoichiometry[n]) for n in reactants),
        forward_orders=tuple(orders.get(n, 0.0) for n in reactants),
        reverse_orders=tuple(0.0 for _ in reactants),
        order_sum=order_sum,
        basis=basis,
        basis_code=BASIS_CODES[basis],
        basis_units=units[0],
        rate_units=units[1],
        A=a,
        E=energy,
        beta=beta,
        A_reverse=0.0,
        E_reverse=energy,
        beta_reverse=0.0,
        phase=VAPOUR_PHASE,
    )


# -- the D0 record: the reactors and their beds ---------------------------------------------------


@dataclass(frozen=True)
class Bed:
    name: str
    unit_id: str
    inlet: str
    outlet: str


def reactor_beds(d0_record: Mapping[str, Any]) -> dict[str, tuple[Bed, ...]]:
    """Per reactor unit id, its plug-flow beds in flow order (the order of the objects of
    D0's substitution, which D0 builds from the feed to the product)."""
    out: dict[str, tuple[Bed, ...]] = {}
    for sub in (d0_record.get("completion") or {}).get("substitute_units") or ():
        beds = [
            Bed(o["hysys_name"], str(sub["unit_id"]), (o.get("feeds") or [""])[0], (o.get("products") or [""])[0])
            for o in sub.get("objects") or ()
            if o.get("type") == PFR_TYPE
        ]
        if beds:
            out[str(sub["unit_id"])] = tuple(beds)
    return out


def _one_reactor(d0_record: Mapping[str, Any]) -> tuple[str, tuple[Bed, ...]]:
    """The one reactor the step takes, with its beds in flow order. A named stop where the D0 record holds more than
    one reactor, or no plug-flow bed (:data:`NO_BED`: ``met`` is never true for an empty list of beds)."""
    groups = reactor_beds(d0_record)
    if len(groups) > 1:
        raise ReactionStepError(f"the step takes one reactor at a time; the D0 record holds {sorted(groups)}")
    if not groups or not any(groups.values()):
        raise ReactionStepError(f"{NO_BED}: the D0 record holds no plug-flow bed of a reactor (met is never true "
                                "for an empty list of beds)")
    [(unit_id, beds)] = groups.items()
    return unit_id, beds


def load_defaults(path: str | Path = DEFAULTS_PATH) -> dict[str, dict[str, str]]:
    with open(path, newline="", encoding="utf-8") as handle:
        rows = {row["id"]: row for row in csv.DictReader(handle)}
    for row_id, row in rows.items():
        if row.get("label") != "DEFAULT" or not (row.get("source") or "").strip():
            raise ValueError(f"step_defaults.csv row {row_id!r} is not labelled DEFAULT with a source")
    return rows


def _number(rows: Mapping[str, Mapping[str, str]], row_id: str) -> float:
    return float(rows[row_id]["value"])


def _budget_min(rows: Mapping[str, Mapping[str, str]]) -> int:
    """The row BED-TRIALS-MIN: a whole number from 1 to the row BED-TRIALS-MAX; a named stop where it holds none."""
    try:
        least, most = (float(rows[row]["value"]) for row in (BUDGET_MIN_ROW, "BED-TRIALS-MAX"))
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {BUDGET_MIN_ROW}: no number, or no row BED-TRIALS-MAX "
                                f"({type(error).__name__})") from error
    if not (math.isfinite(least) and least == int(least) and 1 <= least <= most):
        raise ReactionStepError(f"step_defaults.csv row {BUDGET_MIN_ROW}: {least!r} is not a whole number from 1 to "
                                f"the row BED-TRIALS-MAX ({most:g})")
    return int(least)


def _budget(params: Mapping[str, Any], rows: Mapping[str, Mapping[str, str]]) -> int:
    """The trial budget of each bed's search: the ``trial_budget`` given, else the row BED-TRIALS, raised to the row
    BED-TRIALS-MIN where it is lower. With fewer trials the rule that meets a bed short of its band cannot hold where
    the exit first comes closer by more than BED-SIZE-TOL-K: it needs one trial that brings the exit closer so, and
    two more that show it levelled (:func:`_why_short`). Each bed's result names the budget its search had
    (``trial_budget``)."""
    return max(int(params.get("trial_budget") or _number(rows, "BED-TRIALS")), _budget_min(rows))


def _passes_cap(rows: Mapping[str, Mapping[str, str]]) -> int:
    try:
        cap = float(rows[PASSES_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {PASSES_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(cap) and cap == int(cap) and cap >= 1):
        raise ReactionStepError(f"step_defaults.csv row {PASSES_ROW}: {cap!r} is not a whole number of at least 1")
    return int(cap)


def _pass_time_margin(rows: Mapping[str, Mapping[str, str]]) -> float:
    """The row BED-PASS-TIME-MARGIN: a number of at least :data:`PASS_TIME_MIN` (rule 24); a named stop where it
    holds none."""
    try:
        margin = float(rows[PASS_TIME_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {PASS_TIME_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(margin) and margin >= PASS_TIME_MIN):
        raise ReactionStepError(f"step_defaults.csv row {PASS_TIME_ROW}: {margin!r} is not a number of at least "
                                f"{PASS_TIME_MIN:g} (rule 24)")
    return margin


def _volume_ratio(rows: Mapping[str, Mapping[str, str]]) -> float:
    """The row BED-VOLUME-MAX-RATIO: a number above 1, how many times its first volume a bed's sizing may try at
    most; a named stop where it holds none."""
    try:
        ratio = float(rows[VOLUME_RATIO_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {VOLUME_RATIO_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(ratio) and ratio > 1.0):
        raise ReactionStepError(f"step_defaults.csv row {VOLUME_RATIO_ROW}: {ratio!r} is not a number above 1")
    return ratio


def _time_left(io: Any) -> Callable[[], Any] | None:
    """The caller's clock for mode ``closed_loop``: the door's ``time_left`` (a function that gives the seconds left
    before the caller's deadline), where the caller's door holds one; else None (no pass is held back for time)."""
    fn = getattr(getattr(io.block, "door", None), "time_left", None)
    return fn if callable(fn) else None


def _seconds_left(time_left: Callable[[], Any]) -> float | None:
    """The seconds left that the door's ``time_left`` gives: any number, a negative one or -inf past the deadline;
    None where it gives no number (or nan), and then no pass is held back for time. An error of ``time_left`` itself
    is the caller's and ends the step as any error does."""
    value = time_left()
    try:
        left = float(value)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(left) else left


def _trace(rows: Mapping[str, Mapping[str, str]]) -> float:
    """The row BED-BASE-TRACE: a mole fraction from 0 up to 1, 1 not included; a named stop where it holds none."""
    try:
        value = float(rows[TRACE_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {TRACE_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(value) and 0.0 <= value < 1.0):
        raise ReactionStepError(f"step_defaults.csv row {TRACE_ROW}: {value!r} is not a mole fraction from 0 up to 1")
    return value


def _first_step(rows: Mapping[str, Mapping[str, str]]) -> float:
    """The row BED-FIRST-STEP-DOUBLINGS: a number above 0 and at most 1, the first step of a bed's search in mode
    ``closed_loop`` in doublings; a named stop where it holds none."""
    try:
        value = float(rows[FIRST_STEP_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {FIRST_STEP_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(value) and 0.0 < value <= 1.0):
        raise ReactionStepError(f"step_defaults.csv row {FIRST_STEP_ROW}: {value!r} is not a number above 0 and at "
                                "most 1")
    return value


def _halvings(rows: Mapping[str, Mapping[str, str]]) -> int:
    """The row BED-LOOP-HALVINGS-MAX: a whole number from 0 to :data:`HALVINGS_MAX`, H, so that in mode ``closed_loop``
    a bed's move ceiling is never below 2**-H doublings of its length and a search under U ends where a step would
    reach U with the longest short length within 2**-H doublings of it (:data:`HALVINGS_ROW`); a named stop where it
    holds none."""
    try:
        value = float(rows[HALVINGS_ROW]["value"])
    except (KeyError, TypeError, ValueError) as error:
        raise ReactionStepError(f"step_defaults.csv row {HALVINGS_ROW}: no number ({type(error).__name__})") from error
    if not (math.isfinite(value) and value == int(value) and 0 <= value <= HALVINGS_MAX):
        raise ReactionStepError(f"step_defaults.csv row {HALVINGS_ROW}: {value!r} is not a whole number from 0 to "
                                f"{HALVINGS_MAX}")
    return int(value)


def _all_converted(read: Mapping[str, Any], laws: Sequence[Law], trace: float, full: float) -> bool:
    """Mode ``closed_loop`` (N5): whether a bed's read shows every reaction's base component converted. For each distinct
    base component (every law's, not only the first one's, as :func:`_conversion` reads), the bed converted at least
    ``full`` of it, or its inlet and its outlet each hold at most a trace of it (a mole fraction at most ``trace``; item
    3 of the advising session's word of 16:26 UTC on 4 Dec: a base component at a trace in the inlet that forms in the
    bed, as where one reaction makes another's base component, is not converted). False where the bed reads unknown,
    its inlet has no known flow, or a flow that this needs at the outlet cannot be read."""
    if not read["known"]:
        return False
    fed_flows, left_flows = read["inlet"].get("flows") or {}, read["outlet"].get("flows") or {}
    total = sum(v for v in fed_flows.values() if v is not None)
    if not total > 0:
        return False
    left_total = sum(v for v in left_flows.values() if v is not None)
    for base in dict.fromkeys(law.base for law in laws):
        fed, left = fed_flows.get(base) or 0.0, left_flows.get(base)
        if not fed > trace * total:  # at most a trace of it reaches the bed: converted only where none forms in it
            if left is None or not left_total > 0 or left > trace * left_total:
                return False
            continue
        if left is None or not 1.0 - left / fed >= full:
            return False
    return True


def _bound_lapse(earlier: Sequence[Mapping[str, Any]], start: Mapping[str, Any], sign: float,
                 tol: float, since: int | None = None, *, limit: float | None = None) -> dict[str, Any] | None:
    """Mode ``closed_loop`` ((B) of the advising session's word of 15:32 UTC on 4 Dec, as amended by item 5 of its word
    of 16:31): whether the lengths that the earlier passes of the call read past the limit lapse for a bed. The bed's
    start read is compared with the earliest known read of the same length (within :data:`READ_BACK_REL_TOL`) since
    the pass that read U (``since``, that pass included; every earlier read where None or where a read names no pass),
    so that a drift adds up over the passes: where the start now reads further from its limit by more than ``tol``
    (BED-SIZE-TOL-K), the loop moved away, and the two reads that made the bound lapse are returned, with the pass of
    the earlier one. None where it reads the same within ``tol`` or closer to the limit, where the start reads
    unknown, or where no known read of that length came since (then nothing is compared, and the bound stays).
    Only reads inside the limit are compared (``limit``, its value; None compares every read): a read past it since
    that pass lies at U or beyond, so it holds the start's length, below U, only within the tolerance, as two reads
    on either side of a jump do, which is no drift of the loop (the review of a1fc60b, finding 1). A trial that read
    the loop not whole (``loop_whole`` False, with the guard on) is not compared either."""
    length, now = start["length_m"], start["outlet_temperature_C"]
    if not start["known"] or length is None or now is None:
        return None
    same = [t for t in earlier if t["known"] and t["length_m"] is not None and t["outlet_temperature_C"] is not None
            and t.get("loop_whole") is not False and abs(t["length_m"] - length) <= READ_BACK_REL_TOL * length
            and (since is None or t.get("pass") is None or t["pass"] >= since)
            and (limit is None or sign * (t["outlet_temperature_C"] - limit) <= 0.0)]
    if not same:
        return None
    before = same[0]["outlet_temperature_C"]  # the earliest since the pass that read U: a drift adds up
    if sign * (before - now) > tol:
        return {"length_m": length, "read_before_C": before, "read_now_C": now, "pass_before": same[0].get("pass")}
    return None


def _loop_whole(state: Any, hold: Any) -> bool:
    """Mode ``closed_loop``: whether the block's reads after a release show the loop whole (amendment 117, 117.4, items
    1 and 2, as the advising session's word of 16:58 UTC on 4 Dec keeps them): the reads follow the release of the
    hold numbered ``hold`` (their ``hold``), hold no ``error`` and no ``not_read``, and every entry of their
    ``members`` (B-S1's one definition of converged: one entry per column of the loop and per Recycle, by the object's
    name, true, false or null) reads true. Anything else is not whole: no reads (None), no hold's number to match
    (``hold`` None), another release's reads, a read that raised or was not made, no ``members``, an empty one, or an
    entry that reads false or null. An empty ``members`` reads unknown: a closed loop has at least one Recycle, so a
    read that names no member did not see the loop it is in (amendment 121, item 1). The step never judges the
    column's or the Recycles' own reads."""
    if (hold is None or not isinstance(state, Mapping) or "error" in state or "not_read" in state
            or state.get("hold") != hold):
        return False
    members = state.get("members")
    return isinstance(members, Mapping) and bool(members) and all(value is True for value in members.values())


def _read_past(trials: Sequence[Mapping[str, Any]], target: Limit | None) -> list[float]:
    """Mode ``closed_loop``: the lengths at which a bed's trials so far in the call read its exit past its limit. A
    trial that read the loop not whole (``loop_whole`` False, with the guard on) is not read."""
    if target is None:
        return []
    sign = 1.0 if target.bound == "max" else -1.0
    return [t["length_m"] for t in trials if t["known"] and t["length_m"] is not None
            and t.get("loop_whole") is not False
            and t["outlet_temperature_C"] is not None and sign * (t["outlet_temperature_C"] - target.value) > 0.0]


def _held(previous: Any, start: Mapping[str, Any], inlet_T: float | None, target: Limit, tol: float,
          full: float) -> str | None:
    """Mode ``closed_loop`` with the caller's ``previous`` (X3 of the panel's page of 4 Dec): the reason for which the
    last call of the part met the bed short of its band (``short_of_band``), where the bed's start read now holds it so
    with no write; else None. These are the conditions of the snapshot's test in :func:`_execute_closed_loop`, against
    that call's bed: a reason that is not ``used_up_by_an_earlier_bed``, from a call that did not report the bed off
    its band (its ``met`` not False: a bed met short at its sizing whose exit had moved by the snapshot was off, and
    its record holds the snapshot's reads); the same volume, within READ_BACK_REL_TOL; the bed reads known and
    reacting; its exit within ``tol`` of that call's; its conversion lower than that call's by at most 1 - ``full``;
    its exit and its inlet short of the band."""
    if not isinstance(previous, Mapping):
        return None
    why, volume = previous.get("short_of_band"), previous.get("volume_m3")
    T_then, x_then = previous.get("outlet_temperature_C"), previous.get("conversion")
    now, T_now, x_now = start.get("volume_m3"), start.get("outlet_temperature_C"), start.get("conversion")
    if why in (None, USED_UP) or previous.get("met") is False or any(v is None for v in (volume, now, T_then, T_now)):
        return None
    if not (start["known"] and abs(now - volume) <= READ_BACK_REL_TOL * volume and (x_now or 0.0) > 0.0
            and abs(T_now - T_then) <= tol and (x_now or 0.0) >= (x_then or 0.0) - (1.0 - full)
            and _short(T_now, target, tol) and _short(inlet_T, target, tol)):
        return None
    return why


def check_params(
    params: Mapping[str, Any], d0_record: Mapping[str, Any], reactions: Sequence[Reaction],
    *, defaults: Mapping[str, Mapping[str, str]] | None = None, mode: str = "build",
    max_passes: int | None = None,
) -> list[str]:
    """The problems of a parameter set (empty: valid). Mode ``build``: ``params`` holds
    ``beds`` (bed name to ``volume_m3``, ``diameter_m``, ``pressure_drop_kPa``,
    ``segments``, each optional) and ``trial_budget``; a value left out keeps HYSYS's own
    or takes the first-volume rule. Mode ``closed_loop``: ``params`` holds only
    ``trial_budget`` (each bed keeps its geometry) and, from the caller, ``volume_reference_m3``
    (bed name to a number above 0, :data:`REFERENCE_KEY`) and the keys of the guard on a whole loop
    (:func:`_guard_problems`); ``max_passes``, set by the caller's
    part, is a whole number from 1 to the row BED-PASSES-MAX; the row BED-PASS-TIME-MARGIN
    must hold a number of at least 3 (rule 24), and the rows BED-FIRST-STEP-DOUBLINGS and BED-LOOP-HALVINGS-MAX
    their own, in every call of mode closed_loop (127.4, item 1). In both modes the row BED-VOLUME-MAX-RATIO
    must hold a number above 1. A ``trial_budget`` from 1 to
    the row BED-TRIALS-MAX is valid; one below the row BED-TRIALS-MIN is raised to it when
    the step runs (:func:`_budget`)."""
    rows = load_defaults() if defaults is None else defaults
    problems: list[str] = []
    if mode not in MODES:
        return [f"mode {mode!r} is not one of {MODES}"]
    if not isinstance(params, Mapping):
        return ["params: not an object"]
    keys = PARAM_KEYS if mode == "build" else CLOSED_LOOP_KEYS
    problems += [f"params: unknown key {k!r}" + (" (mode closed_loop keeps each bed's geometry; beds are given in mode build)"
                                                 if k == "beds" else "") for k in params if k not in keys]
    if mode == "build" and max_passes is not None:
        problems.append("max_passes: only mode closed_loop sizes in passes")
    if mode == "closed_loop":
        try:
            cap = _passes_cap(rows)
            if max_passes is not None and (isinstance(max_passes, bool) or not isinstance(max_passes, int)
                                           or not 1 <= max_passes <= cap):
                problems.append(f"max_passes: {max_passes!r} is not a whole number from 1 to {cap} (row {PASSES_ROW})")
        except ReactionStepError as error:
            problems += list(error.problems)
        for row_reader in (_pass_time_margin, _first_step, _halvings):  # rows that mode closed_loop alone reads
            try:
                row_reader(rows)
            except ReactionStepError as error:
                problems += list(error.problems)
    for row_reader in (_trace, _budget_min, _volume_ratio):
        try:
            row_reader(rows)
        except ReactionStepError as error:
            problems += list(error.problems)
    beds = {b.name for group in reactor_beds(d0_record).values() for b in group}
    if not beds:
        problems.append(f"{NO_BED}: the D0 record holds no plug-flow bed of a reactor (met is never true for an "
                        "empty list of beds)")
    given = params.get(REFERENCE_KEY) if mode == "closed_loop" else None
    if given is not None and not isinstance(given, Mapping):
        problems.append(f"{REFERENCE_KEY}: not an object of bed name to volume")
    for name, value in (given.items() if isinstance(given, Mapping) else ()):
        where = f"{REFERENCE_KEY}.{name}"
        if name not in beds:
            problems.append(f"{where}: not a plug-flow bed of the D0 record")
        elif value is not None and (isinstance(value, bool) or not isinstance(value, int | float)
                                    or not math.isfinite(value) or not value > 0):
            problems.append(f"{where}: not a number above 0")
    if mode == "closed_loop":
        problems += _guard_problems(params, beds, rows)
    for name, values in ((params.get("beds") or {}) if mode == "build" else {}).items():
        if name not in beds:
            problems.append(f"beds.{name}: not a plug-flow bed of the D0 record")
            continue
        if not isinstance(values, Mapping):
            problems.append(f"beds.{name}: not an object")
            continue
        for key, value in values.items():
            where = f"beds.{name}.{key}"
            if key not in BED_KEYS:
                problems.append(f"{where}: unknown key")
            elif value is None:
                continue
            elif isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
                problems.append(f"{where}: not a number")
            elif key == "segments" and (value != int(value) or not 1 <= value <= _number(rows, "PFR-SEGMENTS-MAX")):
                problems.append(f"{where}: a whole number from 1 to {rows['PFR-SEGMENTS-MAX']['value']}")
            elif key == "pressure_drop_kPa" and value < 0:
                problems.append(f"{where}: below 0")
            elif key in ("volume_m3", "diameter_m") and value <= 0:
                problems.append(f"{where}: not above 0")
    budget = params.get("trial_budget")
    if budget is not None and (
        isinstance(budget, bool) or not isinstance(budget, int) or not 1 <= budget <= _number(rows, "BED-TRIALS-MAX")
    ):
        problems.append(f"trial_budget: a whole number from 1 to {rows['BED-TRIALS-MAX']['value']}")
    order = list(d0_record.get("component_order") or ())
    for reaction in reactions:
        try:
            build_law(reaction)
        except ReactionStepError as error:
            problems += list(error.problems)
        missing = [n for n in reaction.stoichiometry if n not in order]
        if missing:
            problems.append(f"{reaction.name}: species {missing} are not in the D0 record's components")
    return problems


def _guard_problems(params: Mapping[str, Any], beds: set[str], rows: Mapping[str, Mapping[str, str]]) -> list[str]:
    """Mode ``closed_loop``: the problems of the caller's keys of the guard on a whole loop (X2 of the panel's page of
    4 Dec). :data:`GUARD_KEY` is true or false; :data:`CEILING_KEY` maps beds of the D0 record to a number from 2**-H
    to 1 (H the row BED-LOOP-HALVINGS-MAX) or None; :data:`PREVIOUS_KEY` maps beds of the D0 record to None or to an
    object whose ``volume_m3`` is a number above 0, whose ``outlet_temperature_C`` and ``conversion`` are numbers (a
    conversion may lie below 0 where a bed makes its base component, so no range is asked), whose ``short_of_band`` is
    one of :data:`SHORT_OF_BAND` and whose ``met`` is true or false, each where given and not None."""
    problems: list[str] = []
    guard = params.get(GUARD_KEY)
    if guard is not None and not isinstance(guard, bool):
        problems.append(f"{GUARD_KEY}: not true or false")
    try:
        floor = 2.0 ** -_halvings(rows)
    except ReactionStepError:
        floor = None  # the row's own problem is named by check_params, which reads it in every closed_loop call
    ceilings = params.get(CEILING_KEY)
    if ceilings is not None and not isinstance(ceilings, Mapping):
        problems.append(f"{CEILING_KEY}: not an object of bed name to doublings")
    for name, value in (ceilings.items() if isinstance(ceilings, Mapping) else ()):
        where = f"{CEILING_KEY}.{name}"
        if name not in beds:
            problems.append(f"{where}: not a plug-flow bed of the D0 record")
        elif value is not None and (isinstance(value, bool) or not isinstance(value, int | float)
                                    or not math.isfinite(value) or not value <= 1.0
                                    or not value >= (floor or 0.0) * (1.0 - READ_BACK_REL_TOL) or not value > 0):
            problems.append(f"{where}: not a number from 2**-H to 1 (H the row {HALVINGS_ROW})")
    previous = params.get(PREVIOUS_KEY)
    if previous is not None and not isinstance(previous, Mapping):
        problems.append(f"{PREVIOUS_KEY}: not an object of bed name to the bed as the last call left it")
    for name, then in (previous.items() if isinstance(previous, Mapping) else ()):
        where = f"{PREVIOUS_KEY}.{name}"
        if name not in beds:
            problems.append(f"{where}: not a plug-flow bed of the D0 record")
            continue
        if then is None:
            continue
        if not isinstance(then, Mapping):
            problems.append(f"{where}: not an object")
            continue
        for key in PREVIOUS_FIELDS[:3]:  # the three numbers (133.7, item 2 (b))
            value = then.get(key)
            if value is not None and (isinstance(value, bool) or not isinstance(value, int | float)
                                      or not math.isfinite(value) or (key == "volume_m3" and not value > 0)):
                problems.append(f"{where}.{key}: not a number" + (" above 0" if key == "volume_m3" else ""))
        why = then.get("short_of_band")
        if why is not None and why not in SHORT_OF_BAND:
            problems.append(f"{where}.short_of_band: not None and not one of {SHORT_OF_BAND}")
        if then.get("met") is not None and not isinstance(then.get("met"), bool):
            problems.append(f"{where}.met: not true or false")
    return problems


# -- the first-volume rule ---------------------------------------------------------------------


def first_volume(laws: Sequence[Law], inlet: Mapping[str, Any]) -> float:
    """Rule ``first_volume_inlet_rate``: the smallest F / r over the reactions, F the base
    component's molar flow into the bed (kmol/s) and r the law's rate at the inlet state
    (kmol per m3 per s): the volume in which the inlet rate would use up the base fed."""
    flows = inlet["flows"]
    total = sum(flows.values())
    if not total > 0:
        raise ReactionStepError("the bed's inlet has no flow")
    fractions = {k: v / total for k, v in flows.items()}
    volumes = []
    for law in laws:
        fed = flows.get(law.base, 0.0)
        r = law.rate(inlet["T_C"] + 273.15, inlet["P_kPa"], fractions, inlet.get("molar_density"))
        if fed > 0 and r > 0:
            volumes.append(fed / r)
    if not volumes:
        raise ReactionStepError("no reaction runs at the bed's inlet: which first volume?")
    return min(volumes)


def _no_reaction(inlet: Mapping[str, Any], laws: Sequence[Law], trace: float) -> str | None:
    """Whether a reaction can be read in a bed from what its inlet holds (reads nothing). ``none``: every reaction's
    base component lies at or below the trace (its mole fraction at most ``trace``, the row BED-BASE-TRACE): each
    reaction uses up its base component, one of its reactants, so none can run, and the bed's exit stays where it is at
    every volume. ``first_absent``: the first reaction's base component, on which the step reads the conversion, lies at
    or below it while another reaction's lies above it. None otherwise, and where the inlet's flows are not known or it
    has no flow."""
    flows = inlet.get("flows")
    total = sum(flows.values()) if flows else 0.0
    if not total > 0:
        return None
    above = {c: (flows.get(c) or 0.0) > trace * total for c in dict.fromkeys(law.base for law in laws)}
    if not any(above.values()):
        return "none"
    return None if above[laws[0].base] else "first_absent"


def _conversion(read: Mapping[str, Any], laws: Sequence[Law], trace: float) -> float | None:
    """The bed's conversion of the first reaction's base component, where the bed reads known and its inlet holds more
    than a trace of it (a mole fraction above ``trace``); None otherwise."""
    if not read["known"]:
        return None
    base, flows = laws[0].base, read["inlet"]["flows"]
    fed = flows.get(base) or 0.0
    if not fed > trace * sum(flows.values()):
        return None
    return 1.0 - read["outlet"]["flows"][base] / fed


def _reacted(conversion: float | None, full: float) -> bool:
    """A bed reacted when it converted at least 1 - BED-CONV-FULL of the first reaction's base component."""
    return conversion is not None and conversion >= 1.0 - full


# -- the COM part, through the door's block -------------------------------------------------------


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, list | tuple) and isinstance(b, list | tuple):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        return a == b
    return abs(a - b) <= READ_BACK_REL_TOL * max(1.0, abs(b))


def _names(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value]


def _known(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return None if number == SENTINEL or not math.isfinite(number) else number


_SERVER_GONE = frozenset({-2147023170, -2147023174, -2147417848})
"""RPC_S_CALL_FAILED, RPC_S_SERVER_UNAVAILABLE, RPC_E_DISCONNECTED: the server is gone."""


def _server_gone(error: BaseException) -> bool:
    info = getattr(error, "excepinfo", None)
    scode = info[5] if isinstance(info, tuple) and len(info) > 5 else None
    return getattr(error, "hresult", None) in _SERVER_GONE or scode in _SERVER_GONE


_DISP_E_EXCEPTION, _E_FAIL = -2147352567, -2147467259


def _unset(error: BaseException) -> bool:
    """HYSYS's answer to the get of a value it does not hold yet: DISP_E_EXCEPTION carrying E_FAIL. Seen on HYSYS V11
    for the diameter of a new plug-flow bed (R-S1's try P7-3), where a written value reads back."""
    info = getattr(error, "excepinfo", None)
    scode = info[5] if isinstance(info, tuple) and len(info) > 5 else None
    return getattr(error, "hresult", None) == _DISP_E_EXCEPTION and scode == _E_FAIL


def _read_or_unset(io: _Steps, label: str, fn: Callable[[], Any], name: str) -> Any:
    """A bed value HYSYS may not hold yet: the error of an unset value reads as None (the builder agent's value or the
    default row then applies); every other error passes through."""
    try:
        return io.call(label, fn, name=name)
    except Exception as error:  # noqa: BLE001 - only the unset answer is taken; the rest is raised again
        if _unset(error):
            return None
        raise


class _Steps:
    """The step's calls, each through ``block.call`` with its registry id; the solver held and released only through
    the block; the state that an error must undo (an open basis change, a held solver) is tracked here."""

    def __init__(self, block: Any) -> None:
        self.block = block
        self.case = block.case
        self.held = False
        self.in_change = False
        self.bm: Any = None
        self.writes = 0
        self.releases = 0
        self.read_loop = False
        """Mode ``closed_loop``: the block's ``loop_state()`` is read directly after each release of the step."""
        self.last_hold: Any = None
        self.last_loop: Any = None

    def call(self, label: str, fn: Callable[[], Any], **record: Any) -> Any:
        return self.block.call(label, fn, {"step": STEP, **record})

    def put(self, obj: Any, kind: str, member: str, value: Any, *, source: str, ref: str, unit: str = "",
            label: str | None = None, **record: Any) -> Any:
        self.writes += 1
        self.call(label or f"{kind}.{member}.put", lambda: setattr(obj, member, value), object_kind=kind,
                  member=member, access="put", value=value, unit=unit, source=source, ref=ref, **record)
        back = self.call(f"{kind}.{member}.get", lambda: getattr(obj, member), **record)
        back = tuple(back) if isinstance(back, list | tuple) else back
        if not _same(back, value):
            raise ReactionStepError(f"{record.get('name', kind)}.{member}: read back {back!r} after {value!r}")
        return back

    def hold(self) -> Any:
        """Hold the solver through the block; the hold's number that the block returns is kept, and returned
        (amendment 117, 117.4, item 1)."""
        self.last_hold = self.block.hold()
        self.held = True
        return self.last_hold

    def release(self) -> Any:
        # marked first, as in the recycle step: the door gives up its hold before the solve, so a release that
        # raises (its deadline, a COM error) is not started a second time by undo
        self.held = False
        self.last_loop = None  # a release that raises leaves no reads: not whole
        out = self.block.release()
        self.releases += 1
        if self.read_loop:  # 117.4, item 1: the block's reads, directly after the step's own release
            reader = getattr(self.block, "loop_state", None)
            try:
                self.last_loop = reader() if callable(reader) else None
            except Exception as error:  # noqa: BLE001 - reads that raise read unknown (review of a1fc60b, finding 2)
                self.last_loop = {"error": f"loop_state() raised {type(error).__name__}: {error}"}
        return out

    def loop_whole(self) -> bool:
        """Mode ``closed_loop``: whether the block's reads after the step's last release show the loop whole
        (:func:`_loop_whole`, against the number of the step's last hold). False where the block has no
        ``loop_state()``, as the helpers' stand-in block has none."""
        return _loop_whole(self.last_loop, self.last_hold)

    def managers(self) -> tuple[Any, Any, Any]:
        """Fresh handles: the basis manager, the reaction package manager, the fluid package."""
        bm = self.call("simulation_case.BasisManager.get", lambda: self.case.BasisManager)
        rpm = self.call("simulation_case.BasisManager.ReactionPackageManager.get", lambda: bm.ReactionPackageManager)
        package = self.call("basis_manager.FluidPackages.Item.get", lambda: bm.FluidPackages.Item(0))
        self.bm = bm
        return bm, rpm, package

    def start_change(self, bm: Any) -> None:
        self.call("basis_manager.StartBasisChange.call", lambda: bm.StartBasisChange())
        self.in_change = True

    def end_change(self, bm: Any) -> None:
        self.call("basis_manager.EndBasisChange.call", lambda: bm.EndBasisChange())
        self.in_change = False

    def undo(self) -> dict[str, Any]:
        """After an error: end an open basis change and release a held solver; says what happened."""
        done: dict[str, Any] = {}
        if self.in_change and self.bm is not None:
            try:
                self.end_change(self.bm)
                done["basis_change_ended"] = True
            except Exception as error:  # noqa: BLE001
                done["basis_change_ended"] = f"{type(error).__name__}: {error}"
        if self.held:
            try:
                self.release()
                done["released"] = True
            except Exception as error:  # noqa: BLE001
                done["released"] = f"{type(error).__name__}: {error}"
        return done

    def operation(self, name: str) -> Any:
        fs = self.call("simulation_case.Flowsheet.get", lambda: self.case.Flowsheet)
        return self.call("flowsheet.Operations.Item.get", lambda: fs.Operations.Item(name), name=name)

    def stream(self, name: str) -> Any:
        fs = self.call("simulation_case.Flowsheet.get", lambda: self.case.Flowsheet)
        return self.call("collection.Item.get", lambda: fs.MaterialStreams.Item(name), name=name, collection="flowsheet.MaterialStreams")

    def state(self, name: str, order: Sequence[str], density: bool) -> dict[str, Any]:
        s = self.stream(name)
        out: dict[str, Any] = {
            "T_C": _known(self.call("material_stream.Temperature.GetValue.call", lambda: s.Temperature.GetValue("C"), name=name)),
            "P_kPa": _known(self.call("material_stream.Pressure.GetValue.call", lambda: s.Pressure.GetValue("kPa"), name=name)),
        }
        flows = self.call("material_stream.ComponentMolarFlowValue.get", lambda: s.ComponentMolarFlowValue, name=name)
        values = [_known(v) for v in (flows or ())]
        out["flows"] = dict(zip(order, values)) if len(values) == len(order) and None not in values else None
        if density:
            out["molar_density"] = _known(self.call("material_stream.MolarDensity.GetValue.call", lambda: s.MolarDensity.GetValue("kgmole/m3"), name=name))
        out["known"] = None not in (out["T_C"], out["P_kPa"]) and out["flows"] is not None and (not density or out["molar_density"] is not None)
        return out


def _set_name(unit_id: str) -> str:
    return f"{unit_id} kinetic set"


def run(
    block: Any,
    d0_record: Mapping[str, Any],
    reactions: Sequence[Reaction],
    params: Mapping[str, Any],
    *,
    limits: Sequence[Limit] = (),
    defaults: Mapping[str, Mapping[str, str]] | None = None,
    clock: Callable[[], float] = time.monotonic,
    mode: str = "build",
    max_passes: int | None = None,
) -> dict[str, Any]:
    """The step (STRUCTURE.md section 8). Returns the record of STRUCTURE.md 4.6 (``step``, ``params``, ``result``,
    ``ok``, ``seconds``, ``error``); the caller writes it. ``mode`` (fixed by the caller's part): ``build`` builds
    the set and sizes the beds; ``closed_loop`` sizes the existing beds in passes, at most ``max_passes`` (default:
    the row BED-PASSES-MAX), a further pass only where the seconds left that the caller's door gives (``time_left``)
    hold the row BED-PASS-TIME-MARGIN times the longest pass so far (``clock``). ``ok`` is the result's ``met``.
    After an error the step ends an open basis change and
    releases a held solver; ``error.case_changed`` says that the case may hold writes of the step (a value put, or
    the reaction set that mode build added and the reactions after it; counted before the call, since a call that
    raises may still have acted: reset it to the checkpoint), and ``error.fatal`` that the case cannot be used
    (HYSYS gone, or the undo failed)."""
    begun = clock()
    record: dict[str, Any] = {"step": STEP, "params": dict(params) if isinstance(params, Mapping) else params,
                              "result": None, "ok": False, "seconds": 0.0, "error": None}
    rows = load_defaults() if defaults is None else defaults
    problems = check_params(params, d0_record, reactions, defaults=rows, mode=mode, max_passes=max_passes)
    called = {"mode": mode, "max_passes": max_passes}  # a record with no result still says how the part called it
    if problems:
        record["error"] = {"class": "refused", "problems": problems, "fatal": False, "case_changed": False, **called}
        record["seconds"] = round(clock() - begun, 6)
        return record
    io = _Steps(block)
    progress: dict[str, list[dict[str, Any]]] = {"passes": [], "trials": []}  # kept when an error ends the step
    try:
        if mode == "closed_loop":
            cap = _passes_cap(rows) if max_passes is None else int(max_passes)
            record["result"] = _execute_closed_loop(io, d0_record, reactions, params, limits, rows, cap, progress,
                                                    clock=clock)
        else:
            record["result"] = _execute(io, d0_record, reactions, params, limits, rows, progress)
        record["ok"] = bool(record["result"]["met"])
    except Exception as error:  # noqa: BLE001 - recorded; the caller decides
        gone = _server_gone(error) or any(c.__name__ in SESSION_ERRORS for c in type(error).__mro__)
        undo = {} if gone else io.undo()
        if isinstance(error, ReactionStepError):
            record["error"] = {"class": "stop", "problems": list(error.problems)}
        else:
            record["error"] = {"class": type(error).__name__, "text": str(error)}
        record["error"].update(fatal=gone or any(v is not True for v in undo.values()), undo=undo, case_changed=io.writes > 0,
                               progress=progress, **called)
    record["seconds"] = round(clock() - begun, 6)
    return record


def _execute(
    io: _Steps, d0_record: Mapping[str, Any], reactions: Sequence[Reaction], params: Mapping[str, Any],
    limits: Sequence[Limit], rows: Mapping[str, Mapping[str, str]], progress: dict[str, list[dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    unit_id, beds = _one_reactor(d0_record)
    laws = [build_law(r) for r in reactions]
    order = list(d0_record["component_order"])
    set_name = _set_name(unit_id)
    bed_params = params.get("beds") or {}
    budget = _budget(params, rows)
    ratio = _volume_ratio(rows)
    tol = _number(rows, "BED-SIZE-TOL-K")
    full = _number(rows, CONV_ROW)
    trace = _trace(rows)
    target = _target(limits, unit_id)
    density = any(law.basis == "concentration" for law in laws)
    # 1. the start reads, solver free
    bm, rpm, package = io.managers()
    components = _names(io.call("fluid_package.Components.Names.get", lambda: package.Components.Names))
    if components != order:
        raise ReactionStepError(f"the package lists the components {components}, not the D0 record's order {order}")
    if set_name in _names(io.call("reaction_package_manager.ReactionSets.Names.get", lambda: rpm.ReactionSets.Names)):
        # amendment 59, 59.2: refused, not resized (sizing an existing set is mode closed_loop's); the text says what
        # a reset takes back, and orders none (the advising session's finding of Fri 4 Dec: a refusal leaves the case
        # as it was), and what a given volume does (``_size``: a search runs only with a limit and a known start)
        raise ReactionStepError(
            f"the case already holds a reaction set named {set_name!r}: mode build makes its set once per case, so "
            "this call changed nothing, and the beds keep what the earlier build gave them. A reset to the part's "
            "last checkpoint takes the case back to that checkpoint: where it came before the earlier build, the "
            "set is gone after it, and one call of mode build, after any write the new build needs, builds it again "
            "with every bed value it gives. When a bed has a limit and solves at its given volume_m3, a search by "
            "trial starts there and, unless its exit already lies in the band next to the limit, tries other "
            "volumes (a larger trial_budget lets it try more); the bed ends at the trial whose exit comes nearest "
            "the limit without passing it (where its exit levels off short of the band, at the smallest volume "
            "tried whose exit lies within the tolerance of that one), or at the last trial when no trial stays "
            "within it. Without a limit, or when the bed does not solve at that volume, the bed keeps it."
        )
    present = _names(io.call("reaction_package_manager.Reactions.Names.get", lambda: rpm.Reactions.Names))
    clash = [law.reaction for law in laws if law.reaction in present]
    if clash:
        raise ReactionStepError(f"the case already holds reactions named {clash}")
    held, ops = {}, {}
    for bed in beds:
        op = ops[bed.name] = io.operation(bed.name)
        held[bed.name] = {
            "tubes": io.call("pfr.NumberOfTubes.get", lambda op=op: op.NumberOfTubes, name=bed.name),
            "void_fraction": io.call("pfr.VoidFraction.get", lambda op=op: op.VoidFraction, name=bed.name),
            "segments": io.call("pfr.NumberOfSegments.get", lambda op=op: op.NumberOfSegments, name=bed.name),
            "diameter_m": _read_or_unset(io, "pfr.TubeDiameterValue.get", lambda op=op: op.TubeDiameterValue, bed.name),
            "pressure_drop_kPa": _read_or_unset(io, "pfr.PressureDropValue.get", lambda op=op: op.PressureDropValue,
                                                bed.name),
        }
        if _known(held[bed.name]["void_fraction"]) != 1.0:
            raise ReactionStepError(f"{bed.name}: the void fraction reads {held[bed.name]['void_fraction']!r}, not 1: the law's volume is not the bed's")
    # the first volumes before any write, so that a reactor whose first bed holds no base component stops with the
    # case as it was (the review of (b), its finding 2)
    first, given_beds, previous_beds = _first_volumes(io, laws, beds, bed_params, order, density, trace)
    for bed in beds:
        wanted = (bed_params.get(bed.name) or {}).get("segments")
        if wanted is not None and not _same(held[bed.name]["segments"], wanted):
            io.put(ops[bed.name], "pfr", "NumberOfSegments", int(wanted), source="llm", ref=f"params.beds.{bed.name}.segments",
                   name=bed.name)
            io.block.wait_idle()
    # 2. the reaction set, one basis change under the hold
    io.hold()
    io.start_change(bm)
    io.writes += 1  # the set and the reactions added stay in the case after the undo, as the values put do
    rset = io.call("reaction_package_manager.ReactionSets.Add.call", lambda: rpm.ReactionSets.Add(set_name), name=set_name)
    for law in laws:
        sheet = f"reactions.json:{law.reaction}"
        rxn = io.call("reaction_package_manager.Reactions.Add.call", lambda law=law: rpm.Reactions.Add(law.reaction, "kineticrxn"), name=law.reaction)
        for species in law.reactants:
            io.call("kinetic_reaction.Reactants.Add.call", lambda s=species: rxn.Reactants.Add(s), name=species)
        for member in LAW_MEMBERS[:3]:
            io.put(rxn, "kinetic_reaction", member, law.written()[member], source="answer", ref=sheet, name=law.reaction)
        io.call("reaction_set.ActiveReactions.Add.call", lambda law=law: rset.ActiveReactions.Add(law.reaction), name=law.reaction)
        if law.reaction not in _names(io.call("reaction_set.ActiveReactions.Names.get", lambda: rset.ActiveReactions.Names)):
            raise ReactionStepError(f"{law.reaction}: not active after ActiveReactions.Add")
        for member in LAW_MEMBERS[1:3]:
            again = io.call(f"kinetic_reaction.{member}.get", lambda m=member: getattr(rxn, m), name=law.reaction)
            if not _same(tuple(again or ()), law.written()[member]):
                io.put(rxn, "kinetic_reaction", member, law.written()[member], source="answer", ref=sheet, name=law.reaction)
        io.put(rxn, "kinetic_reaction", "Basis", law.basis_code, source="rule", ref="basis_from_the_unit_of_k0",
               label="kinetic_reaction.Basis.put" if law.basis_code == 2 else "kinetic_reaction.Basis.put.2", name=law.reaction)
        units = (
            str(io.call("kinetic_reaction.BasisUnits.get", lambda: rxn.BasisUnits, name=law.reaction)),
            str(io.call("kinetic_reaction.RateUnits.get", lambda: rxn.RateUnits, name=law.reaction)),
        )
        if units != (law.basis_units, law.rate_units):
            raise ReactionStepError(f"{law.reaction}: BasisUnits and RateUnits read {units}, not {(law.basis_units, law.rate_units)}")
        for member, value in law.arrhenius():
            io.put(rxn, "kinetic_reaction", member, value, source="answer", ref=sheet, name=law.reaction)
        io.put(rxn, "kinetic_reaction", "ReactionPhase", law.phase, source="rule", ref="gas_phase_from_the_regime", name=law.reaction)
    io.call("reaction_set.AssociateFluidPackage.call", lambda: rset.AssociateFluidPackage(package), name=set_name)
    io.end_change(bm)
    bm, rpm, package = io.managers()  # fresh handles after EndBasisChange
    for label, fn in (
        ("fluid_package.ReactionPackage.ReactionSets.Names.get", lambda: package.ReactionPackage.ReactionSets.Names),
        ("reaction_package_manager.ReactionSets.Names.get", lambda: rpm.ReactionSets.Names),
    ):
        if set_name not in _names(io.call(label, fn)):
            raise ReactionStepError(f"after EndBasisChange the set {set_name!r} is not listed ({label})")
    # 3. every bed, still held: its geometry, then the set through the Add handle (D1's order)
    geometry = {}
    for bed in beds:
        op = io.operation(bed.name)
        given = (bed_params.get(bed.name) or {}).get("volume_m3") is not None
        rule = PREVIOUS_VOLUME_RULE if bed.name in previous_beds else FIRST_VOLUME_RULE
        geometry[bed.name] = _geometry(io, op, bed, bed_params.get(bed.name) or {}, held[bed.name], first[bed.name], given, rows,
                                       rule)
        io.writes += 1
        io.call("pfr.ReactionSet.put", lambda op=op: setattr(op, "ReactionSet", rset), object_kind="pfr", member="ReactionSet",
                access="put", value=set_name, unit="", source="repair", ref="reaction_set_attach", name=bed.name)
        ref = io.call("pfr.ReactionSet.get", lambda op=op: op.ReactionSet, name=bed.name)
        if str(io.call("reaction_set.name.get", lambda: ref.name, name=bed.name)) != set_name:
            raise ReactionStepError(f"{bed.name}: the reaction set does not read back")
    timing = io.release()
    # 4. after the first release, through fresh handles: the law, its reactants, base component and units, each bed's set
    bm, rpm, package = io.managers()
    after = {}
    for law in laws:
        fresh = io.call("reaction_package_manager.Reactions.Item.get", lambda law=law: rpm.Reactions.Item(law.reaction), name=law.reaction)
        seen = {m: io.call(f"kinetic_reaction.{m}.get", lambda m=m: getattr(fresh, m), name=law.reaction) for m in LAW_MEMBERS}
        wrong = [m for m, v in seen.items() if not _same(tuple(v) if isinstance(v, list | tuple) else v, law.written()[m])]
        reactants = _names(io.call("kinetic_reaction.Reactants.Names.get", lambda: fresh.Reactants.Names, name=law.reaction))
        base = str(io.call("kinetic_reaction.BaseComponent.get", lambda: fresh.BaseComponent, name=law.reaction))
        units = (str(io.call("kinetic_reaction.BasisUnits.get", lambda: fresh.BasisUnits, name=law.reaction)),
                 str(io.call("kinetic_reaction.RateUnits.get", lambda: fresh.RateUnits, name=law.reaction)))
        if reactants != list(law.reactants):
            wrong.append(f"Reactants {reactants}")
        if base != law.base:
            wrong.append(f"BaseComponent {base!r}")
        if units != (law.basis_units, law.rate_units):
            wrong.append(f"units {units}")
        if wrong:
            raise ReactionStepError(f"{law.reaction}: after the release {wrong} do not read as written")
        after[law.reaction] = {**{m: (list(v) if isinstance(v, list | tuple) else v) for m, v in seen.items()},
                               "Reactants": reactants, "BaseComponent": base}
    for bed in beds:
        op = io.operation(bed.name)
        ref = io.call("pfr.ReactionSet.get", lambda op=op: op.ReactionSet, name=bed.name)
        if str(io.call("reaction_set.name.get", lambda: ref.name, name=bed.name)) != set_name:
            raise ReactionStepError(f"{bed.name}: after the release its reaction set does not read {set_name!r}")
    # 5. each bed sized by trial in flow order; a later bed whose inlet holds at most a trace of every base component
    # keeps the first volume of the bed before it, written in 3 (no first volume follows from a rate there)
    results = []
    reacted = False
    for i, bed in enumerate(beds):
        if i and bed.name not in given_beds:
            inlet = io.state(bed.inlet, order, density)
            if inlet["known"] and _no_reaction(inlet, laws, trace) != "none":
                first[bed.name] = first_volume(laws, inlet)
                geometry[bed.name] = _rewrite_volume(io, bed, geometry[bed.name], first[bed.name])
        results.append(_size(io, bed, laws, order, density, geometry[bed.name], target, tol, budget, held[bed.name],
                             full=full, sink=None if progress is None else progress["trials"], trace=trace,
                             reacted_before=reacted, most_length=ratio * geometry[bed.name]["length_m"]))
        reacted = reacted or _reacted(results[-1]["conversion"], full)
    return {
        "mode": "build",
        "set_name": set_name,
        "reactions": [asdict(law) for law in laws],
        "law_after_release": after,
        "first_release": timing,
        "target": None if target is None else asdict(target),
        "limits_not_applied": limits_not_applied(limits, unit_id),  # amendment 119, 119.5, item 3
        "beds": results,
        "met": bool(results) and all(r["met"] for r in results),
    }


def _execute_closed_loop(
    io: _Steps, d0_record: Mapping[str, Any], reactions: Sequence[Reaction], params: Mapping[str, Any],
    limits: Sequence[Limit], rows: Mapping[str, Mapping[str, str]], cap: int,
    progress: dict[str, list[dict[str, Any]]] | None = None, *, clock: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    """Mode ``closed_loop``: the set and the beds that mode ``build`` made are read (nothing is built); then passes of
    the bed-by-bed sizing in flow order, each bed from its present length with the same trial search, band and
    budget as mode ``build`` (save that a bed whose exit had already levelled where the pass found it ends its search
    there, :data:`EXIT_LEVELLED`), its volume cap the row BED-VOLUME-MAX-RATIO times the volume that the caller gives
    for it (:data:`REFERENCE_KEY`), else times its volume at the start of the step; after each pass every bed is read
    again (the snapshot); another pass while a bed is off
    its band, at most ``cap`` passes, and none after a pass in which every bed ended
    ``no_base_component_reaches_the_reactor`` or ``first_base_component_absent`` (it wrote nothing, so no later pass
    reads otherwise; its beds stay off), nor after any other pass that made no release, nor after a pass after
    which no bed stands at another length, where the loop reads whole after the step's last release and either no
    bed off at the snapshot ran without a search in it (made no release of its own, or its state in any of the
    snapshot's three tests changed since its sizing in it: 118.2, item 3, and the word of 20:36 UTC on 4 Dec, item 3,
    :func:`_moved_since`; a bed bound after a fall never counts so, as no further pass can search it: the word of
    19:40 UTC on 4 Dec, item 4), or the pass before stood too, with such a bed, and every bed ended its search as
    there (``no_bed_moved``; amendment 121, items 2 to 4; :data:`PASSES_ENDS`). The passes count
    in the caller's clock: where the caller's
    door gives the seconds left (``time_left``, :func:`_time_left`), a further pass starts only where they hold the row
    BED-PASS-TIME-MARGIN times the longest pass so far (``clock``); each trial of a pass is a release with every loop
    closed. The last snapshot is the result; ``passes_end`` (:data:`PASSES_ENDS`) says how the passes ended, and
    ``time_stop`` names the seconds left and needed where the time left ended them; no other reading of the clock
    goes into the result, so the same calls give the same result through any door. Each finished pass, and each
    trial as it is made, also goes into ``progress``, which the record keeps when an error ends the step. Each pass's
    record names its beds' sizings (``beds``), its trials, its releases (``releases``: none in a pass that wrote
    nothing; the readers' r_121-3), the beds off at its snapshot (``off``) and the snapshot (``after``).

    With the caller's :data:`GUARD_KEY` true (X1 of the panel's page of 4 Dec, as amended in amendment 115, 115.4, and
    the advising session's word of 16:58 UTC on 4 Dec), each trial is guarded on the whole loop (:func:`_size`), and
    the block must give its reads of the loop (``loop_state()``), else the step stops before any write. A bed whose
    search ended :data:`LOOP_BOUND` writes nothing more in the call: later passes read it and hold it there, so its last
    release in the call is its write-back. Where a bed's search ends
    :data:`LOOP_FELL`, nothing more is written for any bed: the later beds of the pass are read with no write, the
    snapshot is read, every bed is reported not met, none with a ``short_of_band`` (a bed sized earlier in that pass
    keeps its own ``search_end``; the pass's record says the same: the readers' r_guard-8), and the passes end
    ``loop_fell``, with the error None. Each bed's result then carries :data:`GUARD_FIELDS`, and the result ``loop``:
    the guard, how the call ended (``whole`` or ``loop_fell``), the falls and their bound (``falls_max``, one per bed
    per call: 118.3, item 5), the write-backs, the floor of a bed's move ceiling (``halvings_max``, H, and
    ``ceiling_floor_doublings``, 2**-H; the readers' r_guard-7, ``RULES.md`` rule 24) and the loop's reads after the
    step's last release (``at_end``, None where the call made none). The caller's :data:`CEILING_KEY` and
    :data:`PREVIOUS_KEY` go to each bed's sizing, with or without the guard; under a ceiling each bed's result names
    its last sizing's walk to the kept length (``walk``, :func:`_size`; None where the write of the kept length took
    one release or none), and a bed bound after a fall, in the result and in the records of the passes that hold it,
    the walk of the sizing that fell, with the fields of its fall (the review of the word of 19:40, low 3; the review
    of 1f729a3, nit 3)."""
    progress = {"passes": [], "trials": []} if progress is None else progress
    if params.get(GUARD_KEY) is True and not callable(getattr(io.block, "loop_state", None)):
        raise ReactionStepError(f"{GUARD_KEY}: the block gives no reads of the loop (loop_state()), so no trial can be "
                                "guarded on the whole loop; nothing is written")
    margin = _pass_time_margin(rows)
    time_left = _time_left(io)
    unit_id, beds = _one_reactor(d0_record)
    laws = [build_law(r) for r in reactions]
    order = list(d0_record["component_order"])
    set_name = _set_name(unit_id)
    budget = _budget(params, rows)
    ratio = _volume_ratio(rows)
    reference = params.get(REFERENCE_KEY) or {}
    guard = params.get(GUARD_KEY) is True
    ceilings = params.get(CEILING_KEY) or {}
    previous = params.get(PREVIOUS_KEY) or {}
    finest = 2.0 ** -_halvings(rows)  # 2**-H: a ceiling's floor, and the gap to U that ends the middles (127.4, item 1)
    floor = finest if guard else 0.0  # the floor of the ceiling that a fall leaves
    tol = _number(rows, "BED-SIZE-TOL-K")
    full = _number(rows, CONV_ROW)
    trace = _trace(rows)
    first_step = _first_step(rows)
    target = _target(limits, unit_id)
    density = any(law.basis == "concentration" for law in laws)
    # 1. the start reads, solver free: the set and its reactions, each bed's set
    bm, rpm, package = io.managers()
    if set_name not in _names(io.call("reaction_package_manager.ReactionSets.Names.get", lambda: rpm.ReactionSets.Names)):
        raise ReactionStepError(f"the case holds no reaction set named {set_name!r}: mode closed_loop sizes the beds "
                                "that mode build made")
    present = _names(io.call("reaction_package_manager.Reactions.Names.get", lambda: rpm.Reactions.Names))
    missing = [law.reaction for law in laws if law.reaction not in present]
    if missing:
        raise ReactionStepError(f"the case holds no reactions named {missing}: mode closed_loop sizes the beds that "
                                "mode build made")
    for bed in beds:
        op = io.operation(bed.name)
        ref = io.call("pfr.ReactionSet.get", lambda op=op: op.ReactionSet, name=bed.name)
        held_name = None if ref is None else str(io.call("reaction_set.name.get", lambda: ref.name, name=bed.name))
        if held_name != set_name:
            raise ReactionStepError(f"{bed.name}: its reaction set reads {held_name!r}, not {set_name!r}")
    # 2. the passes
    io.read_loop = True  # the block's reads after each release (item 6 of the word of 16:31; 117.4, item 1)
    passes: list[dict[str, Any]] = []
    last: dict[str, dict[str, Any]] = {}
    trials: dict[str, list[dict[str, Any]]] = {bed.name: [] for bed in beds}
    remembered: dict[str, list[tuple[float, int]]] = {bed.name: [] for bed in beds}  # read past, with its pass
    start: dict[str, Any] = {}
    snapshot: list[dict[str, Any]] = []
    passes_end, time_stop, longest = "max_passes", None, 0.0
    bound: dict[str, dict[str, Any]] = {}  # X1: each bed whose search a fall ended, with its GUARD_FIELDS
    fell, falls = False, 0  # X1: a write-back that did not make the loop whole again; the falls of the call
    ends_before = None  # 121, item 3: each bed's end in the pass before, where it stood with an unsearched bed off
    for k in range(1, cap + 1):
        if k > 1 and time_left is not None:  # the passes count in the caller's clock
            left = _seconds_left(time_left)
            if left is not None and left < margin * longest:
                passes_end = "time_left"
                time_stop = {"before_pass": k, "time_left_s": left, "longest_pass_s": longest, "margin": margin,
                             "needed_s": margin * longest}
                break
        began = clock()
        sized = []
        reacted = False
        released, quiet = io.releases, set()  # amendment 121: the releases before the pass; the beds that made none
        for bed in beds:
            op = io.operation(bed.name)
            held = {
                "tubes": io.call("pfr.NumberOfTubes.get", lambda op=op: op.NumberOfTubes, name=bed.name),
                "diameter_m": io.call("pfr.TubeDiameterValue.get", lambda op=op: op.TubeDiameterValue, name=bed.name),
                "length_m": io.call("pfr.TubeLengthValue.get", lambda op=op: op.TubeLengthValue, name=bed.name),
                "void_fraction": io.call("pfr.VoidFraction.get", lambda op=op: op.VoidFraction, name=bed.name),
            }
            D, N, L = _known(held["diameter_m"]), _known(held["tubes"]), _known(held["length_m"])
            if D is None or not D > 0 or N is None or N < 1 or N != int(N) or L is None or not L > 0:
                raise ReactionStepError(f"{bed.name}: diameter {held['diameter_m']!r}, tube count {held['tubes']!r} or "
                                        f"length {held['length_m']!r} does not allow a sizing")
            geom = {"diameter_m": D, "tubes": int(N), "area_m2": math.pi / 4.0 * D**2 * N, "length_m": L}
            start.setdefault(bed.name, L * geom["area_m2"])
            base = reference.get(bed.name)
            base = start[bed.name] if base is None else float(base)  # the caller's reference, else this call's start
            hold_as = LOOP_BOUND if bed.name in bound else LOOP_FELL if fell else None  # X1: held, with no write
            at = io.releases
            one = _size(io, bed, laws, order, density, geom, target, tol, budget, held, full=full,
                        sink=progress["trials"], tag={"pass": k}, trace=trace, reacted_before=reacted,
                        most_length=ratio * base / geom["area_m2"], levelled_end=True, first_step=first_step,
                        past=[length for length, _ in remembered[bed.name]], earlier=list(trials[bed.name]),
                        since=min(remembered[bed.name])[1] if remembered[bed.name] else None,  # the pass that read U
                        guard=guard, ceiling=ceilings.get(bed.name), floor=floor, previous=previous.get(bed.name),
                        no_write=hold_as, finest=finest)
            if io.releases == at:  # amendment 121, item 4: no release of its own, so no search ran in the pass
                quiet.add(bed.name)
            if bed.name in bound:  # the fields of its fall, earlier in the call
                one.update(bound[bed.name])
            elif hold_as is None and one["search_end"] in (LOOP_BOUND, LOOP_FELL):  # a fall in this search
                falls += 1
                kept = (*GUARD_FIELDS, *(("walk",) if "walk" in one else ()))  # the walk that fell too (low 3)
                bound[bed.name] = {key: one[key] for key in kept}
                fell = one["search_end"] == LOOP_FELL
            if one["bound_lapsed"] is not None:  # (B): the loop moved away, so the lengths read past before lapse
                remembered[bed.name] = []
            remembered[bed.name] += [(length, k) for length in _read_past(one["trials"], target)]
            reacted = reacted or _reacted(one["conversion"], full)
            trials[bed.name] += [{**t, "pass": k} for t in one["trials"]]
            last[bed.name] = one
            sized.append({**{key: v for key, v in one.items() if key != "trials"}, "trial_count": len(one["trials"])})
        snapshot, reacted = [], False
        for bed in beds:  # a bed with none of the base components judged again by what the snapshot reads
            snapshot.append(_bed_now(io, bed, laws, order, target, tol, trace, reacted))
            reacted = reacted or _reacted(snapshot[-1]["conversion"], full)
        for b in snapshot:  # met short of its band at its sizing, and its exit still where that sizing left it
            one = last[b["name"]]
            if (target is not None and not b["met"] and one["short_of_band"] not in (None, USED_UP) and b["solved"]
                    and (b["conversion"] or 0.0) > 0.0 and _short(b["outlet_temperature_C"], target, tol)
                    and abs(b["outlet_temperature_C"] - one["outlet_temperature_C"]) <= tol
                    and (b["conversion"] or 0.0) >= (one["conversion"] or 0.0) - (1.0 - full)):
                b["met"] = True
        for b in snapshot:  # X1 as amended: a bed that a fall bound is not met, nor any bed once the loop fell
            if fell or b["name"] in bound:
                b["met"] = False
        off = [b["name"] for b in snapshot if target is not None and (fell or b["name"] in bound or not (b["met"] or (
            b["solved"] and _within(b["outlet_temperature_C"], target, tol) and b["conversion"] is not None)))]
        if fell:  # the pass's record says what the result says (the readers' r_guard-8): once the loop fell, none met
            for s in sized:
                s["met"], s["short_of_band"] = False, None
        passes.append({
            "pass": k, "beds": sized, "trials": sum(s["trial_count"] for s in sized),
            "releases": io.releases - released, "off": off,  # the readers' r_121-3: none in a pass that wrote nothing
            "after": [{key: b[key] for key in ("name", "volume_m3", "outlet_temperature_C", "solved", "met")} for b in snapshot],
        })
        progress["passes"].append(passes[-1])
        longest = max(longest, clock() - began)
        if fell:
            passes_end = LOOP_FELL  # X1 as amended: a write-back left the loop not whole, so nothing more is written
            break
        if not off:
            passes_end = "settled"
            break
        if all(s["search_end"] in (NO_BASE, FIRST_BASE_ABSENT) for s in sized):
            passes_end = "no_base_component"
            break  # no bed could be read reacting, and this pass wrote nothing: none after it reads otherwise
        if io.releases == released:  # amendment 121, item 2: no release in the pass, so the next would read the same
            passes_end = "no_bed_moved"
            break
        stood = all(s["volume_m3"] is not None and s["first_volume_m3"]
                    and abs(s["volume_m3"] - s["first_volume_m3"]) <= READ_BACK_REL_TOL * s["first_volume_m3"]
                    for s in sized)
        unsearched = [s["name"] for s, b in zip(sized, snapshot)  # 121, item 4: by kind; 118.2, item 3: moved since
                      if s["name"] in off and s["name"] not in bound  # the word of 19:40, item 4: never searched again
                      and (s["name"] in quiet or _moved_since(b, last[s["name"]], tol, target, full))]
        ends = [s["search_end"] for s in sized]
        if stood and (not unsearched or ends == ends_before) and io.loop_whole():
            passes_end = "no_bed_moved"  # items 4 and 6 of the words of 16:26 and 16:31 on 4 Dec; amendment 121, item 3
            break  # no bed stands at another length, none off ran without a search or the pass repeats the one before
        ends_before = ends if stood and unsearched else None
    out = [{**b, "sizing_met": last[b["name"]]["met"] and not fell, "start_volume_m3": start[b["name"]],
            "trials": trials[b["name"]], "search_end": last[b["name"]]["search_end"],
            "trial_budget": last[b["name"]]["trial_budget"],
            "short_of_band": None if fell else last[b["name"]]["short_of_band"],  # the review of 5deffe2, nit 1
            "volume_cap_m3": last[b["name"]]["volume_cap_m3"],
            BOUND_GAP_KEY: last[b["name"]].get(BOUND_GAP_KEY),  # the word of 20:05 UTC on 4 Dec, item 1
            **({"walk": last[b["name"]]["walk"]} if "walk" in last[b["name"]] else {}),  # way (a), under a ceiling
            **({key: last[b["name"]][key] for key in GUARD_FIELDS} if guard else {})}
           for b in snapshot]
    result = {
        "mode": "closed_loop",
        "set_name": set_name,
        "target": None if target is None else asdict(target),
        "limits_not_applied": limits_not_applied(limits, unit_id),  # amendment 119, 119.5, item 3
        "band_K": 2 * tol,
        "max_passes": cap,
        "passes": passes,
        "passes_end": passes_end,
        "time_stop": time_stop,
        "settled": not passes[-1]["off"],
        "beds": out,
        "sizings_met": bool(out) and all(b["sizing_met"] for b in out),
        "met": bool(out) and all(b["met"] for b in out),
    }
    if guard:  # X1: how the call ended on the loop, its falls and write-backs, the limits they are held to (the
        # readers' r_guard-7, RULES.md rule 24: one fall per bed per call, 118.3, item 5; the floor 2**-H of a bed's
        # move ceiling, H the row BED-LOOP-HALVINGS-MAX), and the loop's last reads
        result["loop"] = {"guard": True, "end": LOOP_FELL if fell else "whole", "falls": falls, "falls_max": len(beds),
                          "write_backs": falls, "halvings_max": _halvings(rows), "ceiling_floor_doublings": floor,
                          "at_end": io.last_loop}
    return result


def _target(limits: Sequence[Limit], unit_id: str) -> Limit | None:
    found = [x for x in limits if x.quantity == "temperature" and x.unit_label == unit_id]
    if len(found) > 1:
        raise ReactionStepError(f"{unit_id}: more than one temperature limit: which one sizes the beds?")
    if found and found[0].unit != "C":
        raise ReactionStepError(f"{found[0].id}: a temperature limit in {found[0].unit!r}; the step reads C")
    return found[0] if found else None


def limits_not_applied(limits: Sequence[Limit], unit_id: str) -> list[dict[str, Any]]:
    """The limits of the user's sheet that the step does not apply (amendment 119, 119.5, item 3: a limit that the
    code does not apply is never dropped silently), each named by its ``id``, its unit (``unit_label``, the sheet's
    ``location.label``) and its kind (``quantity`` and ``bound``), with ``why``. The step applies one limit alone: the
    temperature limit on the reactor's unit (:func:`_target`), the target and the ceiling of each bed's sizing. A
    limit of another kind, or on another unit, has no effect in the step (nor, by 119.5, item 1, anywhere else in the
    base's build). The result of both modes names them (``limits_not_applied``), in the sheet's order; the stage keeps
    the step's whole record (``steps/<n>_<step>.json``, STRUCTURE.md 4.6), so the base's record names them there. A
    call sizes the beds of the D0 record's one reactor (:func:`_one_reactor`), so a temperature limit on another
    unit is named as not applied by this call."""
    out = []
    for x in limits:
        if x.quantity == "temperature" and x.unit_label == unit_id:
            continue  # the reactor's temperature limit: applied
        why = (f"a limit on another unit: this call sizes the beds of {unit_id}" if x.unit_label != unit_id
               else f"a {x.quantity} limit: the step applies the temperature limit alone")
        out.append({"id": x.id, "unit_label": x.unit_label, "quantity": x.quantity, "bound": x.bound, "why": why})
    return out


def _first_volumes(io: _Steps, laws, beds, bed_params, order, density,
                   trace: float) -> tuple[dict[str, float], set[str], set[str]]:
    """Each bed's first volume, by bed name, with the beds whose volume is given and those that take the first volume
    of the bed before them: the volume given; else, for the first bed, the first-volume rule at its inlet; else the
    first volume of the bed before (mode build replaces it by the rule at the bed's own inlet where a reaction can run
    there). Reads only. Where the first bed has no volume given and its inlet holds at most a trace of every
    reaction's base component, a named stop before any write: no reaction can run in that bed, and the step meets no
    reactor whose first bed holds none of it, also where the base component enters at a later bed. With a volume given,
    such a first bed ends ``no_base_component_reaches_the_reactor`` and is not met."""
    out: dict[str, float] = {}
    given_beds: set[str] = set()
    previous_beds: set[str] = set()
    previous = None
    for i, bed in enumerate(beds):
        given = (bed_params.get(bed.name) or {}).get("volume_m3")
        if given is not None:
            out[bed.name] = float(given)
            given_beds.add(bed.name)
        elif i == 0:
            inlet = io.state(bed.inlet, order, density)
            if not inlet["known"]:
                raise ReactionStepError(f"{bed.name}: its inlet {bed.inlet!r} is not known after the open-loop release")
            if _no_reaction(inlet, laws, trace) == "none":
                total = sum(inlet["flows"].values())
                fractions = {c: (inlet["flows"].get(c) or 0.0) / total for c in dict.fromkeys(law.base for law in laws)}
                raise ReactionStepError(
                    f"{NO_BASE}: the inlet {bed.inlet!r} of the reactor's first bed {bed.name} holds at most a trace of "
                    f"each reaction's base component (mole fractions {fractions}; a trace is at most {trace}, the row "
                    f"{TRACE_ROW} of step_defaults.csv), so no reaction can run in that bed, and the step meets no "
                    "reactor whose first bed holds none of it: the step wrote nothing, made no reaction set and sized "
                    "no bed. Which stream brings the base component to the reactor?")
            out[bed.name] = first_volume(laws, inlet)
        else:
            out[bed.name] = previous
            previous_beds.add(bed.name)
        previous = out[bed.name]
    return out, given_beds, previous_beds


def _geometry(io: _Steps, op: Any, bed: Bed, values: Mapping[str, Any], held: Mapping[str, Any], volume: float,
              given: bool, rows: Mapping[str, Mapping[str, str]] | None = None,
              rule: str = FIRST_VOLUME_RULE) -> dict[str, Any]:
    """The pressure drop and the diameter: the builder agent's value, else HYSYS's own value when it reads one, else the
    row of step_defaults.csv (origin DEFAULT); then the length that carries the volume."""
    chosen: dict[str, float | None] = {}
    for key, member, unit, row in (("pressure_drop_kPa", "PressureDropValue", "kPa", "PFR-PRESSURE-DROP"),
                                   ("diameter_m", "TubeDiameterValue", "m", "PFR-DIAMETER")):
        if values.get(key) is not None:
            chosen[key] = float(values[key])
            io.put(op, "pfr", member, chosen[key], source="llm", ref=f"params.beds.{bed.name}.{key}", unit=unit, name=bed.name)
        elif _known(held[key]) is not None:
            chosen[key] = _known(held[key])
        elif rows is not None and (rows.get(row) or {}).get("value", "") != "":
            chosen[key] = float(rows[row]["value"])
            io.put(op, "pfr", member, chosen[key], source="DEFAULT", ref=f"step_defaults.csv:{row}", unit=unit, name=bed.name)
        else:
            chosen[key] = None
    diameter = chosen["diameter_m"]
    tubes = _known(held["tubes"])
    if diameter is None or not diameter > 0 or tubes is None or tubes < 1 or tubes != int(tubes):
        raise ReactionStepError(f"{bed.name}: diameter {held['diameter_m']!r} or tube count {held['tubes']!r} does not allow a length")
    area = math.pi / 4.0 * diameter**2 * tubes
    source, ref = ("llm", f"params.beds.{bed.name}.volume_m3") if given else ("rule", rule)
    io.put(op, "pfr", "TubeLengthValue", volume / area, source=source, ref=ref, unit="m", name=bed.name)
    return {"diameter_m": diameter, "tubes": int(tubes), "area_m2": area, "length_m": volume / area}


def _rewrite_volume(io: _Steps, bed: Bed, geom: dict[str, Any], volume: float) -> dict[str, Any]:
    op = io.operation(bed.name)
    io.hold()
    io.put(op, "pfr", "TubeLengthValue", volume / geom["area_m2"], source="rule", ref=FIRST_VOLUME_RULE, unit="m", name=bed.name)
    io.release()
    return {**geom, "length_m": volume / geom["area_m2"]}


def _read_bed(io: _Steps, bed: Bed, order) -> dict[str, Any]:
    inlet = io.state(bed.inlet, order, False)
    outlet = io.state(bed.outlet, order, False)
    s = io.stream(bed.outlet)
    known = bool(io.call("real_variable.IsKnown.get", lambda: s.MolarFlow.IsKnown, name=bed.outlet, variable="MolarFlow"))
    return {"inlet": inlet, "outlet": outlet, "known": known and outlet["known"] and inlet["known"]}


def _within(T: float | None, target: Limit | None, tol: float) -> bool:
    """A bed's exit inside its band: never past the limit and at most 2 x tol inside it (with no limit: always)."""
    if target is None:
        return True
    if T is None:
        return False
    sign = 1.0 if target.bound == "max" else -1.0
    return sign * (T - target.value) <= 0 and abs(T - target.value) <= 2 * tol


def _short(T: float | None, target: Limit, tol: float) -> bool:
    """A bed's exit inside its limit but short of its band: on the safe side, more than 2 x tol away from the limit."""
    sign = 1.0 if target.bound == "max" else -1.0
    return T is not None and sign * (T - target.value) < -2 * tol


def _why_short(inside: Sequence[Mapping[str, Any]], best: Mapping[str, Any], end: str, sign: float, tol: float,
               full: float, target: Limit, inlet_of: Mapping[int, float | None]) -> str | None:
    """Why a bed whose every known trial lies inside its limit but short of its band comes no closer within the volumes
    tried at its present feed (one of ``SHORT_OF_BAND``), or None. Only where its exit has levelled off: at least two
    trials are longer than the shortest one whose exit lies within ``tol`` of the exit nearest the band (``best``),
    and every such trial lies within ``tol`` of it too. So None where the exit fell back by more than ``tol`` after
    rising (a response that is not monotonic may peak between two trials, inside the band), moved away from the band
    by more than ``tol`` as the bed grew (a reaction of the opposite heat may lead), or still came closer by more than
    ``tol`` at its last trials (the base component used up, and another reaction still heating). Unless the base
    component is used up, the exit must also have come closer at least once (``best`` is not the shortest trial);
    where it never did, the tests of :func:`_why_flat` decide instead (an exit that only held or dipped may wait for
    a light-off). Where it came closer and the trial budget, the volume cap or an exit already levelled at its start
    (:data:`EXIT_LEVELLED`) ended the search, it must have slowed: its three longest
    trials span at least a fourfold volume (two doublings, as in the search's own stop), and its last step towards
    the band is no larger than the one before (give or take :data:`STEP_TIE_REL` times ``tol``, a numerical tolerance
    that covers the rounding of the readings). A rise that still grows with the volume by more than that at each
    doubling, as before a light-off, gives None."""
    def gap(t: Mapping[str, Any]) -> float:
        return sign * (best["outlet_temperature_C"] - t["outlet_temperature_C"])

    placed = sorted((t for t in inside if t["length_m"] is not None), key=lambda t: t["length_m"])
    near = [t for t in placed if gap(t) <= tol]
    if not near:
        return None
    first = near[0]["length_m"]
    after = [t for t in placed if t["length_m"] > first]
    if len(after) < 2 or any(gap(t) > tol for t in after):
        return None
    if any((t.get("conversion") or 0.0) >= full for t in inside):
        return "base_component_converted"
    if best is placed[0]:
        return _why_flat(placed, sign, tol, full, target, inlet_of)
    if end == "two_steps_no_closer":
        return "exit_no_closer"
    if end in ("trial_budget_used", VOLUME_CAP, EXIT_LEVELLED):
        a, b, c = placed[-3:]
        last = sign * (c["outlet_temperature_C"] - b["outlet_temperature_C"])
        before = sign * (b["outlet_temperature_C"] - a["outlet_temperature_C"])
        slowed = last <= before + STEP_TIE_REL * tol  # a numerical tolerance on the comparison, no process value
        if c["length_m"] >= 4.0 * a["length_m"] * (1.0 - READ_BACK_REL_TOL) and slowed:
            return "exit_levelling_off"
    return None


def _why_flat(placed: Sequence[Mapping[str, Any]], sign: float, tol: float, full: float, target: Limit,
              inlet_of: Mapping[int, float | None]) -> str | None:
    """Why a bed whose exit never came closer (its shortest trial lies nearest the band, every longer one within
    ``tol`` of it) cannot come closer at its present feed, or None. Only where the base component reacts measurably at
    the three longest trials (at least 1 - ``full`` of it at each: below that a trial shows no reaction to read, as
    before a light-off) and their exits lie no further from the band than their inlets (``inlet_of``, by the trial's
    ``id``). Then ``conversion_levelling_off`` where the conversion reached a plateau: the three span at least a
    fourfold volume, its last step is no larger than the one before (both signed), give or take a tenth of 1 - ``full``
    (the noise of a read conversion at a plateau), and that step is at most 1 - ``full`` itself in size, up or down,
    the least conversion read as a reaction (amendment 85, 85.4, item 5, and its review): an equilibrium reached by
    the first volume. A conversion that still grows as fast as the volume, as before a light-off, has not levelled
    off, nor has one that still grows or falls by a measurable step at each doubling, however steadily (it slowed
    against the volume but did not stop). Else ``short_at_full_conversion`` where each
    exit rose towards the band and, extrapolated to a full conversion of the base component (its inlet plus its rise
    over its conversion: with one reaction in an adiabatic bed, the exit at full conversion), the three agree within
    ``tol`` and lie short of the band (a feed that holds little of the base component). Where they disagree, the rise
    is not in proportion to the conversion (another reaction, or noise), and the bed is not met so."""
    if len(placed) < 3:
        return None
    three = placed[-3:]
    conversions = [t.get("conversion") for t in three]
    inlets = [inlet_of.get(id(t)) for t in three]
    if any(x is None or x < 1.0 - full for x in conversions) or any(t_in is None for t_in in inlets):
        return None
    rises = [sign * (t["outlet_temperature_C"] - t_in) for t, t_in in zip(three, inlets)]
    if min(rises) < 0.0:
        return None
    a, b, c = three
    x_a, x_b, x_c = conversions
    noise = (1.0 - full) / 10.0  # a tenth of the least conversion read as a reaction: the noise of a read conversion
    slowed = x_c - x_b <= x_b - x_a + noise
    plateau = abs(x_c - x_b) <= 1.0 - full  # no step, up or down, that the rule reads as a reaction (85.4, item 5)
    if c["length_m"] >= 4.0 * a["length_m"] * (1.0 - READ_BACK_REL_TOL) and slowed and plateau:
        return "conversion_levelling_off"
    if min(rises) > 0.0:
        at_full = [t_in + (t["outlet_temperature_C"] - t_in) / x for t, t_in, x in zip(three, inlets, conversions)]
        if max(at_full) - min(at_full) <= tol and all(_short(e, target, tol) for e in at_full):
            return "short_at_full_conversion"
    return None


def _met(solved: bool, conversion: float | None, T: float | None, target: Limit | None, tol: float) -> bool:
    """A bed is met when its outlet is known, the base component reacts, and its exit is inside its band. (A bed short
    of its band is met by its sizing's own rule, in :func:`_size`.)"""
    return bool(solved) and (conversion or 0.0) > 0.0 and _within(T, target, tol)


def _moved_since(now: Mapping[str, Any], sized: Mapping[str, Any], tol: float, target: Limit | None = None,
                 full: float | None = None) -> bool:
    """Mode ``closed_loop`` (118.2, item 3, of the advising session's amendments of 4 Dec): whether a bed's read at the
    snapshot (``now``, :func:`_bed_now`) shows that its exit moved since its own sizing in the pass (``sized``, the
    sizing's result with its trials): it lies further than ``tol`` (BED-SIZE-TOL-K) from the exit that the sizing last
    read at the length it kept, or from the last known read of that length before it (where the write of the kept
    length followed the search, the exit that its own search last read at the kept length, as the word has it: the
    loop's state may move at the bed's own write too; the review of the low points, medium 1), as where another bed's
    trials and write-back moved the loop's state after its search. A read that is unknown or not solved, at the
    snapshot or at the sizing's end, counts as moved (the review's low 2): nothing shows that the exit stayed. Since
    the advising session's word of 20:36 UTC on 4 Dec, item 3, the rule reads the snapshot's other two tests too (the
    review of the low points, low 3): with ``target``, a bed moved where its exit lies short of its band inside its
    limit (:func:`_short`) at the snapshot but not at its sizing's end, or the other way round; with ``full``
    (BED-CONV-FULL), where its conversion moved by more than 1 - ``full`` since its sizing's end, up or down: "state
    changed" reads both ways (the review of 7a691e4, low 2), though the snapshot's own test of a bed met short reads a
    fall only. So a bed whose conversion fell while its exit stayed gets its next pass, and so does one whose
    conversion rose, which its next pass may find converted at its start. Without ``target`` and ``full`` it reads the
    exit only, as before."""
    if not now.get("solved") or not sized.get("solved"):
        return True
    rows = sized.get("trials") or []
    length = rows[-1]["length_m"] if rows else None
    before = [t for t in rows[:-1] if length is not None and t["known"] and t.get("loop_whole") is not False
              and t["length_m"] is not None and abs(t["length_m"] - length) <= READ_BACK_REL_TOL * length]
    a = now.get("outlet_temperature_C")
    reads = [sized.get("outlet_temperature_C")] + [t["outlet_temperature_C"] for t in before[-1:]]
    if a is None or any(b is None or abs(a - b) > tol for b in reads):
        return True
    if target is not None and _short(a, target, tol) != _short(sized.get("outlet_temperature_C"), target, tol):
        return True  # the snapshot's second test: still short of its band inside its limit
    # the third, the conversion, read both ways: up or down (the review of 7a691e4, low 2)
    return full is not None and abs((now.get("conversion") or 0.0) - (sized.get("conversion") or 0.0)) > 1.0 - full


def _bed_now(io: _Steps, bed: Bed, laws: Sequence[Law], order, target: Limit | None, tol: float,
             trace: float | None = None, reacted_before: bool = False) -> dict[str, Any]:
    """One bed as HYSYS holds it now: its outlet, its volume from the read-back geometry, and ``met``. A bed whose inlet
    holds at most a trace of every base component is met only where ``reacted_before`` (an earlier bed of the reactor
    reacted, as this snapshot reads it), it solves and its exit does not pass its limit; one whose first reaction's base
    component alone lies at or below the trace is not met. ``trace`` is the row BED-BASE-TRACE, read from the rows when
    not given."""
    if trace is None:
        trace = _trace(load_defaults())
    op = io.operation(bed.name)
    read = _read_bed(io, bed, order)
    tubes = _known(io.call("pfr.NumberOfTubes.get", lambda: op.NumberOfTubes, name=bed.name))
    diameter = _known(io.call("pfr.TubeDiameterValue.get", lambda: op.TubeDiameterValue, name=bed.name))
    length = _known(io.call("pfr.TubeLengthValue.get", lambda: op.TubeLengthValue, name=bed.name))
    void = _known(io.call("pfr.VoidFraction.get", lambda: op.VoidFraction, name=bed.name))
    volume = None if None in (tubes, diameter, length) else math.pi / 4.0 * diameter**2 * length * tubes
    conversion = _conversion(read, laws, trace)
    solved = bool(read["known"])
    T = read["outlet"]["T_C"]
    kind = _no_reaction(read["inlet"], laws, trace)
    if kind == "none":
        sign = 1.0 if target is None or target.bound == "max" else -1.0
        met = reacted_before and solved and (target is None or (T is not None and sign * (T - target.value) <= 0))
    else:
        met = kind is None and _met(solved, conversion, T, target, tol)
    return {"name": bed.name, "inlet": bed.inlet, "outlet": bed.outlet, "solved": solved,
            "met": met, "volume_m3": volume, "diameter_m": diameter,
            "tubes": tubes, "void_fraction": void, "outlet_temperature_C": T, "conversion": conversion}


def _levelled_at_start(trials: Sequence[Mapping[str, Any]], target: Limit, sign: float, tol: float, full: float,
                       inlets: Sequence[float | None], closer: bool = True, every_converted: bool = False) -> bool:
    """Mode ``closed_loop`` (amendment 98, 98.4; (b1) of the advising session's word of 15:00 UTC on 4 Dec, as amended at
    15:23, 15:32 and 16:26): whether a bed's search may end now
    (:data:`EXIT_LEVELLED`). Where every known trial so far lies inside its limit and short of its band and the rule of
    a levelled exit (:func:`_why_short`) names ``base_component_converted`` on them, yes, after any known trial on the
    start's side, closer or not (N4), where (ii) of the word of 16:26 holds: (A) the exit rose by at most ``tol`` per
    doubling of the span from the first trial within ``tol`` of the best to the longest known trial, or (B)
    ``every_converted`` (every reaction's base component reads converted on the latest known trial,
    :func:`_all_converted`). Otherwise only where it names ``exit_levelling_off`` after a doubling that came
    ``closer``, every trial so far reads known with a length, the shortest trial within ``tol`` of the best is the
    reading at the start (``trials[0]``), and the last three steps are doublings that shrink, each by a ratio no larger
    than the one before (``0 < s3 < s2 < s1`` and ``s3 * s1 <= s2 * s2``), with the start within ``tol`` of the level
    they point to, read as a geometric series: the best plus ``s3 * r / (1 - r)``, where ``r = s3 / s2``. So equal
    steps, steps that shrink too slowly, and steps whose shrink slows end no search there. Since N6 of the advising
    session's word of 15:23 UTC on 4 Dec a doubling comes ``closer`` only by more than ``tol`` over the best trial so
    far (:func:`_search`), which leaves the start more than ``tol`` from the best: that second end is not reached in
    mode ``closed_loop``, where two doublings no closer end the search instead."""
    known = [t for t in trials if t["known"] and t["length_m"] is not None]
    if len(known) < 3 or not all(_short(t["outlet_temperature_C"], target, tol) for t in known):
        return False
    best = max(known, key=lambda t: sign * t["outlet_temperature_C"])
    inlet_of = {id(t): t_in for t, t_in in zip(trials, inlets)}
    why = _why_short(known, best, EXIT_LEVELLED, sign, tol, full, target, inlet_of)
    if why == "base_component_converted":  # N4, after any known trial on the start's side, where (ii) holds:
        placed = sorted(known, key=lambda t: t["length_m"])
        first = next(t for t in placed if sign * (best["outlet_temperature_C"] - t["outlet_temperature_C"]) <= tol)
        rise = sign * (best["outlet_temperature_C"] - first["outlet_temperature_C"])
        # (A) the exit rose by at most tol per doubling of the span from the first trial within tol of the best to the
        # longest known trial, or (B) every reaction's base component reads converted on the latest known trial
        span = math.log2(placed[-1]["length_m"] / first["length_m"])
        return rise <= tol * span + STEP_TIE_REL * tol or every_converted  # (A) or (B); a numerical tie, no process value
    if why != "exit_levelling_off" or not closer or len(trials) < 4 or len(known) < len(trials):
        return False

    def gap(t: Mapping[str, Any]) -> float:
        return sign * (best["outlet_temperature_C"] - t["outlet_temperature_C"])

    placed = sorted(trials, key=lambda t: t["length_m"])
    if [t for t in placed if gap(t) <= tol][0] is not trials[0]:
        return False
    if any(y["length_m"] < 2.0 * x["length_m"] * (1.0 - READ_BACK_REL_TOL) for x, y in zip(placed[-4:-1], placed[-3:])):
        return False  # the guard reads doublings
    s1, s2, s3 = (sign * (y["outlet_temperature_C"] - x["outlet_temperature_C"])
                  for x, y in zip(placed[-4:-1], placed[-3:]))
    if not (0.0 < s3 < s2 < s1 and s3 * s1 <= s2 * s2):  # three steps that shrink, the shrink not slowing
        return False
    r = s3 / s2
    return gap(trials[0]) + s3 * r / (1.0 - r) <= tol


class _Fell(Exception):
    """Raised by a trial of :func:`_size` whose release read the loop not whole, with the guard on (X1 of the panel's
    page of 4 Dec): it ends the bed's search at once."""


GUARD_FIELDS = ("fell_at", "restored", "last_whole_length_m", "move_ceiling_doublings", "loop_reads")
"""With the guard on a whole loop (:data:`GUARD_KEY`), the keys that each bed's result adds (:func:`_size`): the trial
that fell (``pass``; ``trial``, its place among the bed's trials of that pass, the start read 0; ``length_m``;
``move_doublings``, the move of the write that fell; ``search_end``, the search's end where the write of the kept length
after it, or a step of the walk to it, fell, else None), whether the write-back made the loop whole again, the length
written back (``last_whole_length_m``: the last whole length inside the limit, else the last whole length, other than
the length whose write fell, or, where none is left, the length of the trial before the one that fell), the bed's move
ceiling after the call (the ceiling given where no trial fell), and the loop's reads after the fall and after the
write-back; each None where no trial fell."""


def _size(io: _Steps, bed: Bed, laws, order, density, geom, target: Limit | None, tol: float, budget: int,
          held: Mapping[str, Any], *, full: float | None = None, sink: list[dict[str, Any]] | None = None,
          tag: Mapping[str, Any] | None = None, trace: float | None = None, reacted_before: bool = False,
          most_length: float | None = None, levelled_end: bool = False, first_step: float | None = None,
          past: Sequence[float] = (), earlier: Sequence[Mapping[str, Any]] | None = None,
          since: int | None = None, guard: bool = False, ceiling: float | None = None, floor: float = 0.0,
          previous: Mapping[str, Any] | None = None, no_write: str | None = None,
          finest: float | None = None) -> dict[str, Any]:
    """One bed sized by trial. Each trial also goes to ``sink`` (with the bed's name and ``tag``) as it is made, so
    that a record ended by an error keeps it. The bed ends at the trial inside its limit whose exit lies nearest its
    band. Where every known trial is short of the band and the exit cannot come closer at this feed
    (:func:`_why_short`), the bed is met short of its band, says why in ``short_of_band``, and ends at the smallest
    length tried whose exit lies within ``tol`` of that exit, when its trial there reads within ``tol`` of that exit
    again and its inlet, the exit at no volume, also lies short of its band. Where no reaction can be read in the bed
    at its start (its inlet holds at most a trace of every base component, or of the first reaction's while another's
    lies above it), no search runs: one of ``NO_SEARCH`` is its ``search_end``, and it is met only as
    ``used_up_by_an_earlier_bed`` (``reacted_before``: an earlier bed of its reactor reacted in this pass), where it
    solves and its exit does not pass its limit. ``full`` and ``trace`` are the rows BED-CONV-FULL and BED-BASE-TRACE,
    read from the rows when not given. ``most_length``, the bed's volume cap as a length (:data:`VOLUME_RATIO_ROW`),
    bounds every trial. With ``levelled_end`` (mode ``closed_loop``), the search also ends :data:`EXIT_LEVELLED` where
    :func:`_levelled_at_start` holds on the trials so far, and where the start read shows every base component
    converted (:func:`_all_converted`), with its exit and its inlet short of the band, no search runs and nothing is
    written (:data:`CONVERTED_AT_START`). ``first_step`` and ``past`` (mode ``closed_loop``: the row
    BED-FIRST-STEP-DOUBLINGS and the lengths that earlier passes of the call read past the limit) go to
    :func:`_search`. ``earlier`` (mode ``closed_loop``: the bed's trials earlier in the call) decides whether ``past``
    lapses (:func:`_bound_lapse`, against the earliest read since the pass ``since`` that read U); the result then names
    it (``bound_lapsed``: the length, its two reads and the earlier one's pass, or None), and how close to U a search
    that ended :data:`PAST_LIMIT_BOUND` came (:data:`BOUND_GAP_KEY`; ``finest``, 2**-H, the nearest it comes).
    Mode ``build`` gives none of them, and its search doubles as before.

    With ``guard`` (mode ``closed_loop``, the caller's :data:`GUARD_KEY`; X1 of the panel's page of 4 Dec, as amended
    in amendment 115, 115.4, and the advising session's word of 16:58 UTC on 4 Dec), the loop's reads after each
    trial's own release are judged (:func:`_loop_whole`, against the number of the trial's own hold; ``loop_whole`` on
    the trial's row). A trial that reads the loop not whole ends the search at once and enters none of the tests
    above; the bed's last whole length inside its limit (the limit itself, not the band), else its last whole length,
    other than the length whose write fell, or, where none is left, the length of the trial before the one that fell, is
    written back and the loop judged again: whole, :data:`LOOP_BOUND`, else :data:`LOOP_FELL`, and the bed is not met
    either way. The write of the kept length after a search is guarded so too. After a fall the bed's ceiling becomes
    half of the smaller of the move that fell and ``ceiling`` (else one doubling), never below ``floor`` (2**-H; the
    word of 19:40 UTC on 4 Dec, item 2). The result then adds :data:`GUARD_FIELDS`. With ``no_write``
    (:data:`LOOP_BOUND`: the bed's search ended so earlier in the call; :data:`LOOP_FELL`: the loop fell earlier in the
    call), the bed is read and held, with no write, and that is its ``search_end``. With or without ``guard``,
    ``ceiling`` (the caller's :data:`CEILING_KEY` for this bed) bounds each step of the search (:func:`_search`) and of
    the walk to the kept length (``keep``; ``walk`` in the result, given ``ceiling`` alone), and with ``previous`` (the
    caller's :data:`PREVIOUS_KEY` for this bed; X3) a bed whose start read holds it as that call left it, met short of
    its band, is met so again with no write (:data:`HELD_SHORT`, :func:`_held`)."""
    if full is None:
        full = _number(load_defaults(), CONV_ROW)
    if trace is None:
        trace = _trace(load_defaults())
    op = io.operation(bed.name)
    trials: list[dict[str, Any]] = []
    inlets: list[float | None] = []
    held_in: list[Mapping[str, Any]] = []  # the inlet each trial read
    reads: list[Mapping[str, Any]] = []  # each trial's read of the bed
    loops: list[Any] = []  # with the guard: the loop's reads after each trial's release (None for a read alone)
    sign = 1.0 if target is None or target.bound == "max" else -1.0
    gap: dict[str, Any] = {}  # the word of 20:05 UTC on 4 Dec, item 1: how close to U a search came
    fall: dict[str, Any] = {"fell_at": None, "restored": None, "last_whole_length_m": None,
                            "move_ceiling_doublings": ceiling, "loop_reads": None}

    def write(length: float | None, walk_step: int | None = None) -> float | None:
        """One trial: the length written and released (none for a read alone), the bed read, and with the guard the
        loop's reads after the step's own release (``io.last_loop``), judged against the number of its own hold;
        ``walk_step``, the number of a step of the walk to the kept length, which its row then names."""
        state, whole = None, None
        if length is not None:
            number = io.hold()
            io.put(op, "pfr", "TubeLengthValue", length, source="rule", ref="bed_sizing_by_trial", unit="m", name=bed.name)
            io.release()
            if guard:
                state = io.last_loop
                whole = _loop_whole(state, number)
        read = _read_bed(io, bed, order)
        current = _known(io.call("pfr.TubeLengthValue.get", lambda: op.TubeLengthValue, name=bed.name))
        row = {"length_m": current, "volume_m3": None if current is None else current * geom["area_m2"],
               "outlet_temperature_C": read["outlet"]["T_C"], "known": read["known"]}
        conversion = _conversion(read, laws, trace)
        if conversion is not None:
            row["conversion"] = conversion
        if whole is not None:
            row["loop_whole"] = whole
        if walk_step is not None:
            row["walk_step"] = walk_step  # way (a): a row of its own kind, which judges nothing
        trials.append(row)
        inlets.append(read["inlet"]["T_C"])
        held_in.append(read["inlet"])
        reads.append(read)
        loops.append(state)
        if sink is not None:
            sink.append({"bed": bed.name, **(tag or {}), **row})
        if not read["known"] or target is None:
            return None
        return sign * (read["outlet"]["T_C"] - (target.value - sign * tol))

    def trial(length: float | None, walk_step: int | None = None) -> float | None:
        f = write(length, walk_step)
        if trials[-1].get("loop_whole") is False:
            raise _Fell  # X1: a trial that reads the loop not whole ends the search, and its read enters no test
        return f

    def fall_back(before: str | None) -> str:
        """X1 as amended (the word of 16:58 UTC on 4 Dec, item 2): after the trial that fell, the bed's last whole
        length inside its limit (the limit itself, not the band), else its last whole length, is written back (one
        release, whatever its size; the advising session's word of 19:40 UTC on 4 Dec, item 1) and the loop judged
        again. The length whose write fell, where it is known, is never the length written back (ruling 2 after the
        advising session's readers of build 7b4d6b8, h_r_fall-1): a whole trial at that length, within
        ``READ_BACK_REL_TOL``, is not chosen. Where that leaves no whole trial inside the limit, the last whole length
        is written back, past the limit; the caller's pass test counts such a bed, where the write-back makes the loop
        whole (``loop_bound``), as held, and the advising session reads it in ``beds_off_band`` (amendment 137); where
        the rule leaves no whole trial, the length of the trial before the one that fell (a kept write to the start,
        which the rule leaves out: the review of the return of the five commits and ruling 2, low 2, a point for the
        advising session's word). ``before`` is the search's end where the write of the kept length fell, else None."""
        fallen, prior = trials[-1], trials[-2]
        gone = fallen["length_m"]  # the length whose write fell (ruling 2 after the readers of build 7b4d6b8)
        whole = [t for t in trials[:-1]
                 if t["known"] and t["length_m"] is not None and t.get("loop_whole") is not False
                 and (gone is None or abs(t["length_m"] - gone) > READ_BACK_REL_TOL * gone)]
        inside = [t for t in whole if sign * (t["outlet_temperature_C"] - target.value) <= 0.0]  # the limit itself
        back = (inside or whole)[-1]["length_m"] if whole else prior["length_m"]
        move = (abs(math.log2(fallen["length_m"] / prior["length_m"]))
                if fallen["length_m"] and prior["length_m"] else None)  # the move of the write that fell, in doublings
        given = 1.0 if ceiling is None else ceiling
        fall.update(fell_at={"pass": (tag or {}).get("pass"), "trial": len(trials) - 1, "length_m": fallen["length_m"],
                             "move_doublings": move, "search_end": before},
                    last_whole_length_m=back,
                    move_ceiling_doublings=max(floor, (given if move is None else min(move, given)) / 2.0))
        fell_state = loops[-1]
        write(back)
        fall.update(restored=trials[-1].get("loop_whole") is True,
                    loop_reads={"fell": fell_state, "after_write_back": loops[-1]})
        return LOOP_BOUND if fall["restored"] else LOOP_FELL

    walked: dict[str, Any] | None = None  # way (a): the walk to the kept length, where one ran

    def keep(length: float) -> None:
        """The write of the kept length after the search. Under a given ``ceiling``, where it would move the bed by more
        than the ceiling (way (a) of the advising session's word of 19:40 UTC on 4 Dec, item 3), the bed walks there
        from where the search left it in as few equal steps as the ceiling allows, the last landing on the kept length
        exactly: each moves the bed by the span over the count of steps, at most the ceiling and more than half of it,
        so no step is a small leftover (amendment 132, 132.2, item 2 (f), taken). Each step is a trial (one release,
        guarded like any other, its row marked ``walk_step``) that judges nothing, as its lengths lie between two that
        the search read. The steps lie outside ``budget``, as the write of the kept length does. Each counts in the
        bed's and the call's releases and toward U. Before a bracket the search moved the bed by at most the ceiling per
        trial, and a bracket's trials lie between two trials at most the ceiling apart, so the walk makes at most as
        many steps as the search made trials up to the one that opened its bracket (all of them where none did): where
        the trial halfway back after an unknown read inside the bracket passes the budget by one, the walk makes at most
        the budget less one (R-S1's count after amendment 132, 132.2, item 2 (a), a point for the advising session's
        word). The count takes each length as read back as written, as the stand-ins do: where HYSYS reads a length back
        off within ``READ_BACK_REL_TOL``, the walk may make one step more (one at most while H is at most 22; the review
        of the piece after the try, low 1, a stated limit). ``reached`` is false only where a step fell (the ruling
        after the advising session's readers of build 7b4d6b8, h_r_walk-1 with h_r_end-1). ``walked`` names the kept
        length, the steps made and whether the kept length was reached. Else the one write, as built (also where a
        length is not known: the review's nit 1)."""
        nonlocal walked
        here = trials[-1]["length_m"]
        span = abs(math.log2(length / here)) if ceiling is not None and length and here else 0.0
        if ceiling is None or span <= ceiling * (1.0 + READ_BACK_REL_TOL):
            trial(length)
            return
        steps = math.ceil(span / ceiling - READ_BACK_REL_TOL)
        move = span / steps  # equal steps (132.2, item 2 (f)): at most the ceiling, more than half of it
        towards = 1.0 if length > here else -1.0
        walked = {"kept_length_m": length, "steps": 0, "reached": False}
        for n in range(1, steps + 1):
            walked["steps"] = n
            trial(length if n == steps else here * 2.0 ** (towards * n * move), walk_step=n)
        walked["reached"] = True

    f0 = trial(None)
    kind = _no_reaction(held_in[0], laws, trace)
    lapsed, why_held = None, None
    if no_write is not None:
        end = no_write  # X1: a fall ended its search, or the loop's, earlier in the call; it is held, with no write
    elif kind == "none":
        end = USED_UP if reacted_before else NO_BASE
    elif kind == "first_absent":
        end = FIRST_BASE_ABSENT
    elif target is None:
        end = "no_limit"
    elif f0 is None:
        end = "unknown_at_start"
    elif (why_held := _held(previous, trials[0], inlets[0], target, tol, full)) is not None:
        end = HELD_SHORT  # X3: met short of its band as the last call left it, so nothing is written
    elif (levelled_end and _short(trials[0]["outlet_temperature_C"], target, tol) and _short(inlets[0], target, tol)
          and _all_converted(reads[0], laws, trace, full)):
        end = CONVERTED_AT_START  # N5: every base component converted at the start, so nothing is written
    else:
        if earlier is not None and past:
            lapsed = _bound_lapse(earlier, trials[0], sign, tol, since, limit=target.value)
            past = () if lapsed is not None else past

        def levelled_now(closer: bool) -> bool:
            latest = next((r for r in reversed(reads) if r["known"]), None)  # (ii), (B): the latest known trial's read
            every = latest is not None and _all_converted(latest, laws, trace, full)
            return _levelled_at_start(trials, target, sign, tol, full, inlets, closer, every)

        try:
            end = _search(trial, geom["length_m"], f0, tol, budget, most=most_length,
                          levelled=levelled_now if levelled_end else None, first_step=first_step, past=past,
                          ceiling=ceiling, finest=finest, ended=gap)
        except _Fell:
            end = fall_back(None)
    usable = [t for t in trials if t["known"]]
    why, levelled = None, None
    if end == CONVERTED_AT_START:  # met short of its band at its start by the test below, no length written
        why, levelled = "base_component_converted", trials[0]["outlet_temperature_C"]
    elif end == HELD_SHORT:  # met short of its band again by the test below, for the same reason, no length written
        why, levelled = why_held, previous["outlet_temperature_C"]
    elif end not in NO_SEARCH and end not in (LOOP_BOUND, LOOP_FELL) and target is not None and usable:
        inside = [t for t in usable if sign * (t["outlet_temperature_C"] - target.value) <= 0]
        best = max(inside, key=lambda t: sign * t["outlet_temperature_C"]) if inside else None
        if best is not None and all(_short(t["outlet_temperature_C"], target, tol) for t in usable):
            inlet_of = {id(t): t_in for t, t_in in zip(trials, inlets)}
            why = _why_short(inside, best, end, sign, tol, full, target, inlet_of)
            if why is not None:  # no closer: the smallest length whose exit lies within tol of the best's
                levelled = best["outlet_temperature_C"]
                near = [t for t in inside if t["length_m"] is not None
                        and sign * (best["outlet_temperature_C"] - t["outlet_temperature_C"]) <= tol]
                best = min(near, key=lambda t: t["length_m"]) if near else best
        if best is not None and best is not trials[-1]:
            try:
                keep(best["length_m"])  # under a ceiling, the walk to it (way (a))
            except _Fell:
                end = fall_back(end)  # the write of the kept length, and each step of a walk to it, is guarded
    last = trials[-1]
    solved = bool(last["known"])
    met = _met(solved, last.get("conversion"), last["outlet_temperature_C"], target, tol)
    short_of_band = None
    if end in (LOOP_BOUND, LOOP_FELL):
        met = False  # X1 as amended: a bed whose trial read the loop not whole, or held after a fall, is not met
    elif end in NO_SEARCH:  # no reaction to read: met with no sizing target only where an earlier bed used it up
        T = last["outlet_temperature_C"]
        met = end == USED_UP and solved and (target is None or (T is not None and sign * (T - target.value) <= 0))
        short_of_band = USED_UP if met and target is not None and _short(T, target, tol) else None
    elif target is not None and solved and _within(last["outlet_temperature_C"], target, tol):
        end = "in_band"  # also where a trial in the band came before the budget or two unknown readings ended it
    elif (why is not None and solved and (last.get("conversion") or 0.0) > 0.0
          # medium 2, kept as ruled (amendment 132, 132.2, item 2 (c)): it can no longer decide a result, as a
          # walk not reached means a fall, whose end (LOOP_BOUND or LOOP_FELL) the first branch above takes
          and (walked is None or walked["reached"])
          and _short(last["outlet_temperature_C"], target, tol) and abs(last["outlet_temperature_C"] - levelled) <= tol
          and _short(inlets[-1], target, tol)):
        met, short_of_band = True, why  # no closer at this feed: the limit holds, and is no sizing target here
    tubes = _known(io.call("pfr.NumberOfTubes.get", lambda: op.NumberOfTubes, name=bed.name))
    diameter = _known(io.call("pfr.TubeDiameterValue.get", lambda: op.TubeDiameterValue, name=bed.name))
    length = _known(io.call("pfr.TubeLengthValue.get", lambda: op.TubeLengthValue, name=bed.name))
    void = _known(io.call("pfr.VoidFraction.get", lambda: op.VoidFraction, name=bed.name))
    volume = None if None in (tubes, diameter, length) else math.pi / 4.0 * diameter**2 * length * tubes
    return {
        "name": bed.name, "inlet": bed.inlet, "outlet": bed.outlet, "solved": solved, "met": met,
        "volume_m3": volume, "diameter_m": diameter, "tubes": tubes, "void_fraction": void,
        "outlet_temperature_C": last["outlet_temperature_C"], "conversion": last.get("conversion"),
        "first_volume_m3": geom["length_m"] * geom["area_m2"], "trials": trials,
        "volume_cap_m3": None if most_length is None else most_length * geom["area_m2"],
        "hysys_read_at_start": {k: (v if isinstance(v, int | float | str) or v is None else str(v)) for k, v in held.items()},
        "search_end": end,
        "short_of_band": short_of_band,
        "trial_budget": budget,
        **({"bound_lapsed": lapsed} if earlier is not None else {}),
        **({BOUND_GAP_KEY: gap.get(BOUND_GAP_KEY) if end == PAST_LIMIT_BOUND else None} if earlier is not None else {}),
        **({"walk": walked} if ceiling is not None else {}),
        **(fall if guard else {}),
    }


def _search(trial: Callable[[float | None], float | None], start: float, f_start: float, tol: float, budget: int,
            *, most: float | None = None, levelled: Callable[[bool], bool] | None = None,
            first_step: float | None = None, past: Sequence[float] = (), ceiling: float | None = None,
            finest: float | None = None, ended: dict[str, Any] | None = None) -> str:
    """f < 0: the exit is short of its target, and a longer bed moves it closer. Bracket from the start length by
    doubling or halving (a length that read unknown bounds the next step; two steps in a row that move the exit away
    from its target end the search: the limit lies on the other side); then the Illinois rule, its stop test on the
    true value of the last trial; a trial that reads unknown inside the bracket is bisected towards the known end.
    With ``most`` (the bed's volume cap as a length), the bracket tries no length above it, and none at it between
    two doublings: where the next step would pass it with the exit still short of its target, :data:`VOLUME_CAP`,
    also where the trial budget runs out there (a larger budget would try no longer bed). So in mode ``build`` the
    longest trials stay a doubling apart, as the tests of a levelled exit read them; in mode ``closed_loop`` its first
    steps are shorter (below), so its doublings lie at 2**(k + 7/8) times its start where each step is the reach, and
    its last trial below the cap lies within a doubling of it. With ``levelled`` (mode ``closed_loop``:
    :func:`_levelled_at_start` on the trials so far, told whether the last step was a doubling that came closer), a
    known trial on the start's side ends the search :data:`EXIT_LEVELLED` where it holds.

    With ``first_step`` (mode ``closed_loop``; (a), (b2) and N3 of the advising session's word of 15:00 UTC on 4 Dec, as amended at 15:23 and 15:32), the bracket steps in the logarithm of the
    length:
    - Its reach starts at ``first_step`` doublings (the row BED-FIRST-STEP-DOUBLINGS) and doubles after each known
      trial on the start's side, up to one doubling. The first step is the reach. A later step is the secant step
      towards the target, read from the last two known trials on the start's side with the exit taken as linear in
      the logarithm of the length, where it points the search's way and its slope is usable, within the reach;
      otherwise the reach.
    - A known trial inside the band ends the search ``in_band`` at once, on either side of its centre; only a trial
      past the band opens the bracket, and the Illinois rule follows as before.
    - A step of a full doubling counts towards two steps no closer unless it brings the exit closer than the best
      trial so far by more than ``tol`` (BED-SIZE-TOL-K), which sets the count back. A shorter step never counts and
      never sets the count back (the condition of the advising session's message of 15:40 UTC on 4 Dec, that a
      shorter step reading away by more than ``tol`` counts, is withdrawn by its word of 16:31: an exit that dips and
      recovers reaches its band).
    - Going up, nothing is written at or beyond U, the shortest of ``past`` (the lengths that earlier passes of the
      call read past the limit): a step that would reach U goes to the geometric middle of the longest short length
      and U, and where that length lies within ``finest`` doublings of U (2**-H, the row BED-LOOP-HALVINGS-MAX, read
      from the defaults where not given), or at or above it, the search ends :data:`PAST_LIMIT_BOUND` and names in
      ``ended`` how close it came (:data:`BOUND_GAP_KEY`). No secant test and no test of the gain per doubling remains
      (the advising session's word of 20:05 UTC on 4 Dec, item 1, in place of item 4 of its word of 16:31). Where the
      budget runs out at such a step, the end is that one too: a larger budget would try no length below U; where it
      runs out first, ``trial_budget_used``. A length that read unknown bounds the next step as before.
    - With ``ceiling`` (the bed's move ceiling, :data:`CEILING_KEY`), no step before a bracket moves the length by more
      than ``ceiling`` doublings from the trial it starts from: the reach, the secant step and the geometric middle
      are clipped to it (a bracket's steps lie between two trials that are already at most that far apart). Where the
      ceiling lies below one doubling, no step is a full doubling, so N6 counts at each full doubling moved instead:
      once the steps on the start's side since the last count add up to a doubling, the exit is no closer unless it
      gains more than ``tol`` on the best trial as of that count (the review of the guard, medium 1).
    Returns why it ended: ``in_band``, ``two_steps_no_closer``, ``unknown_twice``, ``trial_budget_used``,
    ``volume_cap``, ``exit_levelled`` or ``past_limit_bound``."""
    lo, f_lo, used = start, f_start, 0
    hi, f_hi = None, None
    up = f_lo < 0
    step = 2.0 if up else 0.5
    cap = None
    away = 0
    bound = min(past) if first_step is not None and up and past else None  # U: nothing at or beyond it
    if bound is not None and finest is None:
        finest = 2.0 ** -_halvings(load_defaults())  # 2**-H: the nearest that the search comes to U
    reach, prev, f_best = first_step, None, f_lo  # mode closed_loop: the reach in doublings, the trial before lo, the best
    by_travel = ceiling is not None and ceiling < 1.0 - READ_BACK_REL_TOL  # N6 counts the doublings moved, not steps
    travel, f_mark = 0.0, f_lo  # with ``by_travel``: the doublings moved since the last count of N6, and the best then

    def ahead() -> float:
        """The next length of the bracket, before a length that read unknown or U bounds it."""
        if first_step is None:
            return lo * step
        size = reach
        if prev is not None:
            span = math.log2(lo / prev[0])
            slope = (f_lo - prev[1]) / span if span != 0.0 else 0.0
            if slope != 0.0 and math.isfinite(slope):
                want = -f_lo / slope  # the secant step in doublings, signed: up where positive
                if math.isfinite(want) and want != 0.0 and (want > 0.0) == up:
                    size = min(abs(want), reach)
        if ceiling is not None:
            size = min(size, ceiling)
        return lo * 2.0 ** (size if up else -size)

    def bounded(x: float) -> float | None:
        """``x`` after a length that read unknown, after U and within the ceiling; None where a step would reach U
        with lo within ``finest`` doublings of U, or at or above it (the word of 20:05 UTC on 4 Dec, item 1), or where
        its middle would lie within READ_BACK_REL_TOL of U (the review of 1f729a3, low 1)."""
        if cap is not None and (x >= cap if up else x <= cap):
            x = (lo + cap) / 2.0
        if bound is not None and x >= bound * (1.0 - READ_BACK_REL_TOL):
            gap = math.log2(bound / lo)  # how far below U the longest short length lies, in doublings
            if gap <= finest * (1.0 + READ_BACK_REL_TOL):
                if ended is not None:
                    ended[BOUND_GAP_KEY] = gap
                return None
            x = math.sqrt(lo * bound)  # the geometric middle of the longest short length and U
            if x >= bound * (1.0 - READ_BACK_REL_TOL):  # a middle that no read-back tells from U (H near 29; low 1)
                if ended is not None:
                    ended[BOUND_GAP_KEY] = gap
                return None
        if ceiling is not None:  # the move ceiling: at most ``ceiling`` doublings from lo
            x = min(max(x, lo * 2.0 ** -ceiling), lo * 2.0 ** ceiling)
        return x

    while used < budget and abs(f_lo) > tol:
        x = bounded(ahead())
        if x is None:
            return PAST_LIMIT_BOUND
        if most is not None and up and x > most * (1.0 + READ_BACK_REL_TOL):
            return VOLUME_CAP  # the volume cap: no trial above it, and none at it between two doublings
        f = trial(x)
        used += 1
        if f is None:
            cap = x
            continue
        if first_step is not None and abs(f) <= tol:
            return "in_band"  # mode closed_loop: a known trial in the band, on either side of its centre
        if (f < 0) == (f_lo < 0):
            doubling = False
            if first_step is None:
                away = away + 1 if abs(f) >= abs(f_lo) else 0
            else:
                doubling = abs(math.log2(x / lo)) >= 1.0 - READ_BACK_REL_TOL
                gain = f - f_best if up else f_best - f  # how much closer to the band than the best trial so far
                if by_travel:  # under a ceiling below a doubling, N6 counts at each full doubling moved (medium 1)
                    travel += abs(math.log2(x / lo))
                    doubling = travel >= 1.0 - READ_BACK_REL_TOL
                    gain = f - f_mark if up else f_mark - f  # how much closer than the best as of the last count
                if doubling:  # N6: a full doubling is no closer unless it gains more than tol on the best
                    away = 0 if gain > tol else away + 1  # a shorter step never counts (the word of 16:31, item 3)
                f_best = max(f_best, f) if up else min(f_best, f)
                if by_travel and doubling:
                    travel, f_mark = 0.0, f_best
                prev, reach = (lo, f_lo), min(2.0 * reach, 1.0)
            lo, f_lo = x, f
            if levelled is not None and up and levelled(away == 0 and (doubling or first_step is None)):
                return EXIT_LEVELLED  # mode closed_loop: the exit had levelled where the call found the bed
            if away >= 2:
                return "two_steps_no_closer"
            continue
        hi, f_hi = x, f
        break
    if hi is None:  # no bracket: the stop test met (at the start or after a step), the budget used, or the cap
        if abs(f_lo) <= tol:
            return "in_band"
        x = bounded(ahead())
        if x is None:
            return PAST_LIMIT_BOUND
        if most is not None and up and x > most * (1.0 + READ_BACK_REL_TOL):
            return VOLUME_CAP  # the budget ran out where the next step would pass the cap: no budget helps
        return "trial_budget_used"
    g_lo, g_hi, side = f_lo, f_hi, 0
    while used < budget:
        x = (lo * g_hi - hi * g_lo) / (g_hi - g_lo)
        f = trial(x)
        used += 1
        if f is None:
            x = (lo + x) / 2.0
            f = trial(x)
            used += 1
            if f is None:
                return "unknown_twice"
        if abs(f) <= tol:
            return "in_band"
        if (f < 0) == (g_hi < 0):
            hi, g_hi = x, f
            if side == 1:
                g_lo /= 2.0
            side = 1
        else:
            lo, g_lo = x, f
            if side == -1:
                g_hi /= 2.0
            side = -1
    return "trial_budget_used"
