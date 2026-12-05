# Trade-offs (A3)

Source: model (call 20261205T192442Z-79eba1).

Recommended point: eval 192.

## Trade-offs

- Moving from the minimum-CAPEX point 108 to point 192 raises CAPEX from 4.83841 to 4.84173 MUSD, but lowers annual OPEX from 4.42724 to 4.40115 MUSD and emissions from 474.368 to 469.959 kg CO₂e/t. (selection/extreme_ids.capex_MUSD.0 = 108; selection/recommended_ids.0 = 192; front/108.capex_MUSD = 4.83841; front/192.capex_MUSD = 4.84173; front/108.opex_MUSD_y = 4.42724; front/192.opex_MUSD_y = 4.40115; front/108.co2e_kg_t = 474.368; front/192.co2e_kg_t = 469.959)
- Point 193 minimizes both OPEX and emissions, but moving there from point 192 lowers emissions only from 469.959 to 469.952 kg CO₂e/t while raising TAC from 79.006 to 79.159 USD/t. (selection/extreme_ids.opex_MUSD_y.0 = 193; selection/extreme_ids.co2e_kg_t.0 = 193; selection/tac_minimal_ids.0 = 192; front/192.co2e_kg_t = 469.959; front/193.co2e_kg_t = 469.952; front/192.tac_USD_t = 79.0061; front/193.tac_USD_t = 79.1591)
- As the carbon price rises, the least-cost choice switches from point 192 to point 255 at 16921 USD/tCO₂e, then to point 190 at 18137 USD/tCO₂e and finally to point 193 at 29487 USD/tCO₂e. Adjacent choices tie at each switch. (carbon_steps/start_eval_id = 192; carbon_steps/0.to_eval_id = 255; carbon_steps/0.switch_price_USD_tCO2e = 16921; carbon_steps/1.to_eval_id = 190; carbon_steps/1.switch_price_USD_tCO2e = 18137.2; carbon_steps/2.to_eval_id = 193; carbon_steps/2.switch_price_USD_tCO2e = 29487.4)
- Of the 100 verified front points, 80 are strictly nondominated. Across those strict points, energy spans 0.0892 GJ/t, while purity is nearly constant, spanning just 1.58e-7 in absolute fraction. (counts/front_points = 100; counts/strict_front_points = 80; ranges_strict/energy_GJ_t.span = 0.0892036; ranges_strict/purity.span = 1.58149e-07)
- In the screening and initial-design rows, not on the verified front, lower CAPEX, OPEX, emissions and energy use tended to occur together. Higher purity showed a weaker tendency to accompany higher values of all four. (spearman/capex_MUSD|opex_MUSD_y = 0.991939; spearman/capex_MUSD|co2e_kg_t = 0.991939; spearman/capex_MUSD|energy_GJ_t = 0.992413; spearman/opex_MUSD_y|co2e_kg_t = 1; spearman/opex_MUSD_y|energy_GJ_t = 0.999763; spearman/co2e_kg_t|energy_GJ_t = 0.999763; spearman/capex_MUSD|purity = 0.360597; spearman/opex_MUSD_y|purity = 0.384305; spearman/co2e_kg_t|purity = 0.384305; spearman/energy_GJ_t|purity = 0.382883)

## Relations (Spearman rank correlations on the screening and initial-design rows, not on the front)

- capex_MUSD and opex_MUSD_y: agree
- capex_MUSD and co2e_kg_t: agree
- capex_MUSD and energy_GJ_t: agree
- capex_MUSD and purity: conflict
- opex_MUSD_y and co2e_kg_t: agree
- opex_MUSD_y and energy_GJ_t: agree
- opex_MUSD_y and purity: conflict
- co2e_kg_t and energy_GJ_t: agree
- co2e_kg_t and purity: conflict
- energy_GJ_t and purity: conflict

## Reason

I recommend point 192 over the other knee, point 107, because point 192 also minimizes total annualized cost (TAC) and has no constraint flagged at its limit. Its emissions are already near the verified minimum, and a lower-emissions design becomes cheaper only at the first carbon-price switch.
