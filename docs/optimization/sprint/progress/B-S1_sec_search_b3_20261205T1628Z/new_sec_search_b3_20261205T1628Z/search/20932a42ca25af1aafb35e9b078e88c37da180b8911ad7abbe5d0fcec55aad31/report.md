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
| llm | 11 |
| repair | 9 |
| rule | 1 |

### Choices of the agents

| Choice | Value | Reason | Call |
| --- | --- | --- | --- |
| package | Peng-Robinson | The 24 bar, 654 °C feed contains hydrogen and methane with benzene and toluene. Peng-Robinson is a suitable cubic equation of state for both the hot gas and the vapor–liquid splits as the aromatics condense. | 20261205T162233Z-3a3807 |
| column.T-101.stages | 22 | Using the 99.6 mol% benzene product target, an assumed 2 mol% benzene in the bottoms and an estimated benzene/toluene relative volatility of 2.4, TW-13 gives about 11 minimum stages. TW-122 suggests doubling that to 22. Benzene makes up 76% of the feed aromatics. If the upstream flashes mainly remove light gas, the column feed's log benzene/toluene ratio is near the midpoint between the product ratios, making stage 11 from the top a reasonable starting point. | 20261205T162233Z-3a3807 |
| column.T-101.feed\_stage | 11 | Using the 99.6 mol% benzene product target, an assumed 2 mol% benzene in the bottoms and an estimated benzene/toluene relative volatility of 2.4, TW-13 gives about 11 minimum stages. TW-122 suggests doubling that to 22. Benzene makes up 76% of the feed aromatics. If the upstream flashes mainly remove light gas, the column feed's log benzene/toluene ratio is near the midpoint between the product ratios, making stage 11 from the top a reasonable starting point. | 20261205T162233Z-3a3807 |
| column.T-101.stages\_basis | theoretical | Using the 99.6 mol% benzene product target, an assumed 2 mol% benzene in the bottoms and an estimated benzene/toluene relative volatility of 2.4, TW-13 gives about 11 minimum stages. TW-122 suggests doubling that to 22. Benzene makes up 76% of the feed aromatics. If the upstream flashes mainly remove light gas, the column feed's log benzene/toluene ratio is near the midpoint between the product ratios, making stage 11 from the top a reasonable starting point. | 20261205T162233Z-3a3807 |
| column: start\_pair | reflux\_ratio, distillate\_rate | unavailable | 20261205T162624Z-79def8 |
| column: final\_pair | purity, reflux\_ratio | unavailable | 20261205T162624Z-79def8 |
| column: iteration\_cap | 1000 | unavailable | 20261205T162624Z-79def8 |
| column: condenser\_temperature\_C | 100 | unavailable | 20261205T162624Z-79def8 |
| column: start\_goals | reflux\_ratio = 3, distillate\_rate = 107.457621028 | unavailable | 20261205T162624Z-79def8 |

### Variables

| Variable | Lower | Base | Upper | Searched |
| --- | --- | --- | --- | --- |
| Feed\_cooler\_T\_out | 34 | 35 | 43 | searched |
| Tee\_from\_V-102\_overhead\_split | 0.85 | 0.9 | 0.95 | held |
| Gas\_compressors\_P\_out | 2700 | 3000 | 3300 | held |
| Feed\_heater\_T\_out | 90 | 100 | 110 | searched |
| Distillation\_column\_P\_top | 170 | 200 | 230 | searched |
| Distillation\_column\_Reflux\_Ratio | 2.6 | 3 | 3.4 | held |
| Benzene\_product\_cooler\_T\_out | 34 | 35 | 40 | held |

### Energy streams removed by D0

None: D0 removed no drawn energy stream.

## Verified designs

Recommended subjects. 192. The representative case is subject 192. All exact ties are retained.

TAC-minimal subjects. 192. Annualization uses interest rate 0.1 and life 10 years.

| Subject | CapEx (MUSD) | OpEx (MUSD/y) | CO₂e (kg/t product) | Energy (GJ/t product) | Product purity (mole fraction) | Annual CO₂e (t/y) | Recovery | Production scale | At limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | 4.83977570522 | 4.40838301874 | 471.17523463 | 8.98670939301 | 0.995999931809 | 30946.7894105 | unavailable | 1.14485471854 | none |
| 105 | 4.83996623427 | 4.40738947515 | 471.007766218 | 8.98330932255 | 0.995999931688 | 30935.7900852 | unavailable | 1.14350826352 | none |
| 106 | 4.83890763588 | 4.41513048751 | 472.314699596 | 9.00973729825 | 0.995999900552 | 31021.6294695 | unavailable | 1.15345817306 | none |
| 107 | 4.83844089689 | 4.42489329011 | 473.969026243 | 9.04296301982 | 0.995999907314 | 31130.2856437 | unavailable | 1.16482829308 | none |
| 108 | 4.83840787164 | 4.42724132558 | 474.367817613 | 9.05095001404 | 0.995999778999 | 31156.4782608 | unavailable | 1.16744024253 | none |
| 112 | 4.83840811717 | 4.42761274114 | 474.43087817 | 9.05221168511 | 0.995999778966 | 31160.6200782 | unavailable | 1.16784778056 | none |
| 113 | 4.8384121449 | 4.42859932385 | 474.598409062 | 9.05556259192 | 0.99599977888 | 31171.6235072 | unavailable | 1.16892548207 | none |
| 114 | 4.83849291282 | 4.4272272277 | 474.365423816 | 9.05090212368 | 0.995999778994 | 31156.3210362 | unavailable | 1.16742479283 | none |
| 115 | 4.8384089845 | 4.42796044104 | 474.489916722 | 9.05339271095 | 0.995999778936 | 31164.4977303 | unavailable | 1.16822838503 | none |
| 119 | 4.83840842389 | 4.42776538724 | 474.456796487 | 9.05273018393 | 0.995999778953 | 31162.3223932 | unavailable | 1.16801497886 | none |
| 123 | 4.8614705669 | 4.40113567544 | 469.956712616 | 8.96183361215 | 0.995999926125 | 30866.7568846 | unavailable | 1.13433155791 | none |
| 125 | 4.85607568143 | 4.4011399924 | 469.957458831 | 8.9618481078 | 0.995999927402 | 30866.805896 | unavailable | 1.13433390664 | none |
| 127 | 4.85066017745 | 4.40114437577 | 469.958216547 | 8.96186282703 | 0.995999928693 | 30866.8556628 | unavailable | 1.13433629189 | none |
| 128 | 4.85784124663 | 4.40113857418 | 469.95721368 | 8.96184334559 | 0.995999926983 | 30866.7897945 | unavailable | 1.13433313499 | none |
| 129 | 4.86136577219 | 4.40113575883 | 469.95672703 | 8.96183389215 | 0.99599992615 | 30866.7578313 | unavailable | 1.13433160328 | none |
| 131 | 4.85888237268 | 4.40113774036 | 469.957069548 | 8.96184054574 | 0.995999926736 | 30866.7803279 | unavailable | 1.13433268133 | none |
| 132 | 4.85823801182 | 4.40138886767 | 469.999140089 | 8.9627062986 | 0.995999926903 | 30869.543521 | unavailable | 1.13473271837 | none |
| 133 | 4.85736928632 | 4.40113895277 | 469.957279122 | 8.96184461684 | 0.995999927095 | 30866.7940928 | unavailable | 1.13433334098 | none |
| 134 | 4.85760619737 | 4.40131409859 | 469.986616288 | 8.96244851483 | 0.995999927049 | 30868.7209578 | unavailable | 1.13461327985 | none |
| 135 | 4.85822394854 | 4.40113826747 | 469.957160663 | 8.96184231569 | 0.995999926892 | 30866.7863123 | unavailable | 1.13433296811 | none |
| 138 | 4.85788539087 | 4.40113853879 | 469.957207562 | 8.96184322674 | 0.995999926972 | 30866.7893927 | unavailable | 1.13433311573 | none |
| 139 | 4.85790186421 | 4.40117663412 | 469.963588107 | 8.96197459047 | 0.995999926971 | 30867.2084669 | unavailable | 1.13439411535 | none |
| 140 | 4.85770627885 | 4.40113868241 | 469.957232388 | 8.961843709 | 0.995999927015 | 30866.7910233 | unavailable | 1.13433319388 | none |
| 143 | 4.85243248422 | 4.40114293568 | 469.95796761 | 8.9618579912 | 0.995999928269 | 30866.8393126 | unavailable | 1.13433550822 | none |
| 146 | 4.8632293976 | 4.40113427861 | 469.956471171 | 8.96182892197 | 0.995999925711 | 30866.7410265 | unavailable | 1.13433079802 | none |
| 149 | 4.8585060104 | 4.40113804157 | 469.957121615 | 8.96184155716 | 0.995999926825 | 30866.7837476 | unavailable | 1.13433284521 | none |
| 151 | 4.85649098917 | 4.40113965832 | 469.957401082 | 8.96184698599 | 0.995999927303 | 30866.8021031 | unavailable | 1.13433372487 | none |
| 153 | 4.85750019038 | 4.40113884773 | 469.957260965 | 8.96184426412 | 0.995999927064 | 30866.7929002 | unavailable | 1.13433328382 | none |
| 154 | 4.85777044398 | 4.40132314883 | 469.988131674 | 8.96247972264 | 0.99599992701 | 30868.8204883 | unavailable | 1.13462781995 | none |
| 156 | 4.85780574552 | 4.40123061495 | 469.97263048 | 8.96216071187 | 0.995999926997 | 30867.8023699 | unavailable | 1.13448032117 | none |
| 157 | 4.85800352318 | 4.40113844409 | 469.957191194 | 8.96184290878 | 0.995999926944 | 30866.7883176 | unavailable | 1.13433306421 | none |
| 159 | 4.85775196092 | 4.40113864577 | 469.957226056 | 8.96184358599 | 0.995999927004 | 30866.7906073 | unavailable | 1.13433317394 | none |
| 160 | 4.85783412972 | 4.40115694223 | 469.960290183 | 8.96190668527 | 0.995999926986 | 30866.9918592 | unavailable | 1.13436254698 | none |
| 161 | 4.85787776901 | 4.4011385449 | 469.957208619 | 8.96184324726 | 0.995999926974 | 30866.7894621 | unavailable | 1.13433311906 | none |
| 162 | 4.85783768723 | 4.4011477558 | 469.958751518 | 8.96187500736 | 0.995999926984 | 30866.8907997 | unavailable | 1.13434783944 | none |
| 164 | 4.85818891883 | 4.40140280258 | 469.998745232 | 8.96263733774 | 0.995999926297 | 30869.5175868 | unavailable | 1.13443895526 | none |
| 165 | 4.85869005362 | 4.40113789424 | 469.957096149 | 8.96184106246 | 0.995999926782 | 30866.782075 | unavailable | 1.13433276505 | none |
| 167 | 4.85730129824 | 4.40113900734 | 469.957288555 | 8.96184480008 | 0.995999927111 | 30866.7947123 | unavailable | 1.13433337067 | none |
| 168 | 4.85799999304 | 4.40113844693 | 469.957191683 | 8.96184291828 | 0.995999926945 | 30866.7883498 | unavailable | 1.13433306575 | none |
| 169 | 4.85818891883 | 4.40140280258 | 469.998745232 | 8.96263733774 | 0.995999926297 | 30869.5175868 | unavailable | 1.13443895526 | none |
| 170 | 4.85789523014 | 4.4011385309 | 469.957206199 | 8.96184320026 | 0.99599992697 | 30866.7893032 | unavailable | 1.13433311144 | none |
| 171 | 4.857803566 | 4.40113860439 | 469.957218903 | 8.96184344704 | 0.995999926992 | 30866.7901375 | unavailable | 1.13433315143 | none |
| 172 | 4.83867290147 | 4.41829301835 | 472.850041627 | 9.02051126849 | 0.995999903122 | 31056.7907341 | unavailable | 1.15725552853 | none |
| 176 | 4.83919961404 | 4.41218660211 | 471.817255079 | 8.9997056141 | 0.995999932248 | 30988.9573136 | unavailable | 1.14981095652 | none |
| 181 | 4.83923492902 | 4.41190543572 | 471.769752421 | 8.99874587443 | 0.995999932217 | 30985.837339 | unavailable | 1.14945407247 | none |
| 182 | 4.83888069996 | 4.41543636061 | 472.36644946 | 9.0107798877 | 0.995999900807 | 31025.0284006 | unavailable | 1.1538311412 | none |
| 184 | 4.83896228772 | 4.41513044848 | 472.314692495 | 9.00973715825 | 0.995999900511 | 31021.6290031 | unavailable | 1.15345814653 | none |
| 186 | 4.83891036779 | 4.41510002182 | 472.309545585 | 9.00963344869 | 0.995999900526 | 31021.290954 | unavailable | 1.15342095644 | none |
| 189 | 4.89652902825 | 4.40111446681 | 469.953115256 | 8.96176419682 | 0.995999933272 | 30866.52061 | unavailable | 1.13432113675 | none |
| 190 | 4.8768848977 | 4.40112232505 | 469.954469252 | 8.9617904726 | 0.995999935145 | 30866.6095405 | unavailable | 1.13432534727 | none |
| 192 | 4.84172729204 | 4.40115171774 | 469.959485741 | 8.96188748245 | 0.995999930842 | 30866.9390235 | unavailable | 1.13434028791 | none |
| 193 | 4.90371489167 | 4.40110968897 | 469.952221229 | 8.96174636819 | 0.995999918376 | 30866.4618903 | unavailable | 1.13431742846 | none |
| 196 | 4.84295409213 | 4.40115070108 | 469.959309989 | 8.96188406827 | 0.995999930545 | 30866.9274801 | unavailable | 1.13433973451 | none |
| 198 | 4.84387084552 | 4.40114994311 | 469.959178958 | 8.96188152283 | 0.995999930324 | 30866.9188739 | unavailable | 1.13433932194 | none |
| 200 | 4.85562848494 | 4.40114035246 | 469.95752107 | 8.96184931684 | 0.995999927508 | 30866.8099839 | unavailable | 1.13433410256 | none |
| 204 | 4.85024447607 | 4.40114471433 | 469.958275073 | 8.96186396394 | 0.995999928792 | 30866.8595068 | unavailable | 1.13433647614 | none |
| 205 | 4.85046114213 | 4.40114453783 | 469.958244562 | 8.96186337125 | 0.99599992874 | 30866.8575029 | unavailable | 1.13433638009 | none |
| 206 | 4.85484912775 | 4.40114098077 | 469.957629681 | 8.96185142668 | 0.995999927693 | 30866.8171175 | unavailable | 1.13433444444 | none |
| 207 | 4.8546641355 | 4.40114113006 | 469.957655488 | 8.96185192799 | 0.995999927737 | 30866.8188124 | unavailable | 1.13433452568 | none |
| 208 | 4.85612264435 | 4.40113995461 | 469.957452298 | 8.96184798089 | 0.99599992739 | 30866.805467 | unavailable | 1.13433388608 | none |
| 209 | 4.85605204869 | 4.40114001142 | 469.957462118 | 8.96184817166 | 0.995999927407 | 30866.8061119 | unavailable | 1.13433391699 | none |
| 210 | 4.85519976954 | 4.40114069796 | 469.957580794 | 8.96185047701 | 0.99599992761 | 30866.8139065 | unavailable | 1.13433429056 | none |
| 211 | 4.85572341367 | 4.401140276 | 469.957507854 | 8.9618490601 | 0.995999927485 | 30866.8091158 | unavailable | 1.13433406096 | none |
| 218 | 4.90047857853 | 4.40111245037 | 469.952698447 | 8.96175563768 | 0.995999919202 | 30866.493234 | unavailable | 1.13431892908 | none |
| 220 | 4.83842775377 | 4.43018558704 | 474.867857707 | 9.06094940112 | 0.995999778855 | 31189.3208942 | unavailable | 1.17064449039 | none |
| 221 | 4.8716229796 | 4.40114189115 | 469.957254824 | 8.96184000351 | 0.995999866678 | 30866.7924968 | unavailable | 1.13432522591 | none |
| 222 | 4.84843168724 | 4.40114619425 | 469.958530901 | 8.96186893363 | 0.995999929227 | 30866.8763095 | unavailable | 1.13433728155 | none |
| 223 | 4.86444229185 | 4.40113331837 | 469.95630519 | 8.96182569774 | 0.995999925426 | 30866.7301249 | unavailable | 1.13433027566 | none |
| 224 | 4.84987719821 | 4.40131579262 | 469.985172879 | 8.9623782168 | 0.995999928485 | 30868.6261547 | unavailable | 1.13440506066 | none |
| 225 | 4.85079236609 | 4.40114426817 | 469.958197947 | 8.96186246571 | 0.995999928661 | 30866.8544412 | unavailable | 1.13433623334 | none |
| 226 | 4.85248793573 | 4.40114289071 | 469.957959836 | 8.96185784019 | 0.995999928256 | 30866.838802 | unavailable | 1.13433548375 | none |
| 227 | 4.85425003433 | 4.40114146447 | 469.957713293 | 8.96185305089 | 0.995999927836 | 30866.8226091 | unavailable | 1.13433470764 | none |
| 228 | 4.85378141519 | 4.40114184325 | 469.957778769 | 8.96185432282 | 0.995999927947 | 30866.8269095 | unavailable | 1.13433491375 | none |
| 229 | 4.85369386986 | 4.40114191405 | 469.957791008 | 8.96185456058 | 0.995999927968 | 30866.8277134 | unavailable | 1.13433495228 | none |
| 230 | 4.855361418 | 4.40114056765 | 469.957558268 | 8.96185003944 | 0.995999927571 | 30866.8124271 | unavailable | 1.13433421965 | none |
| 231 | 4.85535098292 | 4.40114057606 | 469.957559722 | 8.96185006768 | 0.995999927574 | 30866.8125226 | unavailable | 1.13433422423 | none |
| 232 | 4.85590356771 | 4.40118362983 | 469.964320737 | 8.96197930236 | 0.995999927343 | 30867.256586 | unavailable | 1.13435140987 | none |
| 233 | 4.85522348635 | 4.40114067884 | 469.957577488 | 8.9618504128 | 0.995999927604 | 30866.8136894 | unavailable | 1.13433428015 | none |
| 237 | 4.90174077392 | 4.40111137098 | 469.952511909 | 8.96175201434 | 0.995999918879 | 30866.4809822 | unavailable | 1.13431834249 | none |
| 238 | 4.84774574485 | 4.40114675574 | 469.958627962 | 8.96187081916 | 0.995999929391 | 30866.8826846 | unavailable | 1.13433758713 | none |
| 239 | 4.84890406284 | 4.40114580806 | 469.958464141 | 8.96186763677 | 0.995999929113 | 30866.8719248 | unavailable | 1.13433707137 | none |
| 240 | 4.85055458538 | 4.40114446174 | 469.958231408 | 8.96186311572 | 0.995999928718 | 30866.8566389 | unavailable | 1.13433633868 | none |
| 241 | 4.85203431591 | 4.40114325874 | 469.958023454 | 8.96185907603 | 0.995999928364 | 30866.8429805 | unavailable | 1.13433568402 | none |
| 242 | 4.8542087844 | 4.40114149779 | 469.957719053 | 8.9618531628 | 0.995999927846 | 30866.8229874 | unavailable | 1.13433472578 | none |
| 243 | 4.85353767683 | 4.40114204041 | 469.95781285 | 8.96185498488 | 0.995999928005 | 30866.829148 | unavailable | 1.13433502104 | none |
| 244 | 4.85455414983 | 4.40114121885 | 469.957670836 | 8.96185222614 | 0.995999927763 | 30866.8198205 | unavailable | 1.13433457399 | none |
| 245 | 4.85390702638 | 4.40114174168 | 469.957761212 | 8.96185398177 | 0.995999927917 | 30866.8257564 | unavailable | 1.13433485849 | none |
| 246 | 4.85835321347 | 4.40113816392 | 469.957142764 | 8.96184196801 | 0.995999926862 | 30866.7851368 | unavailable | 1.13433291178 | none |
| 247 | 4.85568111399 | 4.40114031007 | 469.957513743 | 8.9618491745 | 0.995999927495 | 30866.8095026 | unavailable | 1.13433407949 | none |
| 248 | 4.8549714363 | 4.4011408821 | 469.957612625 | 8.96185109534 | 0.995999927664 | 30866.8159972 | unavailable | 1.13433439075 | none |
| 249 | 4.85826044176 | 4.40113823823 | 469.957155609 | 8.96184221752 | 0.995999926883 | 30866.7859804 | unavailable | 1.13433295221 | none |
| 253 | 4.84570690285 | 4.40114842953 | 469.958917306 | 8.96187643996 | 0.995999929881 | 30866.9016887 | unavailable | 1.13433849811 | none |
| 254 | 4.84635883177 | 4.40114789353 | 469.95882465 | 8.96187464001 | 0.995999929725 | 30866.895603 | unavailable | 1.13433820638 | none |
| 255 | 4.86609564211 | 4.40113083755 | 469.955936106 | 8.96181893939 | 0.995999937148 | 30866.7058835 | unavailable | 1.13432991044 | none |
| 256 | 4.84915546792 | 4.40121864397 | 469.969910607 | 8.96208646149 | 0.995999928884 | 30867.6237287 | unavailable | 1.13436622353 | none |
| 257 | 4.86001960077 | 4.40113683166 | 469.956912475 | 8.9618374945 | 0.995999926467 | 30866.7700114 | unavailable | 1.13433218694 | none |
| 258 | 4.86025201872 | 4.40113664622 | 469.95688042 | 8.96183687182 | 0.995999926413 | 30866.767906 | unavailable | 1.13433208605 | none |
| 259 | 4.86087748847 | 4.40113614761 | 469.956794234 | 8.96183519761 | 0.995999926265 | 30866.7622453 | unavailable | 1.13433181479 | none |
| 260 | 4.85385366441 | 4.40114178482 | 469.95776867 | 8.96185412664 | 0.99599992793 | 30866.8262462 | unavailable | 1.13433488196 | none |
| 261 | 4.85512464523 | 4.40114075853 | 469.957591265 | 8.96185068041 | 0.995999927628 | 30866.8145943 | unavailable | 1.13433432352 | none |

Delivered cases hold the reference feed and reporting tolerances. Production scaling is recorded per subject.

### Operating variables across verified designs

| Variable | Unit | Subject | Reference-feed value | Lower | Upper | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Feed\_cooler\_T\_out | C | 2 | 37 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 105 | 36.6380489983 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 106 | 39.1836334105 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 107 | 41.7786205312 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 108 | 42.3349337019 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 112 | 42.4205941761 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 113 | 42.6455941761 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 114 | 42.3316889549 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 115 | 42.5003068813 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 119 | 42.4556456026 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 123 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 125 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 127 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 128 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 129 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 131 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 132 | 34.1220120951 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 133 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 134 | 34.0855465204 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 135 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 138 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 139 | 34.01866506 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 140 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 143 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 146 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 149 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 151 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 153 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 154 | 34.09 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 156 | 34.045 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 157 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 159 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 160 | 34.009 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 161 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 162 | 34.0045 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 164 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 165 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 167 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 168 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 169 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 170 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 171 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 172 | 40.0836334105 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 176 | 38.2836334105 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 181 | 38.1936334105 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 182 | 39.2736334105 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 184 | 39.1836334105 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 186 | 39.1746334105 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 189 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 190 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 192 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 193 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 196 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 198 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 200 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 204 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 205 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 206 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 207 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 208 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 209 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 210 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 211 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 218 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 220 | 43 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 221 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 222 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 223 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 224 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 225 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 226 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 227 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 228 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 229 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 230 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 231 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 232 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 233 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 237 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 238 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 239 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 240 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 241 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 242 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 243 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 244 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 245 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 246 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 247 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 248 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 249 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 253 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 254 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 255 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 256 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 257 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 258 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 259 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 260 | 34 | 34 | 43 | default:UT-05 |
| Feed\_cooler\_T\_out | C | 261 | 34 | 34 | 43 | default:UT-05 |
| Tee\_from\_V-102\_overhead\_split | - | 2 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 105 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 106 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 107 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 108 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 112 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 113 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 114 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 115 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 119 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 123 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 125 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 127 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 128 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 129 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 131 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 132 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 133 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 134 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 135 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 138 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 139 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 140 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 143 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 146 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 149 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 151 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 153 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 154 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 156 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 157 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 159 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 160 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 161 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 162 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 164 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 165 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 167 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 168 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 169 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 170 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 171 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 172 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 176 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 181 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 182 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 184 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 186 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 189 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 190 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 192 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 193 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 196 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 198 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 200 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 204 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 205 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 206 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 207 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 208 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 209 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 210 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 211 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 218 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 220 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 221 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 222 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 223 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 224 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 225 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 226 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 227 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 228 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 229 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 230 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 231 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 232 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 233 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 237 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 238 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 239 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 240 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 241 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 242 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 243 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 244 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 245 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 246 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 247 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 248 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 249 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 253 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 254 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 255 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 256 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 257 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 258 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 259 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 260 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 261 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Gas\_compressors\_P\_out | kPa | 2 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 105 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 106 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 107 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 108 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 112 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 113 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 114 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 115 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 119 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 123 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 125 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 127 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 128 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 129 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 131 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 132 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 133 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 134 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 135 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 138 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 139 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 140 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 143 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 146 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 149 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 151 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 153 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 154 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 156 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 157 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 159 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 160 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 161 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 162 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 164 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 165 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 167 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 168 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 169 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 170 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 171 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 172 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 176 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 181 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 182 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 184 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 186 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 189 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 190 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 192 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 193 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 196 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 198 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 200 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 204 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 205 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 206 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 207 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 208 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 209 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 210 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 211 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 218 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 220 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 221 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 222 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 223 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 224 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 225 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 226 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 227 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 228 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 229 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 230 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 231 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 232 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 233 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 237 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 238 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 239 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 240 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 241 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 242 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 243 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 244 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 245 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 246 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 247 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 248 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 249 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 253 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 254 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 255 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 256 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 257 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 258 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 259 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 260 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 261 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Feed\_heater\_T\_out | C | 2 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 105 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 106 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 107 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 108 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 112 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 113 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 114 | 109.968899871 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 115 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 119 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 123 | 102.71752473 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 125 | 104.71752473 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 127 | 106.71752473 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 128 | 104.063832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 129 | 102.756447265 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 131 | 103.677977414 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 132 | 103.881314686 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 133 | 104.23865327 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 134 | 104.125966817 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 135 | 103.922030988 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 138 | 104.047477585 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 139 | 104.03591123 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 140 | 104.113832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 143 | 106.063832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 146 | 102.063832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 149 | 103.817494978 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 151 | 104.563832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 153 | 104.190170326 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 154 | 104.063832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 156 | 104.063832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 157 | 104.003709143 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 159 | 104.096909451 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 160 | 104.063832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 161 | 104.050301387 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 162 | 104.063832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 164 | 104.063832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 165 | 103.749274769 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 167 | 104.263832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 168 | 104.005017125 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 169 | 104.063832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 170 | 104.043832241 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 171 | 104.077791844 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 172 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 176 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 181 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 182 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 184 | 109.98 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 186 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 189 | 93.122980733 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 190 | 96.9592647989 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 192 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 193 | 90 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 196 | 109.550409829 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 198 | 109.214193302 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 200 | 104.882967892 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 204 | 106.870733177 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 205 | 106.790885586 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 206 | 105.171171323 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 207 | 105.239557535 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 208 | 104.700147476 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 209 | 104.726269118 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 210 | 105.04152487 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 211 | 104.847852769 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 218 | 91.4096119761 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 220 | 110 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 221 | 98.9441377799 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 222 | 107.538322715 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 223 | 101.612567156 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 224 | 107.088510835 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 225 | 106.668796705 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 226 | 106.043366543 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 227 | 105.392606295 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 228 | 105.565750678 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 229 | 105.598090404 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 230 | 104.9817461 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 231 | 104.985605277 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 232 | 104.802344488 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 233 | 105.032754651 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 237 | 90.860343347 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 238 | 107.790711626 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 239 | 107.364444175 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 240 | 106.756445351 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 241 | 106.210762336 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 242 | 105.40784952 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 243 | 105.655784029 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 244 | 105.28021179 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 245 | 105.519345739 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 246 | 103.874126219 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 247 | 104.863500156 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 248 | 105.125952546 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 249 | 103.908507272 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 253 | 108.540179363 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 254 | 108.30064966 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 255 | 100.995665714 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 256 | 107.307122017 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 257 | 103.256180712 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 258 | 103.169935285 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 259 | 102.937765925 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 260 | 105.539059922 | 90 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 261 | 105.069304064 | 90 | 110 | default:UT-01 |
| Distillation\_column\_P\_top | kPa | 2 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 105 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 106 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 107 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 108 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 112 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 113 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 114 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 115 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 119 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 123 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 125 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 127 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 128 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 129 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 131 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 132 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 133 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 134 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 135 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 138 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 139 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 140 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 143 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 146 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 149 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 151 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 153 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 154 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 156 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 157 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 159 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 160 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 161 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 162 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 164 | 229.97 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 165 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 167 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 168 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 169 | 229.97 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 170 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 171 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 172 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 176 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 181 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 182 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 184 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 186 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 189 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 190 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 192 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 193 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 196 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 198 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 200 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 204 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 205 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 206 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 207 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 208 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 209 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 210 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 211 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 218 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 220 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 221 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 222 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 223 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 224 | 229.980625971 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 225 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 226 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 227 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 228 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 229 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 230 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 231 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 232 | 229.995063528 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 233 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 237 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 238 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 239 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 240 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 241 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 242 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 243 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 244 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 245 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 246 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 247 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 248 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 249 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 253 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 254 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 255 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 256 | 229.991711674 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 257 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 258 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 259 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 260 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 261 | 230 | 170 | 230 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_Reflux\_Ratio | - | 2 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 105 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 106 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 107 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 108 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 112 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 113 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 114 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 115 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 119 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 123 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 125 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 127 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 128 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 129 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 131 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 132 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 133 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 134 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 135 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 138 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 139 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 140 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 143 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 146 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 149 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 151 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 153 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 154 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 156 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 157 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 159 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 160 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 161 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 162 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 164 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 165 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 167 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 168 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 169 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 170 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 171 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 172 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 176 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 181 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 182 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 184 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 186 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 189 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 190 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 192 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 193 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 196 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 198 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 200 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 204 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 205 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 206 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 207 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 208 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 209 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 210 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 211 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 218 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 220 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 221 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 222 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 223 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 224 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 225 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 226 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 227 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 228 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 229 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 230 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 231 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 232 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 233 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 237 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 238 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 239 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 240 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 241 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 242 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 243 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 244 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 245 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 246 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 247 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 248 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 249 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 253 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 254 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 255 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 256 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 257 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 258 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 259 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 260 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 261 | 3 | 2.6 | 3.4 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Benzene\_product\_cooler\_T\_out | C | 2 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 105 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 106 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 107 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 108 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 112 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 113 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 114 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 115 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 119 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 123 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 125 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 127 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 128 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 129 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 131 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 132 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 133 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 134 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 135 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 138 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 139 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 140 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 143 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 146 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 149 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 151 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 153 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 154 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 156 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 157 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 159 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 160 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 161 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 162 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 164 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 165 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 167 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 168 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 169 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 170 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 171 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 172 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 176 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 181 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 182 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 184 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 186 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 189 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 190 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 192 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 193 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 196 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 198 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 200 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 204 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 205 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 206 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 207 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 208 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 209 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 210 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 211 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 218 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 220 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 221 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 222 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 223 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 224 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 225 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 226 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 227 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 228 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 229 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 230 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 231 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 232 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 233 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 237 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 238 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 239 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 240 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 241 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 242 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 243 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 244 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 245 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 246 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 247 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 248 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 249 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 253 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 254 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 255 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 256 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 257 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 258 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 259 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 260 | 35 | 34 | 40 | default:UT-05 |
| Benzene\_product\_cooler\_T\_out | C | 261 | 35 | 34 | 40 | default:UT-05 |

| Subject | Grass-roots CapEx (MUSD) | Annualized CapEx (MUSD/y) | Straight-line charge (MUSD/y) | TAC (MUSD/y) | TAC (USD/t product) | Implied carbon price (USD/t CO₂e avoided) | Mixed basis | Price years |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | 6.50614200315 | 0.787651208289 | 0.483977570522 | 5.19603422703 | 79.1113615565 | unavailable | no | 2024 |
| 105 | 6.50633081596 | 0.787682216015 | 0.483996623427 | 5.19507169117 | 79.0967066256 | unavailable | no | 2024 |
| 106 | 6.50537015197 | 0.787509934001 | 0.483890763588 | 5.20264042151 | 79.2119430803 | unavailable | no | 2024 |
| 107 | 6.50517993022 | 0.78743397438 | 0.483844089689 | 5.21232726449 | 79.3594285092 | unavailable | no | 2024 |
| 108 | 6.5052226709 | 0.787428599672 | 0.483840787164 | 5.21466992525 | 79.3950963041 | unavailable | no | 2024 |
| 112 | 6.50523668968 | 0.787428639631 | 0.483840811717 | 5.21504138077 | 79.4007518387 | unavailable | no | 2024 |
| 113 | 6.5052779009 | 0.787429295126 | 0.48384121449 | 5.21602861898 | 79.4157828712 | unavailable | no | 2024 |
| 114 | 6.50534172692 | 0.787442439734 | 0.483849291282 | 5.21466966743 | 79.3950923787 | unavailable | no | 2024 |
| 115 | 6.50525056396 | 0.787428780786 | 0.48384089845 | 5.21538922183 | 79.4060478354 | unavailable | no | 2024 |
| 119 | 6.50524269367 | 0.787428689549 | 0.483840842389 | 5.21519407679 | 79.4030766868 | unavailable | no | 2024 |
| 123 | 6.53594860617 | 0.791181947119 | 0.48614705669 | 5.19231762256 | 79.0547750085 | 17553.009816 | no | 2024 |
| 125 | 6.52836294179 | 0.790303954354 | 0.485607568143 | 5.19144394675 | 79.0414730017 | 17452.5175796 | no | 2024 |
| 127 | 6.52074828336 | 0.78942260602 | 0.485066017745 | 5.19056698179 | 79.0281209163 | 17351.6417413 | no | 2024 |
| 128 | 6.5308454758 | 0.79059129196 | 0.485784124663 | 5.19172986614 | 79.0458262202 | 17485.4041388 | no | 2024 |
| 129 | 6.53580125599 | 0.791164892263 | 0.486136577219 | 5.19230065109 | 79.0545166122 | 17551.0572512 | no | 2024 |
| 131 | 6.53230938695 | 0.79076073043 | 0.485888237268 | 5.19189847079 | 79.0483932824 | 17504.7965458 | no | 2024 |
| 132 | 6.5314336664 | 0.790655863667 | 0.485823801182 | 5.19204473134 | 79.0506201483 | unavailable | no | 2024 |
| 133 | 6.53018185971 | 0.790514482592 | 0.485736928632 | 5.19165343536 | 79.044662536 | 17476.6130177 | no | 2024 |
| 134 | 6.53053624192 | 0.790553038775 | 0.485760619737 | 5.19186713736 | 79.0479162205 | unavailable | no | 2024 |
| 135 | 6.53138358702 | 0.790653574933 | 0.485822394854 | 5.1917918424 | 79.0467698295 | 17492.5345953 | no | 2024 |
| 138 | 6.53090754633 | 0.790598476231 | 0.485788539087 | 5.19173701502 | 79.0459350642 | 17486.2262998 | no | 2024 |
| 139 | 6.53093535557 | 0.790601157191 | 0.485790186421 | 5.19177779131 | 79.046555897 | unavailable | no | 2024 |
| 140 | 6.53065569969 | 0.790569326575 | 0.485770627885 | 5.19170800898 | 79.0454934376 | 17482.8894713 | no | 2024 |
| 143 | 6.52324029747 | 0.789711040785 | 0.485243248422 | 5.19085397647 | 79.0324905065 | 17384.653991 | no | 2024 |
| 146 | 6.53842167004 | 0.791468188717 | 0.48632293976 | 5.19260246733 | 79.0591118656 | 17585.7714057 | no | 2024 |
| 149 | 6.5317801898 | 0.790699479201 | 0.48585060104 | 5.19183752077 | 79.047465298 | 17497.7866544 | no | 2024 |
| 151 | 6.52894689963 | 0.790371543777 | 0.485649098917 | 5.19151120209 | 79.0424969868 | 17460.2515651 | no | 2024 |
| 153 | 6.53036592189 | 0.790535786626 | 0.485750019038 | 5.19167463435 | 79.0449852977 | 17479.0522206 | no | 2024 |
| 154 | 6.53076829066 | 0.790579769154 | 0.485777044398 | 5.19190291799 | 79.0484609925 | unavailable | no | 2024 |
| 156 | 6.53080675442 | 0.790585514317 | 0.485780574552 | 5.19181612927 | 79.0471396052 | unavailable | no | 2024 |
| 157 | 6.53107365034 | 0.790617701721 | 0.485800352318 | 5.19175614582 | 79.046226337 | 17488.426995 | no | 2024 |
| 159 | 6.53071993255 | 0.790576761122 | 0.485775196092 | 5.1917154069 | 79.0456060733 | 17483.7415803 | no | 2024 |
| 160 | 6.53083770998 | 0.790590133716 | 0.485783412972 | 5.19174707595 | 79.0460882452 | unavailable | no | 2024 |
| 161 | 6.53089682934 | 0.790597235808 | 0.485787776901 | 5.19173578071 | 79.0459162714 | 17486.0848089 | no | 2024 |
| 162 | 6.53084159167 | 0.790590712684 | 0.485783768723 | 5.19173846848 | 79.0459571937 | 54287.1362705 | no | 2024 |
| 164 | 6.53128338698 | 0.790647874009 | 0.485818891883 | 5.19205067658 | 79.0507106666 | unavailable | no | 2024 |
| 165 | 6.53203897011 | 0.790729431388 | 0.485869005362 | 5.19186732563 | 79.047919087 | 17501.2136538 | no | 2024 |
| 167 | 6.53008626273 | 0.790503417846 | 0.485730129824 | 5.19164242519 | 79.0444949023 | 17475.3461208 | no | 2024 |
| 168 | 6.53106868666 | 0.790617127207 | 0.485799999304 | 5.19175557413 | 79.046217633 | 17488.3636685 | no | 2024 |
| 169 | 6.53128338698 | 0.790647874009 | 0.485818891883 | 5.19205067658 | 79.0507106666 | unavailable | no | 2024 |
| 170 | 6.53092138117 | 0.790600077527 | 0.485789523014 | 5.19173860843 | 79.0459593244 | 17486.4102027 | no | 2024 |
| 171 | 6.53079249364 | 0.79058515961 | 0.4857803566 | 5.191723764 | 79.0457333131 | 17484.7037444 | no | 2024 |
| 172 | 6.50520978483 | 0.787471732056 | 0.483867290147 | 5.20576475041 | 79.2595120342 | unavailable | no | 2024 |
| 176 | 6.50560115708 | 0.787557452102 | 0.483919961404 | 5.19974405421 | 79.167844918 | unavailable | no | 2024 |
| 181 | 6.50563251233 | 0.787563199453 | 0.483923492902 | 5.19946863517 | 79.1636515708 | unavailable | no | 2024 |
| 182 | 6.50534963229 | 0.787505550304 | 0.483888069996 | 5.20294191092 | 79.2165333574 | unavailable | no | 2024 |
| 184 | 6.50544699715 | 0.787518828337 | 0.483896228772 | 5.20264927682 | 79.2120779053 | unavailable | no | 2024 |
| 186 | 6.50537225353 | 0.787510378607 | 0.483891036779 | 5.20261040043 | 79.2114859993 | unavailable | no | 2024 |
| 189 | 6.58524322345 | 0.796887550257 | 0.489652902825 | 5.19800201707 | 79.1413218189 | 21226.5639509 | no | 2024 |
| 190 | 6.55762233562 | 0.793690558472 | 0.48768848977 | 5.19481288353 | 79.0927661925 | 17276.6017207 | no | 2024 |
| 192 | 6.50818788197 | 0.787968820057 | 0.484172729204 | 5.1891205378 | 79.0060983222 | unavailable | no | 2024 |
| 193 | 6.59534728225 | 0.798057016436 | 0.490371489167 | 5.19916670541 | 79.159054589 | 21055.2714172 | no | 2024 |
| 196 | 6.50991286834 | 0.788168476122 | 0.484295409213 | 5.18931917721 | 79.0091226737 | 17208.1111053 | no | 2024 |
| 198 | 6.51120190231 | 0.788317673515 | 0.484387084552 | 5.18946761662 | 79.0113827135 | 17225.1706982 | no | 2024 |
| 200 | 6.52773414566 | 0.790231175184 | 0.485562848494 | 5.19137152764 | 79.0403703965 | 17444.1853489 | no | 2024 |
| 204 | 6.52016377181 | 0.789354952535 | 0.485024447607 | 5.19049966686 | 79.0270960241 | 17343.8971426 | no | 2024 |
| 205 | 6.52046842275 | 0.789390213938 | 0.485046114213 | 5.19053475177 | 79.0276302035 | 17347.9338681 | no | 2024 |
| 206 | 6.52663830341 | 0.790104338391 | 0.485484912775 | 5.19124531916 | 79.0384488301 | 17429.6703393 | no | 2024 |
| 207 | 6.52637818862 | 0.790074231753 | 0.48546641355 | 5.19121536182 | 79.0379927195 | 17426.2224564 | no | 2024 |
| 208 | 6.52842897563 | 0.790311597352 | 0.485612264435 | 5.19145155196 | 79.0415887935 | 17453.393336 | no | 2024 |
| 209 | 6.52832971216 | 0.790300108234 | 0.485605204869 | 5.19144011965 | 79.0414147328 | 17452.0753102 | no | 2024 |
| 210 | 6.52713133549 | 0.790161403728 | 0.485519976954 | 5.19130210169 | 79.0393133631 | 17436.200693 | no | 2024 |
| 211 | 6.52786762349 | 0.790246624398 | 0.485572341367 | 5.1913869004 | 79.0406044518 | 17445.9551274 | no | 2024 |
| 218 | 6.59079674411 | 0.797530321376 | 0.490047857853 | 5.19864277175 | 79.1510775236 | 21360.384834 | no | 2024 |
| 220 | 6.50535476964 | 0.787431835398 | 0.483842775377 | 5.21761742243 | 79.439972936 | unavailable | no | 2024 |
| 221 | 6.55022503784 | 0.792834205534 | 0.48716229796 | 5.19397609668 | 79.0800258326 | 33137.7214999 | no | 2024 |
| 222 | 6.5176148361 | 0.7890599295 | 0.484843168724 | 5.19020612375 | 79.022626732 | 17310.1313783 | no | 2024 |
| 223 | 6.54012710119 | 0.791665581671 | 0.486444229185 | 5.19279890004 | 79.0621026193 | 17608.3656591 | no | 2024 |
| 224 | 6.51961445362 | 0.789295179755 | 0.484987719821 | 5.19061097238 | 79.0287906878 | unavailable | no | 2024 |
| 225 | 6.52093415184 | 0.789444119112 | 0.485079236609 | 5.19058838728 | 79.0284468222 | 17354.1019872 | no | 2024 |
| 226 | 6.523318267 | 0.789720065263 | 0.485248793573 | 5.19086295598 | 79.0326272225 | 17385.6856935 | no | 2024 |
| 227 | 6.52579592726 | 0.790006838696 | 0.485425003433 | 5.19114830316 | 79.036971729 | 17418.5100945 | no | 2024 |
| 228 | 6.52513700899 | 0.789930573089 | 0.485378141519 | 5.19107241634 | 79.0358163267 | 17409.7804031 | no | 2024 |
| 229 | 6.52501391282 | 0.78991632549 | 0.485369386986 | 5.19105823954 | 79.0356004802 | 17408.1474537 | no | 2024 |
| 230 | 6.52735862692 | 0.79018771127 | 0.4855361418 | 5.19132827892 | 79.0397119202 | 17439.2116264 | no | 2024 |
| 231 | 6.5273439543 | 0.790186013008 | 0.485535098292 | 5.19132658907 | 79.0396861917 | 17439.0182333 | no | 2024 |
| 232 | 6.52811255622 | 0.790275943639 | 0.485590356771 | 5.19145957347 | 79.0417109237 | unavailable | no | 2024 |
| 233 | 6.52716468333 | 0.790165263529 | 0.485522348635 | 5.19130594237 | 79.0393718387 | 17436.6433572 | no | 2024 |
| 237 | 6.59257150089 | 0.797735737863 | 0.490174077392 | 5.19884710885 | 79.1541886243 | 21235.1397797 | no | 2024 |
| 238 | 6.51665034253 | 0.788948295535 | 0.484774574485 | 5.19009505127 | 79.0209356162 | 17297.3510803 | no | 2024 |
| 239 | 6.51827903652 | 0.789136806454 | 0.484890406284 | 5.19028261452 | 79.0237913294 | 17318.928145 | no | 2024 |
| 240 | 6.52059981191 | 0.789405421396 | 0.485055458538 | 5.19054988313 | 79.0278605836 | 17349.6758397 | no | 2024 |
| 241 | 6.52268043897 | 0.789646240726 | 0.485203431591 | 5.19078949947 | 79.0315088226 | 17377.2380431 | no | 2024 |
| 242 | 6.52573792636 | 0.79000012546 | 0.48542087844 | 5.19114162325 | 79.0368700251 | 17417.7400279 | no | 2024 |
| 243 | 6.52479429216 | 0.789890905793 | 0.485353767683 | 5.1910329462 | 79.0352153806 | 17405.2401071 | no | 2024 |
| 244 | 6.52622353944 | 0.790056332092 | 0.485455414983 | 5.19119755095 | 79.037721543 | 17424.1747997 | no | 2024 |
| 245 | 6.52531362897 | 0.789951015731 | 0.485390702638 | 5.19109275741 | 79.0361260263 | 17412.1212169 | no | 2024 |
| 246 | 6.53156534442 | 0.790674612204 | 0.485835321347 | 5.19181277613 | 79.0470885525 | 17494.9400923 | no | 2024 |
| 247 | 6.52780814656 | 0.79023974032 | 0.485568111399 | 5.19138005039 | 79.0405001581 | 17445.1684929 | no | 2024 |
| 248 | 6.5268102796 | 0.790124243545 | 0.48549714363 | 5.19126512565 | 79.0387503905 | 17431.9498645 | no | 2024 |
| 249 | 6.53143489957 | 0.790659514037 | 0.485826044176 | 5.19179775227 | 79.0468598092 | 17493.2126812 | no | 2024 |
| 253 | 6.51378355629 | 0.78861648339 | 0.484570690285 | 5.18976491292 | 79.0159091492 | 17259.3736723 | no | 2024 |
| 254 | 6.51470022415 | 0.788722581819 | 0.484635883177 | 5.18987047535 | 79.0175163726 | 17271.5204228 | no | 2024 |
| 255 | 6.54245174481 | 0.791934656812 | 0.486609564211 | 5.19306549436 | 79.0661616072 | 16920.9782105 | no | 2024 |
| 256 | 6.51861846404 | 0.789177721473 | 0.484915546792 | 5.19039636544 | 79.0255232254 | unavailable | no | 2024 |
| 257 | 6.53390842558 | 0.790945809065 | 0.486001960077 | 5.19208264073 | 79.0511973314 | 17525.9814054 | no | 2024 |
| 258 | 6.5342352248 | 0.790983634016 | 0.486025201872 | 5.19212028024 | 79.0517704055 | 17530.3121094 | no | 2024 |
| 259 | 6.53511468797 | 0.791085426337 | 0.486087748847 | 5.19222157395 | 79.0533126363 | 17541.962306 | no | 2024 |
| 260 | 6.52523859751 | 0.789942331316 | 0.485385366441 | 5.19108411614 | 79.0359944601 | 17411.1257867 | no | 2024 |
| 261 | 6.52702570433 | 0.790149177591 | 0.485512464523 | 5.19128993612 | 79.0391281383 | 17434.800924 | no | 2024 |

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
| status | verified\_front |
| objective\_order | capex\_MUSD, opex\_MUSD\_y, co2e\_kg\_t |
| ideal | capex\_MUSD = 4.83840787164, opex\_MUSD\_y = 4.40110968897, co2e\_kg\_t = 469.952221229 |
| nadir | capex\_MUSD = 4.90371489167, opex\_MUSD\_y = 4.43018558704, co2e\_kg\_t = 474.867857707 |
| asf\_scores | 2 = 0.250149789217, 105 = 0.215979096071, 106 = 0.482213774076, 107 = 0.817983371706, 108 = 0.89873876126, 112 = 0.911512762441, 113 = 0.945444051931, 114 = 0.898253896406, 115 = 0.923471117238, 119 = 0.916762681302, 123 = 0.35314266747, 125 = 0.27053461919, 127 = 0.187610854229, 128 = 0.297569464744, 129 = 0.351538020568, 131 = 0.313511488309, 132 = 0.303644848247, 133 = 0.290342671757, 134 = 0.293970322427, 135 = 0.303429507214, 138 = 0.29824541411, 139 = 0.298497658626, 140 = 0.29550279899, 143 = 0.214748928637, 146 = 0.380074392498, 149 = 0.307748519975, 151 = 0.276893931601, 153 = 0.29234711272, 154 = 0.29648531401, 156 = 0.297025861452, 157 = 0.300054290246, 159 = 0.296202296152, 160 = 0.29746048858, 161 = 0.298128705938, 162 = 0.297514962202, 164 = 0.302893122147, 165 = 0.310566643067, 167 = 0.289301618706, 168 = 0.30000023575, 169 = 0.302893122134, 170 = 0.298396075858, 171 = 0.296992487959, 172 = 0.590981896477, 176 = 0.380965468872, 181 = 0.371295384326, 182 = 0.492733590209, 184 = 0.482212431833, 186 = 0.481165975422, 189 = 0.889967978732, 190 = 0.589171363825, 192 = 0.0508279263914, 193 = 1, 196 = 0.0696130445931, 198 = 0.083650637944, 200 = 0.263687017018, 204 = 0.181245514347, 205 = 0.184563167722, 206 = 0.2517532741, 207 = 0.248920619136, 208 = 0.271253728947, 209 = 0.270172747778, 210 = 0.257122402754, 211 = 0.265140593246, 218 = 0.950444636158, 220 = 1, 221 = 0.508599350377, 222 = 0.153487566792, 223 = 0.398646580453, 224 = 0.17562164939, 225 = 0.189634964923, 226 = 0.215598018159, 227 = 0.242579782194, 228 = 0.235404150283, 229 = 0.234063630827, 230 = 0.259597610783, 231 = 0.259437825695, 232 = 0.267899164116, 233 = 0.257485561378, 237 = 0.969771737416, 238 = 0.142984218359, 239 = 0.16072071881, 240 = 0.185993997775, 241 = 0.208652060121, 242 = 0.241948151368, 243 = 0.231671957838, 244 = 0.247236486712, 245 = 0.23732754506, 246 = 0.305408849166, 247 = 0.264492888285, 248 = 0.253626098072, 249 = 0.303988301997, 253 = 0.111764879399, 254 = 0.121747403713, 255 = 0.423963158384, 256 = 0.164570306138, 257 = 0.330925054111, 258 = 0.334483905029, 259 = 0.344061278927, 260 = 0.236510451139, 261 = 0.255972077435 |
| asf\_alternatives | multiplication = ids = 192, scores = 2 = 0.250149789217, 105 = 0.215979096071, 106 = 0.482213774076, 107 = 0.817983371706, 108 = 0.89873876126, 112 = 0.911512762441, 113 = 0.945444051931, 114 = 0.898253896406, 115 = 0.923471117238, 119 = 0.916762681302, 123 = 0.35314266747, 125 = 0.27053461919, 127 = 0.187610854229, 128 = 0.297569464744, 129 = 0.351538020568, 131 = 0.313511488309, 132 = 0.303644848247, 133 = 0.290342671757, 134 = 0.293970322427, 135 = 0.303429507214, 138 = 0.29824541411, 139 = 0.298497658626, 140 = 0.29550279899, 143 = 0.214748928637, 146 = 0.380074392498, 149 = 0.307748519975, 151 = 0.276893931601, 153 = 0.29234711272, 154 = 0.29648531401, 156 = 0.297025861452, 157 = 0.300054290246, 159 = 0.296202296152, 160 = 0.29746048858, 161 = 0.298128705938, 162 = 0.297514962202, 164 = 0.302893122147, 165 = 0.310566643067, 167 = 0.289301618706, 168 = 0.30000023575, 169 = 0.302893122134, 170 = 0.298396075858, 171 = 0.296992487959, 172 = 0.590981896477, 176 = 0.380965468872, 181 = 0.371295384326, 182 = 0.492733590209, 184 = 0.482212431833, 186 = 0.481165975422, 189 = 0.889967978732, 190 = 0.589171363825, 192 = 0.0508279263914, 193 = 1, 196 = 0.0696130445931, 198 = 0.083650637944, 200 = 0.263687017018, 204 = 0.181245514347, 205 = 0.184563167722, 206 = 0.2517532741, 207 = 0.248920619136, 208 = 0.271253728947, 209 = 0.270172747778, 210 = 0.257122402754, 211 = 0.265140593246, 218 = 0.950444636158, 220 = 1, 221 = 0.508599350377, 222 = 0.153487566792, 223 = 0.398646580453, 224 = 0.17562164939, 225 = 0.189634964923, 226 = 0.215598018159, 227 = 0.242579782194, 228 = 0.235404150283, 229 = 0.234063630827, 230 = 0.259597610783, 231 = 0.259437825695, 232 = 0.267899164116, 233 = 0.257485561378, 237 = 0.969771737416, 238 = 0.142984218359, 239 = 0.16072071881, 240 = 0.185993997775, 241 = 0.208652060121, 242 = 0.241948151368, 243 = 0.231671957838, 244 = 0.247236486712, 245 = 0.23732754506, 246 = 0.305408849166, 247 = 0.264492888285, 248 = 0.253626098072, 249 = 0.303988301997, 253 = 0.111764879399, 254 = 0.121747403713, 255 = 0.423963158384, 256 = 0.164570306138, 257 = 0.330925054111, 258 = 0.334483905029, 259 = 0.344061278927, 260 = 0.236510451139, 261 = 0.255972077435, division = ids = 192, scores = 2 = 0.250149789217, 105 = 0.215979096071, 106 = 0.482213774076, 107 = 0.817983371706, 108 = 0.89873876126, 112 = 0.911512762441, 113 = 0.945444051931, 114 = 0.898253896406, 115 = 0.923471117238, 119 = 0.916762681302, 123 = 0.35314266747, 125 = 0.27053461919, 127 = 0.187610854229, 128 = 0.297569464744, 129 = 0.351538020568, 131 = 0.313511488309, 132 = 0.303644848247, 133 = 0.290342671757, 134 = 0.293970322427, 135 = 0.303429507214, 138 = 0.29824541411, 139 = 0.298497658626, 140 = 0.29550279899, 143 = 0.214748928637, 146 = 0.380074392498, 149 = 0.307748519975, 151 = 0.276893931601, 153 = 0.29234711272, 154 = 0.29648531401, 156 = 0.297025861452, 157 = 0.300054290246, 159 = 0.296202296152, 160 = 0.29746048858, 161 = 0.298128705938, 162 = 0.297514962202, 164 = 0.302893122147, 165 = 0.310566643067, 167 = 0.289301618706, 168 = 0.30000023575, 169 = 0.302893122134, 170 = 0.298396075858, 171 = 0.296992487959, 172 = 0.590981896477, 176 = 0.380965468872, 181 = 0.371295384326, 182 = 0.492733590209, 184 = 0.482212431833, 186 = 0.481165975422, 189 = 0.889967978732, 190 = 0.589171363825, 192 = 0.0508279263914, 193 = 1, 196 = 0.0696130445931, 198 = 0.083650637944, 200 = 0.263687017018, 204 = 0.181245514347, 205 = 0.184563167722, 206 = 0.2517532741, 207 = 0.248920619136, 208 = 0.271253728947, 209 = 0.270172747778, 210 = 0.257122402754, 211 = 0.265140593246, 218 = 0.950444636158, 220 = 1, 221 = 0.508599350377, 222 = 0.153487566792, 223 = 0.398646580453, 224 = 0.17562164939, 225 = 0.189634964923, 226 = 0.215598018159, 227 = 0.242579782194, 228 = 0.235404150283, 229 = 0.234063630827, 230 = 0.259597610783, 231 = 0.259437825695, 232 = 0.267899164116, 233 = 0.257485561378, 237 = 0.969771737416, 238 = 0.142984218359, 239 = 0.16072071881, 240 = 0.185993997775, 241 = 0.208652060121, 242 = 0.241948151368, 243 = 0.231671957838, 244 = 0.247236486712, 245 = 0.23732754506, 246 = 0.305408849166, 247 = 0.264492888285, 248 = 0.253626098072, 249 = 0.303988301997, 253 = 0.111764879399, 254 = 0.121747403713, 255 = 0.423963158384, 256 = 0.164570306138, 257 = 0.330925054111, 258 = 0.334483905029, 259 = 0.344061278927, 260 = 0.236510451139, 261 = 0.255972077435, zero\_weight\_divisor = 1e-10 |
| recommendation\_status | selected |
| recommended\_ids | 192 |
| recommended\_case\_id | 192 |
| knee\_ids | 107, 192 |
| knee\_basis | pymoo.HighTradeoffPoints on the normalized verified front. |
| extreme\_ids | capex\_MUSD = 108, opex\_MUSD\_y = 193, co2e\_kg\_t = 193 |
| tac\_minimal\_ids | 192 |
| settings\_identity\_sha256 | 1471ace02cbad9a14a2e28a2587185efe0ab7229a99ab270466cfe3ca15dd773 |

### Financing sensitivities and payback

| Record | Value |
| --- | --- |
| 1 | kind = annualization, label = project set value: 15 % / 10 y (cf. Towler, restated), interest\_rate = 0.15, n\_life = 10, capital\_charge = 0.199252062518, tac\_minimal\_ids = 192, tac\_MUSD\_y = 2 = 5.37271831013, 105 = 5.37176272985, 106 = 5.37929281429, 107 = 5.38896261818, 108 = 5.39130407331, 112 = 5.39167553778, 113 = 5.39266292303, 114 = 5.39130692006, 115 = 5.39202341051, 119 = 5.39182824501, 123 = 5.36979371276, 125 = 5.36872308767, 127 = 5.36764842069, 128 = 5.36907346195, 129 = 5.36977291559, 131 = 5.36928007464, 132 = 5.36940281173, 133 = 5.36897980148, 134 = 5.36920215231, 135 = 5.36914940939, 138 = 5.36908222239, 139 = 5.36912360008, 140 = 5.36904667757, 143 = 5.36800011639, 146 = 5.37014276658, 149 = 5.36920538489, 151 = 5.36880550451, 153 = 5.36900577934, 154 = 5.36924392903, 156 = 5.36915842906, 157 = 5.36910566581, 159 = 5.36905574319, 160 = 5.36909041195, 161 = 5.36908070983, 162 = 5.36908193436, 164 = 5.36940696475, 165 = 5.36924190856, 167 = 5.36896630928, 168 = 5.36910496525, 169 = 5.36940696475, 170 = 5.369084175, 171 = 5.36906598422, 172 = 5.38240857382, 176 = 5.37640710614, 181 = 5.37613297633, 182 = 5.37959332036, 184 = 5.37930366476, 186 = 5.37926289294, 189 = 5.37675797487, 190 = 5.37285169958, 192 = 5.36587586683, 193 = 5.37818499513, 196 = 5.36611929262, 198 = 5.36630119965, 200 = 5.3686343429, 204 = 5.3675659299, 205 = 5.36760892456, 206 = 5.36847968269, 207 = 5.36844297189, 208 = 5.36873240733, 209 = 5.36871839781, 210 = 5.36854926597, 211 = 5.36865318119, 218 = 5.37754291447, 220 = 5.39425229632, 221 = 5.37182281764, 222 = 5.36720620791, 223 = 5.37038347801, 224 = 5.36766382732, 225 = 5.36767465195, 226 = 5.36801112025, 227 = 5.36836079578, 228 = 5.36826780123, 229 = 5.36825042845, 230 = 5.36858134445, 231 = 5.36857927365, 232 = 5.36873243108, 233 = 5.36855397248, 237 = 5.37779333011, 238 = 5.36707009396, 239 = 5.36729994353, 240 = 5.36762746723, 241 = 5.36792110359, 242 = 5.36835260998, 243 = 5.36821943302, 244 = 5.36842114581, 245 = 5.36829272795, 246 = 5.36917506215, 247 = 5.36864478696, 248 = 5.36850395425, 249 = 5.3691566515, 253 = 5.36666552428, 254 = 5.36679488646, 255 = 5.37071043065, 256 = 5.36742287242, 257 = 5.36950576099, 258 = 5.36955188531, 259 = 5.36967601284, 260 = 5.36828213861, 261 = 5.36853435787 |
| 2 | kind = annualization, label = project set value: 3 % / 20 y (Green Book social rate), interest\_rate = 0.03, n\_life = 20, capital\_charge = 0.0672157075969, tac\_minimal\_ids = 192, tac\_MUSD\_y = 2 = 4.73369196738, 105 = 4.73271123033, 106 = 4.74038108825, 107 = 4.75011251866, 108 = 4.75245833432, 112 = 4.75282976638, 113 = 4.75381661982, 114 = 4.75244995254, 115 = 4.75317752458, 119 = 4.7529824331, 123 = 4.72790285955, 125 = 4.72754455547, 127 = 4.7271849319, 128 = 4.72766181097, 129 = 4.72789589909, 131 = 4.72773095717, 132 = 4.72793877331, 133 = 4.72763046641, 134 = 4.72782153637, 135 = 4.72768722783, 138 = 4.72766474276, 139 = 4.72770394536, 140 = 4.72765284724, 143 = 4.72730261868, 146 = 4.72801968378, 149 = 4.72770596092, 151 = 4.72757213659, 153 = 4.72763916018, 154 = 4.72784162657, 156 = 4.7277514655, 157 = 4.72767258841, 159 = 4.72765588116, 160 = 4.72767970065, 161 = 4.72766423656, 162 = 4.72767075334, 164 = 4.72794940839, 165 = 4.72771818419, 167 = 4.72762595111, 168 = 4.72767235396, 169 = 4.72794940839, 170 = 4.72766539623, 171 = 4.72765930845, 172 = 4.74352784125, 176 = 4.73745682837, 181 = 4.7371780357, 182 = 4.74068515084, 184 = 4.74038472269, 186 = 4.74035080619, 189 = 4.73023813021, 190 = 4.72892559432, 192 = 4.72659184367, 193 = 4.73071635527, 196 = 4.72667328725, 198 = 4.7267341495, 200 = 4.7275148569, 204 = 4.72715732881, 205 = 4.72717171567, 206 = 4.72746310017, 207 = 4.72745081508, 208 = 4.72754767432, 209 = 4.727542986, 210 = 4.72748638599, 211 = 4.72752116114, 218 = 4.73050158559, 220 = 4.75540393216, 221 = 4.72859147687, 222 = 4.72703696085, 223 = 4.72810024908, 224 = 4.72730372026, 225 = 4.72719370946, 226 = 4.72730630092, 227 = 4.72742331538, 228 = 4.72739219559, 229 = 4.72738638197, 230 = 4.727497121, 231 = 4.72749642801, 232 = 4.72757662416, 233 = 4.72748796101, 237 = 4.73058534556, 238 = 4.72699141623, 239 = 4.72706832572, 240 = 4.72717792043, 241 = 4.72727617857, 242 = 4.72742057606, 243 = 4.7273760097, 244 = 4.7274435111, 245 = 4.72740053707, 246 = 4.72769581292, 247 = 4.72751835201, 248 = 4.72747122255, 249 = 4.72768965152, 253 = 4.72685604781, 254 = 4.72689933168, 255 = 4.72820889937, 256 = 4.72715805999, 257 = 4.72780648806, 258 = 4.72782192476, 259 = 4.72786346754, 260 = 4.72739699345, 261 = 4.72748139703 |
| 3 | kind = payback, label = Simple payback, n\_payback = 3, capital\_charge = 0.333333333333, tac\_minimal\_ids = 192, tac\_MUSD\_y = 2 = 6.02164158715, 105 = 6.02071155324, 106 = 6.02809969947, 107 = 6.0377069224, 108 = 6.04004394946, 112 = 6.04041544686, 113 = 6.04140337215, 114 = 6.04005819864, 115 = 6.04076343588, 119 = 6.04056819521, 123 = 6.0216258644, 125 = 6.01983188621, 127 = 6.01803110158, 128 = 6.02041898972, 129 = 6.02159101622, 131 = 6.02076519792, 132 = 6.02080153828, 133 = 6.02026204821, 134 = 6.02051616438, 135 = 6.02054625032, 138 = 6.02043366908, 139 = 6.02047725553, 140 = 6.02037410869, 143 = 6.01862043042, 146 = 6.02221074448, 149 = 6.02064004503, 151 = 6.01996998804, 153 = 6.02030557785, 154 = 6.02057996349, 156 = 6.02049919679, 157 = 6.02047295182, 159 = 6.02038929942, 160 = 6.02043498547, 161 = 6.02043113457, 162 = 6.02042698488, 164 = 6.02079910885, 165 = 6.02070124545, 167 = 6.02023944009, 168 = 6.02047177794, 169 = 6.02079910885, 170 = 6.02043694095, 171 = 6.02040645973, 172 = 6.03118398551, 176 = 6.02525314012, 181 = 6.02498374539, 182 = 6.02839659393, 184 = 6.02811787773, 186 = 6.02807014442, 189 = 6.03329080956, 190 = 6.02675062429, 192 = 6.01506081509, 193 = 6.03568131953, 196 = 6.01546873179, 198 = 6.01577355828, 200 = 6.01968318077, 204 = 6.01789287302, 205 = 6.01796491854, 206 = 6.01942402336, 207 = 6.01936250856, 208 = 6.01984750272, 209 = 6.01982402765, 210 = 6.01954062114, 211 = 6.01971474722, 218 = 6.03460530988, 220 = 6.04299483829, 221 = 6.02501621768, 222 = 6.01729009, 223 = 6.02261408232, 224 = 6.01794152536, 225 = 6.01807505686, 226 = 6.01863886929, 227 = 6.01922480924, 228 = 6.01906898164, 229 = 6.01903987067, 230 = 6.01959437365, 231 = 6.0195909037, 232 = 6.0198181524, 233 = 6.01954850762, 237 = 6.03502496229, 238 = 6.01706200402, 239 = 6.01744716234, 240 = 6.01799599019, 241 = 6.01848803071, 242 = 6.01921109259, 243 = 6.01898793268, 244 = 6.01932593546, 245 = 6.01911075047, 246 = 6.02058923508, 247 = 6.0197006814, 248 = 6.0194646942, 249 = 6.02055838549, 253 = 6.01638406381, 254 = 6.01660083746, 255 = 6.02316271825, 256 = 6.01760379994, 257 = 6.02114336525, 258 = 6.02122065246, 259 = 6.02142864377, 260 = 6.01909300629, 261 = 6.01951564027 |

### Carbon-price baselines

Each price needs a reduction in CO₂e against its TAC-minimal baseline. Baselines with zero or negative avoided CO₂e have undefined prices.

| Subject | TAC-minimal baseline | USD/t CO₂e avoided |
| --- | --- | --- |
| 2 | 192 | unavailable |
| 105 | 192 | unavailable |
| 106 | 192 | unavailable |
| 107 | 192 | unavailable |
| 108 | 192 | unavailable |
| 112 | 192 | unavailable |
| 113 | 192 | unavailable |
| 114 | 192 | unavailable |
| 115 | 192 | unavailable |
| 119 | 192 | unavailable |
| 123 | 192 | 17553.009816 |
| 125 | 192 | 17452.5175796 |
| 127 | 192 | 17351.6417413 |
| 128 | 192 | 17485.4041388 |
| 129 | 192 | 17551.0572512 |
| 131 | 192 | 17504.7965458 |
| 132 | 192 | unavailable |
| 133 | 192 | 17476.6130177 |
| 134 | 192 | unavailable |
| 135 | 192 | 17492.5345953 |
| 138 | 192 | 17486.2262998 |
| 139 | 192 | unavailable |
| 140 | 192 | 17482.8894713 |
| 143 | 192 | 17384.653991 |
| 146 | 192 | 17585.7714057 |
| 149 | 192 | 17497.7866544 |
| 151 | 192 | 17460.2515651 |
| 153 | 192 | 17479.0522206 |
| 154 | 192 | unavailable |
| 156 | 192 | unavailable |
| 157 | 192 | 17488.426995 |
| 159 | 192 | 17483.7415803 |
| 160 | 192 | unavailable |
| 161 | 192 | 17486.0848089 |
| 162 | 192 | 54287.1362705 |
| 164 | 192 | unavailable |
| 165 | 192 | 17501.2136538 |
| 167 | 192 | 17475.3461208 |
| 168 | 192 | 17488.3636685 |
| 169 | 192 | unavailable |
| 170 | 192 | 17486.4102027 |
| 171 | 192 | 17484.7037444 |
| 172 | 192 | unavailable |
| 176 | 192 | unavailable |
| 181 | 192 | unavailable |
| 182 | 192 | unavailable |
| 184 | 192 | unavailable |
| 186 | 192 | unavailable |
| 189 | 192 | 21226.5639509 |
| 190 | 192 | 17276.6017207 |
| 192 | 192 | unavailable |
| 193 | 192 | 21055.2714172 |
| 196 | 192 | 17208.1111053 |
| 198 | 192 | 17225.1706982 |
| 200 | 192 | 17444.1853489 |
| 204 | 192 | 17343.8971426 |
| 205 | 192 | 17347.9338681 |
| 206 | 192 | 17429.6703393 |
| 207 | 192 | 17426.2224564 |
| 208 | 192 | 17453.393336 |
| 209 | 192 | 17452.0753102 |
| 210 | 192 | 17436.200693 |
| 211 | 192 | 17445.9551274 |
| 218 | 192 | 21360.384834 |
| 220 | 192 | unavailable |
| 221 | 192 | 33137.7214999 |
| 222 | 192 | 17310.1313783 |
| 223 | 192 | 17608.3656591 |
| 224 | 192 | unavailable |
| 225 | 192 | 17354.1019872 |
| 226 | 192 | 17385.6856935 |
| 227 | 192 | 17418.5100945 |
| 228 | 192 | 17409.7804031 |
| 229 | 192 | 17408.1474537 |
| 230 | 192 | 17439.2116264 |
| 231 | 192 | 17439.0182333 |
| 232 | 192 | unavailable |
| 233 | 192 | 17436.6433572 |
| 237 | 192 | 21235.1397797 |
| 238 | 192 | 17297.3510803 |
| 239 | 192 | 17318.928145 |
| 240 | 192 | 17349.6758397 |
| 241 | 192 | 17377.2380431 |
| 242 | 192 | 17417.7400279 |
| 243 | 192 | 17405.2401071 |
| 244 | 192 | 17424.1747997 |
| 245 | 192 | 17412.1212169 |
| 246 | 192 | 17494.9400923 |
| 247 | 192 | 17445.1684929 |
| 248 | 192 | 17431.9498645 |
| 249 | 192 | 17493.2126812 |
| 253 | 192 | 17259.3736723 |
| 254 | 192 | 17271.5204228 |
| 255 | 192 | 16920.9782105 |
| 256 | 192 | unavailable |
| 257 | 192 | 17525.9814054 |
| 258 | 192 | 17530.3121094 |
| 259 | 192 | 17541.962306 |
| 260 | 192 | 17411.1257867 |
| 261 | 192 | 17434.800924 |

### Workbook reference carbon prices

| Reference | Value | Unit | USD per currency unit | FX date | USD/t CO₂e | Price year | Basis | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EU ETS allowance, 2025 average | 74 | EUR/t CO2e | 1.13 | 2025 | 83.62 | 2025 | allowance price | ESMA, EU carbon markets 2026 (ESMA50-481369926-34622, 9 Jul 2026): 2025 average EUA spot price EUR 74/t; fx: ECB euro reference rate, 2025 annual average 1.1300 USD/EUR |
| UK appraisal central value, 2025 | 312.19 | GBP/t CO2e | 1.3185 | 2025 | 411.622515 | 2025 | appraisal value used with a 3 % social discount rate | DESNZ, valuation of energy use and greenhouse gas emissions for appraisal, data tables 1 to 18 (Oct 2026), Table 3: central 2025, 2025 prices, GBP 312.19/t; fx: Bank of England XUAAUSS, 2025 annual average 1.3185 USD/GBP |
| UK ETS official carbon price, 2026 | 49.41 | GBP/t CO2e | 1.3292 | 2026-10 | 65.675772 | 2026 | allowance price | UK ETS Authority determination for 2026 (GOV.UK, 28 Nov 2025): GBP 49.41/t, set for civil penalties from the 2026 UKA December futures; fx: Bank of England XUMAUSS, October 2026 monthly average 1.3292 USD/GBP (no 2026 annual yet) |

UK appraisal values use the Green Book’s 3% social rate. Comparison with a private capital charge is limited. Carbon prices are comparison values.

## Verification and outcomes

Search identity. 20932a42ca25af1aafb35e9b078e88c37da180b8911ad7abbe5d0fcec55aad31. Base case. cs4\_separation-3dd26ba0d761826f.

F1 outcome. verified\_front. Phase 1 complete. yes.

### Constraint diagnostics and least-violating designs

Disposition. verified\_front.

No outcome constraint has a recorded observation.

Least-violating subjects. 1, 2, 3, 4, 5, 6, 10, 11, 16, 17, 20, 21, 22, 24, 25, 26, 27, 28, 30, 31, 33, 34, 35, 37, 38, 39, 40, 42, 44, 47, 48, 49, 50, 52, 53, 55, 56, 57, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 260, 261. Sum of negative scaled-slack magnitudes. 0.

| Subject | Variable | Bound | Value | Unit | Source |
| --- | --- | --- | --- | --- | --- |
| 2 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 2 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 3 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 4 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 4 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 5 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 10 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 16 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 17 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 17 | Feed\_heater\_T\_out | lower | 90 | C | default:UT-01 |
| 99 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 100 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 103 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 104 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 105 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 105 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 106 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 106 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 107 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 107 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 108 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 108 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 110 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 112 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 112 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 113 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 113 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 114 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 115 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 115 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 119 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 119 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 120 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 122 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 123 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 123 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 124 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 125 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 125 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 127 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 127 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 128 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 128 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 129 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 129 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 131 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 131 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 132 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 133 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 133 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 134 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 135 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 135 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 138 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 138 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 139 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 140 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 140 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 142 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 143 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 143 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 144 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 145 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 146 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 146 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 148 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 149 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 149 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 150 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 151 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 151 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 152 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 153 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 153 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 154 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 155 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 156 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 157 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 157 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 158 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 159 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 159 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 160 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 161 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 161 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 162 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 163 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 164 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 165 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 165 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 166 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 167 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 167 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 168 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 168 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 169 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 170 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 170 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 171 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 171 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 172 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 172 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 174 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 175 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 176 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 176 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 177 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 178 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 179 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 180 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 181 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 181 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 182 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 182 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 183 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 184 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 185 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 186 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 186 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 187 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 187 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 188 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 188 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 189 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 189 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 190 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 190 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 191 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 191 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 192 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 192 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 192 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 193 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 193 | Feed\_heater\_T\_out | lower | 90 | C | default:UT-01 |
| 193 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 194 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 194 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 195 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 195 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 196 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 196 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 197 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 198 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 198 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 199 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 200 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 200 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 201 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 202 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 203 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 204 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 204 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 205 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 205 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 206 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 206 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 207 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 207 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 208 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 208 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 209 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 209 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 210 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 210 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 211 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 211 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 212 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 212 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 213 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 213 | Feed\_heater\_T\_out | lower | 90 | C | default:UT-01 |
| 214 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 214 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 215 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 216 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 216 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 217 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 217 | Feed\_heater\_T\_out | lower | 90 | C | default:UT-01 |
| 218 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 218 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 219 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 219 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 220 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 220 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 220 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 221 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 221 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 222 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 222 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 223 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 223 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 224 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 225 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 225 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 226 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 226 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 227 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 227 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 228 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 228 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 229 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 229 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 230 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 230 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 231 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 231 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 232 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 233 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 233 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 234 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 234 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 235 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 235 | Feed\_heater\_T\_out | lower | 90 | C | default:UT-01 |
| 236 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 236 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 237 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 237 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 238 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 238 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 239 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 239 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 240 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 240 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 241 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 241 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 242 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 242 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 243 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 243 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 244 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 244 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 245 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 245 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 246 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 246 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 247 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 247 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 248 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 248 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 249 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 249 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 250 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 250 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 251 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 252 | Feed\_cooler\_T\_out | upper | 43 | C | default:UT-05 |
| 252 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 253 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 253 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 254 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 254 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 255 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 255 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 256 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 257 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 257 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 258 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 258 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 259 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 259 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 260 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 260 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |
| 261 | Feed\_cooler\_T\_out | lower | 34 | C | default:UT-05 |
| 261 | Distillation\_column\_P\_top | upper | 230 | kPa | derived:a1 Distillation\_column\_P\_top |

### Base-row gate and signed slacks

| Field | Recorded value |
| --- | --- |
| status | ok |
| failure\_label | unavailable |
| hidden | solver\_idle = yes, sentinels = 0, unknown = none, columns = Distillation column = yes, degrees\_of\_freedom = Distillation column = 0, recycles = none, balance\_rel\_error = 1.46545155991e-15, purity\_spec\_met = yes, product\_flow\_kgmole\_h = 71.9734320004, over\_specified = no, com\_error = unavailable, timeout = no |
| slacks | none |
| scaled\_slacks | none |
| slack\_errors | none |
| plausibility\_flags | none |

| Metric | ε in metric unit |
| --- | --- |
| CapEx (MUSD) | 0.000380982190457 |
| OpEx (MUSD/y) | 0.000283835992846 |
| CO₂e (kg/t product) | 0.0438396834058 |
| Energy (GJ/t product) | 0.000833967018465 |
| Product purity (mole fraction) | 1.82504215629e-06 |

Constraint tolerances are unavailable.

### Nearest-rank 95th percentile and linear interpolation

F1 uses nearest rank. For n sorted absolute paired discrepancies, the 95th percentile is the value at rank ceil(0.95 × n), counting from one. Each component requires 20 usable pairs. The linear-interpolation comparison uses the same cold observations.

| Channel | Quantity | Usable pairs | Nearest-rank width | Linear width | Width unit | Physical scale | Physical unit | Nearest-rank physical width | Linear physical width |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| objectives | capex\_MUSD | 38 | 0.000380982190457 | 0.000161666632946 | MUSD (CapEx, study estimate) | unavailable | unavailable | unavailable | unavailable |
| objectives | opex\_MUSD\_y | 38 | 0.000283835992846 | 0.000138872190105 | MUSD/y | unavailable | unavailable | unavailable | unavailable |
| objectives | co2e\_kg\_t | 38 | 0.0438396834058 | 0.0217366515026 | kg CO2e per tonne of product | unavailable | unavailable | unavailable | unavailable |

| Subject | Nearest-rank front | Nearest-rank disposition | Nearest-rank at limit | Linear front | Linear disposition | Linear at limit | Affected objectives | Affected constraints |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 132 | yes | verified\_front | none | no | dominated | none | capex\_MUSD, co2e\_kg\_t, opex\_MUSD\_y | none |
| 134 | yes | verified\_front | none | no | dominated | none | capex\_MUSD, co2e\_kg\_t, opex\_MUSD\_y | none |
| 154 | yes | verified\_front | none | no | dominated | none | capex\_MUSD, co2e\_kg\_t, opex\_MUSD\_y | none |
| 164 | yes | verified\_front | none | no | dominated | none | capex\_MUSD, co2e\_kg\_t, opex\_MUSD\_y | none |
| 169 | yes | verified\_front | none | no | dominated | none | capex\_MUSD, co2e\_kg\_t, opex\_MUSD\_y | none |
| 224 | yes | verified\_front | none | no | dominated | none | co2e\_kg\_t, opex\_MUSD\_y | none |

No cold verification supplied a signed constraint reading.

### Calibration evidence

The complete pair evidence is stored in search.json.

Estimator. nearest\_rank. Percentile. 95. Minimum usable pairs per channel. 20. Slack difference. absolute\_scaled.

| Channel | Quantity | Usable pairs | Eligible subjects | Usable subject IDs | Missing or invalid reading IDs | Failed receipt IDs | Missing receipt IDs |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Metric | CapEx (MUSD) | 38 | 38 | 1, 2, 3, 4, 5, 6, 10, 11, 16, 17, 20, 21, 22, 24, 25, 26, 27, 28, 30, 31, 33, 34, 35, 37, 38, 39, 40, 42, 44, 47, 48, 49, 50, 52, 53, 55, 56, 57 | none | none | none |
| Metric | OpEx (MUSD/y) | 38 | 38 | 1, 2, 3, 4, 5, 6, 10, 11, 16, 17, 20, 21, 22, 24, 25, 26, 27, 28, 30, 31, 33, 34, 35, 37, 38, 39, 40, 42, 44, 47, 48, 49, 50, 52, 53, 55, 56, 57 | none | none | none |
| Metric | CO₂e (kg/t product) | 38 | 38 | 1, 2, 3, 4, 5, 6, 10, 11, 16, 17, 20, 21, 22, 24, 25, 26, 27, 28, 30, 31, 33, 34, 35, 37, 38, 39, 40, 42, 44, 47, 48, 49, 50, 52, 53, 55, 56, 57 | none | none | none |
| Metric | Energy (GJ/t product) | 38 | 38 | 1, 2, 3, 4, 5, 6, 10, 11, 16, 17, 20, 21, 22, 24, 25, 26, 27, 28, 30, 31, 33, 34, 35, 37, 38, 39, 40, 42, 44, 47, 48, 49, 50, 52, 53, 55, 56, 57 | none | none | none |
| Metric | Product purity (mole fraction) | 38 | 38 | 1, 2, 3, 4, 5, 6, 10, 11, 16, 17, 20, 21, 22, 24, 25, 26, 27, 28, 30, 31, 33, 34, 35, 37, 38, 39, 40, 42, 44, 47, 48, 49, 50, 52, 53, 55, 56, 57 | none | none | none |

Every listed subject has a successful comparison receipt.

No observed pair has an excluded channel reading.

Nearest rank governs current nominal membership. Linear interpolation supplies the required comparison. The higher convention, when recorded, is an additional sensitivity.

| Estimator convention | Initial candidates | Candidates after verification | Changed membership | Near-limit outcomes by subject | Pending verifies |
| --- | --- | --- | --- | --- | --- |
| nearest\_rank | 2, 105, 106, 107, 108, 112, 113, 114, 115, 119, 123, 125, 127, 128, 129, 131, 133, 134, 135, 138, 139, 140, 143, 146, 149, 151, 153, 154, 156, 157, 159, 160, 161, 162, 165, 167, 168, 170, 171, 172, 176, 181, 182, 184, 186, 189, 190, 192, 193, 196, 198, 200, 204, 205, 206, 207, 208, 209, 210, 211, 218, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 253, 254, 255, 256, 257, 258, 259, 260, 261 | 2, 105, 106, 107, 108, 112, 113, 114, 115, 119, 123, 125, 127, 128, 129, 131, 132, 133, 134, 135, 138, 139, 140, 143, 146, 149, 151, 153, 154, 156, 157, 159, 160, 161, 162, 164, 165, 167, 168, 169, 170, 171, 172, 176, 181, 182, 184, 186, 189, 190, 192, 193, 196, 198, 200, 204, 205, 206, 207, 208, 209, 210, 211, 218, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 253, 254, 255, 256, 257, 258, 259, 260, 261 | 132, 164, 169 | 2 = none, 105 = none, 106 = none, 107 = none, 108 = none, 112 = none, 113 = none, 114 = none, 115 = none, 119 = none, 123 = none, 125 = none, 127 = none, 128 = none, 129 = none, 131 = none, 132 = none, 133 = none, 134 = none, 135 = none, 138 = none, 139 = none, 140 = none, 143 = none, 146 = none, 149 = none, 151 = none, 153 = none, 154 = none, 156 = none, 157 = none, 159 = none, 160 = none, 161 = none, 162 = none, 164 = none, 165 = none, 167 = none, 168 = none, 169 = none, 170 = none, 171 = none, 172 = none, 176 = none, 181 = none, 182 = none, 184 = none, 186 = none, 189 = none, 190 = none, 192 = none, 193 = none, 196 = none, 198 = none, 200 = none, 204 = none, 205 = none, 206 = none, 207 = none, 208 = none, 209 = none, 210 = none, 211 = none, 218 = none, 220 = none, 221 = none, 222 = none, 223 = none, 224 = none, 225 = none, 226 = none, 227 = none, 228 = none, 229 = none, 230 = none, 231 = none, 232 = none, 233 = none, 237 = none, 238 = none, 239 = none, 240 = none, 241 = none, 242 = none, 243 = none, 244 = none, 245 = none, 246 = none, 247 = none, 248 = none, 249 = none, 253 = none, 254 = none, 255 = none, 256 = none, 257 = none, 258 = none, 259 = none, 260 = none, 261 = none | none |
| linear | 2, 105, 106, 107, 108, 112, 113, 114, 115, 119, 123, 125, 127, 128, 129, 131, 133, 135, 138, 139, 140, 143, 146, 149, 151, 153, 156, 157, 159, 160, 161, 162, 165, 167, 168, 170, 171, 172, 176, 181, 182, 184, 186, 189, 190, 192, 193, 196, 198, 200, 204, 205, 206, 207, 208, 209, 210, 211, 218, 220, 221, 222, 223, 225, 226, 227, 228, 229, 230, 231, 232, 233, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 253, 254, 255, 256, 257, 258, 259, 260, 261 | 2, 105, 106, 107, 108, 112, 113, 114, 115, 119, 123, 125, 127, 128, 129, 131, 133, 135, 138, 139, 140, 143, 146, 149, 151, 153, 156, 157, 159, 160, 161, 162, 165, 167, 168, 170, 171, 172, 176, 181, 182, 184, 186, 189, 190, 192, 193, 196, 198, 200, 204, 205, 206, 207, 208, 209, 210, 211, 218, 220, 221, 222, 223, 225, 226, 227, 228, 229, 230, 231, 232, 233, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 253, 254, 255, 256, 257, 258, 259, 260, 261 | none | 2 = none, 105 = none, 106 = none, 107 = none, 108 = none, 112 = none, 113 = none, 114 = none, 115 = none, 119 = none, 123 = none, 125 = none, 127 = none, 128 = none, 129 = none, 131 = none, 133 = none, 135 = none, 138 = none, 139 = none, 140 = none, 143 = none, 146 = none, 149 = none, 151 = none, 153 = none, 156 = none, 157 = none, 159 = none, 160 = none, 161 = none, 162 = none, 165 = none, 167 = none, 168 = none, 170 = none, 171 = none, 172 = none, 176 = none, 181 = none, 182 = none, 184 = none, 186 = none, 189 = none, 190 = none, 192 = none, 193 = none, 196 = none, 198 = none, 200 = none, 204 = none, 205 = none, 206 = none, 207 = none, 208 = none, 209 = none, 210 = none, 211 = none, 218 = none, 220 = none, 221 = none, 222 = none, 223 = none, 225 = none, 226 = none, 227 = none, 228 = none, 229 = none, 230 = none, 231 = none, 232 = none, 233 = none, 237 = none, 238 = none, 239 = none, 240 = none, 241 = none, 242 = none, 243 = none, 244 = none, 245 = none, 246 = none, 247 = none, 248 = none, 249 = none, 253 = none, 254 = none, 255 = none, 256 = none, 257 = none, 258 = none, 259 = none, 260 = none, 261 = none | none |
| higher | 2, 105, 106, 107, 108, 112, 113, 114, 115, 119, 123, 125, 127, 128, 129, 131, 133, 134, 135, 138, 139, 140, 143, 146, 149, 151, 153, 154, 156, 157, 159, 160, 161, 162, 165, 167, 168, 170, 171, 172, 176, 181, 182, 184, 186, 189, 190, 192, 193, 196, 198, 200, 204, 205, 206, 207, 208, 209, 210, 211, 218, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 253, 254, 255, 256, 257, 258, 259, 260, 261 | 2, 105, 106, 107, 108, 112, 113, 114, 115, 119, 123, 125, 127, 128, 129, 131, 132, 133, 134, 135, 138, 139, 140, 143, 146, 149, 151, 153, 154, 156, 157, 159, 160, 161, 162, 164, 165, 167, 168, 169, 170, 171, 172, 176, 181, 182, 184, 186, 189, 190, 192, 193, 196, 198, 200, 204, 205, 206, 207, 208, 209, 210, 211, 218, 220, 221, 222, 223, 224, 225, 226, 227, 228, 229, 230, 231, 232, 233, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 253, 254, 255, 256, 257, 258, 259, 260, 261 | 132, 164, 169 | 2 = none, 105 = none, 106 = none, 107 = none, 108 = none, 112 = none, 113 = none, 114 = none, 115 = none, 119 = none, 123 = none, 125 = none, 127 = none, 128 = none, 129 = none, 131 = none, 132 = none, 133 = none, 134 = none, 135 = none, 138 = none, 139 = none, 140 = none, 143 = none, 146 = none, 149 = none, 151 = none, 153 = none, 154 = none, 156 = none, 157 = none, 159 = none, 160 = none, 161 = none, 162 = none, 164 = none, 165 = none, 167 = none, 168 = none, 169 = none, 170 = none, 171 = none, 172 = none, 176 = none, 181 = none, 182 = none, 184 = none, 186 = none, 189 = none, 190 = none, 192 = none, 193 = none, 196 = none, 198 = none, 200 = none, 204 = none, 205 = none, 206 = none, 207 = none, 208 = none, 209 = none, 210 = none, 211 = none, 218 = none, 220 = none, 221 = none, 222 = none, 223 = none, 224 = none, 225 = none, 226 = none, 227 = none, 228 = none, 229 = none, 230 = none, 231 = none, 232 = none, 233 = none, 237 = none, 238 = none, 239 = none, 240 = none, 241 = none, 242 = none, 243 = none, 244 = none, 245 = none, 246 = none, 247 = none, 248 = none, 249 = none, 253 = none, 254 = none, 255 = none, 256 = none, 257 = none, 258 = none, 259 = none, 260 = none, 261 = none | none |

A missing objective, constraint reading or calibration prevents a feasibility or front claim where it can affect the result. A measured empty feasible set is reported only when F1 establishes that outcome.

| Subject | Verify row | At limit | Within ε | Max difference / archive range | Qualification | Delivered case |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | 262 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_2.hsc |
| 105 | 263 | none | yes | 0.0233193090684 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_105.hsc |
| 106 | 264 | none | yes | 0.114826737426 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_106.hsc |
| 107 | 265 | none | yes | 0.123180624394 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_107.hsc |
| 108 | 266 | none | yes | 0.0309385070677 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_108.hsc |
| 112 | 267 | none | yes | 0.100030861013 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_112.hsc |
| 113 | 268 | none | yes | 0.0490636669734 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_113.hsc |
| 114 | 269 | none | yes | 0.0842489818026 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_114.hsc |
| 115 | 270 | none | yes | 0.054099430502 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_115.hsc |
| 119 | 271 | none | yes | 0.0134951220158 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_119.hsc |
| 123 | 272 | none | yes | 0.0542349701447 |  | pareto/point\_123.hsc |
| 125 | 273 | none | yes | 0.104384929384 |  | pareto/point\_125.hsc |
| 127 | 274 | none | yes | 0.304164128014 |  | pareto/point\_127.hsc |
| 128 | 275 | none | yes | 0.0178271337603 |  | pareto/point\_128.hsc |
| 129 | 276 | none | yes | 0.0180129242144 |  | pareto/point\_129.hsc |
| 131 | 277 | none | yes | 0.143361029416 |  | pareto/point\_131.hsc |
| 132 | 359 | none | yes | 0.0125796075666 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_132.hsc |
| 133 | 278 | none | yes | 0.0142388069121 |  | pareto/point\_133.hsc |
| 134 | 279 | none | yes | 0.0179773969622 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_134.hsc |
| 135 | 280 | none | yes | 0.0261894232709 |  | pareto/point\_135.hsc |
| 138 | 281 | none | yes | 0.40925035575 |  | pareto/point\_138.hsc |
| 139 | 282 | none | yes | 0.0401747785118 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_139.hsc |
| 140 | 283 | none | yes | 0.0192974953783 |  | pareto/point\_140.hsc |
| 143 | 284 | none | yes | 0.0981494576826 |  | pareto/point\_143.hsc |
| 146 | 285 | none | yes | 0.111648300086 |  | pareto/point\_146.hsc |
| 149 | 286 | none | yes | 0 |  | pareto/point\_149.hsc |
| 151 | 287 | none | yes | 0 |  | pareto/point\_151.hsc |
| 153 | 288 | none | yes | 0 |  | pareto/point\_153.hsc |
| 154 | 289 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_154.hsc |
| 156 | 290 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_156.hsc |
| 157 | 291 | none | yes | 0 |  | pareto/point\_157.hsc |
| 159 | 292 | none | yes | 0 |  | pareto/point\_159.hsc |
| 160 | 293 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_160.hsc |
| 161 | 294 | none | yes | 0 |  | pareto/point\_161.hsc |
| 162 | 295 | none | yes | 0 |  | pareto/point\_162.hsc |
| 164 | 360 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_164.hsc |
| 165 | 296 | none | yes | 0 |  | pareto/point\_165.hsc |
| 167 | 297 | none | yes | 0 |  | pareto/point\_167.hsc |
| 168 | 298 | none | yes | 0 |  | pareto/point\_168.hsc |
| 169 | 361 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_169.hsc |
| 170 | 299 | none | yes | 0 |  | pareto/point\_170.hsc |
| 171 | 300 | none | yes | 0 |  | pareto/point\_171.hsc |
| 172 | 301 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_172.hsc |
| 176 | 302 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_176.hsc |
| 181 | 303 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_181.hsc |
| 182 | 304 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_182.hsc |
| 184 | 305 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_184.hsc |
| 186 | 306 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_186.hsc |
| 189 | 307 | none | yes | 0 |  | pareto/point\_189.hsc |
| 190 | 308 | none | yes | 0 |  | pareto/point\_190.hsc |
| 192 | 309 | none | yes | 0 |  | pareto/point\_192.hsc |
| 193 | 310 | none | yes | 0 |  | pareto/point\_193.hsc |
| 196 | 311 | none | yes | 0 |  | pareto/point\_196.hsc |
| 198 | 312 | none | yes | 0 |  | pareto/point\_198.hsc |
| 200 | 313 | none | yes | 0 |  | pareto/point\_200.hsc |
| 204 | 314 | none | yes | 0 |  | pareto/point\_204.hsc |
| 205 | 315 | none | yes | 0 |  | pareto/point\_205.hsc |
| 206 | 316 | none | yes | 0 |  | pareto/point\_206.hsc |
| 207 | 317 | none | yes | 0 |  | pareto/point\_207.hsc |
| 208 | 318 | none | yes | 0 |  | pareto/point\_208.hsc |
| 209 | 319 | none | yes | 0 |  | pareto/point\_209.hsc |
| 210 | 320 | none | yes | 0 |  | pareto/point\_210.hsc |
| 211 | 321 | none | yes | 0 |  | pareto/point\_211.hsc |
| 218 | 322 | none | yes | 0 |  | pareto/point\_218.hsc |
| 220 | 323 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_220.hsc |
| 221 | 324 | none | yes | 0 |  | pareto/point\_221.hsc |
| 222 | 325 | none | yes | 0 |  | pareto/point\_222.hsc |
| 223 | 326 | none | yes | 0 |  | pareto/point\_223.hsc |
| 224 | 327 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_224.hsc |
| 225 | 328 | none | yes | 0 |  | pareto/point\_225.hsc |
| 226 | 329 | none | yes | 0 |  | pareto/point\_226.hsc |
| 227 | 330 | none | yes | 0 |  | pareto/point\_227.hsc |
| 228 | 331 | none | yes | 0 |  | pareto/point\_228.hsc |
| 229 | 332 | none | yes | 0 |  | pareto/point\_229.hsc |
| 230 | 333 | none | yes | 0 |  | pareto/point\_230.hsc |
| 231 | 334 | none | yes | 0 |  | pareto/point\_231.hsc |
| 232 | 335 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_232.hsc |
| 233 | 336 | none | yes | 0 |  | pareto/point\_233.hsc |
| 237 | 337 | none | yes | 0 |  | pareto/point\_237.hsc |
| 238 | 338 | none | yes | 0 |  | pareto/point\_238.hsc |
| 239 | 339 | none | yes | 0 |  | pareto/point\_239.hsc |
| 240 | 340 | none | yes | 0 |  | pareto/point\_240.hsc |
| 241 | 341 | none | yes | 0 |  | pareto/point\_241.hsc |
| 242 | 342 | none | yes | 0 |  | pareto/point\_242.hsc |
| 243 | 343 | none | yes | 0 |  | pareto/point\_243.hsc |
| 244 | 344 | none | yes | 0 |  | pareto/point\_244.hsc |
| 245 | 345 | none | yes | 0 |  | pareto/point\_245.hsc |
| 246 | 346 | none | yes | 0 |  | pareto/point\_246.hsc |
| 247 | 347 | none | yes | 0 |  | pareto/point\_247.hsc |
| 248 | 348 | none | yes | 0 |  | pareto/point\_248.hsc |
| 249 | 349 | none | yes | 0 |  | pareto/point\_249.hsc |
| 253 | 350 | none | yes | 0 |  | pareto/point\_253.hsc |
| 254 | 351 | none | yes | 0 |  | pareto/point\_254.hsc |
| 255 | 352 | none | yes | 0 |  | pareto/point\_255.hsc |
| 256 | 353 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_256.hsc |
| 257 | 354 | none | yes | 0 |  | pareto/point\_257.hsc |
| 258 | 355 | none | yes | 0 |  | pareto/point\_258.hsc |
| 259 | 356 | none | yes | 0 |  | pareto/point\_259.hsc |
| 260 | 357 | none | yes | 0 |  | pareto/point\_260.hsc |
| 261 | 358 | none | yes | 0 |  | pareto/point\_261.hsc |

Changed front membership. 132, 164, 169.

| Search subject | F1 disposition |
| --- | --- |
| 1 | dominated |
| 2 | verified\_front |
| 3 | dominated |
| 4 | dominated |
| 5 | dominated |
| 6 | dominated |
| 7 | stage1\_failed |
| 8 | stage1\_failed |
| 9 | stage1\_failed |
| 10 | dominated |
| 11 | dominated |
| 12 | stage1\_failed |
| 13 | stage1\_failed |
| 14 | stage1\_failed |
| 15 | stage1\_failed |
| 16 | dominated |
| 17 | dominated |
| 18 | stage1\_failed |
| 19 | stage1\_failed |
| 20 | dominated |
| 21 | dominated |
| 22 | dominated |
| 23 | stage1\_failed |
| 24 | dominated |
| 25 | dominated |
| 26 | dominated |
| 27 | dominated |
| 28 | dominated |
| 29 | stage1\_failed |
| 30 | dominated |
| 31 | dominated |
| 32 | stage1\_failed |
| 33 | dominated |
| 34 | dominated |
| 35 | dominated |
| 36 | stage1\_failed |
| 37 | dominated |
| 38 | dominated |
| 39 | dominated |
| 40 | dominated |
| 41 | stage1\_failed |
| 42 | dominated |
| 43 | stage1\_failed |
| 44 | dominated |
| 45 | stage1\_failed |
| 46 | stage1\_failed |
| 47 | dominated |
| 48 | dominated |
| 49 | dominated |
| 50 | dominated |
| 51 | stage1\_failed |
| 52 | dominated |
| 53 | dominated |
| 54 | stage1\_failed |
| 55 | dominated |
| 56 | dominated |
| 57 | dominated |
| 96 | dominated |
| 97 | dominated |
| 98 | dominated |
| 99 | dominated |
| 100 | dominated |
| 101 | dominated |
| 102 | dominated |
| 103 | dominated |
| 104 | dominated |
| 105 | verified\_front |
| 106 | verified\_front |
| 107 | verified\_front |
| 108 | verified\_front |
| 109 | dominated |
| 110 | dominated |
| 111 | dominated |
| 112 | verified\_front |
| 113 | verified\_front |
| 114 | verified\_front |
| 115 | verified\_front |
| 116 | dominated |
| 117 | dominated |
| 118 | dominated |
| 119 | verified\_front |
| 120 | dominated |
| 122 | dominated |
| 123 | verified\_front |
| 124 | dominated |
| 125 | verified\_front |
| 126 | dominated |
| 127 | verified\_front |
| 128 | verified\_front |
| 129 | verified\_front |
| 130 | dominated |
| 131 | verified\_front |
| 132 | verified\_front |
| 133 | verified\_front |
| 134 | verified\_front |
| 135 | verified\_front |
| 136 | dominated |
| 137 | dominated |
| 138 | verified\_front |
| 139 | verified\_front |
| 140 | verified\_front |
| 141 | dominated |
| 142 | dominated |
| 143 | verified\_front |
| 144 | dominated |
| 145 | dominated |
| 146 | verified\_front |
| 148 | dominated |
| 149 | verified\_front |
| 150 | dominated |
| 151 | verified\_front |
| 152 | dominated |
| 153 | verified\_front |
| 154 | verified\_front |
| 155 | dominated |
| 156 | verified\_front |
| 157 | verified\_front |
| 158 | dominated |
| 159 | verified\_front |
| 160 | verified\_front |
| 161 | verified\_front |
| 162 | verified\_front |
| 163 | dominated |
| 164 | verified\_front |
| 165 | verified\_front |
| 166 | dominated |
| 167 | verified\_front |
| 168 | verified\_front |
| 169 | verified\_front |
| 170 | verified\_front |
| 171 | verified\_front |
| 172 | verified\_front |
| 174 | dominated |
| 175 | dominated |
| 176 | verified\_front |
| 177 | dominated |
| 178 | dominated |
| 179 | dominated |
| 180 | dominated |
| 181 | verified\_front |
| 182 | verified\_front |
| 183 | dominated |
| 184 | verified\_front |
| 185 | dominated |
| 186 | verified\_front |
| 187 | dominated |
| 188 | dominated |
| 189 | verified\_front |
| 190 | verified\_front |
| 191 | dominated |
| 192 | verified\_front |
| 193 | verified\_front |
| 194 | dominated |
| 195 | dominated |
| 196 | verified\_front |
| 197 | dominated |
| 198 | verified\_front |
| 199 | dominated |
| 200 | verified\_front |
| 201 | dominated |
| 202 | dominated |
| 203 | dominated |
| 204 | verified\_front |
| 205 | verified\_front |
| 206 | verified\_front |
| 207 | verified\_front |
| 208 | verified\_front |
| 209 | verified\_front |
| 210 | verified\_front |
| 211 | verified\_front |
| 212 | dominated |
| 213 | dominated |
| 214 | dominated |
| 215 | dominated |
| 216 | dominated |
| 217 | dominated |
| 218 | verified\_front |
| 219 | dominated |
| 220 | verified\_front |
| 221 | verified\_front |
| 222 | verified\_front |
| 223 | verified\_front |
| 224 | verified\_front |
| 225 | verified\_front |
| 226 | verified\_front |
| 227 | verified\_front |
| 228 | verified\_front |
| 229 | verified\_front |
| 230 | verified\_front |
| 231 | verified\_front |
| 232 | verified\_front |
| 233 | verified\_front |
| 234 | dominated |
| 235 | dominated |
| 236 | dominated |
| 237 | verified\_front |
| 238 | verified\_front |
| 239 | verified\_front |
| 240 | verified\_front |
| 241 | verified\_front |
| 242 | verified\_front |
| 243 | verified\_front |
| 244 | verified\_front |
| 245 | verified\_front |
| 246 | verified\_front |
| 247 | verified\_front |
| 248 | verified\_front |
| 249 | verified\_front |
| 250 | dominated |
| 251 | dominated |
| 252 | dominated |
| 253 | verified\_front |
| 254 | verified\_front |
| 255 | verified\_front |
| 256 | verified\_front |
| 257 | verified\_front |
| 258 | verified\_front |
| 259 | verified\_front |
| 260 | verified\_front |
| 261 | verified\_front |

## Plausibility checks

| Subject | Criterion | Input | Evidence | Source | Disposition |
| --- | --- | --- | --- | --- | --- |
| 2 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 2 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 2 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 2 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 2 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 2 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 2 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 2 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 2 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 2 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 2 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 2 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 105 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.6380489983, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 105 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 105 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 105 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 105 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 105 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 105 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 105 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 105 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 105 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 105 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 105 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 106 | variable at bound | variable = Feed\_cooler\_T\_out, value = 39.1836334105, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 106 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 106 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 106 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 106 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 106 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 106 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 106 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 106 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 106 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 106 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 106 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 107 | variable at bound | variable = Feed\_cooler\_T\_out, value = 41.7786205312, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 107 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 107 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 107 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 107 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 107 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 107 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 107 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 107 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 107 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 107 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 107 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 108 | variable at bound | variable = Feed\_cooler\_T\_out, value = 42.3349337019, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 108 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 108 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 108 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 108 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 108 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 108 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 108 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 108 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 108 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 108 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 108 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 112 | variable at bound | variable = Feed\_cooler\_T\_out, value = 42.4205941761, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 112 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 112 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 112 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 112 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 112 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 112 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 112 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 112 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 112 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 112 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 112 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 113 | variable at bound | variable = Feed\_cooler\_T\_out, value = 42.6455941761, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 113 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 113 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 113 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 113 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 113 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 113 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 113 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 113 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 113 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 113 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 113 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 114 | variable at bound | variable = Feed\_cooler\_T\_out, value = 42.3316889549, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 114 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 114 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 114 | variable at bound | variable = Feed\_heater\_T\_out, value = 109.968899871, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 114 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 114 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 114 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 114 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 114 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 114 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 114 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 114 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 115 | variable at bound | variable = Feed\_cooler\_T\_out, value = 42.5003068813, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 115 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 115 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 115 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 115 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 115 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 115 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 115 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 115 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 115 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 115 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 115 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 119 | variable at bound | variable = Feed\_cooler\_T\_out, value = 42.4556456026, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 119 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 119 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 119 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 119 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 119 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 119 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 119 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 119 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 119 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 119 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 119 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 123 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 123 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 123 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 123 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.71752473, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 123 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 123 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 123 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 123 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 123 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 123 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 123 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 123 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 125 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 125 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 125 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 125 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.71752473, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 125 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 125 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 125 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 125 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 125 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 125 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 125 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 125 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 127 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 127 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 127 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 127 | variable at bound | variable = Feed\_heater\_T\_out, value = 106.71752473, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 127 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 127 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 127 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 127 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 127 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 127 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 127 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 127 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 128 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 128 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 128 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 128 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.063832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 128 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 128 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 128 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 128 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 128 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 128 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 128 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 128 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 129 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 129 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 129 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 129 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.756447265, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 129 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 129 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 129 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 129 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 129 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 129 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 129 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 129 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 131 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 131 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 131 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 131 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.677977414, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 131 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 131 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 131 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 131 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 131 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 131 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 131 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 131 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 132 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.1220120951, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 132 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 132 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 132 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.881314686, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 132 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 132 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 132 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 132 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 132 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 132 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 132 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 132 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 133 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 133 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 133 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 133 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.23865327, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 133 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 133 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 133 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 133 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 133 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 133 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 133 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 133 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 134 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.0855465204, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 134 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 134 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 134 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.125966817, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 134 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 134 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 134 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 134 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 134 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 134 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 134 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 134 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 135 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 135 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 135 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 135 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.922030988, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 135 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 135 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 135 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 135 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 135 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 135 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 135 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 135 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 138 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 138 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 138 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 138 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.047477585, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 138 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 138 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 138 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 138 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 138 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 138 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 138 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 138 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 139 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.01866506, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 139 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 139 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 139 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.03591123, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 139 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 139 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 139 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 139 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 139 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 139 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 139 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 139 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 140 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 140 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 140 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 140 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.113832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 140 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 140 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 140 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 140 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 140 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 140 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 140 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 140 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 143 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 143 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 143 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 143 | variable at bound | variable = Feed\_heater\_T\_out, value = 106.063832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 143 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 143 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 143 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 143 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 143 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 143 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 143 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 143 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 146 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 146 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 146 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 146 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.063832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 146 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 146 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 146 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 146 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 146 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 146 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 146 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 146 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 149 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 149 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 149 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 149 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.817494978, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 149 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 149 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 149 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 149 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 149 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 149 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 149 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 149 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 151 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 151 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 151 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 151 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.563832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 151 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 151 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 151 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 151 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 151 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 151 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 151 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 151 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 153 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 153 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 153 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 153 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.190170326, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 153 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 153 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 153 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 153 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 153 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 153 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 153 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 153 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 154 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.09, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 154 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 154 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 154 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.063832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 154 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 154 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 154 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 154 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 154 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 154 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 154 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 154 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 156 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.045, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 156 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 156 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 156 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.063832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 156 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 156 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 156 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 156 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 156 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 156 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 156 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 156 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 157 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 157 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 157 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 157 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.003709143, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 157 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 157 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 157 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 157 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 157 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 157 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 157 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 157 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 159 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 159 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 159 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 159 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.096909451, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 159 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 159 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 159 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 159 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 159 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 159 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 159 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 159 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 160 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.009, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 160 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 160 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 160 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.063832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 160 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 160 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 160 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 160 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 160 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 160 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 160 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 160 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 161 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 161 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 161 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 161 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.050301387, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 161 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 161 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 161 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 161 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 161 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 161 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 161 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 161 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 162 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.0045, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 162 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 162 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 162 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.063832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 162 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 162 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 162 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 162 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 162 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 162 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 162 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 162 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 164 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 164 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 164 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 164 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.063832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 164 | variable at bound | variable = Distillation\_column\_P\_top, value = 229.97, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 164 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 164 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 164 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 164 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 164 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 164 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 164 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 165 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 165 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 165 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 165 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.749274769, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 165 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 165 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 165 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 165 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 165 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 165 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 165 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 165 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 167 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 167 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 167 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 167 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.263832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 167 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 167 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 167 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 167 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 167 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 167 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 167 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 167 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 168 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 168 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 168 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 168 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.005017125, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 168 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 168 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 168 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 168 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 168 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 168 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 168 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 168 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 169 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 169 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 169 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 169 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.063832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 169 | variable at bound | variable = Distillation\_column\_P\_top, value = 229.97, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 169 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 169 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 169 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 169 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 169 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 169 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 169 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 170 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 170 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 170 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 170 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.043832241, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 170 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 170 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 170 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 170 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 170 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 170 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 170 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 170 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 171 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 171 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 171 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 171 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.077791844, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 171 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 171 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 171 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 171 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 171 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 171 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 171 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 171 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 172 | variable at bound | variable = Feed\_cooler\_T\_out, value = 40.0836334105, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 172 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 172 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 172 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 172 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 172 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 172 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 172 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 172 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 172 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 172 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 172 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 176 | variable at bound | variable = Feed\_cooler\_T\_out, value = 38.2836334105, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 176 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 176 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 176 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 176 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 176 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 176 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 176 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 176 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 176 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 176 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 176 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 181 | variable at bound | variable = Feed\_cooler\_T\_out, value = 38.1936334105, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 181 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 181 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 181 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 181 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 181 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 181 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 181 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 181 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 181 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 181 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 181 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 182 | variable at bound | variable = Feed\_cooler\_T\_out, value = 39.2736334105, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 182 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 182 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 182 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 182 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 182 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 182 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 182 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 182 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 182 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 182 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 182 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 184 | variable at bound | variable = Feed\_cooler\_T\_out, value = 39.1836334105, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 184 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 184 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 184 | variable at bound | variable = Feed\_heater\_T\_out, value = 109.98, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 184 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 184 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 184 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 184 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 184 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 184 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 184 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 184 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 186 | variable at bound | variable = Feed\_cooler\_T\_out, value = 39.1746334105, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | inside bounds |
| 186 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 186 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 186 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 186 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 186 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 186 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 186 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 186 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 186 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 186 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 186 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 189 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 189 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 189 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 189 | variable at bound | variable = Feed\_heater\_T\_out, value = 93.122980733, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 189 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 189 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 189 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 189 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 189 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 189 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 189 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 189 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 190 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 190 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 190 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 190 | variable at bound | variable = Feed\_heater\_T\_out, value = 96.9592647989, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 190 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 190 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 190 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 190 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 190 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 190 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 190 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 190 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 192 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 192 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 192 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 192 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 192 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 192 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 192 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 192 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 192 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 192 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 192 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 192 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 193 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 193 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 193 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 193 | variable at bound | variable = Feed\_heater\_T\_out, value = 90, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 193 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 193 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 193 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 193 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 193 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 193 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 193 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 193 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 196 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 196 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 196 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 196 | variable at bound | variable = Feed\_heater\_T\_out, value = 109.550409829, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 196 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 196 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 196 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 196 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 196 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 196 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 196 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 196 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 198 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 198 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 198 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 198 | variable at bound | variable = Feed\_heater\_T\_out, value = 109.214193302, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 198 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 198 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 198 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 198 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 198 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 198 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 198 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 198 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 200 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 200 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 200 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 200 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.882967892, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 200 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 200 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 200 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 200 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 200 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 200 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 200 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 200 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 204 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 204 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 204 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 204 | variable at bound | variable = Feed\_heater\_T\_out, value = 106.870733177, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 204 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 204 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 204 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 204 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 204 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 204 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 204 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 204 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 205 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 205 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 205 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 205 | variable at bound | variable = Feed\_heater\_T\_out, value = 106.790885586, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 205 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 205 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 205 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 205 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 205 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 205 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 205 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 205 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 206 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 206 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 206 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 206 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.171171323, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 206 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 206 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 206 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 206 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 206 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 206 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 206 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 206 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 207 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 207 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 207 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 207 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.239557535, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 207 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 207 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 207 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 207 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 207 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 207 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 207 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 207 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 208 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 208 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 208 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 208 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.700147476, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 208 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 208 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 208 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 208 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 208 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 208 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 208 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 208 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 209 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 209 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 209 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 209 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.726269118, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 209 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 209 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 209 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 209 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 209 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 209 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 209 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 209 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 210 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 210 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 210 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 210 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.04152487, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 210 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 210 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 210 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 210 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 210 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 210 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 210 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 210 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 211 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 211 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 211 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 211 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.847852769, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 211 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 211 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 211 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 211 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 211 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 211 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 211 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 211 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 218 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 218 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 218 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 218 | variable at bound | variable = Feed\_heater\_T\_out, value = 91.4096119761, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 218 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 218 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 218 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 218 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 218 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 218 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 218 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 218 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 220 | variable at bound | variable = Feed\_cooler\_T\_out, value = 43, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 220 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 220 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 220 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 220 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 220 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 220 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 220 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 220 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 220 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 220 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 220 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 221 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 221 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 221 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 221 | variable at bound | variable = Feed\_heater\_T\_out, value = 98.9441377799, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 221 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 221 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 221 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 221 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 221 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 221 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 221 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 221 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 222 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 222 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 222 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 222 | variable at bound | variable = Feed\_heater\_T\_out, value = 107.538322715, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 222 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 222 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 222 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 222 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 222 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 222 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 222 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 222 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 223 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 223 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 223 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 223 | variable at bound | variable = Feed\_heater\_T\_out, value = 101.612567156, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 223 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 223 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 223 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 223 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 223 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 223 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 223 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 223 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 224 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 224 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 224 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 224 | variable at bound | variable = Feed\_heater\_T\_out, value = 107.088510835, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 224 | variable at bound | variable = Distillation\_column\_P\_top, value = 229.980625971, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 224 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 224 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 224 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 224 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 224 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 224 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 224 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 225 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 225 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 225 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 225 | variable at bound | variable = Feed\_heater\_T\_out, value = 106.668796705, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 225 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 225 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 225 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 225 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 225 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 225 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 225 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 225 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 226 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 226 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 226 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 226 | variable at bound | variable = Feed\_heater\_T\_out, value = 106.043366543, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 226 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 226 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 226 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 226 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 226 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 226 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 226 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 226 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 227 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 227 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 227 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 227 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.392606295, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 227 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 227 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 227 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 227 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 227 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 227 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 227 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 227 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 228 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 228 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 228 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 228 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.565750678, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 228 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 228 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 228 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 228 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 228 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 228 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 228 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 228 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 229 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 229 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 229 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 229 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.598090404, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 229 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 229 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 229 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 229 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 229 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 229 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 229 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 229 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 230 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 230 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 230 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 230 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.9817461, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 230 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 230 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 230 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 230 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 230 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 230 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 230 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 230 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 231 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 231 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 231 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 231 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.985605277, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 231 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 231 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 231 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 231 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 231 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 231 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 231 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 231 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 232 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 232 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 232 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 232 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.802344488, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 232 | variable at bound | variable = Distillation\_column\_P\_top, value = 229.995063528, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 232 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 232 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 232 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 232 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 232 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 232 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 232 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 233 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 233 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 233 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 233 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.032754651, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 233 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 233 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 233 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 233 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 233 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 233 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 233 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 233 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 237 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 237 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 237 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 237 | variable at bound | variable = Feed\_heater\_T\_out, value = 90.860343347, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 237 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 237 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 237 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 237 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 237 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 237 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 237 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 237 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 238 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 238 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 238 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 238 | variable at bound | variable = Feed\_heater\_T\_out, value = 107.790711626, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 238 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 238 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 238 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 238 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 238 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 238 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 238 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 238 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 239 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 239 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 239 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 239 | variable at bound | variable = Feed\_heater\_T\_out, value = 107.364444175, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 239 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 239 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 239 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 239 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 239 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 239 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 239 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 239 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 240 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 240 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 240 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 240 | variable at bound | variable = Feed\_heater\_T\_out, value = 106.756445351, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 240 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 240 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 240 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 240 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 240 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 240 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 240 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 240 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 241 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 241 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 241 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 241 | variable at bound | variable = Feed\_heater\_T\_out, value = 106.210762336, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 241 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 241 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 241 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 241 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 241 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 241 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 241 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 241 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 242 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 242 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 242 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 242 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.40784952, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 242 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 242 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 242 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 242 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 242 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 242 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 242 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 242 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 243 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 243 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 243 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 243 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.655784029, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 243 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 243 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 243 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 243 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 243 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 243 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 243 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 243 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 244 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 244 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 244 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 244 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.28021179, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 244 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 244 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 244 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 244 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 244 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 244 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 244 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 244 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 245 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 245 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 245 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 245 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.519345739, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 245 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 245 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 245 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 245 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 245 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 245 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 245 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 245 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 246 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 246 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 246 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 246 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.874126219, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 246 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 246 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 246 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 246 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 246 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 246 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 246 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 246 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 247 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 247 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 247 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 247 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.863500156, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 247 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 247 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 247 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 247 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 247 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 247 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 247 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 247 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 248 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 248 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 248 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 248 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.125952546, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 248 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 248 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 248 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 248 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 248 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 248 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 248 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 248 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 249 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 249 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 249 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 249 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.908507272, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 249 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 249 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 249 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 249 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 249 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 249 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 249 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 249 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 253 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 253 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 253 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 253 | variable at bound | variable = Feed\_heater\_T\_out, value = 108.540179363, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 253 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 253 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 253 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 253 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 253 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 253 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 253 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 253 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 254 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 254 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 254 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 254 | variable at bound | variable = Feed\_heater\_T\_out, value = 108.30064966, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 254 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 254 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 254 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 254 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 254 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 254 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 254 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 254 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 255 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 255 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 255 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 255 | variable at bound | variable = Feed\_heater\_T\_out, value = 100.995665714, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 255 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 255 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 255 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 255 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 255 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 255 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 255 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 255 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 256 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 256 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 256 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 256 | variable at bound | variable = Feed\_heater\_T\_out, value = 107.307122017, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 256 | variable at bound | variable = Distillation\_column\_P\_top, value = 229.991711674, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 256 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 256 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 256 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 256 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 256 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 256 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 256 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 257 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 257 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 257 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 257 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.256180712, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 257 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 257 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 257 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 257 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 257 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 257 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 257 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 257 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 258 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 258 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 258 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 258 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.169935285, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 258 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 258 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 258 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 258 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 258 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 258 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 258 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 258 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 259 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 259 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 259 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 259 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.937765925, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 259 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 259 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 259 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 259 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 259 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 259 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 259 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 259 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 260 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 260 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 260 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 260 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.539059922, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 260 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 260 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 260 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 260 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 260 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 260 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 260 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 260 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 261 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 43 | A 34 °C outlet leaves a 7 K approach with 27 °C supply water, while 43 °C tests the effect of less feed condensation. Colder operation can require more cooler area but leave less vapor to compress and recover more liquid, potentially reducing power cost and emissions per tonne of product. | default:UT-05 | at bound |
| 261 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps both overhead branches flowing and the same branch dominant. Hold the base split because no branch delivery requirement or competing benefit from rerouting gas is specified. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 261 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | The ±10% interval is local to the base discharge pressure; a per-stage ratio cannot set an absolute pressure without suction pressure and stage count. Hold the base value because raising pressure costs power and no benefit at the off-sheet destination is specified. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 261 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.069304064, unit = C, bounds = 90, 110 | The 90–110 °C interval tests shifting duty between the heater and reboiler while leaving an 11 K approach at the upper end if 121 °C steam is available. More preheat can require more heater area but reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 261 | variable at bound | variable = Distillation\_column\_P\_top, value = 230, unit = kPa, bounds = 170, 230 | Use 170–230 kPa around the base because the overhead composition needed to translate a condensing temperature into pressure is not given. Lower pressure can require a larger column diameter for the vapor traffic but may lower the bottoms temperature enough to use cheaper steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 261 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 3, unit = -, bounds = 2.6, 3.4 | Use a local interval of 2.6–3.4 because the minimum reflux ratio is unknown. With stage count fixed, more reflux raises internal traffic and utility duty, and no stated purity or recovery target rewards the additional separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 261 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 40 | The 34–40 °C interval stays near the base product temperature; its cold end allows a 7 K approach with 27 °C supply water. Hold the base outlet because further product cooling requires duty and area without a stated delivery benefit. | default:UT-05 | inside bounds |
| 261 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 261 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 261 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 261 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 261 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |

## Verified carbon and operating-cost breakdowns

Flow rates are those of the verified, production-scaled E2 calculation. Process CO₂ is the flowsheet contribution. The purge figure is conditional complete-oxidation potential and is excluded from the nominal scope 1 + 2 objective.

| Subject | Scope 1 fired (kg CO₂e/h) | Scope 1 steam (kg CO₂e/h) | Scope 2 electricity (kg CO₂e/h) | Process CO₂ (kg/h) | Conditional purge-combustion potential (kg CO₂/h) | Nominal CO₂e (kg/t product) | Annual CO₂e (t/y) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | 0 | 1075.6333762 | 2792.71530011 | 0 | unavailable | 471.17523463 | 30946.7894105 |
| 105 | 0 | 1076.21717055 | 2790.7565901 | 0 | unavailable | 471.007766218 | 30935.7900852 |
| 106 | 0 | 1072.1602039 | 2805.54347978 | 0 | unavailable | 472.314699596 | 31021.6294695 |
| 107 | 0 | 1068.08979938 | 2823.19590607 | 0 | unavailable | 473.969026243 | 31130.2856437 |
| 108 | 0 | 1067.21360015 | 2827.34618245 | 0 | unavailable | 474.367817613 | 31156.4782608 |
| 112 | 0 | 1067.08117326 | 2827.99633652 | 0 | unavailable | 474.43087817 | 31160.6200782 |
| 113 | 0 | 1066.73373529 | 2829.71920311 | 0 | unavailable | 474.598409062 | 31171.6235072 |
| 114 | 0 | 1067.21861285 | 2827.32151667 | 0 | unavailable | 474.365423816 | 31156.3210362 |
| 115 | 0 | 1066.95801721 | 2828.60419908 | 0 | unavailable | 474.489916722 | 31164.4977303 |
| 119 | 0 | 1067.02701012 | 2828.26328904 | 0 | unavailable | 474.456796487 | 31162.3223932 |
| 123 | 0 | 1080.52109868 | 2777.8235119 | 0 | unavailable | 469.956712616 | 30866.7568846 |
| 125 | 0 | 1080.52156792 | 2777.82916908 | 0 | unavailable | 469.957458831 | 30866.805896 |
| 127 | 0 | 1080.52204364 | 2777.83491421 | 0 | unavailable | 469.958216547 | 30866.8556628 |
| 128 | 0 | 1080.52141385 | 2777.82731047 | 0 | unavailable | 469.95721368 | 30866.7897945 |
| 129 | 0 | 1080.52110775 | 2777.82362117 | 0 | unavailable | 469.95672703 | 30866.7578313 |
| 131 | 0 | 1080.52132322 | 2777.82621777 | 0 | unavailable | 469.957069548 | 30866.7803279 |
| 132 | 0 | 1080.32022763 | 2778.3727125 | 0 | unavailable | 469.999140089 | 30869.543521 |
| 133 | 0 | 1080.52145499 | 2777.82780661 | 0 | unavailable | 469.957279122 | 30866.7940928 |
| 134 | 0 | 1080.38037925 | 2778.20974047 | 0 | unavailable | 469.986616288 | 30868.7209578 |
| 135 | 0 | 1080.52138052 | 2777.82690852 | 0 | unavailable | 469.957160663 | 30866.7863123 |
| 138 | 0 | 1080.52141 | 2777.82726409 | 0 | unavailable | 469.957207562 | 30866.7893927 |
| 139 | 0 | 1080.49062488 | 2777.91043348 | 0 | unavailable | 469.963588107 | 30867.2084669 |
| 140 | 0 | 1080.52142561 | 2777.8274523 | 0 | unavailable | 469.957232388 | 30866.7910233 |
| 143 | 0 | 1080.52188743 | 2777.83302664 | 0 | unavailable | 469.95796761 | 30866.8393126 |
| 146 | 0 | 1080.52094668 | 2777.82168163 | 0 | unavailable | 469.956471171 | 30866.7410265 |
| 149 | 0 | 1080.52135596 | 2777.82661249 | 0 | unavailable | 469.957121615 | 30866.7837476 |
| 151 | 0 | 1080.52153163 | 2777.82873125 | 0 | unavailable | 469.957401082 | 30866.8021031 |
| 153 | 0 | 1080.52144357 | 2777.82766895 | 0 | unavailable | 469.957260965 | 30866.7929002 |
| 154 | 0 | 1080.37302653 | 2778.22953451 | 0 | unavailable | 469.988131674 | 30868.8204883 |
| 156 | 0 | 1080.44720559 | 2778.02809065 | 0 | unavailable | 469.97263048 | 30867.8023699 |
| 157 | 0 | 1080.52139971 | 2777.82713999 | 0 | unavailable | 469.957191194 | 30866.7883176 |
| 159 | 0 | 1080.52142163 | 2777.82740429 | 0 | unavailable | 469.957226056 | 30866.7906073 |
| 160 | 0 | 1080.50656961 | 2777.86741279 | 0 | unavailable | 469.960290183 | 30866.9918592 |
| 161 | 0 | 1080.52141066 | 2777.82727209 | 0 | unavailable | 469.957208619 | 30866.7894621 |
| 162 | 0 | 1080.5139916 | 2777.84735836 | 0 | unavailable | 469.958751518 | 30866.8907997 |
| 164 | 0 | 1080.60748936 | 2778.08220899 | 0 | unavailable | 469.998745232 | 30869.5175868 |
| 165 | 0 | 1080.52133995 | 2777.82641943 | 0 | unavailable | 469.957096149 | 30866.782075 |
| 167 | 0 | 1080.52146091 | 2777.82787812 | 0 | unavailable | 469.957288555 | 30866.7947123 |
| 168 | 0 | 1080.52140002 | 2777.8271437 | 0 | unavailable | 469.957191683 | 30866.7883498 |
| 169 | 0 | 1080.60748936 | 2778.08220899 | 0 | unavailable | 469.998745232 | 30869.5175868 |
| 170 | 0 | 1080.52140914 | 2777.82725375 | 0 | unavailable | 469.957206199 | 30866.7893032 |
| 171 | 0 | 1080.52141713 | 2777.82735006 | 0 | unavailable | 469.957218903 | 30866.7901375 |
| 172 | 0 | 1070.7394028 | 2811.35943896 | 0 | unavailable | 472.850041627 | 31056.7907341 |
| 176 | 0 | 1073.57619674 | 2800.04346746 | 0 | unavailable | 471.817255079 | 30988.9573136 |
| 181 | 0 | 1073.71976567 | 2799.5099017 | 0 | unavailable | 471.769752421 | 30985.837339 |
| 182 | 0 | 1072.01768557 | 2806.1108645 | 0 | unavailable | 472.36644946 | 31025.0284006 |
| 184 | 0 | 1072.1602091 | 2805.54341628 | 0 | unavailable | 472.314692495 | 31021.6290031 |
| 186 | 0 | 1072.17445985 | 2805.4869094 | 0 | unavailable | 472.309545585 | 31021.290954 |
| 189 | 0 | 1080.51665321 | 2777.79842304 | 0 | unavailable | 469.953115256 | 30866.52061 |
| 190 | 0 | 1080.51762831 | 2777.80856425 | 0 | unavailable | 469.954469252 | 30866.6095405 |
| 192 | 0 | 1080.52283886 | 2777.84453907 | 0 | unavailable | 469.959485741 | 30866.9390235 |
| 193 | 0 | 1080.51825655 | 2777.78947974 | 0 | unavailable | 469.952221229 | 30866.4618903 |
| 196 | 0 | 1080.52272886 | 2777.84320615 | 0 | unavailable | 469.959309989 | 30866.9274801 |
| 198 | 0 | 1080.52264683 | 2777.84221242 | 0 | unavailable | 469.959178958 | 30866.9188739 |
| 200 | 0 | 1080.52160703 | 2777.82964096 | 0 | unavailable | 469.95752107 | 30866.8099839 |
| 204 | 0 | 1080.52208036 | 2777.83535799 | 0 | unavailable | 469.958275073 | 30866.8595068 |
| 205 | 0 | 1080.52206122 | 2777.83512664 | 0 | unavailable | 469.958244562 | 30866.8575029 |
| 206 | 0 | 1080.52167526 | 2777.83046443 | 0 | unavailable | 469.957629681 | 30866.8171175 |
| 207 | 0 | 1080.52169146 | 2777.83066009 | 0 | unavailable | 469.957655488 | 30866.8188124 |
| 208 | 0 | 1080.52156382 | 2777.82911955 | 0 | unavailable | 469.957452298 | 30866.805467 |
| 209 | 0 | 1080.52156999 | 2777.829194 | 0 | unavailable | 469.957462118 | 30866.8061119 |
| 210 | 0 | 1080.52164455 | 2777.83009377 | 0 | unavailable | 469.957580794 | 30866.8139065 |
| 211 | 0 | 1080.52159872 | 2777.82954075 | 0 | unavailable | 469.957507854 | 30866.8091158 |
| 218 | 0 | 1080.51856013 | 2777.79309412 | 0 | unavailable | 469.952698447 | 30866.493234 |
| 220 | 0 | 1066.1872627 | 2832.47784908 | 0 | unavailable | 474.867857707 | 31189.3208942 |
| 221 | 0 | 1080.54086635 | 2777.80819575 | 0 | unavailable | 469.957254824 | 30866.7924968 |
| 222 | 0 | 1080.52224079 | 2777.83729791 | 0 | unavailable | 469.958530901 | 30866.8763095 |
| 223 | 0 | 1080.52084215 | 2777.82042346 | 0 | unavailable | 469.95630519 | 30866.7301249 |
| 224 | 0 | 1080.57770586 | 2778.00056348 | 0 | unavailable | 469.985172879 | 30868.6261547 |
| 225 | 0 | 1080.52203197 | 2777.83477317 | 0 | unavailable | 469.958197947 | 30866.8544412 |
| 226 | 0 | 1080.52188255 | 2777.8329677 | 0 | unavailable | 469.957959836 | 30866.838802 |
| 227 | 0 | 1080.52172777 | 2777.83109837 | 0 | unavailable | 469.957713293 | 30866.8226091 |
| 228 | 0 | 1080.52176888 | 2777.83159481 | 0 | unavailable | 469.957778769 | 30866.8269095 |
| 229 | 0 | 1080.52177656 | 2777.83168761 | 0 | unavailable | 469.957791008 | 30866.8277134 |
| 230 | 0 | 1080.5216304 | 2777.82992299 | 0 | unavailable | 469.957558268 | 30866.8124271 |
| 231 | 0 | 1080.52163131 | 2777.82993401 | 0 | unavailable | 469.957559722 | 30866.8125226 |
| 232 | 0 | 1080.53574264 | 2777.87133061 | 0 | unavailable | 469.964320737 | 30867.256586 |
| 233 | 0 | 1080.52164247 | 2777.83006871 | 0 | unavailable | 469.957577488 | 30866.8136894 |
| 237 | 0 | 1080.51844151 | 2777.79168126 | 0 | unavailable | 469.952511909 | 30866.4809822 |
| 238 | 0 | 1080.52230163 | 2777.83803394 | 0 | unavailable | 469.958627962 | 30866.8826846 |
| 239 | 0 | 1080.52219893 | 2777.83679167 | 0 | unavailable | 469.958464141 | 30866.8719248 |
| 240 | 0 | 1080.52205297 | 2777.8350269 | 0 | unavailable | 469.958231408 | 30866.8566389 |
| 241 | 0 | 1080.52192248 | 2777.83345008 | 0 | unavailable | 469.958023454 | 30866.8429805 |
| 242 | 0 | 1080.52173138 | 2777.83114205 | 0 | unavailable | 469.957719053 | 30866.8229874 |
| 243 | 0 | 1080.52179028 | 2777.83185322 | 0 | unavailable | 469.95781285 | 30866.829148 |
| 244 | 0 | 1080.5217011 | 2777.83077646 | 0 | unavailable | 469.957670836 | 30866.8198205 |
| 245 | 0 | 1080.52175786 | 2777.83146169 | 0 | unavailable | 469.957761212 | 30866.8257564 |
| 246 | 0 | 1080.52136926 | 2777.82677284 | 0 | unavailable | 469.957142764 | 30866.7851368 |
| 247 | 0 | 1080.52160243 | 2777.8295854 | 0 | unavailable | 469.957513743 | 30866.8095026 |
| 248 | 0 | 1080.52166454 | 2777.8303351 | 0 | unavailable | 469.957612625 | 30866.8159972 |
| 249 | 0 | 1080.52137734 | 2777.82687021 | 0 | unavailable | 469.957155609 | 30866.7859804 |
| 253 | 0 | 1080.52248295 | 2777.84022813 | 0 | unavailable | 469.958917306 | 30866.9016887 |
| 254 | 0 | 1080.5224249 | 2777.83952547 | 0 | unavailable | 469.95882465 | 30866.895603 |
| 255 | 0 | 1080.51868059 | 2777.81955484 | 0 | unavailable | 469.955936106 | 30866.7058835 |
| 256 | 0 | 1080.54595304 | 2777.90701304 | 0 | unavailable | 469.969910607 | 30867.6237287 |
| 257 | 0 | 1080.52122443 | 2777.82502699 | 0 | unavailable | 469.956912475 | 30866.7700114 |
| 258 | 0 | 1080.52120427 | 2777.82478398 | 0 | unavailable | 469.95688042 | 30866.767906 |
| 259 | 0 | 1080.52115004 | 2777.82413062 | 0 | unavailable | 469.956794234 | 30866.7622453 |
| 260 | 0 | 1080.52176254 | 2777.83151824 | 0 | unavailable | 469.95776867 | 30866.8262462 |
| 261 | 0 | 1080.52165112 | 2777.83017316 | 0 | unavailable | 469.957591265 | 30866.8145943 |

E2 subtracts fuel and by-product credits from utility and feed costs. OpEx can therefore be negative when the credited value exceeds those costs. A missing breakdown leaves that explanation unconfirmed for the affected subject.

| Subject | Utility total (MUSD/y) | Feed total (MUSD/y) | Credits (MUSD/y) | Utility + feed − credits (MUSD/y) | Verified OpEx (MUSD/y) |
| --- | --- | --- | --- | --- | --- |
| 2 | 4.40838301874 | 0 | 0 | 4.40838301874 | 4.40838301874 |
| 105 | 4.40738947515 | 0 | 0 | 4.40738947515 | 4.40738947515 |
| 106 | 4.41513048751 | 0 | 0 | 4.41513048751 | 4.41513048751 |
| 107 | 4.42489329011 | 0 | 0 | 4.42489329011 | 4.42489329011 |
| 108 | 4.42724132558 | 0 | 0 | 4.42724132558 | 4.42724132558 |
| 112 | 4.42761274114 | 0 | 0 | 4.42761274114 | 4.42761274114 |
| 113 | 4.42859932385 | 0 | 0 | 4.42859932385 | 4.42859932385 |
| 114 | 4.4272272277 | 0 | 0 | 4.4272272277 | 4.4272272277 |
| 115 | 4.42796044104 | 0 | 0 | 4.42796044104 | 4.42796044104 |
| 119 | 4.42776538724 | 0 | 0 | 4.42776538724 | 4.42776538724 |
| 123 | 4.40113567544 | 0 | 0 | 4.40113567544 | 4.40113567544 |
| 125 | 4.4011399924 | 0 | 0 | 4.4011399924 | 4.4011399924 |
| 127 | 4.40114437577 | 0 | 0 | 4.40114437577 | 4.40114437577 |
| 128 | 4.40113857418 | 0 | 0 | 4.40113857418 | 4.40113857418 |
| 129 | 4.40113575883 | 0 | 0 | 4.40113575883 | 4.40113575883 |
| 131 | 4.40113774036 | 0 | 0 | 4.40113774036 | 4.40113774036 |
| 132 | 4.40138886767 | 0 | 0 | 4.40138886767 | 4.40138886767 |
| 133 | 4.40113895277 | 0 | 0 | 4.40113895277 | 4.40113895277 |
| 134 | 4.40131409859 | 0 | 0 | 4.40131409859 | 4.40131409859 |
| 135 | 4.40113826747 | 0 | 0 | 4.40113826747 | 4.40113826747 |
| 138 | 4.40113853879 | 0 | 0 | 4.40113853879 | 4.40113853879 |
| 139 | 4.40117663412 | 0 | 0 | 4.40117663412 | 4.40117663412 |
| 140 | 4.40113868241 | 0 | 0 | 4.40113868241 | 4.40113868241 |
| 143 | 4.40114293568 | 0 | 0 | 4.40114293568 | 4.40114293568 |
| 146 | 4.40113427861 | 0 | 0 | 4.40113427861 | 4.40113427861 |
| 149 | 4.40113804157 | 0 | 0 | 4.40113804157 | 4.40113804157 |
| 151 | 4.40113965832 | 0 | 0 | 4.40113965832 | 4.40113965832 |
| 153 | 4.40113884773 | 0 | 0 | 4.40113884773 | 4.40113884773 |
| 154 | 4.40132314883 | 0 | 0 | 4.40132314883 | 4.40132314883 |
| 156 | 4.40123061495 | 0 | 0 | 4.40123061495 | 4.40123061495 |
| 157 | 4.40113844409 | 0 | 0 | 4.40113844409 | 4.40113844409 |
| 159 | 4.40113864577 | 0 | 0 | 4.40113864577 | 4.40113864577 |
| 160 | 4.40115694223 | 0 | 0 | 4.40115694223 | 4.40115694223 |
| 161 | 4.4011385449 | 0 | 0 | 4.4011385449 | 4.4011385449 |
| 162 | 4.4011477558 | 0 | 0 | 4.4011477558 | 4.4011477558 |
| 164 | 4.40140280258 | 0 | 0 | 4.40140280258 | 4.40140280258 |
| 165 | 4.40113789424 | 0 | 0 | 4.40113789424 | 4.40113789424 |
| 167 | 4.40113900734 | 0 | 0 | 4.40113900734 | 4.40113900734 |
| 168 | 4.40113844693 | 0 | 0 | 4.40113844693 | 4.40113844693 |
| 169 | 4.40140280258 | 0 | 0 | 4.40140280258 | 4.40140280258 |
| 170 | 4.4011385309 | 0 | 0 | 4.4011385309 | 4.4011385309 |
| 171 | 4.40113860439 | 0 | 0 | 4.40113860439 | 4.40113860439 |
| 172 | 4.41829301835 | 0 | 0 | 4.41829301835 | 4.41829301835 |
| 176 | 4.41218660211 | 0 | 0 | 4.41218660211 | 4.41218660211 |
| 181 | 4.41190543572 | 0 | 0 | 4.41190543572 | 4.41190543572 |
| 182 | 4.41543636061 | 0 | 0 | 4.41543636061 | 4.41543636061 |
| 184 | 4.41513044848 | 0 | 0 | 4.41513044848 | 4.41513044848 |
| 186 | 4.41510002182 | 0 | 0 | 4.41510002182 | 4.41510002182 |
| 189 | 4.40111446681 | 0 | 0 | 4.40111446681 | 4.40111446681 |
| 190 | 4.40112232505 | 0 | 0 | 4.40112232505 | 4.40112232505 |
| 192 | 4.40115171774 | 0 | 0 | 4.40115171774 | 4.40115171774 |
| 193 | 4.40110968897 | 0 | 0 | 4.40110968897 | 4.40110968897 |
| 196 | 4.40115070108 | 0 | 0 | 4.40115070108 | 4.40115070108 |
| 198 | 4.40114994311 | 0 | 0 | 4.40114994311 | 4.40114994311 |
| 200 | 4.40114035246 | 0 | 0 | 4.40114035246 | 4.40114035246 |
| 204 | 4.40114471433 | 0 | 0 | 4.40114471433 | 4.40114471433 |
| 205 | 4.40114453783 | 0 | 0 | 4.40114453783 | 4.40114453783 |
| 206 | 4.40114098077 | 0 | 0 | 4.40114098077 | 4.40114098077 |
| 207 | 4.40114113006 | 0 | 0 | 4.40114113006 | 4.40114113006 |
| 208 | 4.40113995461 | 0 | 0 | 4.40113995461 | 4.40113995461 |
| 209 | 4.40114001142 | 0 | 0 | 4.40114001142 | 4.40114001142 |
| 210 | 4.40114069796 | 0 | 0 | 4.40114069796 | 4.40114069796 |
| 211 | 4.401140276 | 0 | 0 | 4.401140276 | 4.401140276 |
| 218 | 4.40111245037 | 0 | 0 | 4.40111245037 | 4.40111245037 |
| 220 | 4.43018558704 | 0 | 0 | 4.43018558704 | 4.43018558704 |
| 221 | 4.40114189115 | 0 | 0 | 4.40114189115 | 4.40114189115 |
| 222 | 4.40114619425 | 0 | 0 | 4.40114619425 | 4.40114619425 |
| 223 | 4.40113331837 | 0 | 0 | 4.40113331837 | 4.40113331837 |
| 224 | 4.40131579262 | 0 | 0 | 4.40131579262 | 4.40131579262 |
| 225 | 4.40114426817 | 0 | 0 | 4.40114426817 | 4.40114426817 |
| 226 | 4.40114289071 | 0 | 0 | 4.40114289071 | 4.40114289071 |
| 227 | 4.40114146447 | 0 | 0 | 4.40114146447 | 4.40114146447 |
| 228 | 4.40114184325 | 0 | 0 | 4.40114184325 | 4.40114184325 |
| 229 | 4.40114191405 | 0 | 0 | 4.40114191405 | 4.40114191405 |
| 230 | 4.40114056765 | 0 | 0 | 4.40114056765 | 4.40114056765 |
| 231 | 4.40114057606 | 0 | 0 | 4.40114057606 | 4.40114057606 |
| 232 | 4.40118362983 | 0 | 0 | 4.40118362983 | 4.40118362983 |
| 233 | 4.40114067884 | 0 | 0 | 4.40114067884 | 4.40114067884 |
| 237 | 4.40111137098 | 0 | 0 | 4.40111137098 | 4.40111137098 |
| 238 | 4.40114675574 | 0 | 0 | 4.40114675574 | 4.40114675574 |
| 239 | 4.40114580806 | 0 | 0 | 4.40114580806 | 4.40114580806 |
| 240 | 4.40114446174 | 0 | 0 | 4.40114446174 | 4.40114446174 |
| 241 | 4.40114325874 | 0 | 0 | 4.40114325874 | 4.40114325874 |
| 242 | 4.40114149779 | 0 | 0 | 4.40114149779 | 4.40114149779 |
| 243 | 4.40114204041 | 0 | 0 | 4.40114204041 | 4.40114204041 |
| 244 | 4.40114121885 | 0 | 0 | 4.40114121885 | 4.40114121885 |
| 245 | 4.40114174168 | 0 | 0 | 4.40114174168 | 4.40114174168 |
| 246 | 4.40113816392 | 0 | 0 | 4.40113816392 | 4.40113816392 |
| 247 | 4.40114031007 | 0 | 0 | 4.40114031007 | 4.40114031007 |
| 248 | 4.4011408821 | 0 | 0 | 4.4011408821 | 4.4011408821 |
| 249 | 4.40113823823 | 0 | 0 | 4.40113823823 | 4.40113823823 |
| 253 | 4.40114842953 | 0 | 0 | 4.40114842953 | 4.40114842953 |
| 254 | 4.40114789353 | 0 | 0 | 4.40114789353 | 4.40114789353 |
| 255 | 4.40113083755 | 0 | 0 | 4.40113083755 | 4.40113083755 |
| 256 | 4.40121864397 | 0 | 0 | 4.40121864397 | 4.40121864397 |
| 257 | 4.40113683166 | 0 | 0 | 4.40113683166 | 4.40113683166 |
| 258 | 4.40113664622 | 0 | 0 | 4.40113664622 | 4.40113664622 |
| 259 | 4.40113614761 | 0 | 0 | 4.40113614761 | 4.40113614761 |
| 260 | 4.40114178482 | 0 | 0 | 4.40114178482 | 4.40114178482 |
| 261 | 4.40114075853 | 0 | 0 | 4.40114075853 | 4.40114075853 |

| Subject | Verified E2 cost term | Unit or stream | Recorded amount (MUSD/y) |
| --- | --- | --- | --- |
| 2 | Utility cost | C-101A/B | 0.183040216901 |
| 2 | Utility cost | E-102 | 1.67882414042 |
| 2 | Utility cost | E-103 | 0.156984056027 |
| 2 | Utility cost | E-105 | 0.0289482624238 |
| 2 | Utility cost | T-101/cond | 0.949512492208 |
| 2 | Utility cost | T-101/reb | 1.41107385077 |
| 2 | Feed cost | no entry recorded | unavailable |
| 2 | Fuel or by-product credit | no entry recorded | unavailable |
| 105 | Utility cost | C-101A/B | 0.182584173881 |
| 105 | Utility cost | E-102 | 1.67773930181 |
| 105 | Utility cost | E-103 | 0.15764125985 |
| 105 | Utility cost | E-105 | 0.0289482756033 |
| 105 | Utility cost | T-101/cond | 0.949538560769 |
| 105 | Utility cost | T-101/reb | 1.41093790324 |
| 105 | Feed cost | no entry recorded | unavailable |
| 105 | Fuel or by-product credit | no entry recorded | unavailable |
| 106 | Utility cost | C-101A/B | 0.185887243523 |
| 106 | Utility cost | E-102 | 1.68597667369 |
| 106 | Utility cost | E-103 | 0.15300628308 |
| 106 | Utility cost | E-105 | 0.0289481404394 |
| 106 | Utility cost | T-101/cond | 0.949362007886 |
| 106 | Utility cost | T-101/reb | 1.4119501389 |
| 106 | Feed cost | no entry recorded | unavailable |
| 106 | Fuel or by-product credit | no entry recorded | unavailable |
| 107 | Utility cost | C-101A/B | 0.189500569077 |
| 107 | Utility cost | E-102 | 1.69592260016 |
| 107 | Utility cost | E-103 | 0.148252737485 |
| 107 | Utility cost | E-105 | 0.0289480084955 |
| 107 | Utility cost | T-101/cond | 0.949201305162 |
| 107 | Utility cost | T-101/reb | 1.41306806973 |
| 107 | Feed cost | no entry recorded | unavailable |
| 107 | Fuel or by-product credit | no entry recorded | unavailable |
| 108 | Utility cost | C-101A/B | 0.190310406202 |
| 108 | Utility cost | E-102 | 1.69827446081 |
| 108 | Utility cost | E-103 | 0.147230555175 |
| 108 | Utility cost | E-105 | 0.0289480228127 |
| 108 | Utility cost | T-101/cond | 0.949170349644 |
| 108 | Utility cost | T-101/reb | 1.41330753094 |
| 108 | Feed cost | no entry recorded | unavailable |
| 108 | Fuel or by-product credit | no entry recorded | unavailable |
| 112 | Utility cost | C-101A/B | 0.190436202175 |
| 112 | Utility cost | E-102 | 1.69864325811 |
| 112 | Utility cost | E-103 | 0.147072875769 |
| 112 | Utility cost | E-105 | 0.0289480176204 |
| 112 | Utility cost | T-101/cond | 0.94916547948 |
| 112 | Utility cost | T-101/reb | 1.41334690798 |
| 112 | Feed cost | no entry recorded | unavailable |
| 112 | Fuel or by-product credit | no entry recorded | unavailable |
| 113 | Utility cost | C-101A/B | 0.190768099308 |
| 113 | Utility cost | E-102 | 1.6996210423 |
| 113 | Utility cost | E-103 | 0.146658538809 |
| 113 | Utility cost | E-105 | 0.0289480038192 |
| 113 | Utility cost | T-101/cond | 0.94915277968 |
| 113 | Utility cost | T-101/reb | 1.41345085994 |
| 113 | Feed cost | no entry recorded | unavailable |
| 113 | Fuel or by-product credit | no entry recorded | unavailable |
| 114 | Utility cost | C-101A/B | 0.190305640283 |
| 114 | Utility cost | E-102 | 1.69826046701 |
| 114 | Utility cost | E-103 | 0.147162817677 |
| 114 | Utility cost | E-105 | 0.0289480230061 |
| 114 | Utility cost | T-101/cond | 0.949170533252 |
| 114 | Utility cost | T-101/reb | 1.41337974647 |
| 114 | Feed cost | no entry recorded | unavailable |
| 114 | Fuel or by-product credit | no entry recorded | unavailable |
| 115 | Utility cost | C-101A/B | 0.190553542006 |
| 115 | Utility cost | E-102 | 1.69898815876 |
| 115 | Utility cost | E-103 | 0.146926112988 |
| 115 | Utility cost | E-105 | 0.028948012758 |
| 115 | Utility cost | T-101/cond | 0.949160964947 |
| 115 | Utility cost | T-101/reb | 1.41338364958 |
| 115 | Feed cost | no entry recorded | unavailable |
| 115 | Fuel or by-product credit | no entry recorded | unavailable |
| 119 | Utility cost | C-101A/B | 0.190487766507 |
| 119 | Utility cost | E-102 | 1.6987947156 |
| 119 | Utility cost | E-103 | 0.147008344748 |
| 119 | Utility cost | E-105 | 0.028948015486 |
| 119 | Utility cost | T-101/cond | 0.949163492322 |
| 119 | Utility cost | T-101/reb | 1.41336305258 |
| 119 | Feed cost | no entry recorded | unavailable |
| 119 | Fuel or by-product credit | no entry recorded | unavailable |
| 123 | Utility cost | C-101A/B | 0.179386500151 |
| 123 | Utility cost | E-102 | 1.67063975445 |
| 123 | Utility cost | E-103 | 0.145435823695 |
| 123 | Utility cost | E-105 | 0.0289483561792 |
| 123 | Utility cost | T-101/cond | 0.949739575597 |
| 123 | Utility cost | T-101/reb | 1.42698566536 |
| 123 | Feed cost | no entry recorded | unavailable |
| 123 | Fuel or by-product credit | no entry recorded | unavailable |
| 125 | Utility cost | C-101A/B | 0.179386871587 |
| 125 | Utility cost | E-102 | 1.67064320965 |
| 125 | Utility cost | E-103 | 0.15006787485 |
| 125 | Utility cost | E-105 | 0.0289483561194 |
| 125 | Utility cost | T-101/cond | 0.949739647122 |
| 125 | Utility cost | T-101/reb | 1.42235403307 |
| 125 | Feed cost | no entry recorded | unavailable |
| 125 | Fuel or by-product credit | no entry recorded | unavailable |
| 127 | Utility cost | C-101A/B | 0.179387248797 |
| 127 | Utility cost | E-102 | 1.67064671855 |
| 127 | Utility cost | E-103 | 0.154723319746 |
| 127 | Utility cost | E-105 | 0.0289483560628 |
| 127 | Utility cost | T-101/cond | 0.949739719785 |
| 127 | Utility cost | T-101/reb | 1.41769901282 |
| 127 | Feed cost | no entry recorded | unavailable |
| 127 | Fuel or by-product credit | no entry recorded | unavailable |
| 128 | Utility cost | C-101A/B | 0.179386749555 |
| 128 | Utility cost | E-102 | 1.67064207448 |
| 128 | Utility cost | E-103 | 0.148551337875 |
| 128 | Utility cost | E-105 | 0.0289483561386 |
| 128 | Utility cost | T-101/cond | 0.949739623621 |
| 128 | Utility cost | T-101/reb | 1.42387043251 |
| 128 | Feed cost | no entry recorded | unavailable |
| 128 | Fuel or by-product credit | no entry recorded | unavailable |
| 129 | Utility cost | C-101A/B | 0.179386507325 |
| 129 | Utility cost | E-102 | 1.67063982119 |
| 129 | Utility cost | E-103 | 0.145525746718 |
| 129 | Utility cost | E-105 | 0.028948356178 |
| 129 | Utility cost | T-101/cond | 0.949739576978 |
| 129 | Utility cost | T-101/reb | 1.42689575044 |
| 129 | Feed cost | no entry recorded | unavailable |
| 129 | Fuel or by-product credit | no entry recorded | unavailable |
| 131 | Utility cost | C-101A/B | 0.179386677812 |
| 131 | Utility cost | E-102 | 1.6706414071 |
| 131 | Utility cost | E-103 | 0.147657343606 |
| 131 | Utility cost | E-105 | 0.0289483561501 |
| 131 | Utility cost | T-101/cond | 0.949739609805 |
| 131 | Utility cost | T-101/reb | 1.42476434589 |
| 131 | Feed cost | no entry recorded | unavailable |
| 131 | Fuel or by-product credit | no entry recorded | unavailable |
| 132 | Utility cost | C-101A/B | 0.179529783006 |
| 132 | Utility cost | E-102 | 1.67093868408 |
| 132 | Utility cost | E-103 | 0.147906850362 |
| 132 | Utility cost | E-105 | 0.0289483530204 |
| 132 | Utility cost | T-101/cond | 0.949729864344 |
| 132 | Utility cost | T-101/reb | 1.42433533286 |
| 132 | Feed cost | no entry recorded | unavailable |
| 132 | Fuel or by-product credit | no entry recorded | unavailable |
| 133 | Utility cost | C-101A/B | 0.179386782131 |
| 133 | Utility cost | E-102 | 1.6706423775 |
| 133 | Utility cost | E-103 | 0.14895667015 |
| 133 | Utility cost | E-105 | 0.0289483561334 |
| 133 | Utility cost | T-101/cond | 0.949739629894 |
| 133 | Utility cost | T-101/reb | 1.42346513696 |
| 133 | Feed cost | no entry recorded | unavailable |
| 133 | Fuel or by-product credit | no entry recorded | unavailable |
| 134 | Utility cost | C-101A/B | 0.17948702358 |
| 134 | Utility cost | E-102 | 1.67085006056 |
| 134 | Utility cost | E-103 | 0.148540122239 |
| 134 | Utility cost | E-105 | 0.0289483539526 |
| 134 | Utility cost | T-101/cond | 0.949732783221 |
| 134 | Utility cost | T-101/reb | 1.42375575504 |
| 134 | Feed cost | no entry recorded | unavailable |
| 134 | Fuel or by-product credit | no entry recorded | unavailable |
| 135 | Utility cost | C-101A/B | 0.179386723165 |
| 135 | Utility cost | E-102 | 1.67064182898 |
| 135 | Utility cost | E-103 | 0.14822269489 |
| 135 | Utility cost | E-105 | 0.0289483561428 |
| 135 | Utility cost | T-101/cond | 0.949739618539 |
| 135 | Utility cost | T-101/reb | 1.42419904575 |
| 135 | Feed cost | no entry recorded | unavailable |
| 135 | Fuel or by-product credit | no entry recorded | unavailable |
| 138 | Utility cost | C-101A/B | 0.17938674651 |
| 138 | Utility cost | E-102 | 1.67064204615 |
| 138 | Utility cost | E-103 | 0.148513427822 |
| 138 | Utility cost | E-105 | 0.0289483561391 |
| 138 | Utility cost | T-101/cond | 0.949739623034 |
| 138 | Utility cost | T-101/reb | 1.42390833913 |
| 138 | Feed cost | no entry recorded | unavailable |
| 138 | Fuel or by-product credit | no entry recorded | unavailable |
| 139 | Utility cost | C-101A/B | 0.179408601592 |
| 139 | Utility cost | E-102 | 1.67068726186 |
| 139 | Utility cost | E-103 | 0.14845274272 |
| 139 | Utility cost | E-105 | 0.0289483556653 |
| 139 | Utility cost | T-101/cond | 0.949738127995 |
| 139 | Utility cost | T-101/reb | 1.42394154429 |
| 139 | Feed cost | no entry recorded | unavailable |
| 139 | Fuel or by-product credit | no entry recorded | unavailable |
| 140 | Utility cost | C-101A/B | 0.179386758868 |
| 140 | Utility cost | E-102 | 1.6706421611 |
| 140 | Utility cost | E-103 | 0.148667247437 |
| 140 | Utility cost | E-105 | 0.0289483561371 |
| 140 | Utility cost | T-101/cond | 0.949739625414 |
| 140 | Utility cost | T-101/reb | 1.42375453345 |
| 140 | Feed cost | no entry recorded | unavailable |
| 140 | Fuel or by-product credit | no entry recorded | unavailable |
| 143 | Utility cost | C-101A/B | 0.179387124864 |
| 143 | Utility cost | E-102 | 1.6706455657 |
| 143 | Utility cost | E-103 | 0.153199125084 |
| 143 | Utility cost | E-105 | 0.0289483560809 |
| 143 | Utility cost | T-101/cond | 0.949739695909 |
| 143 | Utility cost | T-101/reb | 1.41922306805 |
| 143 | Feed cost | no entry recorded | unavailable |
| 143 | Fuel or by-product credit | no entry recorded | unavailable |
| 146 | Utility cost | C-101A/B | 0.17938637998 |
| 146 | Utility cost | E-102 | 1.67063863659 |
| 146 | Utility cost | E-103 | 0.143926910479 |
| 146 | Utility cost | E-105 | 0.0289483561995 |
| 146 | Utility cost | T-101/cond | 0.949739552462 |
| 146 | Utility cost | T-101/reb | 1.4284944429 |
| 146 | Feed cost | no entry recorded | unavailable |
| 146 | Fuel or by-product credit | no entry recorded | unavailable |
| 149 | Utility cost | C-101A/B | 0.179386703728 |
| 149 | Utility cost | E-102 | 1.67064164818 |
| 149 | Utility cost | E-103 | 0.147980494149 |
| 149 | Utility cost | E-105 | 0.0289483561459 |
| 149 | Utility cost | T-101/cond | 0.949739614796 |
| 149 | Utility cost | T-101/reb | 1.42444122457 |
| 149 | Feed cost | no entry recorded | unavailable |
| 149 | Fuel or by-product credit | no entry recorded | unavailable |
| 151 | Utility cost | C-101A/B | 0.17938684284 |
| 151 | Utility cost | E-102 | 1.67064294224 |
| 151 | Utility cost | E-103 | 0.149711090661 |
| 151 | Utility cost | E-105 | 0.0289483561239 |
| 151 | Utility cost | T-101/cond | 0.949739641586 |
| 151 | Utility cost | T-101/reb | 1.42271078487 |
| 151 | Feed cost | no entry recorded | unavailable |
| 151 | Fuel or by-product credit | no entry recorded | unavailable |
| 153 | Utility cost | C-101A/B | 0.179386773092 |
| 153 | Utility cost | E-102 | 1.67064229342 |
| 153 | Utility cost | E-103 | 0.148844241866 |
| 153 | Utility cost | E-105 | 0.0289483561349 |
| 153 | Utility cost | T-101/cond | 0.949739628153 |
| 153 | Utility cost | T-101/reb | 1.42357755506 |
| 153 | Feed cost | no entry recorded | unavailable |
| 153 | Fuel or by-product credit | no entry recorded | unavailable |
| 154 | Utility cost | C-101A/B | 0.17949223796 |
| 154 | Utility cost | E-102 | 1.67086081734 |
| 154 | Utility cost | E-103 | 0.148387987108 |
| 154 | Utility cost | E-105 | 0.02894835384 |
| 154 | Utility cost | T-101/cond | 0.949732425781 |
| 154 | Utility cost | T-101/reb | 1.4239013268 |
| 154 | Feed cost | no entry recorded | unavailable |
| 154 | Fuel or by-product credit | no entry recorded | unavailable |
| 156 | Utility cost | C-101A/B | 0.17943946285 |
| 156 | Utility cost | E-102 | 1.67075124634 |
| 156 | Utility cost | E-103 | 0.148469666736 |
| 156 | Utility cost | E-105 | 0.0289483549931 |
| 156 | Utility cost | T-101/cond | 0.949736021508 |
| 156 | Utility cost | T-101/reb | 1.42388586252 |
| 156 | Feed cost | no entry recorded | unavailable |
| 156 | Fuel or by-product credit | no entry recorded | unavailable |
| 157 | Utility cost | C-101A/B | 0.179386738362 |
| 157 | Utility cost | E-102 | 1.67064197036 |
| 157 | Utility cost | E-103 | 0.148411980382 |
| 157 | Utility cost | E-105 | 0.0289483561404 |
| 157 | Utility cost | T-101/cond | 0.949739621465 |
| 157 | Utility cost | T-101/reb | 1.42400977739 |
| 157 | Feed cost | no entry recorded | unavailable |
| 157 | Fuel or by-product credit | no entry recorded | unavailable |
| 159 | Utility cost | C-101A/B | 0.179386755715 |
| 159 | Utility cost | E-102 | 1.67064213178 |
| 159 | Utility cost | E-103 | 0.148628015537 |
| 159 | Utility cost | E-105 | 0.0289483561376 |
| 159 | Utility cost | T-101/cond | 0.949739624807 |
| 159 | Utility cost | T-101/reb | 1.4237937618 |
| 159 | Feed cost | no entry recorded | unavailable |
| 159 | Fuel or by-product credit | no entry recorded | unavailable |
| 160 | Utility cost | C-101A/B | 0.17939728728 |
| 160 | Utility cost | E-102 | 1.67066387652 |
| 160 | Utility cost | E-103 | 0.148535004304 |
| 160 | Utility cost | E-105 | 0.0289483559101 |
| 160 | Utility cost | T-101/cond | 0.949738902638 |
| 160 | Utility cost | T-101/reb | 1.42387351558 |
| 160 | Feed cost | no entry recorded | unavailable |
| 160 | Fuel or by-product credit | no entry recorded | unavailable |
| 161 | Utility cost | C-101A/B | 0.179386747036 |
| 161 | Utility cost | E-102 | 1.67064205104 |
| 161 | Utility cost | E-103 | 0.148519973275 |
| 161 | Utility cost | E-105 | 0.028948356139 |
| 161 | Utility cost | T-101/cond | 0.949739623135 |
| 161 | Utility cost | T-101/reb | 1.42390179427 |
| 161 | Feed cost | no entry recorded | unavailable |
| 161 | Fuel or by-product credit | no entry recorded | unavailable |
| 162 | Utility cost | C-101A/B | 0.179392018128 |
| 162 | Utility cost | E-102 | 1.67065297353 |
| 162 | Utility cost | E-103 | 0.148543171133 |
| 162 | Utility cost | E-105 | 0.0289483560244 |
| 162 | Utility cost | T-101/cond | 0.9497392631 |
| 162 | Utility cost | T-101/reb | 1.42387197388 |
| 162 | Feed cost | no entry recorded | unavailable |
| 162 | Fuel or by-product credit | no entry recorded | unavailable |
| 164 | Utility cost | C-101A/B | 0.179403484282 |
| 164 | Utility cost | E-102 | 1.67079774537 |
| 164 | Utility cost | E-103 | 0.148560620917 |
| 164 | Utility cost | E-105 | 0.0289483654551 |
| 164 | Utility cost | T-101/cond | 0.949754603143 |
| 164 | Utility cost | T-101/reb | 1.42393798341 |
| 164 | Feed cost | no entry recorded | unavailable |
| 164 | Fuel or by-product credit | no entry recorded | unavailable |
| 165 | Utility cost | C-101A/B | 0.179386691052 |
| 165 | Utility cost | E-102 | 1.67064153026 |
| 165 | Utility cost | E-103 | 0.147822468327 |
| 165 | Utility cost | E-105 | 0.028948356148 |
| 165 | Utility cost | T-101/cond | 0.949739612355 |
| 165 | Utility cost | T-101/reb | 1.4245992361 |
| 165 | Feed cost | no entry recorded | unavailable |
| 165 | Fuel or by-product credit | no entry recorded | unavailable |
| 167 | Utility cost | C-101A/B | 0.179386786826 |
| 167 | Utility cost | E-102 | 1.67064242118 |
| 167 | Utility cost | E-103 | 0.149015063709 |
| 167 | Utility cost | E-105 | 0.0289483561327 |
| 167 | Utility cost | T-101/cond | 0.949739630798 |
| 167 | Utility cost | T-101/reb | 1.42340674869 |
| 167 | Feed cost | no entry recorded | unavailable |
| 167 | Fuel or by-product credit | no entry recorded | unavailable |
| 168 | Utility cost | C-101A/B | 0.179386738606 |
| 168 | Utility cost | E-102 | 1.67064197262 |
| 168 | Utility cost | E-103 | 0.148415011891 |
| 168 | Utility cost | E-105 | 0.0289483561404 |
| 168 | Utility cost | T-101/cond | 0.949739621512 |
| 168 | Utility cost | T-101/reb | 1.42400674616 |
| 168 | Feed cost | no entry recorded | unavailable |
| 168 | Fuel or by-product credit | no entry recorded | unavailable |
| 169 | Utility cost | C-101A/B | 0.179403484282 |
| 169 | Utility cost | E-102 | 1.67079774537 |
| 169 | Utility cost | E-103 | 0.148560620917 |
| 169 | Utility cost | E-105 | 0.0289483654551 |
| 169 | Utility cost | T-101/cond | 0.949754603143 |
| 169 | Utility cost | T-101/reb | 1.42393798341 |
| 169 | Feed cost | no entry recorded | unavailable |
| 169 | Fuel or by-product credit | no entry recorded | unavailable |
| 170 | Utility cost | C-101A/B | 0.179386745831 |
| 170 | Utility cost | E-102 | 1.67064203984 |
| 170 | Utility cost | E-103 | 0.148504978137 |
| 170 | Utility cost | E-105 | 0.0289483561392 |
| 170 | Utility cost | T-101/cond | 0.949739622904 |
| 170 | Utility cost | T-101/reb | 1.42391678805 |
| 170 | Feed cost | no entry recorded | unavailable |
| 170 | Fuel or by-product credit | no entry recorded | unavailable |
| 171 | Utility cost | C-101A/B | 0.179386752155 |
| 171 | Utility cost | E-102 | 1.67064209866 |
| 171 | Utility cost | E-103 | 0.148583697437 |
| 171 | Utility cost | E-105 | 0.0289483561382 |
| 171 | Utility cost | T-101/cond | 0.949739624121 |
| 171 | Utility cost | T-101/reb | 1.42383807588 |
| 171 | Feed cost | no entry recorded | unavailable |
| 171 | Fuel or by-product credit | no entry recorded | unavailable |
| 172 | Utility cost | C-101A/B | 0.187110975753 |
| 172 | Utility cost | E-102 | 1.68924224859 |
| 172 | Utility cost | E-103 | 0.151361142833 |
| 172 | Utility cost | E-105 | 0.0289480980379 |
| 172 | Utility cost | T-101/cond | 0.949304209124 |
| 172 | Utility cost | T-101/reb | 1.41232634401 |
| 172 | Feed cost | no entry recorded | unavailable |
| 172 | Fuel or by-product credit | no entry recorded | unavailable |
| 176 | Utility cost | C-101A/B | 0.184693570129 |
| 176 | Utility cost | E-102 | 1.68290086389 |
| 176 | Utility cost | E-103 | 0.154648839012 |
| 176 | Utility cost | E-105 | 0.028948211346 |
| 176 | Utility cost | T-101/cond | 0.949423000088 |
| 176 | Utility cost | T-101/reb | 1.41157211765 |
| 176 | Feed cost | no entry recorded | unavailable |
| 176 | Fuel or by-product credit | no entry recorded | unavailable |
| 181 | Utility cost | C-101A/B | 0.184575776796 |
| 181 | Utility cost | E-102 | 1.68260315569 |
| 181 | Utility cost | E-103 | 0.154812800384 |
| 181 | Utility cost | E-105 | 0.0289482151506 |
| 181 | Utility cost | T-101/cond | 0.949429124894 |
| 181 | Utility cost | T-101/reb | 1.41153636281 |
| 181 | Feed cost | no entry recorded | unavailable |
| 181 | Fuel or by-product credit | no entry recorded | unavailable |
| 182 | Utility cost | C-101A/B | 0.186008257015 |
| 182 | Utility cost | E-102 | 1.68629469678 |
| 182 | Utility cost | E-103 | 0.152841932675 |
| 182 | Utility cost | E-105 | 0.028948136356 |
| 182 | Utility cost | T-101/cond | 0.949356128562 |
| 182 | Utility cost | T-101/reb | 1.41198720923 |
| 182 | Feed cost | no entry recorded | unavailable |
| 182 | Fuel or by-product credit | no entry recorded | unavailable |
| 184 | Utility cost | C-101A/B | 0.185887239247 |
| 184 | Utility cost | E-102 | 1.68597663495 |
| 184 | Utility cost | E-103 | 0.152959022188 |
| 184 | Utility cost | E-105 | 0.0289481404285 |
| 184 | Utility cost | T-101/cond | 0.949362007235 |
| 184 | Utility cost | T-101/reb | 1.41199740444 |
| 184 | Feed cost | no entry recorded | unavailable |
| 184 | Fuel or by-product credit | no entry recorded | unavailable |
| 186 | Utility cost | C-101A/B | 0.185875158274 |
| 186 | Utility cost | E-102 | 1.68594497231 |
| 186 | Utility cost | E-103 | 0.153022716009 |
| 186 | Utility cost | E-105 | 0.0289481408458 |
| 186 | Utility cost | T-101/cond | 0.949362596786 |
| 186 | Utility cost | T-101/reb | 1.4119464376 |
| 186 | Feed cost | no entry recorded | unavailable |
| 186 | Fuel or by-product credit | no entry recorded | unavailable |
| 189 | Utility cost | C-101A/B | 0.179384852119 |
| 189 | Utility cost | E-102 | 1.67062442401 |
| 189 | Utility cost | E-103 | 0.123536970649 |
| 189 | Utility cost | E-105 | 0.028948363814 |
| 189 | Utility cost | T-101/cond | 0.949739305995 |
| 189 | Utility cost | T-101/reb | 1.44888055023 |
| 189 | Feed cost | no entry recorded | unavailable |
| 189 | Fuel or by-product credit | no entry recorded | unavailable |
| 190 | Utility cost | C-101A/B | 0.179385517983 |
| 190 | Utility cost | E-102 | 1.67063061805 |
| 190 | Utility cost | E-103 | 0.132229417417 |
| 190 | Utility cost | E-105 | 0.028948363527 |
| 190 | Utility cost | T-101/cond | 0.949739434208 |
| 190 | Utility cost | T-101/reb | 1.44018897387 |
| 190 | Feed cost | no entry recorded | unavailable |
| 190 | Fuel or by-product credit | no entry recorded | unavailable |
| 192 | Utility cost | C-101A/B | 0.179387880738 |
| 192 | Utility cost | E-102 | 1.67065259704 |
| 192 | Utility cost | E-103 | 0.162414999561 |
| 192 | Utility cost | E-105 | 0.0289483559769 |
| 192 | Utility cost | T-101/cond | 0.949739841577 |
| 192 | Utility cost | T-101/reb | 1.41000804285 |
| 192 | Feed cost | no entry recorded | unavailable |
| 192 | Fuel or by-product credit | no entry recorded | unavailable |
| 193 | Utility cost | C-101A/B | 0.179384265679 |
| 193 | Utility cost | E-102 | 1.67061896879 |
| 193 | Utility cost | E-103 | 0.116522760721 |
| 193 | Utility cost | E-105 | 0.0289483566318 |
| 193 | Utility cost | T-101/cond | 0.949739145794 |
| 193 | Utility cost | T-101/reb | 1.45589619135 |
| 193 | Feed cost | no entry recorded | unavailable |
| 193 | Fuel or by-product credit | no entry recorded | unavailable |
| 196 | Utility cost | C-101A/B | 0.179387793222 |
| 196 | Utility cost | E-102 | 1.67065178295 |
| 196 | Utility cost | E-103 | 0.16135773509 |
| 196 | Utility cost | E-105 | 0.0289483559882 |
| 196 | Utility cost | T-101/cond | 0.949739824706 |
| 196 | Utility cost | T-101/reb | 1.41106520913 |
| 196 | Feed cost | no entry recorded | unavailable |
| 196 | Fuel or by-product credit | no entry recorded | unavailable |
| 198 | Utility cost | C-101A/B | 0.179387727977 |
| 198 | Utility cost | E-102 | 1.67065117601 |
| 198 | Utility cost | E-103 | 0.160567863625 |
| 198 | Utility cost | E-105 | 0.0289483559967 |
| 198 | Utility cost | T-101/cond | 0.949739812129 |
| 198 | Utility cost | T-101/reb | 1.41185500737 |
| 198 | Feed cost | no entry recorded | unavailable |
| 198 | Fuel or by-product credit | no entry recorded | unavailable |
| 200 | Utility cost | C-101A/B | 0.179386902569 |
| 200 | Utility cost | E-102 | 1.67064349785 |
| 200 | Utility cost | E-103 | 0.150452091632 |
| 200 | Utility cost | E-105 | 0.0289483561146 |
| 200 | Utility cost | T-101/cond | 0.94973965309 |
| 200 | Utility cost | T-101/reb | 1.4219698512 |
| 200 | Feed cost | no entry recorded | unavailable |
| 200 | Fuel or by-product credit | no entry recorded | unavailable |
| 204 | Utility cost | C-101A/B | 0.179387277934 |
| 204 | Utility cost | E-102 | 1.6706469896 |
| 204 | Utility cost | E-103 | 0.155080914178 |
| 204 | Utility cost | E-105 | 0.0289483560586 |
| 204 | Utility cost | T-101/cond | 0.949739725399 |
| 204 | Utility cost | T-101/reb | 1.41734145116 |
| 204 | Feed cost | no entry recorded | unavailable |
| 204 | Fuel or by-product credit | no entry recorded | unavailable |
| 205 | Utility cost | C-101A/B | 0.179387262744 |
| 205 | Utility cost | E-102 | 1.6706468483 |
| 205 | Utility cost | E-103 | 0.154894529606 |
| 205 | Utility cost | E-105 | 0.0289483560608 |
| 205 | Utility cost | T-101/cond | 0.949739722473 |
| 205 | Utility cost | T-101/reb | 1.41752781865 |
| 205 | Feed cost | no entry recorded | unavailable |
| 205 | Fuel or by-product credit | no entry recorded | unavailable |
| 206 | Utility cost | C-101A/B | 0.179386956636 |
| 206 | Utility cost | E-102 | 1.6706440008 |
| 206 | Utility cost | E-103 | 0.15112178312 |
| 206 | Utility cost | E-105 | 0.0289483561063 |
| 206 | Utility cost | T-101/cond | 0.949739663503 |
| 206 | Utility cost | T-101/reb | 1.42130022061 |
| 206 | Feed cost | no entry recorded | unavailable |
| 206 | Fuel or by-product credit | no entry recorded | unavailable |
| 207 | Utility cost | C-101A/B | 0.179386969483 |
| 207 | Utility cost | E-102 | 1.6706441203 |
| 207 | Utility cost | E-103 | 0.151280761907 |
| 207 | Utility cost | E-105 | 0.0289483561043 |
| 207 | Utility cost | T-101/cond | 0.949739665978 |
| 207 | Utility cost | T-101/reb | 1.42114125629 |
| 207 | Feed cost | no entry recorded | unavailable |
| 207 | Fuel or by-product credit | no entry recorded | unavailable |
| 208 | Utility cost | C-101A/B | 0.179386868335 |
| 208 | Utility cost | E-102 | 1.6706431794 |
| 208 | Utility cost | E-103 | 0.150027528086 |
| 208 | Utility cost | E-105 | 0.0289483561199 |
| 208 | Utility cost | T-101/cond | 0.949739646496 |
| 208 | Utility cost | T-101/reb | 1.42239437617 |
| 208 | Feed cost | no entry recorded | unavailable |
| 208 | Fuel or by-product credit | no entry recorded | unavailable |
| 209 | Utility cost | C-101A/B | 0.179386873223 |
| 209 | Utility cost | E-102 | 1.67064322487 |
| 209 | Utility cost | E-103 | 0.150088178363 |
| 209 | Utility cost | E-105 | 0.0289483561192 |
| 209 | Utility cost | T-101/cond | 0.949739647438 |
| 209 | Utility cost | T-101/reb | 1.4223337314 |
| 209 | Feed cost | no entry recorded | unavailable |
| 209 | Fuel or by-product credit | no entry recorded | unavailable |
| 210 | Utility cost | C-101A/B | 0.179386932299 |
| 210 | Utility cost | E-102 | 1.67064377441 |
| 210 | Utility cost | E-103 | 0.150820466571 |
| 210 | Utility cost | E-105 | 0.02894835611 |
| 210 | Utility cost | T-101/cond | 0.949739658816 |
| 210 | Utility cost | T-101/reb | 1.42160150975 |
| 210 | Feed cost | no entry recorded | unavailable |
| 210 | Fuel or by-product credit | no entry recorded | unavailable |
| 211 | Utility cost | C-101A/B | 0.17938689599 |
| 211 | Utility cost | E-102 | 1.67064343665 |
| 211 | Utility cost | E-103 | 0.150370528683 |
| 211 | Utility cost | E-105 | 0.0289483561156 |
| 211 | Utility cost | T-101/cond | 0.949739651822 |
| 211 | Utility cost | T-101/reb | 1.42205140673 |
| 211 | Feed cost | no entry recorded | unavailable |
| 211 | Fuel or by-product credit | no entry recorded | unavailable |
| 218 | Utility cost | C-101A/B | 0.179384502992 |
| 218 | Utility cost | E-102 | 1.67062117634 |
| 218 | Utility cost | E-103 | 0.11968180106 |
| 218 | Utility cost | E-105 | 0.0289483565758 |
| 218 | Utility cost | T-101/cond | 0.949739191407 |
| 218 | Utility cost | T-101/reb | 1.452737422 |
| 218 | Feed cost | no entry recorded | unavailable |
| 218 | Fuel or by-product credit | no entry recorded | unavailable |
| 220 | Utility cost | C-101A/B | 0.191295255287 |
| 220 | Utility cost | E-102 | 1.70118812094 |
| 220 | Utility cost | E-103 | 0.1460054272 |
| 220 | Utility cost | E-105 | 0.0289479820369 |
| 220 | Utility cost | T-101/cond | 0.949133036388 |
| 220 | Utility cost | T-101/reb | 1.41361576518 |
| 220 | Feed cost | no entry recorded | unavailable |
| 220 | Fuel or by-product credit | no entry recorded | unavailable |
| 221 | Utility cost | C-101A/B | 0.17938549879 |
| 221 | Utility cost | E-102 | 1.67063043957 |
| 221 | Utility cost | E-103 | 0.136758660107 |
| 221 | Utility cost | E-105 | 0.0289483152419 |
| 221 | Utility cost | T-101/cond | 0.949738503154 |
| 221 | Utility cost | T-101/reb | 1.43568047428 |
| 221 | Feed cost | no entry recorded | unavailable |
| 221 | Fuel or by-product credit | no entry recorded | unavailable |
| 222 | Utility cost | C-101A/B | 0.179387405304 |
| 222 | Utility cost | E-102 | 1.67064817442 |
| 222 | Utility cost | E-103 | 0.156640704814 |
| 222 | Utility cost | E-105 | 0.0289483560405 |
| 222 | Utility cost | T-101/cond | 0.949739749941 |
| 222 | Utility cost | T-101/reb | 1.41578180373 |
| 222 | Feed cost | no entry recorded | unavailable |
| 222 | Fuel or by-product credit | no entry recorded | unavailable |
| 223 | Utility cost | C-101A/B | 0.179386297372 |
| 223 | Utility cost | E-102 | 1.67063786815 |
| 223 | Utility cost | E-103 | 0.142886708729 |
| 223 | Utility cost | E-105 | 0.0289483562137 |
| 223 | Utility cost | T-101/cond | 0.949739536559 |
| 223 | Utility cost | T-101/reb | 1.42953455134 |
| 223 | Feed cost | no entry recorded | unavailable |
| 223 | Fuel or by-product credit | no entry recorded | unavailable |
| 224 | Utility cost | C-101A/B | 0.179398124091 |
| 224 | Utility cost | E-102 | 1.67074788344 |
| 224 | Utility cost | E-103 | 0.15559573063 |
| 224 | Utility cost | E-105 | 0.0289483620687 |
| 224 | Utility cost | T-101/cond | 0.949749404416 |
| 224 | Utility cost | T-101/reb | 1.41687628797 |
| 224 | Feed cost | no entry recorded | unavailable |
| 224 | Fuel or by-product credit | no entry recorded | unavailable |
| 225 | Utility cost | C-101A/B | 0.179387239537 |
| 225 | Utility cost | E-102 | 1.67064663241 |
| 225 | Utility cost | E-103 | 0.154609615566 |
| 225 | Utility cost | E-105 | 0.0289483560641 |
| 225 | Utility cost | T-101/cond | 0.949739718001 |
| 225 | Utility cost | T-101/reb | 1.41781270658 |
| 225 | Feed cost | no entry recorded | unavailable |
| 225 | Fuel or by-product credit | no entry recorded | unavailable |
| 226 | Utility cost | C-101A/B | 0.179387120994 |
| 226 | Utility cost | E-102 | 1.6706455297 |
| 226 | Utility cost | E-103 | 0.153151446329 |
| 226 | Utility cost | E-105 | 0.0289483560815 |
| 226 | Utility cost | T-101/cond | 0.949739695163 |
| 226 | Utility cost | T-101/reb | 1.41927074244 |
| 226 | Feed cost | no entry recorded | unavailable |
| 226 | Fuel or by-product credit | no entry recorded | unavailable |
| 227 | Utility cost | C-101A/B | 0.179386998259 |
| 227 | Utility cost | E-102 | 1.67064438798 |
| 227 | Utility cost | E-103 | 0.15163665663 |
| 227 | Utility cost | E-105 | 0.0289483560999 |
| 227 | Utility cost | T-101/cond | 0.949739671521 |
| 227 | Utility cost | T-101/reb | 1.42078539398 |
| 227 | Feed cost | no entry recorded | unavailable |
| 227 | Fuel or by-product credit | no entry recorded | unavailable |
| 228 | Utility cost | C-101A/B | 0.179387030854 |
| 228 | Utility cost | E-102 | 1.67064469119 |
| 228 | Utility cost | E-103 | 0.152039446485 |
| 228 | Utility cost | E-105 | 0.028948356095 |
| 228 | Utility cost | T-101/cond | 0.949739677799 |
| 228 | Utility cost | T-101/reb | 1.42038264082 |
| 228 | Feed cost | no entry recorded | unavailable |
| 228 | Fuel or by-product credit | no entry recorded | unavailable |
| 229 | Utility cost | C-101A/B | 0.179387036947 |
| 229 | Utility cost | E-102 | 1.67064474787 |
| 229 | Utility cost | E-103 | 0.152114698621 |
| 229 | Utility cost | E-105 | 0.0289483560941 |
| 229 | Utility cost | T-101/cond | 0.949739678973 |
| 229 | Utility cost | T-101/reb | 1.42030739554 |
| 229 | Feed cost | no entry recorded | unavailable |
| 229 | Fuel or by-product credit | no entry recorded | unavailable |
| 230 | Utility cost | C-101A/B | 0.179386921086 |
| 230 | Utility cost | E-102 | 1.67064367011 |
| 230 | Utility cost | E-103 | 0.150681565468 |
| 230 | Utility cost | E-105 | 0.0289483561117 |
| 230 | Utility cost | T-101/cond | 0.949739656656 |
| 230 | Utility cost | T-101/reb | 1.42174039822 |
| 230 | Feed cost | no entry recorded | unavailable |
| 230 | Fuel or by-product credit | no entry recorded | unavailable |
| 231 | Utility cost | C-101A/B | 0.17938692181 |
| 231 | Utility cost | E-102 | 1.67064367684 |
| 231 | Utility cost | E-103 | 0.150690531966 |
| 231 | Utility cost | E-105 | 0.0289483561116 |
| 231 | Utility cost | T-101/cond | 0.949739656796 |
| 231 | Utility cost | T-101/reb | 1.42173143254 |
| 231 | Feed cost | no entry recorded | unavailable |
| 231 | Fuel or by-product credit | no entry recorded | unavailable |
| 232 | Utility cost | C-101A/B | 0.179389639598 |
| 232 | Utility cost | E-102 | 1.67066895843 |
| 232 | Utility cost | E-103 | 0.150266380265 |
| 232 | Utility cost | E-105 | 0.0289483576502 |
| 232 | Utility cost | T-101/cond | 0.949742113373 |
| 232 | Utility cost | T-101/reb | 1.42216818052 |
| 232 | Feed cost | no entry recorded | unavailable |
| 232 | Fuel or by-product credit | no entry recorded | unavailable |
| 233 | Utility cost | C-101A/B | 0.179386930654 |
| 233 | Utility cost | E-102 | 1.67064375911 |
| 233 | Utility cost | E-103 | 0.150800086902 |
| 233 | Utility cost | E-105 | 0.0289483561103 |
| 233 | Utility cost | T-101/cond | 0.949739658499 |
| 233 | Utility cost | T-101/reb | 1.42162188756 |
| 233 | Feed cost | no entry recorded | unavailable |
| 233 | Fuel or by-product credit | no entry recorded | unavailable |
| 237 | Utility cost | C-101A/B | 0.179384410226 |
| 237 | Utility cost | E-102 | 1.67062031341 |
| 237 | Utility cost | E-103 | 0.11844950617 |
| 237 | Utility cost | E-105 | 0.0289483565975 |
| 237 | Utility cost | T-101/cond | 0.949739173576 |
| 237 | Utility cost | T-101/reb | 1.45396961101 |
| 237 | Feed cost | no entry recorded | unavailable |
| 237 | Fuel or by-product credit | no entry recorded | unavailable |
| 238 | Utility cost | C-101A/B | 0.179387453629 |
| 238 | Utility cost | E-102 | 1.67064862396 |
| 238 | Utility cost | E-103 | 0.15723108245 |
| 238 | Utility cost | E-105 | 0.0289483560338 |
| 238 | Utility cost | T-101/cond | 0.949739759254 |
| 238 | Utility cost | T-101/reb | 1.41519148041 |
| 238 | Feed cost | no entry recorded | unavailable |
| 238 | Fuel or by-product credit | no entry recorded | unavailable |
| 239 | Utility cost | C-101A/B | 0.179387372066 |
| 239 | Utility cost | E-102 | 1.67064786523 |
| 239 | Utility cost | E-103 | 0.156234193523 |
| 239 | Utility cost | E-105 | 0.0289483560452 |
| 239 | Utility cost | T-101/cond | 0.949739743537 |
| 239 | Utility cost | T-101/reb | 1.41618827766 |
| 239 | Feed cost | no entry recorded | unavailable |
| 239 | Fuel or by-product credit | no entry recorded | unavailable |
| 240 | Utility cost | C-101A/B | 0.179387256195 |
| 240 | Utility cost | E-102 | 1.67064678738 |
| 240 | Utility cost | E-103 | 0.154814148917 |
| 240 | Utility cost | E-105 | 0.0289483560617 |
| 240 | Utility cost | T-101/cond | 0.949739721211 |
| 240 | Utility cost | T-101/reb | 1.41760819197 |
| 240 | Feed cost | no entry recorded | unavailable |
| 240 | Fuel or by-product credit | no entry recorded | unavailable |
| 241 | Utility cost | C-101A/B | 0.179387152666 |
| 241 | Utility cost | E-102 | 1.67064582432 |
| 241 | Utility cost | E-103 | 0.153541498933 |
| 241 | Utility cost | E-105 | 0.0289483560768 |
| 241 | Utility cost | T-101/cond | 0.949739701265 |
| 241 | Utility cost | T-101/reb | 1.41888072548 |
| 241 | Feed cost | no entry recorded | unavailable |
| 241 | Fuel or by-product credit | no entry recorded | unavailable |
| 242 | Utility cost | C-101A/B | 0.179387001126 |
| 242 | Utility cost | E-102 | 1.67064441466 |
| 242 | Utility cost | E-103 | 0.151672110255 |
| 242 | Utility cost | E-105 | 0.0289483560995 |
| 242 | Utility cost | T-101/cond | 0.949739672073 |
| 242 | Utility cost | T-101/reb | 1.42074994358 |
| 242 | Feed cost | no entry recorded | unavailable |
| 242 | Fuel or by-product credit | no entry recorded | unavailable |
| 243 | Utility cost | C-101A/B | 0.17938704782 |
| 243 | Utility cost | E-102 | 1.67064484902 |
| 243 | Utility cost | E-103 | 0.152248962602 |
| 243 | Utility cost | E-105 | 0.0289483560924 |
| 243 | Utility cost | T-101/cond | 0.949739681067 |
| 243 | Utility cost | T-101/reb | 1.42017314381 |
| 243 | Feed cost | no entry recorded | unavailable |
| 243 | Fuel or by-product credit | no entry recorded | unavailable |
| 244 | Utility cost | C-101A/B | 0.179386977123 |
| 244 | Utility cost | E-102 | 1.67064419137 |
| 244 | Utility cost | E-103 | 0.151375284636 |
| 244 | Utility cost | E-105 | 0.0289483561032 |
| 244 | Utility cost | T-101/cond | 0.94973966745 |
| 244 | Utility cost | T-101/reb | 1.42104674217 |
| 244 | Feed cost | no entry recorded | unavailable |
| 244 | Fuel or by-product credit | no entry recorded | unavailable |
| 245 | Utility cost | C-101A/B | 0.179387022114 |
| 245 | Utility cost | E-102 | 1.67064460989 |
| 245 | Utility cost | E-103 | 0.151931476344 |
| 245 | Utility cost | E-105 | 0.0289483560963 |
| 245 | Utility cost | T-101/cond | 0.949739676116 |
| 245 | Utility cost | T-101/reb | 1.42049060112 |
| 245 | Feed cost | no entry recorded | unavailable |
| 245 | Fuel or by-product credit | no entry recorded | unavailable |
| 246 | Utility cost | C-101A/B | 0.179386714256 |
| 246 | Utility cost | E-102 | 1.67064174611 |
| 246 | Utility cost | E-103 | 0.148111695825 |
| 246 | Utility cost | E-105 | 0.0289483561442 |
| 246 | Utility cost | T-101/cond | 0.949739616823 |
| 246 | Utility cost | T-101/reb | 1.42431003476 |
| 246 | Feed cost | no entry recorded | unavailable |
| 246 | Fuel or by-product credit | no entry recorded | unavailable |
| 247 | Utility cost | C-101A/B | 0.179386898922 |
| 247 | Utility cost | E-102 | 1.67064346392 |
| 247 | Utility cost | E-103 | 0.150406872436 |
| 247 | Utility cost | E-105 | 0.0289483561152 |
| 247 | Utility cost | T-101/cond | 0.949739652387 |
| 247 | Utility cost | T-101/reb | 1.42201506629 |
| 247 | Feed cost | no entry recorded | unavailable |
| 247 | Fuel or by-product credit | no entry recorded | unavailable |
| 248 | Utility cost | C-101A/B | 0.179386948145 |
| 248 | Utility cost | E-102 | 1.67064392181 |
| 248 | Utility cost | E-103 | 0.15101667716 |
| 248 | Utility cost | E-105 | 0.0289483561076 |
| 248 | Utility cost | T-101/cond | 0.949739661868 |
| 248 | Utility cost | T-101/reb | 1.42140531701 |
| 248 | Feed cost | no entry recorded | unavailable |
| 248 | Fuel or by-product credit | no entry recorded | unavailable |
| 249 | Utility cost | C-101A/B | 0.179386720649 |
| 249 | Utility cost | E-102 | 1.67064180559 |
| 249 | Utility cost | E-103 | 0.148191358034 |
| 249 | Utility cost | E-105 | 0.0289483561432 |
| 249 | Utility cost | T-101/cond | 0.949739618054 |
| 249 | Utility cost | T-101/reb | 1.42423037977 |
| 249 | Feed cost | no entry recorded | unavailable |
| 249 | Fuel or by-product credit | no entry recorded | unavailable |
| 253 | Utility cost | C-101A/B | 0.179387597694 |
| 253 | Utility cost | E-102 | 1.67064996409 |
| 253 | Utility cost | E-103 | 0.158986418357 |
| 253 | Utility cost | E-105 | 0.028948356014 |
| 253 | Utility cost | T-101/cond | 0.949739787018 |
| 253 | Utility cost | T-101/reb | 1.41343630635 |
| 253 | Feed cost | no entry recorded | unavailable |
| 253 | Fuel or by-product credit | no entry recorded | unavailable |
| 254 | Utility cost | C-101A/B | 0.179387551559 |
| 254 | Utility cost | E-102 | 1.67064953493 |
| 254 | Utility cost | E-103 | 0.15842505335 |
| 254 | Utility cost | E-105 | 0.0289483560203 |
| 254 | Utility cost | T-101/cond | 0.949739778126 |
| 254 | Utility cost | T-101/reb | 1.41399761954 |
| 254 | Feed cost | no entry recorded | unavailable |
| 254 | Fuel or by-product credit | no entry recorded | unavailable |
| 255 | Utility cost | C-101A/B | 0.179386239615 |
| 255 | Utility cost | E-102 | 1.67063733087 |
| 255 | Utility cost | E-103 | 0.14146676119 |
| 255 | Utility cost | E-105 | 0.0289483632241 |
| 255 | Utility cost | T-101/cond | 0.949739573247 |
| 255 | Utility cost | T-101/reb | 1.4309525694 |
| 255 | Feed cost | no entry recorded | unavailable |
| 255 | Fuel or by-product credit | no entry recorded | unavailable |
| 256 | Utility cost | C-101A/B | 0.179391982273 |
| 256 | Utility cost | E-102 | 1.67069075062 |
| 256 | Utility cost | E-103 | 0.156102912606 |
| 256 | Utility cost | E-105 | 0.0289483586206 |
| 256 | Utility cost | T-101/cond | 0.949743877506 |
| 256 | Utility cost | T-101/reb | 1.41634076234 |
| 256 | Feed cost | no entry recorded | unavailable |
| 256 | Fuel or by-product credit | no entry recorded | unavailable |
| 257 | Utility cost | C-101A/B | 0.179386599628 |
| 257 | Utility cost | E-102 | 1.67064067981 |
| 257 | Utility cost | E-103 | 0.146681068777 |
| 257 | Utility cost | E-105 | 0.0289483561628 |
| 257 | Utility cost | T-101/cond | 0.94973959475 |
| 257 | Utility cost | T-101/reb | 1.42574053253 |
| 257 | Feed cost | no entry recorded | unavailable |
| 257 | Fuel or by-product credit | no entry recorded | unavailable |
| 258 | Utility cost | C-101A/B | 0.179386583673 |
| 258 | Utility cost | E-102 | 1.67064053139 |
| 258 | Utility cost | E-103 | 0.14648157609 |
| 258 | Utility cost | E-105 | 0.0289483561654 |
| 258 | Utility cost | T-101/cond | 0.949739591678 |
| 258 | Utility cost | T-101/reb | 1.42594000722 |
| 258 | Feed cost | no entry recorded | unavailable |
| 258 | Fuel or by-product credit | no entry recorded | unavailable |
| 259 | Utility cost | C-101A/B | 0.179386540775 |
| 259 | Utility cost | E-102 | 1.67064013235 |
| 259 | Utility cost | E-103 | 0.145944764906 |
| 259 | Utility cost | E-105 | 0.0289483561725 |
| 259 | Utility cost | T-101/cond | 0.949739583418 |
| 259 | Utility cost | T-101/reb | 1.42647677 |
| 259 | Feed cost | no entry recorded | unavailable |
| 259 | Fuel or by-product credit | no entry recorded | unavailable |
| 260 | Utility cost | C-101A/B | 0.179387025826 |
| 260 | Utility cost | E-102 | 1.67064464442 |
| 260 | Utility cost | E-103 | 0.151977343693 |
| 260 | Utility cost | E-105 | 0.0289483560958 |
| 260 | Utility cost | T-101/cond | 0.949739676831 |
| 260 | Utility cost | T-101/reb | 1.42044473795 |
| 260 | Feed cost | no entry recorded | unavailable |
| 260 | Fuel or by-product credit | no entry recorded | unavailable |
| 261 | Utility cost | C-101A/B | 0.179386937512 |
| 261 | Utility cost | E-102 | 1.6706438229 |
| 261 | Utility cost | E-103 | 0.150885021039 |
| 261 | Utility cost | E-105 | 0.0289483561092 |
| 261 | Utility cost | T-101/cond | 0.94973965982 |
| 261 | Utility cost | T-101/reb | 1.42153696115 |
| 261 | Feed cost | no entry recorded | unavailable |
| 261 | Fuel or by-product credit | no entry recorded | unavailable |

| Subject | Carbon method and qualifications | Purge method and qualifications | OpEx flags | Price rows used |
| --- | --- | --- | --- | --- |
| 2 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15046.102180166434 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 105 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15036.533223222841 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 106 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15109.191717997408 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 107 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15196.92100568023 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 108 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15217.666296639793 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 112 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15220.919318381002 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 113 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15229.543983485893 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 114 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15217.542862608627 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 115 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15223.961556768994 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 119 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15222.255267664821 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 123 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.910730443162 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 125 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.941207232809 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 127 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.972157854685 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 128 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.931194383544 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 129 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.911319103056 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 131 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.92530771106 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 132 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14976.54748007177 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 133 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.933867241509 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 134 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14975.765764091151 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 135 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.92902900354 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 138 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.930944516804 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 139 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.329775889699 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 140 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.931958471343 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 143 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.961989002812 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 146 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.900870260492 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 149 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.927434198147 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 151 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.938848532489 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 153 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.933125618392 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 154 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14975.860645807701 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 156 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.894159773681 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 157 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.93027598258 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 159 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.931699825838 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 160 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.123502329052 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 161 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.930987657006 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 162 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.027330977211 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 164 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14975.304407438509 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 165 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.926394120483 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 167 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.934252503499 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 168 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.930295955848 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 169 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14975.30440744141 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 170 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.930888828343 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 171 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.93140767757 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 172 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15137.99613118467 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 176 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15082.061430796639 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 181 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15079.435458585083 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 182 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15111.996880700723 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 184 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15109.191376220027 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 186 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15108.912092044038 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 189 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.775572062284 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 190 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.830205518783 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 192 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.024009651703 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 193 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.72738974852 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 196 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.01682884578 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 198 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.011475335175 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 200 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.943749403084 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 204 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.974548635977 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 205 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.973302277078 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 206 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.948185637406 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 207 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.949239740296 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 208 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.940940404416 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 209 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.941341519223 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 210 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.946188805076 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 211 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.943209558045 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 218 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.746861438864 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 220 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 15243.36659660673 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 221 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.82820531148 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 222 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.984999493496 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 223 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.894092175982 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 224 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.864558998162 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 225 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.971398062204 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 226 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.961671470453 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 227 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.95160084325 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 228 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.95427533359 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 229 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.954775270646 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 230 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.945268756117 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 231 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.945328138669 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 232 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.168343763287 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 233 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.946053796188 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 237 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.739249931234 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 238 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.988964704826 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 239 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.98227226449 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 240 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.972764931661 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 241 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.96427016166 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 242 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.951836156852 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 243 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.955667456328 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 244 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.949866648896 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 245 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.953558184232 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 246 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.92829800858 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 247 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.943450094965 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 248 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.94748894446 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 249 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.928822614183 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 253 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.000785443455 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 254 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.997000022708 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 255 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.889414830131 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 256 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14974.360575361836 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 257 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.918892649917 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 258 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.917583510907 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 259 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.914063663364 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 260 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.953862819337 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 261 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14973.946616496249 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |

## Screening and initial-design diagnostics

The common cohort contains 37 of 56 current-base screening and initial-design rows. Stage 1 failed on 19, 0 lack finite readings and 0 have purity outside [0, 1]. 0 of these rows have both missing data and invalid purity. Measured constraint violations are included. Purity is maximized in the five-metric diagnostic. Every other metric is minimized.

| Metric | Metric | Spearman ρ |
| --- | --- | --- |
| CapEx (MUSD) | OpEx (MUSD/y) | 0.991939307729 |
| CapEx (MUSD) | CO₂e (kg/t product) | 0.991939307729 |
| CapEx (MUSD) | Energy (GJ/t product) | 0.992413466098 |
| CapEx (MUSD) | Product purity (mole fraction) | 0.360597439545 |
| OpEx (MUSD/y) | CO₂e (kg/t product) | 1 |
| OpEx (MUSD/y) | Energy (GJ/t product) | 0.999762920816 |
| OpEx (MUSD/y) | Product purity (mole fraction) | 0.38430535799 |
| CO₂e (kg/t product) | Energy (GJ/t product) | 0.999762920816 |
| CO₂e (kg/t product) | Product purity (mole fraction) | 0.38430535799 |
| Energy (GJ/t product) | Product purity (mole fraction) | 0.382882882883 |

Constant series and cohorts with fewer than two readings have no defined rank correlation.

Removing the two report-only metrics changed 421 of 666 labelled pair relations. Left and right identify the earlier and later ledger subjects.

| Five metrics | Three objectives | Pair count |
| --- | --- | --- |
| incomparable | incomparable | 16 |
| incomparable | left | 217 |
| incomparable | right | 204 |
| left | left | 85 |
| right | right | 144 |

## Hypervolume and plots

The CSV has one row per paid search evaluation. Each value uses the feasible archive and the frozen reference in native objective units. A missing reference leaves the value blank. Frozen reference and rule.

| Field | Recorded value |
| --- | --- |
| values | capex\_MUSD = 13.3421112182, opex\_MUSD\_y = 11.0472028546, co2e\_kg\_t = 1507.24871311 |
| rule | feasible |
| n\_rows | 38 |

[Hypervolume history](hv_history.csv) · [Verified-front plots](plots/fronts.html)

Renderer. self-contained local renderer.

## Sections left out for a base made by the chain

- Reactor shell costing comparison. Left out: it reads the modelling register's shell entries, and a base made by the chain carries no modelling register.
- Register entries of the basis. Left out: a base made by the chain carries no modelling register; the agents' choices are in the base folder's hand-over note (handover.json).
- Scenario sections. Left out: they read a case's hand-written register and its scenario study, which a base made by the chain does not have.
