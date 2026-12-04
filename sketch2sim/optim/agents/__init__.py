"""The optimizer's language-model agents (stream B-S2; A4 is stream A-S3's).

- ``_harness``: the shared harness (``run_agent``, the pin, the call log, ``summarize``).
- ``a2_strategy``: A2, the optimizer's two strategy fields after Morris.
- ``a1_slots``, ``a1_variables``: A1, search variables and bounds.
- ``a3_tradeoff``: A3, the trade-off text and one verified front point.
- ``live_check``: one agent run once on a stored folder, without HYSYS; also L0.

Nothing is imported here, so that importing one agent does not import the engine or
the model layer of another.
"""
