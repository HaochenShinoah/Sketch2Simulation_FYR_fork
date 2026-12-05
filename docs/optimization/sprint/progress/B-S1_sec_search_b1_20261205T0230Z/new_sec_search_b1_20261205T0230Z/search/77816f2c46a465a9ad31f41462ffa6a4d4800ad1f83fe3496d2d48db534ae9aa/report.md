# Nominal process optimization

## Process basis

| Field | Recorded value |
| --- | --- |
| label | case study developed with access |
| remark | a published design exists; its feed is a solved stream of that design |
| book | closed |
| property package | Peng-Robinson |
| components | Hydrogen, Methane, Benzene, Toluene |

### Values by origin

| Origin | Values |
| --- | --- |
| DEFAULT | 7 |
| answer | 5 |
| llm | 10 |
| repair | 9 |
| rule | 1 |

### Choices of the agents

| Choice | Value | Reason | Call |
| --- | --- | --- | --- |
| package | Peng-Robinson | The 24 bar, 654 °C feed contains hydrogen and methane with benzene and toluene. Peng-Robinson is suitable for estimating vapor-liquid equilibrium as this mixture cools and the aromatics condense. | 20261205T014817Z-3494ca |
| column.T-101.stages | 22 | For a preliminary benzene/toluene split, assume a relative volatility of 2.4 and 2 mol% benzene in the bottoms. The 99.6 mol% benzene product then implies about 11 minimum stages; 22 is twice that estimate. Benzene makes up about 76 mol% of the incoming aromatics, so stage 11 from the top is a starting point until the separator liquid composition is known. | 20261205T014817Z-3494ca |
| column.T-101.feed\_stage | 11 | For a preliminary benzene/toluene split, assume a relative volatility of 2.4 and 2 mol% benzene in the bottoms. The 99.6 mol% benzene product then implies about 11 minimum stages; 22 is twice that estimate. Benzene makes up about 76 mol% of the incoming aromatics, so stage 11 from the top is a starting point until the separator liquid composition is known. | 20261205T014817Z-3494ca |
| column.T-101.stages\_basis | theoretical | For a preliminary benzene/toluene split, assume a relative volatility of 2.4 and 2 mol% benzene in the bottoms. The 99.6 mol% benzene product then implies about 11 minimum stages; 22 is twice that estimate. Benzene makes up about 76 mol% of the incoming aromatics, so stage 11 from the top is a starting point until the separator liquid composition is known. | 20261205T014817Z-3494ca |
| column: start\_pair | reflux\_ratio, distillate\_rate | unavailable | 20261205T015204Z-fbe484 |
| column: final\_pair | purity, reflux\_ratio | unavailable | 20261205T015204Z-fbe484 |
| column: iteration\_cap | 1000 | unavailable | 20261205T015204Z-fbe484 |
| column: condenser\_temperature\_C | 92 | unavailable | 20261205T015204Z-fbe484 |
| column: start\_goals | reflux\_ratio = 2, distillate\_rate = 107.457621028 | unavailable | 20261205T015204Z-fbe484 |

### Variables

| Variable | Lower | Base | Upper | Searched |
| --- | --- | --- | --- | --- |
| Feed\_cooler\_T\_out | 34 | 35 | 42 | searched |
| Tee\_from\_V-102\_overhead\_split | 0.85 | 0.9 | 0.95 | held |
| Gas\_compressors\_P\_out | 2700 | 3000 | 3300 | held |
| Feed\_heater\_T\_out | 85 | 95 | 105 | searched |
| Distillation\_column\_P\_top | 125 | 150 | 180 | searched |
| Distillation\_column\_Reflux\_Ratio | 1.8 | 2 | 2.2 | held |
| Benzene\_product\_cooler\_T\_out | 34 | 35 | 40 | held |

### Energy streams removed by D0

None: D0 removed no drawn energy stream.

## Verification and outcomes

Search identity. 77816f2c46a465a9ad31f41462ffa6a4d4800ad1f83fe3496d2d48db534ae9aa. Base case. cs4\_separation-7f222954fc8447eb.

F1 outcome. insufficient\_calibration. Phase 1 complete. yes.

### Constraint diagnostics and least-violating designs

Disposition. insufficient\_calibration.

No outcome constraint has a recorded observation.

Least-violating subjects. 1, 2, 6, 10, 11, 16, 17, 21, 22, 24, 25, 26, 27, 28, 31, 33, 34, 35, 37, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241. Sum of negative scaled-slack magnitudes. 0.

| Subject | Variable | Bound | Value | Unit | Source |
| --- | --- | --- | --- | --- | --- |
| 2 | Feed\_heater\_T\_out | upper | 105 | C | default:UT-01 |
| 2 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 10 | Feed\_heater\_T\_out | upper | 105 | C | default:UT-01 |
| 16 | Feed\_cooler\_T\_out | upper | 42 | C | default:UT-05 |
| 17 | Feed\_cooler\_T\_out | upper | 42 | C | default:UT-05 |
| 17 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 60 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 61 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 64 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 65 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 66 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 67 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 68 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 69 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 71 | Feed\_heater\_T\_out | upper | 105 | C | default:UT-01 |
| 71 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 72 | Feed\_heater\_T\_out | upper | 105 | C | default:UT-01 |
| 72 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 73 | Feed\_heater\_T\_out | upper | 105 | C | default:UT-01 |
| 73 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 74 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 77 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 78 | Feed\_heater\_T\_out | upper | 105 | C | default:UT-01 |
| 78 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 79 | Feed\_heater\_T\_out | upper | 105 | C | default:UT-01 |
| 79 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 81 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 83 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 84 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 84 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 85 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 86 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 86 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 87 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 87 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 88 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 88 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 89 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 89 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 90 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 90 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 90 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 91 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 93 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 94 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 95 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 95 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 98 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 99 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 99 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 100 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 100 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 101 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 101 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 102 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 102 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 103 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 103 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 104 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 104 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 105 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 105 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 106 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 106 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 107 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 107 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 109 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 109 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 110 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 110 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 111 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 112 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 113 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 113 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 115 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 115 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 116 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 116 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 117 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 118 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 118 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 119 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 119 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 121 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 121 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 122 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 122 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 123 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 124 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 124 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 125 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 126 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 126 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 128 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 128 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 130 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 130 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 131 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 131 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 132 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 133 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 135 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 136 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 138 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 138 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 139 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 140 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 141 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 142 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 143 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 143 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 144 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 146 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 147 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 147 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 148 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 149 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 149 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 150 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 152 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 153 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 153 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 154 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 154 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 156 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 157 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 157 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 158 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 158 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 159 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 162 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 162 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 164 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 165 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 165 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 168 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 170 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 170 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 171 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 172 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 173 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 174 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 175 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 175 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 176 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 176 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 178 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 178 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 179 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 179 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 180 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 180 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 181 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 182 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 183 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 187 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 188 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 189 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 190 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 190 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 192 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 193 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 194 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 195 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 196 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 196 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 197 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 197 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 198 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 199 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 200 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 202 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 203 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 204 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 205 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 205 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 206 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 206 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 207 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 207 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 208 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 208 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 209 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 211 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 213 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 214 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 215 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 216 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 218 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 219 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 219 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 221 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 222 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 222 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 223 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 224 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 225 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 225 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 226 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 226 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 227 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 227 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 228 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 228 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 229 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 229 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 230 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 230 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 231 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 232 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 232 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 234 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 238 | Feed\_heater\_T\_out | lower | 85 | C | default:UT-01 |
| 240 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 241 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |

### Base-row gate and signed slacks

| Field | Recorded value |
| --- | --- |
| status | ok |
| failure\_label | unavailable |
| hidden | solver\_idle = yes, sentinels = 0, unknown = none, columns = Distillation column = yes, degrees\_of\_freedom = Distillation column = 0, recycles = none, balance\_rel\_error = 1.96851702078e-16, purity\_spec\_met = yes, product\_flow\_kgmole\_h = 20.6021118657, over\_specified = no, com\_error = unavailable, timeout = no |
| slacks | none |
| scaled\_slacks | none |
| slack\_errors | none |
| plausibility\_flags | none |

Metric tolerances are unavailable.

Constraint tolerances are unavailable.

### Nearest-rank 95th percentile and linear interpolation

F1 uses nearest rank. For n sorted absolute paired discrepancies, the 95th percentile is the value at rank ceil(0.95 × n), counting from one. Each component requires 20 usable pairs. The linear-interpolation comparison uses the same cold observations.

| Channel | Quantity | Usable pairs | Nearest-rank width | Linear width | Width unit | Physical scale | Physical unit | Nearest-rank physical width | Linear physical width |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| objectives | capex\_MUSD | 19 | unavailable | unavailable | MUSD (CapEx, study estimate) | unavailable | unavailable | unavailable | unavailable |
| objectives | opex\_MUSD\_y | 19 | unavailable | unavailable | MUSD/y | unavailable | unavailable | unavailable | unavailable |
| objectives | co2e\_kg\_t | 19 | unavailable | unavailable | kg CO2e per tonne of product | unavailable | unavailable | unavailable | unavailable |

The classification comparison is unavailable. F1 recorded insufficient\_calibration.

No cold verification supplied a signed constraint reading.

### Calibration evidence

This calculation is returned by F1. Its pair evidence has not been published to search.json.

Estimator. nearest\_rank. Percentile. 95. Minimum usable pairs per channel. 20. Slack difference. absolute\_scaled.

| Channel | Quantity | Usable pairs | Eligible subjects | Usable subject IDs | Missing or invalid reading IDs | Failed receipt IDs | Missing receipt IDs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Metric | CapEx (MUSD) | 19 | 19 | 1, 2, 6, 10, 11, 16, 17, 21, 22, 24, 25, 26, 27, 28, 31, 33, 34, 35, 37 | none | none | none |
| Metric | OpEx (MUSD/y) | 19 | 19 | 1, 2, 6, 10, 11, 16, 17, 21, 22, 24, 25, 26, 27, 28, 31, 33, 34, 35, 37 | none | none | none |
| Metric | CO₂e (kg/t product) | 19 | 19 | 1, 2, 6, 10, 11, 16, 17, 21, 22, 24, 25, 26, 27, 28, 31, 33, 34, 35, 37 | none | none | none |
| Metric | Energy (GJ/t product) | 19 | 19 | 1, 2, 6, 10, 11, 16, 17, 21, 22, 24, 25, 26, 27, 28, 31, 33, 34, 35, 37 | none | none | none |
| Metric | Product purity (mole fraction) | 19 | 19 | 1, 2, 6, 10, 11, 16, 17, 21, 22, 24, 25, 26, 27, 28, 31, 33, 34, 35, 37 | none | none | none |

Every listed subject has a successful comparison receipt.

No observed pair has an excluded channel reading.

Nearest rank governs current nominal membership. Linear interpolation supplies the required comparison. The higher convention, when recorded, is an additional sensitivity.

The evidence does not support a comparison of estimator conventions.

A missing objective, constraint reading or calibration prevents a feasibility or front claim where it can affect the result. A measured empty feasible set is reported only when F1 establishes that outcome.

No verified case was delivered.

Changed front membership. none.

| Search subject | F1 disposition |
| --- | --- |
| 1 | awaiting\_calibration |
| 2 | awaiting\_calibration |
| 3 | stage1\_failed |
| 4 | stage1\_failed |
| 5 | stage1\_failed |
| 6 | awaiting\_calibration |
| 7 | stage1\_failed |
| 8 | stage1\_failed |
| 9 | stage1\_failed |
| 10 | awaiting\_calibration |
| 11 | awaiting\_calibration |
| 12 | stage1\_failed |
| 13 | stage1\_failed |
| 14 | stage1\_failed |
| 15 | stage1\_failed |
| 16 | awaiting\_calibration |
| 17 | awaiting\_calibration |
| 18 | stage1\_failed |
| 19 | stage1\_failed |
| 20 | stage1\_failed |
| 21 | awaiting\_calibration |
| 22 | awaiting\_calibration |
| 23 | stage1\_failed |
| 24 | awaiting\_calibration |
| 25 | awaiting\_calibration |
| 26 | awaiting\_calibration |
| 27 | awaiting\_calibration |
| 28 | awaiting\_calibration |
| 29 | stage1\_failed |
| 30 | stage1\_failed |
| 31 | awaiting\_calibration |
| 32 | stage1\_failed |
| 33 | awaiting\_calibration |
| 34 | awaiting\_calibration |
| 35 | awaiting\_calibration |
| 36 | stage1\_failed |
| 37 | awaiting\_calibration |
| 57 | awaiting\_calibration |
| 58 | awaiting\_calibration |
| 59 | awaiting\_calibration |
| 60 | awaiting\_calibration |
| 61 | awaiting\_calibration |
| 62 | awaiting\_calibration |
| 63 | awaiting\_calibration |
| 64 | awaiting\_calibration |
| 65 | awaiting\_calibration |
| 66 | awaiting\_calibration |
| 67 | awaiting\_calibration |
| 68 | awaiting\_calibration |
| 69 | awaiting\_calibration |
| 70 | awaiting\_calibration |
| 71 | awaiting\_calibration |
| 72 | awaiting\_calibration |
| 73 | awaiting\_calibration |
| 74 | awaiting\_calibration |
| 75 | awaiting\_calibration |
| 76 | awaiting\_calibration |
| 77 | awaiting\_calibration |
| 78 | awaiting\_calibration |
| 79 | awaiting\_calibration |
| 80 | awaiting\_calibration |
| 81 | awaiting\_calibration |
| 83 | awaiting\_calibration |
| 84 | awaiting\_calibration |
| 85 | awaiting\_calibration |
| 86 | awaiting\_calibration |
| 87 | awaiting\_calibration |
| 88 | awaiting\_calibration |
| 89 | awaiting\_calibration |
| 90 | awaiting\_calibration |
| 91 | awaiting\_calibration |
| 92 | awaiting\_calibration |
| 93 | awaiting\_calibration |
| 94 | awaiting\_calibration |
| 95 | awaiting\_calibration |
| 96 | awaiting\_calibration |
| 97 | awaiting\_calibration |
| 98 | awaiting\_calibration |
| 99 | awaiting\_calibration |
| 100 | awaiting\_calibration |
| 101 | awaiting\_calibration |
| 102 | awaiting\_calibration |
| 103 | awaiting\_calibration |
| 104 | awaiting\_calibration |
| 105 | awaiting\_calibration |
| 106 | awaiting\_calibration |
| 107 | awaiting\_calibration |
| 109 | awaiting\_calibration |
| 110 | awaiting\_calibration |
| 111 | awaiting\_calibration |
| 112 | awaiting\_calibration |
| 113 | awaiting\_calibration |
| 114 | awaiting\_calibration |
| 115 | awaiting\_calibration |
| 116 | awaiting\_calibration |
| 117 | awaiting\_calibration |
| 118 | awaiting\_calibration |
| 119 | awaiting\_calibration |
| 120 | awaiting\_calibration |
| 121 | awaiting\_calibration |
| 122 | awaiting\_calibration |
| 123 | awaiting\_calibration |
| 124 | awaiting\_calibration |
| 125 | awaiting\_calibration |
| 126 | awaiting\_calibration |
| 127 | awaiting\_calibration |
| 128 | awaiting\_calibration |
| 129 | awaiting\_calibration |
| 130 | awaiting\_calibration |
| 131 | awaiting\_calibration |
| 132 | awaiting\_calibration |
| 133 | awaiting\_calibration |
| 134 | awaiting\_calibration |
| 135 | awaiting\_calibration |
| 136 | awaiting\_calibration |
| 137 | awaiting\_calibration |
| 138 | awaiting\_calibration |
| 139 | awaiting\_calibration |
| 140 | awaiting\_calibration |
| 141 | awaiting\_calibration |
| 142 | awaiting\_calibration |
| 143 | awaiting\_calibration |
| 144 | awaiting\_calibration |
| 145 | awaiting\_calibration |
| 146 | awaiting\_calibration |
| 147 | awaiting\_calibration |
| 148 | awaiting\_calibration |
| 149 | awaiting\_calibration |
| 150 | awaiting\_calibration |
| 151 | awaiting\_calibration |
| 152 | awaiting\_calibration |
| 153 | awaiting\_calibration |
| 154 | awaiting\_calibration |
| 155 | awaiting\_calibration |
| 156 | awaiting\_calibration |
| 157 | awaiting\_calibration |
| 158 | awaiting\_calibration |
| 159 | awaiting\_calibration |
| 160 | awaiting\_calibration |
| 161 | awaiting\_calibration |
| 162 | awaiting\_calibration |
| 163 | awaiting\_calibration |
| 164 | awaiting\_calibration |
| 165 | awaiting\_calibration |
| 166 | awaiting\_calibration |
| 167 | awaiting\_calibration |
| 168 | awaiting\_calibration |
| 169 | awaiting\_calibration |
| 170 | awaiting\_calibration |
| 171 | awaiting\_calibration |
| 172 | awaiting\_calibration |
| 173 | awaiting\_calibration |
| 174 | awaiting\_calibration |
| 175 | awaiting\_calibration |
| 176 | awaiting\_calibration |
| 177 | awaiting\_calibration |
| 178 | awaiting\_calibration |
| 179 | awaiting\_calibration |
| 180 | awaiting\_calibration |
| 181 | awaiting\_calibration |
| 182 | awaiting\_calibration |
| 183 | awaiting\_calibration |
| 184 | awaiting\_calibration |
| 185 | awaiting\_calibration |
| 186 | awaiting\_calibration |
| 187 | awaiting\_calibration |
| 188 | awaiting\_calibration |
| 189 | awaiting\_calibration |
| 190 | awaiting\_calibration |
| 191 | awaiting\_calibration |
| 192 | awaiting\_calibration |
| 193 | awaiting\_calibration |
| 194 | awaiting\_calibration |
| 195 | awaiting\_calibration |
| 196 | awaiting\_calibration |
| 197 | awaiting\_calibration |
| 198 | awaiting\_calibration |
| 199 | awaiting\_calibration |
| 200 | awaiting\_calibration |
| 201 | awaiting\_calibration |
| 202 | awaiting\_calibration |
| 203 | awaiting\_calibration |
| 204 | awaiting\_calibration |
| 205 | awaiting\_calibration |
| 206 | awaiting\_calibration |
| 207 | awaiting\_calibration |
| 208 | awaiting\_calibration |
| 209 | awaiting\_calibration |
| 210 | awaiting\_calibration |
| 211 | awaiting\_calibration |
| 212 | awaiting\_calibration |
| 213 | awaiting\_calibration |
| 214 | awaiting\_calibration |
| 215 | awaiting\_calibration |
| 216 | awaiting\_calibration |
| 217 | awaiting\_calibration |
| 218 | awaiting\_calibration |
| 219 | awaiting\_calibration |
| 220 | awaiting\_calibration |
| 221 | awaiting\_calibration |
| 222 | awaiting\_calibration |
| 223 | awaiting\_calibration |
| 224 | awaiting\_calibration |
| 225 | awaiting\_calibration |
| 226 | awaiting\_calibration |
| 227 | awaiting\_calibration |
| 228 | awaiting\_calibration |
| 229 | awaiting\_calibration |
| 230 | awaiting\_calibration |
| 231 | awaiting\_calibration |
| 232 | awaiting\_calibration |
| 233 | awaiting\_calibration |
| 234 | awaiting\_calibration |
| 235 | awaiting\_calibration |
| 236 | awaiting\_calibration |
| 237 | awaiting\_calibration |
| 238 | awaiting\_calibration |
| 239 | awaiting\_calibration |
| 240 | awaiting\_calibration |
| 241 | awaiting\_calibration |

## Verified designs

Recommended subjects. none. A representative case is unavailable. All exact ties are retained.

TAC-minimal subjects. none. Annualization uses interest rate 0.1 and life 10 years.

Insufficient measured calibration prevents a verified membership claim.

Delivered cases hold the reference feed and reporting tolerances. Production scaling is recorded per subject.

### Operating variables across verified designs

No verified operating point was delivered.

No verified economics are available.

### Workbook weights and recommendation rule

| Objective | Workbook weight |
| --- | --- |
| CapEx (MUSD) | 1 |
| OpEx (MUSD/y) | 1 |
| CO₂e (kg/t product) | 1 |

Multiply each ideal–nadir normalized departure by its workbook weight and minimize the largest weighted departure. A zero weight drops the objective.

### Choice and normalization

| Field | Recorded value |
| --- | --- |
| status | insufficient\_calibration |
| objective\_order | capex\_MUSD, opex\_MUSD\_y, co2e\_kg\_t |
| ideal | none |
| nadir | none |
| asf\_scores | none |
| asf\_alternatives | multiplication = ids = none, scores = none, division = ids = none, scores = none, zero\_weight\_divisor = 1e-10 |
| recommendation\_status | empty |
| recommended\_ids | none |
| recommended\_case\_id | unavailable |
| knee\_ids | none |
| knee\_basis | Fewer than three distinct designs or two varying objectives. |
| extreme\_ids | capex\_MUSD = none, opex\_MUSD\_y = none, co2e\_kg\_t = none |
| tac\_minimal\_ids | none |
| settings\_identity\_sha256 | 3f25cd69f753498c693a9231f06f111030bcc4a2ae41ff8e242361bb7301f738 |

### Financing sensitivities and payback

None recorded.

### Carbon-price baselines

Each price needs a reduction in CO₂e against its TAC-minimal baseline. Baselines with zero or negative avoided CO₂e have undefined prices.

No observation is available.

### Workbook reference carbon prices

| Reference | Value | Unit | USD per currency unit | FX date | USD/t CO₂e | Price year | Basis | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EU ETS allowance, 2025 average | 74 | EUR/t CO2e | 1.13 | 2025 | 83.62 | 2025 | allowance price | ESMA, EU carbon markets 2026 (ESMA50-481369926-34622, 9 Jul 2026): 2025 average EUA spot price EUR 74/t; fx: ECB euro reference rate, 2025 annual average 1.1300 USD/EUR |
| UK appraisal central value, 2025 | 312.19 | GBP/t CO2e | 1.3185 | 2025 | 411.622515 | 2025 | appraisal value used with a 3 % social discount rate | DESNZ, valuation of energy use and greenhouse gas emissions for appraisal, data tables 1 to 18 (Oct 2026), Table 3: central 2025, 2025 prices, GBP 312.19/t; fx: Bank of England XUAAUSS, 2025 annual average 1.3185 USD/GBP |
| UK ETS official carbon price, 2026 | 49.41 | GBP/t CO2e | 1.3292 | 2026-10 | 65.675772 | 2026 | allowance price | UK ETS Authority determination for 2026 (GOV.UK, 28 Nov 2025): GBP 49.41/t, set for civil penalties from the 2026 UKA December futures; fx: Bank of England XUMAUSS, October 2026 monthly average 1.3292 USD/GBP (no 2026 annual yet) |

UK appraisal values use the Green Book’s 3% social rate. Comparison with a private capital charge is limited. Carbon prices are comparison values.

## Plausibility checks

No verified subject was available for a plausibility check.

## Verified carbon and operating-cost breakdowns

Flow rates are those of the verified, production-scaled E2 calculation. Process CO₂ is the flowsheet contribution. The purge figure is conditional complete-oxidation potential and is excluded from the nominal scope 1 + 2 objective.

No verified emissions breakdown was delivered.

E2 subtracts fuel and by-product credits from utility and feed costs. OpEx can therefore be negative when the credited value exceeds those costs. A missing breakdown leaves that explanation unconfirmed for the affected subject.

No complete verified operating-cost balance was delivered.

No verified operating-cost breakdown was delivered.

No verified method flags were delivered.

## Screening and initial-design diagnostics

The common cohort contains 18 of 36 current-base screening and initial-design rows. Stage 1 failed on 18, 0 lack finite readings and 0 have purity outside [0, 1]. 0 of these rows have both missing data and invalid purity. Measured constraint violations are included. Purity is maximized in the five-metric diagnostic. Every other metric is minimized.

| Metric | Metric | Spearman ρ |
| --- | --- | --- |
| CapEx (MUSD) | OpEx (MUSD/y) | 0.973168214654 |
| CapEx (MUSD) | CO₂e (kg/t product) | 0.973168214654 |
| CapEx (MUSD) | Energy (GJ/t product) | 0.973168214654 |
| CapEx (MUSD) | Product purity (mole fraction) | 0.384932920537 |
| OpEx (MUSD/y) | CO₂e (kg/t product) | 1 |
| OpEx (MUSD/y) | Energy (GJ/t product) | 1 |
| OpEx (MUSD/y) | Product purity (mole fraction) | 0.411764705882 |
| CO₂e (kg/t product) | Energy (GJ/t product) | 1 |
| CO₂e (kg/t product) | Product purity (mole fraction) | 0.411764705882 |
| Energy (GJ/t product) | Product purity (mole fraction) | 0.411764705882 |

Constant series and cohorts with fewer than two readings have no defined rank correlation.

Removing the two report-only metrics changed 99 of 153 labelled pair relations. Left and right identify the earlier and later ledger subjects.

| Five metrics | Three objectives | Pair count |
| --- | --- | --- |
| incomparable | incomparable | 7 |
| incomparable | left | 65 |
| incomparable | right | 34 |
| left | left | 16 |
| right | right | 31 |

## Hypervolume and plots

The CSV has one row per paid search evaluation. Each value uses the feasible archive and the frozen reference in native objective units. A missing reference leaves the value blank. Frozen reference and rule.

| Field | Recorded value |
| --- | --- |
| values | capex\_MUSD = 91.7574829337, opex\_MUSD\_y = 68.5851727334, co2e\_kg\_t = 10881.2818484 |
| rule | feasible |
| n\_rows | 19 |

[Hypervolume history](hv_history.csv) · [Verified-front plots](plots/fronts.html)

Renderer. no verified front.

## Sections left out for a base made by the chain

- Reactor shell costing comparison. Left out: it reads the modelling register's shell entries, and a base made by the chain carries no modelling register.
- Register entries of the basis. Left out: a base made by the chain carries no modelling register; the agents' choices are in the base folder's hand-over note (handover.json).
- Scenario sections. Left out: they read a case's hand-written register and its scenario study, which a base made by the chain does not have.
