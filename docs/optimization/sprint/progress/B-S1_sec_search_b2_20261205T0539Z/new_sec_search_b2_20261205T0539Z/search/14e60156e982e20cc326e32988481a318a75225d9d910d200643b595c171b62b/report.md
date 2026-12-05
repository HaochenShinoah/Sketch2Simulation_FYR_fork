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
| package | Peng-Robinson | The feed contains hydrogen, methane, benzene and toluene at 654 °C and 24 bar absolute. This cubic equation of state suits the light-gas and aromatic mixture as it cools and separates into vapor and liquid. | 20261205T053341Z-76a390 |
| column.T-101.stages | 24 | Using an estimated benzene/toluene relative volatility of 2.3 and assuming 1 mol% benzene in the bottoms, the 99.6 mol% benzene product implies about 12 theoretical stages at total reflux. Use twice that count as a starting point. Benzene makes up about 76 mol% of the incoming aromatics, so stage 11 from the top leaves slightly more stages below the feed for stripping. | 20261205T053341Z-76a390 |
| column.T-101.feed\_stage | 11 | Using an estimated benzene/toluene relative volatility of 2.3 and assuming 1 mol% benzene in the bottoms, the 99.6 mol% benzene product implies about 12 theoretical stages at total reflux. Use twice that count as a starting point. Benzene makes up about 76 mol% of the incoming aromatics, so stage 11 from the top leaves slightly more stages below the feed for stripping. | 20261205T053341Z-76a390 |
| column.T-101.stages\_basis | theoretical | Using an estimated benzene/toluene relative volatility of 2.3 and assuming 1 mol% benzene in the bottoms, the 99.6 mol% benzene product implies about 12 theoretical stages at total reflux. Use twice that count as a starting point. Benzene makes up about 76 mol% of the incoming aromatics, so stage 11 from the top leaves slightly more stages below the feed for stripping. | 20261205T053341Z-76a390 |
| column: start\_pair | reflux\_ratio, distillate\_rate | unavailable | 20261205T053735Z-6122a8 |
| column: final\_pair | purity, reflux\_ratio | unavailable | 20261205T053735Z-6122a8 |
| column: iteration\_cap | 1000 | unavailable | 20261205T053735Z-6122a8 |
| column: condenser\_temperature\_C | 90 | unavailable | 20261205T053735Z-6122a8 |
| column: start\_goals | reflux\_ratio = 2, distillate\_rate = 107.457621028 | unavailable | 20261205T053735Z-6122a8 |

### Variables

| Variable | Lower | Base | Upper | Searched |
| --- | --- | --- | --- | --- |
| Feed\_cooler\_T\_out | 34 | 35 | 45 | searched |
| Tee\_from\_V-102\_overhead\_split | 0.85 | 0.9 | 0.95 | held |
| Gas\_compressors\_P\_out | 2700 | 3000 | 3300 | held |
| Feed\_heater\_T\_out | 80 | 100 | 110 | searched |
| Distillation\_column\_P\_top | 125 | 150 | 180 | searched |
| Distillation\_column\_Reflux\_Ratio | 1.8 | 2 | 2.2 | held |
| Benzene\_product\_cooler\_T\_out | 34 | 35 | 42 | held |

### Energy streams removed by D0

None: D0 removed no drawn energy stream.

## Verified designs

Recommended subjects. 220. The representative case is subject 220. All exact ties are retained.

TAC-minimal subjects. 220. Annualization uses interest rate 0.1 and life 10 years.

| Subject | CapEx (MUSD) | OpEx (MUSD/y) | CO₂e (kg/t product) | Energy (GJ/t product) | Product purity (mole fraction) | Annual CO₂e (t/y) | Recovery | Production scale | At limit |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | 3.94114605067 | 4.06207667787 | 431.454461032 | 8.26633725512 | 0.995999640163 | 28337.9290006 | unavailable | 1.12361139604 | none |
| 104 | 3.9414709194 | 4.07479299979 | 433.599775778 | 8.30940548106 | 0.995999699589 | 28478.8332731 | unavailable | 1.1384505514 | none |
| 105 | 3.94114383348 | 4.06655775917 | 432.208927427 | 8.28152371179 | 0.995999700363 | 28387.4823534 | unavailable | 1.12905254148 | none |
| 106 | 3.94112287359 | 4.06337144834 | 431.672376402 | 8.27073003988 | 0.99599969462 | 28352.2416821 | unavailable | 1.12521736217 | none |
| 110 | 3.94112241611 | 4.06355818298 | 431.703782144 | 8.27136247108 | 0.99599969462 | 28354.3044112 | unavailable | 1.12544560122 | none |
| 112 | 3.94114040196 | 4.06256293924 | 431.536172208 | 8.26798427241 | 0.99599964149 | 28343.2957906 | unavailable | 1.12421399279 | none |
| 115 | 3.94161132069 | 4.06392021019 | 431.7623943 | 8.27248634008 | 0.995999726337 | 28358.1540576 | unavailable | 1.1255946058 | none |
| 117 | 3.94111966933 | 4.0630183574 | 431.613120314 | 8.26953740522 | 0.99599970073 | 28348.3497422 | unavailable | 1.12478840198 | none |
| 118 | 3.94112266268 | 4.06344421899 | 431.68461481 | 8.27097650134 | 0.99599969462 | 28353.0455007 | unavailable | 1.12530636738 | none |
| 119 | 3.94136441871 | 4.06364350214 | 431.717055478 | 8.27160209898 | 0.995999700877 | 28355.1762038 | unavailable | 1.1254055558 | none |
| 120 | 3.94113669428 | 4.06614296339 | 432.139031539 | 8.28011910744 | 0.995999700405 | 28382.8915915 | unavailable | 1.12856098079 | none |
| 124 | 3.94120207424 | 4.05926584239 | 430.983180794 | 8.25682639003 | 0.995999701149 | 28306.9753145 | unavailable | 1.12006626507 | none |
| 127 | 3.94137280055 | 4.05628006055 | 430.483592477 | 8.24670952866 | 0.995999701512 | 28274.1623539 | unavailable | 1.11611852361 | none |
| 128 | 3.94177197529 | 4.05254775617 | 429.861818714 | 8.23405635327 | 0.995999702099 | 28233.3242531 | unavailable | 1.11085772455 | none |
| 129 | 3.9473170026 | 4.05253950845 | 429.8602703 | 8.2340258319 | 0.995999677135 | 28233.2225533 | unavailable | 1.11085205808 | none |
| 130 | 3.95284195698 | 4.05237961218 | 429.833614598 | 8.23348308763 | 0.99599967189 | 28231.4718068 | unavailable | 1.11062549988 | none |
| 131 | 3.99642208019 | 4.05236211365 | 429.830704347 | 8.23342702823 | 0.995999706515 | 28231.2806615 | unavailable | 1.11061726988 | none |
| 136 | 3.952121658 | 4.05237623321 | 429.833215061 | 8.23347603801 | 0.995999703204 | 28231.4455652 | unavailable | 1.11062564009 | none |
| 137 | 3.95069252381 | 4.05237877531 | 429.833659074 | 8.23348467519 | 0.99599968319 | 28231.474728 | unavailable | 1.11062706181 | none |
| 139 | 3.95157123188 | 4.05237727237 | 429.833396209 | 8.23347956071 | 0.995999703148 | 28231.457463 | unavailable | 1.11062621768 | none |
| 140 | 3.95222744245 | 4.0526128898 | 429.87249931 | 8.23427803334 | 0.995999710902 | 28234.0257547 | unavailable | 1.11097290471 | none |
| 141 | 3.95169212866 | 4.05254267767 | 429.8607099 | 8.23403607493 | 0.995999675241 | 28233.2514262 | unavailable | 1.11086365245 | none |
| 143 | 3.95194515663 | 4.05237656604 | 429.83327308 | 8.23347716628 | 0.995999703186 | 28231.4493759 | unavailable | 1.11062582509 | none |
| 145 | 3.9466104227 | 4.05239100392 | 429.835623978 | 8.233522248 | 0.99599967858 | 28231.6037828 | unavailable | 1.11063207308 | none |
| 149 | 3.99401329498 | 4.05236552057 | 429.83137117 | 8.23344020368 | 0.995999726703 | 28231.3244584 | unavailable | 1.11061980978 | none |
| 151 | 3.95100532804 | 4.05237988635 | 429.8337975 | 8.23348716465 | 0.995999704075 | 28231.4838198 | unavailable | 1.11062710298 | none |
| 153 | 3.95272995288 | 4.05237982516 | 429.833651724 | 8.23348380915 | 0.995999672159 | 28231.4742453 | unavailable | 1.11062561737 | none |
| 155 | 3.95183243141 | 4.05238057141 | 429.833818277 | 8.23348719323 | 0.995999671593 | 28231.4851844 | unavailable | 1.11062643338 | none |
| 156 | 3.95208786068 | 4.05262104322 | 429.873855821 | 8.23430568404 | 0.995999711035 | 28234.1148503 | unavailable | 1.11098462791 | none |
| 158 | 3.95210431477 | 4.05249790119 | 429.853416449 | 8.23388861104 | 0.995999703188 | 28232.7723924 | unavailable | 1.11080485274 | none |
| 159 | 3.95228319852 | 4.05237592891 | 429.833162016 | 8.23347500646 | 0.995999703221 | 28231.4420812 | unavailable | 1.11062547096 | none |
| 160 | 3.95222769123 | 4.05237603344 | 429.833180237 | 8.23347536079 | 0.995999703215 | 28231.4432779 | unavailable | 1.11062552906 | none |
| 162 | 3.95236395968 | 4.0523757769 | 429.833135516 | 8.23347449114 | 0.995999703229 | 28231.4403407 | unavailable | 1.11062538647 | none |
| 163 | 3.95247816289 | 4.05237556207 | 429.833098067 | 8.23347376287 | 0.995999703241 | 28231.437881 | unavailable | 1.11062526706 | none |
| 164 | 3.95263964991 | 4.05237525855 | 429.833045158 | 8.23347273397 | 0.995999703257 | 28231.434406 | unavailable | 1.11062509836 | none |
| 165 | 3.95287446722 | 4.05237955023 | 429.833603806 | 8.23348287792 | 0.995999671814 | 28231.471098 | unavailable | 1.11062546577 | none |
| 166 | 3.95256093403 | 4.05241565193 | 429.839641162 | 8.23360642709 | 0.995999681755 | 28231.8676315 | unavailable | 1.11067976713 | none |
| 167 | 3.95257225617 | 4.05237538518 | 429.833067232 | 8.23347316324 | 0.99599970325 | 28231.4358558 | unavailable | 1.11062516874 | none |
| 169 | 3.95511090837 | 4.05237065149 | 429.832242051 | 8.23345711629 | 0.995999703473 | 28231.3816579 | unavailable | 1.11062253768 | none |
| 172 | 4.00082433107 | 4.05235217646 | 429.828991793 | 8.23339372383 | 0.995999701339 | 28231.1681809 | unavailable | 1.11061180959 | none |
| 175 | 4.00520278098 | 4.05234434932 | 429.827553887 | 8.23336558121 | 0.995999661509 | 28231.0737393 | unavailable | 1.11060686914 | none |
| 176 | 4.00955204239 | 4.05233532946 | 429.825987433 | 8.23333514674 | 0.995999660956 | 28230.9708546 | unavailable | 1.11060192855 | none |
| 177 | 4.01565564684 | 4.05232211207 | 429.823743076 | 8.23329169527 | 0.995999710945 | 28230.8234452 | unavailable | 1.11059515286 | none |
| 178 | 4.02419872907 | 4.0523060377 | 429.820944191 | 8.23323728028 | 0.995999712255 | 28230.6396145 | unavailable | 1.11058625563 | none |
| 181 | 4.02212859576 | 4.0526746972 | 429.882162256 | 8.2344863662 | 0.995999665415 | 28234.660417 | unavailable | 1.11112311108 | none |
| 183 | 4.01994052727 | 4.05231392856 | 429.822318316 | 8.23326399569 | 0.995999711635 | 28230.729867 | unavailable | 1.11059062404 | none |
| 184 | 4.02493421503 | 4.05230469847 | 429.820710944 | 8.23323274555 | 0.995999712357 | 28230.6242948 | unavailable | 1.11058551414 | none |
| 185 | 4.0245167341 | 4.05236742631 | 429.831131384 | 8.23344545145 | 0.995999712295 | 28231.3087093 | unavailable | 1.11067731105 | none |
| 187 | 4.02464765836 | 4.05230521944 | 429.820801679 | 8.23323450961 | 0.995999712318 | 28230.6302543 | unavailable | 1.11058580259 | none |
| 188 | 4.02472549992 | 4.05233604113 | 429.825917493 | 8.23333902677 | 0.995999712326 | 28230.966261 | unavailable | 1.11063139858 | none |
| 190 | 4.02489181132 | 4.0523047755 | 429.820724359 | 8.23323300637 | 0.995999712351 | 28230.6251759 | unavailable | 1.11058555679 | none |
| 191 | 4.02489247526 | 4.05231096256 | 429.821751497 | 8.23325398707 | 0.995999712351 | 28230.6926383 | unavailable | 1.11059468831 | none |
| 193 | 3.94961124447 | 4.05238255707 | 429.834262504 | 8.23349620588 | 0.995999703737 | 28231.5143613 | unavailable | 1.11062858262 | none |
| 200 | 3.99420811642 | 4.05236508196 | 429.831294724 | 8.23343871692 | 0.995999726812 | 28231.3194374 | unavailable | 1.11061956576 | none |
| 202 | 3.9931023245 | 4.05236959995 | 429.832007068 | 8.23345235473 | 0.995999705513 | 28231.3662242 | unavailable | 1.11062140977 | none |
| 203 | 3.95456201225 | 4.05237166891 | 429.832419406 | 8.23346056523 | 0.995999703451 | 28231.3933066 | unavailable | 1.11062310316 | none |
| 204 | 3.95566032307 | 4.05237052417 | 429.832197852 | 8.23345610406 | 0.995999707789 | 28231.3787549 | unavailable | 1.1106220973 | none |
| 206 | 3.99276958923 | 4.05251818054 | 429.856708005 | 8.23395679593 | 0.995999707531 | 28232.9885818 | unavailable | 1.1108402451 | none |
| 208 | 3.95542460632 | 4.05259735771 | 429.869867785 | 8.23422529263 | 0.995999708098 | 28233.8529161 | unavailable | 1.11095544695 | none |
| 209 | 3.955464517 | 4.05237088086 | 429.832260224 | 8.23345731778 | 0.995999707948 | 28231.3828515 | unavailable | 1.11062229775 | none |
| 211 | 3.95579743752 | 4.05237027463 | 429.832154218 | 8.23345525497 | 0.995999707678 | 28231.3758891 | unavailable | 1.11062195708 | none |
| 212 | 3.99270351923 | 4.05236992212 | 429.832092581 | 8.23345405554 | 0.995999707522 | 28231.3718407 | unavailable | 1.11062175901 | none |
| 213 | 3.95573840186 | 4.05240605018 | 429.838094662 | 8.2335765714 | 0.995999707743 | 28231.7660574 | unavailable | 1.11067462231 | none |
| 214 | 3.99262504248 | 4.05237009832 | 429.83212339 | 8.23345465507 | 0.995999707599 | 28231.3738642 | unavailable | 1.11062185801 | none |
| 220 | 3.94179275511 | 4.05239793072 | 429.836941253 | 8.23354829638 | 0.995999702088 | 28231.6903015 | unavailable | 1.11063711967 | none |
| 223 | 3.9420460418 | 4.0526157515 | 429.872209102 | 8.23422573569 | 0.995999702095 | 28234.0066938 | unavailable | 1.11073320418 | none |
| 224 | 3.94135933011 | 4.05645677502 | 430.513112681 | 8.2473083912 | 0.99599970149 | 28276.1012409 | unavailable | 1.11635778347 | none |
| 226 | 3.94131777554 | 4.07174726891 | 433.084629829 | 8.29909143013 | 0.995999695132 | 28444.9984872 | unavailable | 1.13504381643 | none |
| 227 | 3.9413904361 | 4.05611265908 | 430.455524436 | 8.24613904187 | 0.995999695495 | 28272.318845 | unavailable | 1.11588680269 | none |
| 228 | 3.94134242745 | 4.07227717866 | 433.174188151 | 8.30088544004 | 0.99599969519 | 28450.8806778 | unavailable | 1.13564149213 | none |
| 229 | 3.94118358732 | 4.05976237242 | 431.066414056 | 8.25850851752 | 0.995999701092 | 28312.4420752 | unavailable | 1.12070499316 | none |
| 230 | 3.9411833288 | 4.05976982536 | 431.067663696 | 8.25853376591 | 0.995999701091 | 28312.5241515 | unavailable | 1.1207145458 | none |
| 231 | 3.94118301729 | 4.05977882765 | 431.069173126 | 8.25856426298 | 0.99599970109 | 28312.6232909 | unavailable | 1.1207260829 | none |
| 232 | 3.94125118938 | 4.05984782094 | 431.080311141 | 8.25877954694 | 0.995999694593 | 28313.3548358 | unavailable | 1.12076429851 | none |
| 233 | 3.94115422067 | 4.0615601871 | 431.367704834 | 8.26458778635 | 0.995999638749 | 28332.2308535 | unavailable | 1.12296731804 | none |
| 234 | 3.94115431575 | 4.06155493224 | 431.366822348 | 8.26456998656 | 0.995999638735 | 28332.1728918 | unavailable | 1.12296074312 | none |
| 235 | 3.94115425604 | 4.06155823033 | 431.36737622 | 8.26458115819 | 0.995999638744 | 28332.2092701 | unavailable | 1.12296486978 | none |
| 236 | 3.94112649471 | 4.0653895349 | 432.01211967 | 8.2775677316 | 0.995999700481 | 28374.5560199 | unavailable | 1.12766283681 | none |
| 240 | 3.94147198894 | 4.05679516018 | 430.569079885 | 8.24842419751 | 0.99599970157 | 28279.7771669 | unavailable | 1.11671356453 | none |
| 241 | 3.94147293275 | 4.05678640478 | 430.567615356 | 8.24839445422 | 0.995999701572 | 28279.6809766 | unavailable | 1.11670153764 | none |
| 242 | 3.94134929228 | 4.05659481819 | 430.536177394 | 8.24777619339 | 0.995999701472 | 28277.6161312 | unavailable | 1.11654415527 | none |
| 243 | 3.94137680767 | 4.07024361659 | 432.82995845 | 8.29397284103 | 0.99599970013 | 28428.271671 | unavailable | 1.13325876565 | none |
| 244 | 3.94116506283 | 4.06034507676 | 431.164142391 | 8.26048249183 | 0.995999701025 | 28318.8608723 | unavailable | 1.12144880113 | none |
| 245 | 3.94117908838 | 4.05989458564 | 431.088583611 | 8.25895641339 | 0.995999701076 | 28313.8981716 | unavailable | 1.12087429892 | none |
| 246 | 3.94125159651 | 4.05988556784 | 431.086632206 | 8.25890702671 | 0.995999694583 | 28313.7700033 | unavailable | 1.12081145777 | none |
| 247 | 3.94124881008 | 4.05995590492 | 431.09842873 | 8.25914540239 | 0.995999694578 | 28314.544799 | unavailable | 1.12090177855 | none |
| 248 | 3.94112002242 | 4.06295976659 | 431.603269733 | 8.26933896532 | 0.995999700736 | 28347.702756 | unavailable | 1.12471639499 | none |
| 249 | 3.9411543012 | 4.06532494328 | 432.001082131 | 8.27734217192 | 0.995999700515 | 28373.8310744 | unavailable | 1.12756682806 | none |
| 250 | 3.9411544121 | 4.06154962017 | 431.365930261 | 8.26455199302 | 0.99599963872 | 28332.1142995 | unavailable | 1.12295409619 | none |
| 251 | 3.94118437941 | 4.0617128668 | 431.393179538 | 8.26509726307 | 0.995999639167 | 28333.9040321 | unavailable | 1.12313571557 | none |
| 257 | 3.94162144752 | 4.05370792099 | 430.05468687 | 8.23798996628 | 0.995999702186 | 28245.9918337 | unavailable | 1.11253874247 | none |
| 258 | 3.9413426968 | 4.05668753092 | 430.551670358 | 8.24809037482 | 0.995999701461 | 28278.6337091 | unavailable | 1.11666906731 | none |
| 259 | 3.94141173553 | 4.05795818723 | 430.763204764 | 8.25235539117 | 0.995999628899 | 28292.5272889 | unavailable | 1.1182527281 | none |
| 260 | 3.94121029226 | 4.06912703795 | 432.642241104 | 8.29022335103 | 0.995999700111 | 28415.9423957 | unavailable | 1.13205449189 | none |
| 261 | 3.9412727357 | 4.05779182929 | 430.736337754 | 8.25183232276 | 0.995999701325 | 28290.7626637 | unavailable | 1.11814156258 | none |
| 262 | 3.94117263769 | 4.06009390866 | 431.122011293 | 8.25963164501 | 0.995999701053 | 28316.0937017 | unavailable | 1.12112893934 | none |
| 263 | 3.94117241743 | 4.06010092622 | 431.123188295 | 8.25965541778 | 0.995999701053 | 28316.1710072 | unavailable | 1.12113789173 | none |

Delivered cases hold the reference feed and reporting tolerances. Production scaling is recorded per subject.

### Operating variables across verified designs

| Variable | Unit | Subject | Reference-feed value | Lower | Upper | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Feed\_cooler\_T\_out | C | 2 | 37.6666666667 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 104 | 41.2443650814 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 105 | 39.0443650814 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 106 | 38.0823886987 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 110 | 38.1407753377 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 112 | 37.8233162462 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 115 | 38.1355218944 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 117 | 37.9723886987 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 118 | 38.10517534 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 119 | 38.1089552966 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 120 | 38.9233162462 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 124 | 36.7233162462 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 127 | 35.6233162473 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 128 | 34.0676813304 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 129 | 34.067735294 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 130 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 131 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 136 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 137 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 139 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 140 | 34.1064595609 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 141 | 34.0726969381 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 143 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 145 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 149 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 151 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 153 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 155 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 156 | 34.11 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 158 | 34.055 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 159 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 160 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 162 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 163 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 164 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 165 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 166 | 34.0166255197 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 167 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 169 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 172 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 175 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 176 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 177 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 178 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 181 | 34.1637199618 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 183 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 184 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 185 | 34.0280668594 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 187 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 188 | 34.0140334297 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 190 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 191 | 34.0028066859 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 193 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 200 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 202 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 203 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 204 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 206 | 34.0670681837 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 208 | 34.102132436 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 209 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 211 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 212 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 213 | 34.0161602257 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 214 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 220 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 223 | 34 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 224 | 35.6915408044 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 226 | 40.4706768445 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 227 | 35.5568981245 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 228 | 40.6082668801 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 229 | 36.8963484857 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 230 | 36.8989263145 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 231 | 36.9020392695 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 232 | 36.905623791 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 233 | 37.4980324821 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 234 | 37.4963045283 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 235 | 37.4973890692 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 236 | 38.7004823972 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 240 | 35.7786559694 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 241 | 35.7752117344 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 242 | 35.7445409372 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 243 | 40.043026863 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 244 | 37.0961922071 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 245 | 36.9419924808 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 246 | 36.9181710669 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 247 | 36.9425502903 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 248 | 37.9538483672 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 249 | 38.6737687569 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 250 | 37.494557518 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 251 | 37.5389890732 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 257 | 34.5767020586 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 258 | 35.7799930102 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 259 | 36.2106975044 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 260 | 39.7701022648 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 261 | 36.1937396091 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 262 | 37.0104689945 | 34 | 45 | default:HX-07 |
| Feed\_cooler\_T\_out | C | 263 | 37.0128726952 | 34 | 45 | default:HX-07 |
| Tee\_from\_V-102\_overhead\_split | - | 2 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 104 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 105 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 106 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 110 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 112 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 115 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 117 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 118 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 119 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 120 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 124 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 127 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 128 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 129 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 130 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 131 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 136 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 137 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 139 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 140 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 141 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 143 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 145 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 149 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 151 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 153 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 155 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 156 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 158 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 159 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 160 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 162 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 163 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 164 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 165 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 166 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 167 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 169 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 172 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 175 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 176 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 177 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 178 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 181 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 183 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 184 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 185 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 187 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 188 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 190 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 191 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 193 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 200 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 202 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 203 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 204 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 206 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 208 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 209 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 211 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 212 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 213 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 214 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 220 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 223 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 224 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 226 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 227 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 228 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 229 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 230 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 231 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 232 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 233 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 234 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 235 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 236 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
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
| Tee\_from\_V-102\_overhead\_split | - | 250 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 251 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 257 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 258 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 259 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 260 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 261 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 262 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Tee\_from\_V-102\_overhead\_split | - | 263 | 0.9 | 0.85 | 0.95 | derived:a1 Tee\_from\_V-102\_overhead\_split |
| Gas\_compressors\_P\_out | kPa | 2 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 104 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 105 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 106 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 110 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 112 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 115 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 117 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 118 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 119 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 120 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 124 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 127 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 128 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 129 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 130 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 131 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 136 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 137 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 139 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 140 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 141 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 143 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 145 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 149 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 151 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 153 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 155 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 156 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 158 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 159 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 160 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 162 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 163 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 164 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 165 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 166 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 167 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 169 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 172 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 175 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 176 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 177 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 178 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 181 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 183 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 184 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 185 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 187 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 188 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 190 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 191 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 193 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 200 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 202 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 203 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 204 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 206 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 208 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 209 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 211 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 212 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 213 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 214 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 220 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 223 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 224 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 226 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 227 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 228 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 229 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 230 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 231 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 232 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 233 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 234 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 235 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 236 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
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
| Gas\_compressors\_P\_out | kPa | 250 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 251 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 257 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 258 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 259 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 260 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 261 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 262 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Gas\_compressors\_P\_out | kPa | 263 | 3000 | 2700 | 3300 | derived:a1 Gas\_compressors\_P\_out |
| Feed\_heater\_T\_out | C | 2 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 104 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 105 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 106 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 110 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 112 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 115 | 109.972600509 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 117 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 118 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 119 | 109.986300255 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 120 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 124 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 127 | 109.999870851 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 128 | 109.999666494 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 129 | 106.999666498 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 130 | 104.00535959 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 131 | 99.7627189028 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 136 | 104.394641466 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 137 | 105.173205218 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 139 | 104.694641466 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 140 | 104.319141715 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 141 | 104.619788611 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 143 | 104.4908571 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 145 | 107.394641466 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 149 | 101.394641466 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 151 | 105.003971668 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 153 | 104.066458368 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 155 | 104.555152088 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 156 | 104.394641466 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 158 | 104.394641466 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 159 | 104.306567572 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 160 | 104.336832323 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 162 | 104.262530625 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 163 | 104.200252977 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 164 | 104.112179083 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 165 | 103.987623787 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 166 | 104.154870755 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 167 | 104.148936762 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 169 | 102.762718903 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 172 | 96.7627189028 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 175 | 93.7627189028 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 176 | 90.7627189028 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 177 | 86.5200782157 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 178 | 80.5200782157 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 181 | 81.9520802146 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 183 | 83.5200782157 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 184 | 80 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 185 | 80.2900701862 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 187 | 80.2026979226 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 188 | 80.1450350931 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 190 | 80.03 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 191 | 80.0290070186 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 193 | 105.762718903 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 200 | 101.262718903 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 202 | 102.012718903 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 203 | 103.062718903 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 204 | 102.462718903 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 206 | 102.224931706 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 208 | 102.574136106 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 209 | 102.569805837 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 211 | 102.387718903 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 212 | 102.281652886 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 213 | 102.417215351 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 214 | 102.334685894 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 220 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 223 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 224 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 226 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 227 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 228 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 229 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 230 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 231 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 232 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 233 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 234 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 235 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 236 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 240 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 241 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 242 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 243 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 244 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 245 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 246 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 247 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 248 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 249 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 250 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 251 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 257 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 258 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 259 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 260 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 261 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 262 | 110 | 80 | 110 | default:UT-01 |
| Feed\_heater\_T\_out | C | 263 | 110 | 80 | 110 | default:UT-01 |
| Distillation\_column\_P\_top | kPa | 2 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 104 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 105 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 106 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 110 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 112 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 115 | 179.9497676 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 117 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 118 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 119 | 179.9748838 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 120 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 124 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 127 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 128 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 129 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 130 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 131 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 136 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 137 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 139 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 140 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 141 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 143 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 145 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 149 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 151 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 153 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 155 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 156 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 158 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 159 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 160 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 162 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 163 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 164 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 165 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 166 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 167 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 169 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 172 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 175 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 176 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 177 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 178 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 181 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 183 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 184 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 185 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 187 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 188 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 190 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 191 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 193 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 200 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 202 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 203 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 204 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 206 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 208 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 209 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 211 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 212 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 213 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 214 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 220 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 223 | 179.971484551 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 224 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 226 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 227 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 228 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 229 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 230 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 231 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 232 | 179.99277395 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 233 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 234 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 235 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 236 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 240 | 179.985411354 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 241 | 179.985376712 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 242 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 243 | 179.985065851 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 244 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 245 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 246 | 179.992587209 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 247 | 179.992632447 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 248 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 249 | 179.996727071 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 250 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 251 | 179.99632698 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 257 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 258 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 259 | 179.985952275 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 260 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 261 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 262 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_P\_top | kPa | 263 | 180 | 125 | 180 | derived:a1 Distillation\_column\_P\_top |
| Distillation\_column\_Reflux\_Ratio | - | 2 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 104 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 105 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 106 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 110 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 112 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 115 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 117 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 118 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 119 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 120 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 124 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 127 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 128 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 129 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 130 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 131 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 136 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 137 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 139 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 140 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 141 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 143 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 145 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 149 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 151 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 153 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 155 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 156 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 158 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 159 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 160 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 162 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 163 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 164 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 165 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 166 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 167 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 169 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 172 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 175 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 176 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 177 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 178 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 181 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 183 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 184 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 185 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 187 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 188 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 190 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 191 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 193 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 200 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 202 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 203 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 204 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 206 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 208 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 209 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 211 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 212 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 213 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 214 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 220 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 223 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 224 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 226 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 227 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 228 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 229 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 230 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 231 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 232 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 233 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 234 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 235 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 236 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 240 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 241 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 242 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 243 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 244 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 245 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 246 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 247 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 248 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 249 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 250 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 251 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 257 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 258 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 259 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 260 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 261 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 262 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Distillation\_column\_Reflux\_Ratio | - | 263 | 2 | 1.8 | 2.2 | derived:a1 Distillation\_column\_Reflux\_Ratio |
| Benzene\_product\_cooler\_T\_out | C | 2 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 104 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 105 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 106 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 110 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 112 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 115 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 117 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 118 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 119 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 120 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 124 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 127 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 128 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 129 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 130 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 131 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 136 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 137 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 139 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 140 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 141 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 143 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 145 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 149 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 151 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 153 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 155 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 156 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 158 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 159 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 160 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 162 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 163 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 164 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 165 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 166 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 167 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 169 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 172 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 175 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 176 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 177 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 178 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 181 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 183 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 184 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 185 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 187 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 188 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 190 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 191 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 193 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 200 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 202 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 203 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 204 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 206 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 208 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 209 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 211 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 212 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 213 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 214 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 220 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 223 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 224 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 226 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 227 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 228 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 229 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 230 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 231 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 232 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 233 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 234 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 235 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 236 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 240 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 241 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 242 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 243 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 244 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 245 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 246 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 247 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 248 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 249 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 250 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 251 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 257 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 258 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 259 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 260 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 261 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 262 | 35 | 34 | 42 | default:HX-07 |
| Benzene\_product\_cooler\_T\_out | C | 263 | 35 | 34 | 42 | default:HX-07 |

| Subject | Grass-roots CapEx (MUSD) | Annualized CapEx (MUSD/y) | Straight-line charge (MUSD/y) | TAC (MUSD/y) | TAC (USD/t product) | Implied carbon price (USD/t CO₂e avoided) | Mixed basis | Price years |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | 5.27673062105 | 0.641403370305 | 0.394114605067 | 4.70348004817 | 71.6120591987 | unavailable | no | 2024 |
| 104 | 5.27776774788 | 0.641456241195 | 0.39414709194 | 4.71624924098 | 71.8064744364 | unavailable | no | 2024 |
| 105 | 5.27696624998 | 0.641403009468 | 0.394114383348 | 4.70796076864 | 71.6802796687 | unavailable | no | 2024 |
| 106 | 5.27677290496 | 0.641399598343 | 0.394112287359 | 4.70477104669 | 71.6317150835 | unavailable | no | 2024 |
| 110 | 5.27678243146 | 0.64139952389 | 0.394112241611 | 4.70495770687 | 71.6345570474 | unavailable | no | 2024 |
| 112 | 5.27675050337 | 0.641402451004 | 0.394114040196 | 4.70396539025 | 71.6194486944 | unavailable | no | 2024 |
| 115 | 5.27739075682 | 0.641479090858 | 0.394161132069 | 4.70539930105 | 71.6412804666 | unavailable | no | 2024 |
| 117 | 5.27674952068 | 0.641399076865 | 0.394111966933 | 4.70441743427 | 71.626331216 | unavailable | no | 2024 |
| 118 | 5.27677658128 | 0.641399564018 | 0.394112266268 | 4.70484378301 | 71.6328225183 | unavailable | no | 2024 |
| 119 | 5.2770782348 | 0.641438908699 | 0.394136441871 | 4.70508241084 | 71.6364557071 | unavailable | no | 2024 |
| 120 | 5.27693611135 | 0.641401847597 | 0.394113669428 | 4.70754481099 | 71.6739465742 | unavailable | no | 2024 |
| 124 | 5.27663889896 | 0.641412487883 | 0.394120207424 | 4.70067833028 | 71.5694021053 | unavailable | no | 2024 |
| 127 | 5.27666735519 | 0.641440272805 | 0.394137280055 | 4.69772033335 | 71.5243656114 | unavailable | no | 2024 |
| 128 | 5.27690963096 | 0.641505236655 | 0.394177197529 | 4.69405299282 | 71.4685291234 | unavailable | no | 2024 |
| 129 | 5.28470644848 | 0.642407664315 | 0.39473170026 | 4.69494717277 | 71.4821433125 | unavailable | no | 2024 |
| 130 | 5.29246080086 | 0.643306825197 | 0.395284195698 | 4.69568643738 | 71.4933988639 | 8146.14020458 | no | 2024 |
| 131 | 5.35373734007 | 0.650399289558 | 0.399642208019 | 4.70276140321 | 71.6011175885 | 21616.1850678 | no | 2024 |
| 136 | 5.29144847137 | 0.643189599855 | 0.3952121658 | 4.69556583306 | 71.4915626228 | 6779.88508856 | no | 2024 |
| 137 | 5.28943893324 | 0.642957014846 | 0.395069252381 | 4.69533579016 | 71.4880601425 | 6629.94736956 | no | 2024 |
| 139 | 5.29067449926 | 0.643100020539 | 0.395157123188 | 4.69547729291 | 71.4902145692 | 6746.06503014 | no | 2024 |
| 140 | 5.29161987871 | 0.643206815786 | 0.395222744245 | 4.69581970558 | 71.4954279169 | unavailable | no | 2024 |
| 141 | 5.29085946254 | 0.643119695933 | 0.395169212866 | 4.6956623736 | 71.4930324848 | unavailable | no | 2024 |
| 143 | 5.29120028706 | 0.64316087507 | 0.395194515663 | 4.69553744111 | 71.4911303457 | 6769.27664205 | no | 2024 |
| 145 | 5.28369849601 | 0.64229267169 | 0.39466104227 | 4.69468367561 | 71.47813148 | 8982.18517821 | no | 2024 |
| 149 | 5.35035055041 | 0.650007270857 | 0.399401329498 | 4.70237279142 | 71.5952008439 | 23141.7322349 | no | 2024 |
| 151 | 5.2898785921 | 0.643007922295 | 0.395100532804 | 4.69538780864 | 71.4888521413 | 7173.80474062 | no | 2024 |
| 153 | 5.29230330883 | 0.643288597045 | 0.395272995288 | 4.69566842221 | 71.4931245769 | 8154.69691394 | no | 2024 |
| 155 | 5.29104136365 | 0.643142529559 | 0.395183243141 | 4.69552310096 | 71.4909120123 | 7881.11723197 | no | 2024 |
| 156 | 5.29142435923 | 0.643184099497 | 0.395208786068 | 4.69580514272 | 71.4952061924 | unavailable | no | 2024 |
| 158 | 5.29143578645 | 0.643186777324 | 0.395210431477 | 4.69568467851 | 71.4933720845 | unavailable | no | 2024 |
| 159 | 5.29167561872 | 0.64321588983 | 0.395228319852 | 4.69559181874 | 71.4919582634 | 6789.41116607 | no | 2024 |
| 160 | 5.29159756813 | 0.643206856274 | 0.395222769123 | 4.69558288971 | 71.4918223159 | 6786.15701744 | no | 2024 |
| 162 | 5.29178917961 | 0.643229033338 | 0.395236395968 | 4.69560481024 | 71.4921560633 | 6794.11046084 | no | 2024 |
| 163 | 5.29194976442 | 0.643247619384 | 0.395247816289 | 4.69562318145 | 71.4924357712 | 6800.68594668 | no | 2024 |
| 164 | 5.29217683652 | 0.643273900652 | 0.395263964991 | 4.6956491592 | 71.4928312912 | 6809.84955674 | no | 2024 |
| 165 | 5.29250651441 | 0.643312116088 | 0.395287446722 | 4.69569166632 | 71.4934784762 | 8143.65265925 | no | 2024 |
| 166 | 5.29206931848 | 0.643261090005 | 0.395256093403 | 4.69567674194 | 71.4932512475 | unavailable | no | 2024 |
| 167 | 5.29208207202 | 0.643262932633 | 0.395257225617 | 4.69563831782 | 71.4926662274 | 6806.04437194 | no | 2024 |
| 169 | 5.29565175084 | 0.643676086587 | 0.395511090837 | 4.69604673807 | 71.4988845627 | 6934.17626058 | no | 2024 |
| 172 | 5.35992771563 | 0.651115735615 | 0.400082433107 | 4.70346791207 | 71.6118744226 | 18312.55864 | no | 2024 |
| 175 | 5.36608411766 | 0.651828308175 | 0.400520278098 | 4.70417265749 | 71.6226044076 | 16650.5642884 | no | 2024 |
| 176 | 5.37219979395 | 0.65253613044 | 0.400955204239 | 4.7048714599 | 71.6332439084 | 15240.7505785 | no | 2024 |
| 177 | 5.38078248692 | 0.653529463957 | 0.401565564684 | 4.70585157603 | 71.6481665047 | 13779.7084752 | no | 2024 |
| 178 | 5.39279519301 | 0.654919811249 | 0.402419872907 | 4.70722584895 | 71.6690902702 | 12676.7532339 | no | 2024 |
| 181 | 5.3899189134 | 0.654582906585 | 0.402212859576 | 4.70725760378 | 71.6695737482 | unavailable | no | 2024 |
| 183 | 5.38680760365 | 0.654226808515 | 0.401994052727 | 4.70654073708 | 71.6586592125 | 13154.6589901 | no | 2024 |
| 184 | 5.39382938119 | 0.655039508202 | 0.402493421503 | 4.70734420667 | 71.6708923062 | 12605.6034165 | no | 2024 |
| 185 | 5.39324832499 | 0.654971565102 | 0.40245167341 | 4.70733899142 | 71.6708129022 | 35201.0419605 | no | 2024 |
| 187 | 5.39342644557 | 0.654992872422 | 0.402464765836 | 4.70729809186 | 71.6701901927 | 12632.9685928 | no | 2024 |
| 188 | 5.39353888951 | 0.655005540778 | 0.402472549992 | 4.70734158191 | 71.6708523433 | 18555.6363713 | no | 2024 |
| 190 | 5.39376975611 | 0.655032607193 | 0.402489181132 | 4.70733738269 | 71.6707884088 | 12609.6246489 | no | 2024 |
| 191 | 5.39377128766 | 0.655032715245 | 0.402489247526 | 4.70734367781 | 71.6708842541 | 13468.6028514 | no | 2024 |
| 193 | 5.2879183221 | 0.642781041614 | 0.394961124447 | 4.69516359868 | 71.4854384696 | 7144.75301249 | no | 2024 |
| 200 | 5.35062449892 | 0.65003897715 | 0.399420811642 | 4.70240405911 | 71.5956769048 | 22912.7365991 | no | 2024 |
| 202 | 5.34906925897 | 0.649859014607 | 0.39931023245 | 4.70222861456 | 71.5930057028 | 25679.2638407 | no | 2024 |
| 203 | 5.29487993098 | 0.64358675627 | 0.395456201225 | 4.69595842518 | 71.4975399692 | 6908.79230473 | no | 2024 |
| 204 | 5.29642432758 | 0.6437655013 | 0.395566032307 | 4.69613602547 | 71.5002439931 | 7156.15770701 | no | 2024 |
| 206 | 5.34861583639 | 0.649804863474 | 0.399276958923 | 4.70232304401 | 71.5944434228 | unavailable | no | 2024 |
| 208 | 5.29611458687 | 0.643727139484 | 0.395542460632 | 4.6963244972 | 71.5031135383 | unavailable | no | 2024 |
| 209 | 5.29614899906 | 0.643733634764 | 0.3955464517 | 4.69610451562 | 71.4997642451 | 7149.0209034 | no | 2024 |
| 211 | 5.2966171281 | 0.643787816044 | 0.395579743752 | 4.69615809067 | 71.5005799432 | 7161.10856868 | no | 2024 |
| 212 | 5.34850866607 | 0.649794110886 | 0.399270351923 | 4.70216403301 | 71.592022427 | 25929.3577913 | no | 2024 |
| 213 | 5.29653755756 | 0.643778208262 | 0.395573840186 | 4.69618425844 | 71.5009783563 | unavailable | no | 2024 |
| 214 | 5.34839831609 | 0.649781339156 | 0.399262504248 | 4.70215143748 | 71.5918306558 | 26055.3655498 | no | 2024 |
| 220 | 5.27692445422 | 0.641508618476 | 0.394179275511 | 4.69390654919 | 71.46629947 | unavailable | no | 2024 |
| 223 | 5.27723561915 | 0.641549839717 | 0.39420460418 | 4.69416559122 | 71.4702434717 | unavailable | no | 2024 |
| 224 | 5.27666187055 | 0.641438080552 | 0.394135933011 | 4.69789485557 | 71.5270227706 | unavailable | no | 2024 |
| 226 | 5.27743703539 | 0.641431317738 | 0.394131777554 | 4.71317858665 | 71.7597226956 | unavailable | no | 2024 |
| 227 | 5.27667866386 | 0.641443142909 | 0.39413904361 | 4.69755580199 | 71.5218605662 | unavailable | no | 2024 |
| 228 | 5.27749255642 | 0.641435329722 | 0.394134242745 | 4.71371250838 | 71.7678518328 | unavailable | no | 2024 |
| 229 | 5.27664515305 | 0.641409479222 | 0.394118358732 | 4.70117185164 | 71.5769161333 | unavailable | no | 2024 |
| 230 | 5.27664526789 | 0.64140943715 | 0.39411833288 | 4.70117926251 | 71.5770289664 | unavailable | no | 2024 |
| 231 | 5.27664540745 | 0.641409386453 | 0.394118301729 | 4.7011882141 | 71.5771652573 | unavailable | no | 2024 |
| 232 | 5.27673023773 | 0.641420481147 | 0.394125118938 | 4.70126830209 | 71.5783846237 | unavailable | no | 2024 |
| 233 | 5.27671189849 | 0.641404699935 | 0.394115422067 | 4.70296488704 | 71.6042156979 | unavailable | no | 2024 |
| 234 | 5.27671172122 | 0.64140471541 | 0.394115431575 | 4.70295964765 | 71.6041359265 | unavailable | no | 2024 |
| 235 | 5.27671183244 | 0.641404705692 | 0.394115425604 | 4.70296293603 | 71.6041859931 | unavailable | no | 2024 |
| 236 | 5.2768844111 | 0.641400187663 | 0.394112649471 | 4.70678972257 | 71.6624501 | unavailable | no | 2024 |
| 240 | 5.27681447282 | 0.641456415259 | 0.394147198894 | 4.69825157544 | 71.5324539501 | unavailable | no | 2024 |
| 241 | 5.27681506996 | 0.641456568859 | 0.394147293275 | 4.69824297364 | 71.5323229847 | unavailable | no | 2024 |
| 242 | 5.27665817956 | 0.641436446942 | 0.394134929228 | 4.69803126513 | 71.5290996518 | unavailable | no | 2024 |
| 243 | 5.27743117236 | 0.641440924945 | 0.394137680767 | 4.71168454153 | 71.7369753583 | unavailable | no | 2024 |
| 244 | 5.27665600116 | 0.641406464448 | 0.394116506283 | 4.70175154121 | 71.5857421012 | unavailable | no | 2024 |
| 245 | 5.27664728709 | 0.641408747041 | 0.394117908838 | 4.70130333268 | 71.5789179763 | unavailable | no | 2024 |
| 246 | 5.27673284351 | 0.641420547406 | 0.394125159651 | 4.70130611524 | 71.5789603417 | unavailable | no | 2024 |
| 247 | 5.27673351319 | 0.641420093926 | 0.394124881008 | 4.70137599885 | 71.580024343 | unavailable | no | 2024 |
| 248 | 5.27674676235 | 0.641399134328 | 0.394112002242 | 4.70435890091 | 71.6254400261 | unavailable | no | 2024 |
| 249 | 5.27691388545 | 0.641404713042 | 0.39411543012 | 4.70672965632 | 71.6615355712 | unavailable | no | 2024 |
| 250 | 5.27671154228 | 0.64140473109 | 0.39411544121 | 4.70295435126 | 71.6040552872 | unavailable | no | 2024 |
| 251 | 5.27675591751 | 0.641409608133 | 0.394118437941 | 4.70312247493 | 71.6066150264 | unavailable | no | 2024 |
| 257 | 5.27680483509 | 0.641480738955 | 0.394162144752 | 4.69518865995 | 71.4858200357 | unavailable | no | 2024 |
| 258 | 5.27665586288 | 0.641435373558 | 0.39413426968 | 4.69812290448 | 71.5304948915 | unavailable | no | 2024 |
| 259 | 5.27681253868 | 0.641446609293 | 0.394141173553 | 4.69940479652 | 71.5500121273 | unavailable | no | 2024 |
| 260 | 5.27717734778 | 0.641413825329 | 0.394121029226 | 4.71054086328 | 71.7195624738 | unavailable | no | 2024 |
| 261 | 5.27663780824 | 0.641423987711 | 0.39412727357 | 4.699215817 | 71.5471348508 | unavailable | no | 2024 |
| 262 | 5.27665087173 | 0.641407697221 | 0.394117263769 | 4.70150160588 | 71.5819367521 | unavailable | no | 2024 |
| 263 | 5.27665100548 | 0.641407661375 | 0.394117241743 | 4.70150858759 | 71.582043051 | unavailable | no | 2024 |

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
| ideal | capex\_MUSD = 3.94111966933, opex\_MUSD\_y = 4.05230469847, co2e\_kg\_t = 429.820710944 |
| nadir | capex\_MUSD = 4.02493421503, opex\_MUSD\_y = 4.07479299979, co2e\_kg\_t = 433.599775778 |
| asf\_scores | 2 = 0.434536128747, 104 = 1, 105 = 0.633798902721, 106 = 0.492111419006, 110 = 0.500415053723, 112 = 0.456158988057, 115 = 0.516513522152, 117 = 0.476410324772, 118 = 0.495347352347, 119 = 0.504208988981, 120 = 0.615353944629, 124 = 0.309545119715, 127 = 0.176774671491, 128 = 0.0108777626254, 129 = 0.0739410232423, 130 = 0.139859824492, 131 = 0.659818774882, 136 = 0.131265862953, 137 = 0.114214715292, 139 = 0.124698672076, 140 = 0.132527988096, 141 = 0.126141104057, 143 = 0.129160006869, 145 = 0.0655107455038, 149 = 0.631079309726, 151 = 0.117946814928, 153 = 0.138523491931, 155 = 0.127815070578, 156 = 0.13086262366, 158 = 0.131058939077, 159 = 0.13319321955, 160 = 0.132530956323, 162 = 0.134156789332, 163 = 0.135519359577, 164 = 0.137446077855, 165 = 0.14024770745, 166 = 0.136506910571, 167 = 0.13664199629, 169 = 0.166930917831, 172 = 0.712342484685, 175 = 0.764582222727, 176 = 0.816473709667, 177 = 0.88929644472, 178 = 0.99122484104, 181 = 0.966525866722, 183 = 0.940419795592, 184 = 1, 185 = 0.995018991839, 187 = 0.996581062683, 188 = 0.997509798384, 190 = 0.999494076903, 191 = 0.999501998404, 193 = 0.101313859905, 200 = 0.633403744467, 202 = 0.620210426888, 203 = 0.160381981468, 204 = 0.173486041379, 206 = 0.616240528036, 208 = 0.170673680471, 209 = 0.171149858924, 211 = 0.175121967923, 212 = 0.615452240026, 213 = 0.174417607379, 214 = 0.614515925781, 220 = 0.00803065598088, 223 = 0.0138317709637, 224 = 0.184632733702, 226 = 0.864563764217, 227 = 0.169330735697, 228 = 0.888127560365, 229 = 0.33162460071, 230 = 0.331956015095, 231 = 0.332356324794, 232 = 0.335424288552, 233 = 0.411569042206, 234 = 0.411335371145, 235 = 0.41148202941, 236 = 0.581850814283, 240 = 0.199679897991, 241 = 0.199290566374, 242 = 0.190771177284, 243 = 0.797700006918, 244 = 0.357536043984, 245 = 0.33750380098, 246 = 0.337102801112, 247 = 0.340230519964, 248 = 0.473804933743, 249 = 0.578978581866, 250 = 0.411099156548, 251 = 0.418358336543, 257 = 0.062397888627, 258 = 0.194893886618, 259 = 0.251396878703, 260 = 0.748048473945, 261 = 0.243999346098, 262 = 0.346367209995, 263 = 0.346679263826 |
| asf\_alternatives | multiplication = ids = 220, scores = 2 = 0.434536128747, 104 = 1, 105 = 0.633798902721, 106 = 0.492111419006, 110 = 0.500415053723, 112 = 0.456158988057, 115 = 0.516513522152, 117 = 0.476410324772, 118 = 0.495347352347, 119 = 0.504208988981, 120 = 0.615353944629, 124 = 0.309545119715, 127 = 0.176774671491, 128 = 0.0108777626254, 129 = 0.0739410232423, 130 = 0.139859824492, 131 = 0.659818774882, 136 = 0.131265862953, 137 = 0.114214715292, 139 = 0.124698672076, 140 = 0.132527988096, 141 = 0.126141104057, 143 = 0.129160006869, 145 = 0.0655107455038, 149 = 0.631079309726, 151 = 0.117946814928, 153 = 0.138523491931, 155 = 0.127815070578, 156 = 0.13086262366, 158 = 0.131058939077, 159 = 0.13319321955, 160 = 0.132530956323, 162 = 0.134156789332, 163 = 0.135519359577, 164 = 0.137446077855, 165 = 0.14024770745, 166 = 0.136506910571, 167 = 0.13664199629, 169 = 0.166930917831, 172 = 0.712342484685, 175 = 0.764582222727, 176 = 0.816473709667, 177 = 0.88929644472, 178 = 0.99122484104, 181 = 0.966525866722, 183 = 0.940419795592, 184 = 1, 185 = 0.995018991839, 187 = 0.996581062683, 188 = 0.997509798384, 190 = 0.999494076903, 191 = 0.999501998404, 193 = 0.101313859905, 200 = 0.633403744467, 202 = 0.620210426888, 203 = 0.160381981468, 204 = 0.173486041379, 206 = 0.616240528036, 208 = 0.170673680471, 209 = 0.171149858924, 211 = 0.175121967923, 212 = 0.615452240026, 213 = 0.174417607379, 214 = 0.614515925781, 220 = 0.00803065598088, 223 = 0.0138317709637, 224 = 0.184632733702, 226 = 0.864563764217, 227 = 0.169330735697, 228 = 0.888127560365, 229 = 0.33162460071, 230 = 0.331956015095, 231 = 0.332356324794, 232 = 0.335424288552, 233 = 0.411569042206, 234 = 0.411335371145, 235 = 0.41148202941, 236 = 0.581850814283, 240 = 0.199679897991, 241 = 0.199290566374, 242 = 0.190771177284, 243 = 0.797700006918, 244 = 0.357536043984, 245 = 0.33750380098, 246 = 0.337102801112, 247 = 0.340230519964, 248 = 0.473804933743, 249 = 0.578978581866, 250 = 0.411099156548, 251 = 0.418358336543, 257 = 0.062397888627, 258 = 0.194893886618, 259 = 0.251396878703, 260 = 0.748048473945, 261 = 0.243999346098, 262 = 0.346367209995, 263 = 0.346679263826, division = ids = 220, scores = 2 = 0.434536128747, 104 = 1, 105 = 0.633798902721, 106 = 0.492111419006, 110 = 0.500415053723, 112 = 0.456158988057, 115 = 0.516513522152, 117 = 0.476410324772, 118 = 0.495347352347, 119 = 0.504208988981, 120 = 0.615353944629, 124 = 0.309545119715, 127 = 0.176774671491, 128 = 0.0108777626254, 129 = 0.0739410232423, 130 = 0.139859824492, 131 = 0.659818774882, 136 = 0.131265862953, 137 = 0.114214715292, 139 = 0.124698672076, 140 = 0.132527988096, 141 = 0.126141104057, 143 = 0.129160006869, 145 = 0.0655107455038, 149 = 0.631079309726, 151 = 0.117946814928, 153 = 0.138523491931, 155 = 0.127815070578, 156 = 0.13086262366, 158 = 0.131058939077, 159 = 0.13319321955, 160 = 0.132530956323, 162 = 0.134156789332, 163 = 0.135519359577, 164 = 0.137446077855, 165 = 0.14024770745, 166 = 0.136506910571, 167 = 0.13664199629, 169 = 0.166930917831, 172 = 0.712342484685, 175 = 0.764582222727, 176 = 0.816473709667, 177 = 0.88929644472, 178 = 0.99122484104, 181 = 0.966525866722, 183 = 0.940419795592, 184 = 1, 185 = 0.995018991839, 187 = 0.996581062683, 188 = 0.997509798384, 190 = 0.999494076903, 191 = 0.999501998404, 193 = 0.101313859905, 200 = 0.633403744467, 202 = 0.620210426888, 203 = 0.160381981468, 204 = 0.173486041379, 206 = 0.616240528036, 208 = 0.170673680471, 209 = 0.171149858924, 211 = 0.175121967923, 212 = 0.615452240026, 213 = 0.174417607379, 214 = 0.614515925781, 220 = 0.00803065598088, 223 = 0.0138317709637, 224 = 0.184632733702, 226 = 0.864563764217, 227 = 0.169330735697, 228 = 0.888127560365, 229 = 0.33162460071, 230 = 0.331956015095, 231 = 0.332356324794, 232 = 0.335424288552, 233 = 0.411569042206, 234 = 0.411335371145, 235 = 0.41148202941, 236 = 0.581850814283, 240 = 0.199679897991, 241 = 0.199290566374, 242 = 0.190771177284, 243 = 0.797700006918, 244 = 0.357536043984, 245 = 0.33750380098, 246 = 0.337102801112, 247 = 0.340230519964, 248 = 0.473804933743, 249 = 0.578978581866, 250 = 0.411099156548, 251 = 0.418358336543, 257 = 0.062397888627, 258 = 0.194893886618, 259 = 0.251396878703, 260 = 0.748048473945, 261 = 0.243999346098, 262 = 0.346367209995, 263 = 0.346679263826, zero\_weight\_divisor = 1e-10 |
| recommendation\_status | selected |
| recommended\_ids | 220 |
| recommended\_case\_id | 220 |
| knee\_ids | 214, 220, 227 |
| knee\_basis | pymoo.HighTradeoffPoints on the normalized verified front. |
| extreme\_ids | capex\_MUSD = 117, opex\_MUSD\_y = 184, co2e\_kg\_t = 184 |
| tac\_minimal\_ids | 220 |
| settings\_identity\_sha256 | 84d7535ae0bd50b5c50215c89815079d0c68302ad4ee63ab8cae6e638a89dca1 |

### Financing sensitivities and payback

| Record | Value |
| --- | --- |
| 1 | kind = annualization, label = project set value: 15 % / 10 y (cf. Towler, restated), interest\_rate = 0.15, n\_life = 10, capital\_charge = 0.199252062518, tac\_minimal\_ids = 220, tac\_MUSD\_y = 2 = 4.84735815715, 104 = 4.86013920983, 105 = 4.85183879667, 106 = 4.84864830954, 110 = 4.84883495303, 112 = 4.847843293, 115 = 4.84929439548, 117 = 4.84829458015, 118 = 4.84872103816, 119 = 4.8489684917, 120 = 4.85142257839, 124 = 4.84455848448, 127 = 4.84160672021, 128 = 4.83795395222, 129 = 4.83905056263, 130 = 4.83999152492, 131 = 4.84865745582, 136 = 4.83984462488, 137 = 4.83956240906, 139 = 4.8397359905, 140 = 4.84010235924, 141 = 4.83992548474, 143 = 4.83980978945, 145 = 4.8387612706, 149 = 4.84818090731, 151 = 4.83962584698, 153 = 4.83996942085, 155 = 4.83979133409, 156 = 4.84008270071, 158 = 4.83996283719, 159 = 4.83987650787, 160 = 4.83986555245, 162 = 4.83989244768, 163 = 4.83991498808, 164 = 4.83994686118, 165 = 4.8399979407, 166 = 4.83997157026, 167 = 4.83993355947, 169 = 4.84043465747, 172 = 4.84952467619, 175 = 4.85038926423, 176 = 4.85124684368, 177 = 4.85244978207, 178 = 4.85413593445, 181 = 4.85409211561, 183 = 4.85329536982, 184 = 4.85428114231, 185 = 4.85426068622, 187 = 4.85422456627, 188 = 4.85427089806, 190 = 4.85427277031, 191 = 4.85427908967, 193 = 4.83935074367, 200 = 4.84821928728, 202 = 4.84800347395, 203 = 4.8403263062, 204 = 4.84054400216, 206 = 4.84808575635, 208 = 4.84072386865, 209 = 4.84050534408, 211 = 4.84057107295, 212 = 4.84792433335, 213 = 4.84059508553, 214 = 4.84790887289, 220 = 4.83780826719, 223 = 4.83807655587, 224 = 4.84178075067, 226 = 4.85706296472, 227 = 4.84144283266, 228 = 4.85759778641, 229 = 4.84505133095, 230 = 4.84505873239, 231 = 4.8450676726, 232 = 4.84515024932, 233 = 4.84684329427, 234 = 4.84683805835, 235 = 4.84684134455, 236 = 4.85066711762, 240 = 4.84214158334, 241 = 4.84213301598, 242 = 4.84191679378, 243 = 4.85557107467, 244 = 4.84563034425, 245 = 4.84518264775, 246 = 4.84518807734, 247 = 4.84525785922, 248 = 4.84823605968, 249 = 4.85060806649, 250 = 4.84683276549, 251 = 4.84700198316, 257 = 4.83908412407, 258 = 4.84200819234, 259 = 4.84329260476, 260 = 4.8544213175, 261 = 4.84309855082, 262 = 4.84538068545, 263 = 4.84538765913 |
| 2 | kind = annualization, label = project set value: 3 % / 20 y (Green Book social rate), interest\_rate = 0.03, n\_life = 20, capital\_charge = 0.0672157075969, tac\_minimal\_ids = 220, tac\_MUSD\_y = 2 = 4.32698359841, 104 = 4.33972175661, 105 = 4.33146453068, 106 = 4.32827681102, 110 = 4.32846351491, 112 = 4.3274694801, 115 = 4.32885840418, 117 = 4.3279235047, 118 = 4.32834956748, 119 = 4.32856510044, 120 = 4.33104925504, 124 = 4.3241765286, 127 = 4.32120222224, 128 = 4.31749674867, 129 = 4.31786121389, 130 = 4.31807268134, 131 = 4.32098445163, 136 = 4.31802088696, 137 = 4.3179273688, 139 = 4.31798492884, 140 = 4.31826465392, 141 = 4.3181584603, 143 = 4.31800935612, 145 = 4.31766521609, 149 = 4.32082595034, 151 = 4.31794950519, 153 = 4.31806536589, 155 = 4.31800578459, 156 = 4.31826342526, 158 = 4.3181413892, 159 = 4.31803144072, 160 = 4.31802781429, 162 = 4.31803671713, 163 = 4.31804417855, 164 = 4.3180547295, 165 = 4.31807480459, 166 = 4.31808983193, 167 = 4.31805032621, 169 = 4.31821622982, 172 = 4.32127041484, 175 = 4.32155688831, 176 = 4.32184020714, 177 = 4.32223724784, 178 = 4.32279540278, 181 = 4.32302491681, 183 = 4.3225170756, 184 = 4.32284349977, 185 = 4.32287816633, 187 = 4.32282475962, 188 = 4.32286081349, 190 = 4.32284072659, 191 = 4.32284695829, 193 = 4.3178584716, 200 = 4.32083860679, 202 = 4.3207687982, 203 = 4.3181803528, 204 = 4.31825303179, 206 = 4.32089501375, 208 = 4.31846402147, 209 = 4.31824022724, 211 = 4.3182619985, 212 = 4.32074231439, 213 = 4.31829380593, 214 = 4.32073721572, 220 = 4.31734831995, 223 = 4.31758316558, 224 = 4.32137803129, 226 = 4.33666573206, 227 = 4.32103600616, 228 = 4.3371972988, 229 = 4.32467181601, 230 = 4.32467925158, 231 = 4.32468823292, 232 = 4.32476180845, 233 = 4.3264676568, 234 = 4.32646240832, 235 = 4.3264657024, 236 = 4.33029514097, 240 = 4.32172398889, 241 = 4.32171529693, 242 = 4.32151539976, 243 = 4.33516604762, 244 = 4.32525327521, 245 = 4.32480372683, 246 = 4.32479958271, 247 = 4.32486973251, 248 = 4.32786493762, 249 = 4.33023241838, 250 = 4.32645710273, 251 = 4.32662236363, 257 = 4.31864679567, 258 = 4.32160766916, 259 = 4.32288296596, 260 = 4.33403827653, 261 = 4.32270726505, 262 = 4.32500261626, 263 = 4.32500961901 |
| 3 | kind = payback, label = Simple payback, n\_payback = 3, capital\_charge = 0.333333333333, tac\_minimal\_ids = 220, tac\_MUSD\_y = 2 = 5.37579202809, 104 = 5.38861663959, 105 = 5.38027237033, 106 = 5.37707907287, 110 = 5.37726565502, 112 = 5.37627640656, 115 = 5.37779065042, 117 = 5.37672491385, 118 = 5.37715177321, 119 = 5.37743164171, 120 = 5.37985519482, 124 = 5.37299986714, 127 = 5.37007099407, 128 = 5.36647174793, 129 = 5.36831184265, 130 = 5.36999359784, 131 = 5.38450280705, 136 = 5.36975011921, 137 = 5.36927628325, 139 = 5.36956768299, 140 = 5.37002203728, 141 = 5.36977338722, 143 = 5.36969161825, 145 = 5.36792781149, 149 = 5.38370328556, 151 = 5.36938166236, 153 = 5.36995647612, 155 = 5.36965804854, 156 = 5.36998366345, 158 = 5.36986600611, 159 = 5.36980366175, 160 = 5.36978526385, 162 = 5.36983043013, 163 = 5.36986828303, 164 = 5.36992180852, 165 = 5.37000437264, 166 = 5.36993596327, 167 = 5.36989947057, 169 = 5.37074095428, 172 = 5.38596028681, 175 = 5.38741194298, 176 = 5.38885267693, 177 = 5.39087399435, 178 = 5.39370561406, 181 = 5.39338422912, 183 = 5.39229410432, 184 = 5.39394943682, 185 = 5.39387300435, 187 = 5.39385443889, 188 = 5.39391120777, 190 = 5.39393537927, 191 = 5.39394178765, 193 = 5.36891963856, 200 = 5.38376778743, 202 = 5.38340370812, 203 = 5.37055900632, 204 = 5.37092396519, 206 = 5.38344137695, 208 = 5.37107222649, 209 = 5.37085905319, 211 = 5.37096942047, 212 = 5.3832710952, 213 = 5.37098551747, 214 = 5.38324511248, 220 = 5.36632884909, 223 = 5.36663109877, 224 = 5.37024321839, 226 = 5.38551986076, 227 = 5.36990947111, 228 = 5.38605798781, 229 = 5.37349023485, 230 = 5.37349760163, 231 = 5.37350650008, 232 = 5.3735982174, 233 = 5.37527826066, 234 = 5.37527303749, 235 = 5.37527631568, 236 = 5.37909836647, 240 = 5.3706191565, 241 = 5.37061071569, 242 = 5.37037791561, 243 = 5.38403588581, 244 = 5.37406676437, 245 = 5.37362094844, 246 = 5.37363610001, 247 = 5.37370550828, 248 = 5.37666644073, 249 = 5.37904304368, 250 = 5.37526775754, 251 = 5.37544099327, 257 = 5.36758173683, 258 = 5.37046842985, 259 = 5.37176209907, 260 = 5.38286380204, 261 = 5.37154940785, 262 = 5.37381812122, 263 = 5.37382506536 |

### Carbon-price baselines

Each price needs a reduction in CO₂e against its TAC-minimal baseline. Baselines with zero or negative avoided CO₂e have undefined prices.

| Subject | TAC-minimal baseline | USD/t CO₂e avoided |
| --- | --- | --- |
| 2 | 220 | unavailable |
| 104 | 220 | unavailable |
| 105 | 220 | unavailable |
| 106 | 220 | unavailable |
| 110 | 220 | unavailable |
| 112 | 220 | unavailable |
| 115 | 220 | unavailable |
| 117 | 220 | unavailable |
| 118 | 220 | unavailable |
| 119 | 220 | unavailable |
| 120 | 220 | unavailable |
| 124 | 220 | unavailable |
| 127 | 220 | unavailable |
| 128 | 220 | unavailable |
| 129 | 220 | unavailable |
| 130 | 220 | 8146.14020458 |
| 131 | 220 | 21616.1850678 |
| 136 | 220 | 6779.88508856 |
| 137 | 220 | 6629.94736956 |
| 139 | 220 | 6746.06503014 |
| 140 | 220 | unavailable |
| 141 | 220 | unavailable |
| 143 | 220 | 6769.27664205 |
| 145 | 220 | 8982.18517821 |
| 149 | 220 | 23141.7322349 |
| 151 | 220 | 7173.80474062 |
| 153 | 220 | 8154.69691394 |
| 155 | 220 | 7881.11723197 |
| 156 | 220 | unavailable |
| 158 | 220 | unavailable |
| 159 | 220 | 6789.41116607 |
| 160 | 220 | 6786.15701744 |
| 162 | 220 | 6794.11046084 |
| 163 | 220 | 6800.68594668 |
| 164 | 220 | 6809.84955674 |
| 165 | 220 | 8143.65265925 |
| 166 | 220 | unavailable |
| 167 | 220 | 6806.04437194 |
| 169 | 220 | 6934.17626058 |
| 172 | 220 | 18312.55864 |
| 175 | 220 | 16650.5642884 |
| 176 | 220 | 15240.7505785 |
| 177 | 220 | 13779.7084752 |
| 178 | 220 | 12676.7532339 |
| 181 | 220 | unavailable |
| 183 | 220 | 13154.6589901 |
| 184 | 220 | 12605.6034165 |
| 185 | 220 | 35201.0419605 |
| 187 | 220 | 12632.9685928 |
| 188 | 220 | 18555.6363713 |
| 190 | 220 | 12609.6246489 |
| 191 | 220 | 13468.6028514 |
| 193 | 220 | 7144.75301249 |
| 200 | 220 | 22912.7365991 |
| 202 | 220 | 25679.2638407 |
| 203 | 220 | 6908.79230473 |
| 204 | 220 | 7156.15770701 |
| 206 | 220 | unavailable |
| 208 | 220 | unavailable |
| 209 | 220 | 7149.0209034 |
| 211 | 220 | 7161.10856868 |
| 212 | 220 | 25929.3577913 |
| 213 | 220 | unavailable |
| 214 | 220 | 26055.3655498 |
| 220 | 220 | unavailable |
| 223 | 220 | unavailable |
| 224 | 220 | unavailable |
| 226 | 220 | unavailable |
| 227 | 220 | unavailable |
| 228 | 220 | unavailable |
| 229 | 220 | unavailable |
| 230 | 220 | unavailable |
| 231 | 220 | unavailable |
| 232 | 220 | unavailable |
| 233 | 220 | unavailable |
| 234 | 220 | unavailable |
| 235 | 220 | unavailable |
| 236 | 220 | unavailable |
| 240 | 220 | unavailable |
| 241 | 220 | unavailable |
| 242 | 220 | unavailable |
| 243 | 220 | unavailable |
| 244 | 220 | unavailable |
| 245 | 220 | unavailable |
| 246 | 220 | unavailable |
| 247 | 220 | unavailable |
| 248 | 220 | unavailable |
| 249 | 220 | unavailable |
| 250 | 220 | unavailable |
| 251 | 220 | unavailable |
| 257 | 220 | unavailable |
| 258 | 220 | unavailable |
| 259 | 220 | unavailable |
| 260 | 220 | unavailable |
| 261 | 220 | unavailable |
| 262 | 220 | unavailable |
| 263 | 220 | unavailable |

### Workbook reference carbon prices

| Reference | Value | Unit | USD per currency unit | FX date | USD/t CO₂e | Price year | Basis | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EU ETS allowance, 2025 average | 74 | EUR/t CO2e | 1.13 | 2025 | 83.62 | 2025 | allowance price | ESMA, EU carbon markets 2026 (ESMA50-481369926-34622, 9 Jul 2026): 2025 average EUA spot price EUR 74/t; fx: ECB euro reference rate, 2025 annual average 1.1300 USD/EUR |
| UK appraisal central value, 2025 | 312.19 | GBP/t CO2e | 1.3185 | 2025 | 411.622515 | 2025 | appraisal value used with a 3 % social discount rate | DESNZ, valuation of energy use and greenhouse gas emissions for appraisal, data tables 1 to 18 (Oct 2026), Table 3: central 2025, 2025 prices, GBP 312.19/t; fx: Bank of England XUAAUSS, 2025 annual average 1.3185 USD/GBP |
| UK ETS official carbon price, 2026 | 49.41 | GBP/t CO2e | 1.3292 | 2026-10 | 65.675772 | 2026 | allowance price | UK ETS Authority determination for 2026 (GOV.UK, 28 Nov 2025): GBP 49.41/t, set for civil penalties from the 2026 UKA December futures; fx: Bank of England XUMAUSS, October 2026 monthly average 1.3292 USD/GBP (no 2026 annual yet) |

UK appraisal values use the Green Book’s 3% social rate. Comparison with a private capital charge is limited. Carbon prices are comparison values.

## Verification and outcomes

Search identity. 14e60156e982e20cc326e32988481a318a75225d9d910d200643b595c171b62b. Base case. cs4\_separation-591d8de238d23e04.

F1 outcome. verified\_front. Phase 1 complete. yes.

### Constraint diagnostics and least-violating designs

Disposition. verified\_front.

No outcome constraint has a recorded observation.

Least-violating subjects. 1, 2, 3, 4, 5, 6, 10, 11, 16, 17, 20, 21, 22, 24, 25, 26, 27, 28, 30, 31, 33, 34, 35, 37, 38, 39, 40, 42, 44, 47, 48, 49, 50, 52, 53, 55, 56, 57, 96, 97, 98, 99, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111, 112, 113, 114, 115, 116, 117, 118, 119, 120, 122, 123, 124, 125, 126, 127, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 148, 149, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165, 166, 167, 168, 169, 170, 171, 172, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192, 193, 194, 195, 196, 197, 198, 200, 201, 202, 203, 204, 205, 206, 207, 208, 209, 210, 211, 212, 213, 214, 215, 216, 217, 218, 219, 220, 221, 222, 223, 224, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262, 263. Sum of negative scaled-slack magnitudes. 0.

| Subject | Variable | Bound | Value | Unit | Source |
| --- | --- | --- | --- | --- | --- |
| 2 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 2 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 3 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 4 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 4 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 5 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 10 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 16 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 17 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 17 | Feed\_heater\_T\_out | lower | 80 | C | default:UT-01 |
| 96 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 97 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 97 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 99 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 99 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 100 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 102 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 103 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 103 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 104 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 104 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 105 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 105 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 106 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 106 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 107 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 109 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 110 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 110 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 111 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 112 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 112 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 114 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 116 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 117 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 117 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 118 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 118 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 120 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 120 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 122 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 123 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 124 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 124 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 125 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 126 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 127 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 128 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 129 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 130 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 130 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 131 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 131 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 133 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 134 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 135 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 136 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 136 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 137 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 137 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 139 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 139 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 140 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 141 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 143 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 143 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 144 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 145 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 145 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 146 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 148 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 149 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 149 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 150 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 151 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 151 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 152 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 153 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 153 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 154 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 155 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 155 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 156 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 157 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 158 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 159 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 159 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 160 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 160 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 161 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 162 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 162 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 163 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 163 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 164 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 164 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 165 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 165 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 166 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 167 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 167 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 168 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 169 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 169 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 170 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 171 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 172 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 172 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 174 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 175 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 175 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 176 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 176 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 177 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 177 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 178 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 178 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 179 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 180 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 181 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 182 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 183 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 183 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 184 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 184 | Feed\_heater\_T\_out | lower | 80 | C | default:UT-01 |
| 184 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 185 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 186 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 187 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 187 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 188 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 189 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 190 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 190 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 191 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 192 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 193 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 193 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 194 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 195 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 196 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 197 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 198 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 200 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 200 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 201 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 202 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 202 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 203 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 203 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 204 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 204 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 205 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 206 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 207 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 208 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 209 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 209 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 210 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 211 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 211 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 212 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 212 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 213 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 214 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 214 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 215 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 215 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 216 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 216 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 217 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 217 | Feed\_heater\_T\_out | lower | 80 | C | default:UT-01 |
| 218 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 218 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 219 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 219 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 219 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 220 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 220 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 220 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 221 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 221 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 222 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 222 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 223 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 223 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 224 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 224 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 226 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 226 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 227 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 227 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 228 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 228 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 229 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 229 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 230 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 230 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 231 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 231 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 232 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 233 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 233 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 234 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 234 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 235 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 235 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 236 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 236 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 237 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 237 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 238 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 238 | Feed\_heater\_T\_out | lower | 80 | C | default:UT-01 |
| 239 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 239 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 240 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 241 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 242 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 242 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 243 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 244 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 244 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 245 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 245 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 246 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 247 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 248 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 248 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 249 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 250 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 250 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 251 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 252 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 252 | Feed\_heater\_T\_out | lower | 80 | C | default:UT-01 |
| 253 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 253 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 254 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 254 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 255 | Feed\_cooler\_T\_out | upper | 45 | C | default:HX-07 |
| 255 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 256 | Feed\_cooler\_T\_out | lower | 34 | C | default:HX-07 |
| 256 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 257 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 257 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 258 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 258 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 259 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 260 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 260 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 261 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 261 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 262 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 262 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |
| 263 | Feed\_heater\_T\_out | upper | 110 | C | default:UT-01 |
| 263 | Distillation\_column\_P\_top | upper | 180 | kPa | derived:a1 Distillation\_column\_P\_top |

### Base-row gate and signed slacks

| Field | Recorded value |
| --- | --- |
| status | ok |
| failure\_label | unavailable |
| hidden | solver\_idle = yes, sentinels = 0, unknown = none, columns = Distillation column = yes, degrees\_of\_freedom = Distillation column = 0, recycles = none, balance\_rel\_error = 3.93703404155e-16, purity\_spec\_met = yes, product\_flow\_kgmole\_h = 68.6105919398, over\_specified = no, com\_error = unavailable, timeout = no |
| slacks | none |
| scaled\_slacks | none |
| slack\_errors | none |
| plausibility\_flags | none |

| Metric | ε in metric unit |
| --- | --- |
| CapEx (MUSD) | 0.000610038681178 |
| OpEx (MUSD/y) | 0.000521847209097 |
| CO₂e (kg/t product) | 0.0831981941008 |
| Energy (GJ/t product) | 0.00158997659142 |
| Product purity (mole fraction) | 8.67241370717e-07 |

Constraint tolerances are unavailable.

### Nearest-rank 95th percentile and linear interpolation

F1 uses nearest rank. For n sorted absolute paired discrepancies, the 95th percentile is the value at rank ceil(0.95 × n), counting from one. Each component requires 20 usable pairs. The linear-interpolation comparison uses the same cold observations.

| Channel | Quantity | Usable pairs | Nearest-rank width | Linear width | Width unit | Physical scale | Physical unit | Nearest-rank physical width | Linear physical width |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| objectives | capex\_MUSD | 38 | 0.000610038681178 | 0.000438111048113 | MUSD (CapEx, study estimate) | unavailable | unavailable | unavailable | unavailable |
| objectives | opex\_MUSD\_y | 38 | 0.000521847209097 | 0.000369654756715 | MUSD/y | unavailable | unavailable | unavailable | unavailable |
| objectives | co2e\_kg\_t | 38 | 0.0831981941008 | 0.059168118081 | kg CO2e per tonne of product | unavailable | unavailable | unavailable | unavailable |

| Subject | Nearest-rank front | Nearest-rank disposition | Nearest-rank at limit | Linear front | Linear disposition | Linear at limit | Affected objectives | Affected constraints |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 115 | yes | verified\_front | none | no | dominated | none | capex\_MUSD, co2e\_kg\_t, opex\_MUSD\_y | none |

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
| nearest\_rank | 2, 104, 105, 106, 110, 112, 115, 117, 118, 119, 120, 124, 127, 128, 129, 130, 131, 136, 137, 139, 140, 141, 143, 145, 149, 151, 153, 155, 156, 158, 159, 160, 162, 163, 164, 165, 166, 167, 169, 172, 175, 176, 177, 178, 181, 183, 184, 185, 187, 188, 190, 191, 193, 200, 202, 203, 204, 206, 208, 209, 211, 212, 213, 214, 220, 223, 224, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 257, 258, 259, 260, 261, 262, 263 | 2, 104, 105, 106, 110, 112, 115, 117, 118, 119, 120, 124, 127, 128, 129, 130, 131, 136, 137, 139, 140, 141, 143, 145, 149, 151, 153, 155, 156, 158, 159, 160, 162, 163, 164, 165, 166, 167, 169, 172, 175, 176, 177, 178, 181, 183, 184, 185, 187, 188, 190, 191, 193, 200, 202, 203, 204, 206, 208, 209, 211, 212, 213, 214, 220, 223, 224, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 257, 258, 259, 260, 261, 262, 263 | none | 2 = none, 104 = none, 105 = none, 106 = none, 110 = none, 112 = none, 115 = none, 117 = none, 118 = none, 119 = none, 120 = none, 124 = none, 127 = none, 128 = none, 129 = none, 130 = none, 131 = none, 136 = none, 137 = none, 139 = none, 140 = none, 141 = none, 143 = none, 145 = none, 149 = none, 151 = none, 153 = none, 155 = none, 156 = none, 158 = none, 159 = none, 160 = none, 162 = none, 163 = none, 164 = none, 165 = none, 166 = none, 167 = none, 169 = none, 172 = none, 175 = none, 176 = none, 177 = none, 178 = none, 181 = none, 183 = none, 184 = none, 185 = none, 187 = none, 188 = none, 190 = none, 191 = none, 193 = none, 200 = none, 202 = none, 203 = none, 204 = none, 206 = none, 208 = none, 209 = none, 211 = none, 212 = none, 213 = none, 214 = none, 220 = none, 223 = none, 224 = none, 226 = none, 227 = none, 228 = none, 229 = none, 230 = none, 231 = none, 232 = none, 233 = none, 234 = none, 235 = none, 236 = none, 240 = none, 241 = none, 242 = none, 243 = none, 244 = none, 245 = none, 246 = none, 247 = none, 248 = none, 249 = none, 250 = none, 251 = none, 257 = none, 258 = none, 259 = none, 260 = none, 261 = none, 262 = none, 263 = none | none |
| linear | 2, 104, 105, 106, 110, 112, 117, 118, 119, 120, 124, 127, 128, 129, 130, 131, 136, 137, 139, 140, 141, 143, 145, 149, 151, 153, 155, 156, 158, 159, 160, 162, 163, 164, 165, 166, 167, 169, 172, 175, 176, 177, 178, 181, 183, 184, 185, 187, 188, 190, 191, 193, 200, 202, 203, 204, 206, 208, 209, 211, 212, 213, 214, 220, 223, 224, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 257, 258, 259, 260, 261, 262, 263 | 2, 104, 105, 106, 110, 112, 117, 118, 119, 120, 124, 127, 128, 129, 130, 131, 136, 137, 139, 140, 141, 143, 145, 149, 151, 153, 155, 156, 158, 159, 160, 162, 163, 164, 165, 166, 167, 169, 172, 175, 176, 177, 178, 181, 183, 184, 185, 187, 188, 190, 191, 193, 200, 202, 203, 204, 206, 208, 209, 211, 212, 213, 214, 220, 223, 224, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 257, 258, 259, 260, 261, 262, 263 | none | 2 = none, 104 = none, 105 = none, 106 = none, 110 = none, 112 = none, 117 = none, 118 = none, 119 = none, 120 = none, 124 = none, 127 = none, 128 = none, 129 = none, 130 = none, 131 = none, 136 = none, 137 = none, 139 = none, 140 = none, 141 = none, 143 = none, 145 = none, 149 = none, 151 = none, 153 = none, 155 = none, 156 = none, 158 = none, 159 = none, 160 = none, 162 = none, 163 = none, 164 = none, 165 = none, 166 = none, 167 = none, 169 = none, 172 = none, 175 = none, 176 = none, 177 = none, 178 = none, 181 = none, 183 = none, 184 = none, 185 = none, 187 = none, 188 = none, 190 = none, 191 = none, 193 = none, 200 = none, 202 = none, 203 = none, 204 = none, 206 = none, 208 = none, 209 = none, 211 = none, 212 = none, 213 = none, 214 = none, 220 = none, 223 = none, 224 = none, 226 = none, 227 = none, 228 = none, 229 = none, 230 = none, 231 = none, 232 = none, 233 = none, 234 = none, 235 = none, 236 = none, 240 = none, 241 = none, 242 = none, 243 = none, 244 = none, 245 = none, 246 = none, 247 = none, 248 = none, 249 = none, 250 = none, 251 = none, 257 = none, 258 = none, 259 = none, 260 = none, 261 = none, 262 = none, 263 = none | none |
| higher | 2, 104, 105, 106, 110, 112, 115, 117, 118, 119, 120, 124, 127, 128, 129, 130, 131, 136, 137, 139, 140, 141, 143, 145, 149, 151, 153, 155, 156, 158, 159, 160, 162, 163, 164, 165, 166, 167, 169, 172, 175, 176, 177, 178, 181, 183, 184, 185, 187, 188, 190, 191, 193, 200, 202, 203, 204, 206, 208, 209, 211, 212, 213, 214, 220, 223, 224, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 257, 258, 259, 260, 261, 262, 263 | 2, 104, 105, 106, 110, 112, 115, 117, 118, 119, 120, 124, 127, 128, 129, 130, 131, 136, 137, 139, 140, 141, 143, 145, 149, 151, 153, 155, 156, 158, 159, 160, 162, 163, 164, 165, 166, 167, 169, 172, 175, 176, 177, 178, 181, 183, 184, 185, 187, 188, 190, 191, 193, 200, 202, 203, 204, 206, 208, 209, 211, 212, 213, 214, 220, 223, 224, 226, 227, 228, 229, 230, 231, 232, 233, 234, 235, 236, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250, 251, 257, 258, 259, 260, 261, 262, 263 | none | 2 = none, 104 = none, 105 = none, 106 = none, 110 = none, 112 = none, 115 = none, 117 = none, 118 = none, 119 = none, 120 = none, 124 = none, 127 = none, 128 = none, 129 = none, 130 = none, 131 = none, 136 = none, 137 = none, 139 = none, 140 = none, 141 = none, 143 = none, 145 = none, 149 = none, 151 = none, 153 = none, 155 = none, 156 = none, 158 = none, 159 = none, 160 = none, 162 = none, 163 = none, 164 = none, 165 = none, 166 = none, 167 = none, 169 = none, 172 = none, 175 = none, 176 = none, 177 = none, 178 = none, 181 = none, 183 = none, 184 = none, 185 = none, 187 = none, 188 = none, 190 = none, 191 = none, 193 = none, 200 = none, 202 = none, 203 = none, 204 = none, 206 = none, 208 = none, 209 = none, 211 = none, 212 = none, 213 = none, 214 = none, 220 = none, 223 = none, 224 = none, 226 = none, 227 = none, 228 = none, 229 = none, 230 = none, 231 = none, 232 = none, 233 = none, 234 = none, 235 = none, 236 = none, 240 = none, 241 = none, 242 = none, 243 = none, 244 = none, 245 = none, 246 = none, 247 = none, 248 = none, 249 = none, 250 = none, 251 = none, 257 = none, 258 = none, 259 = none, 260 = none, 261 = none, 262 = none, 263 = none | none |

A missing objective, constraint reading or calibration prevents a feasibility or front claim where it can affect the result. A measured empty feasible set is reported only when F1 establishes that outcome.

| Subject | Verify row | At limit | Within ε | Max difference / archive range | Qualification | Delivered case |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | 264 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_2.hsc |
| 104 | 265 | none | yes | 0.182387985969 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_104.hsc |
| 105 | 266 | none | yes | 0.24366760957 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_105.hsc |
| 106 | 267 | none | yes | 0.138486030052 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_106.hsc |
| 110 | 268 | none | yes | 0.244343792399 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_110.hsc |
| 112 | 269 | none | yes | 0.187865805678 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_112.hsc |
| 115 | 270 | none | no | 0.49456339444 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_115.hsc |
| 117 | 271 | none | yes | 0.286773973519 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_117.hsc |
| 118 | 272 | none | yes | 0.12126566802 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_118.hsc |
| 119 | 273 | none | yes | 0.204231554646 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_119.hsc |
| 120 | 274 | none | yes | 0.0466678219261 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_120.hsc |
| 124 | 275 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_124.hsc |
| 127 | 276 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_127.hsc |
| 128 | 277 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_128.hsc |
| 129 | 278 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_129.hsc |
| 130 | 279 | none | yes | 0 |  | pareto/point\_130.hsc |
| 131 | 280 | none | yes | 0 |  | pareto/point\_131.hsc |
| 136 | 281 | none | yes | 0 |  | pareto/point\_136.hsc |
| 137 | 282 | none | yes | 0 |  | pareto/point\_137.hsc |
| 139 | 283 | none | yes | 0 |  | pareto/point\_139.hsc |
| 140 | 284 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_140.hsc |
| 141 | 285 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_141.hsc |
| 143 | 286 | none | yes | 0 |  | pareto/point\_143.hsc |
| 145 | 287 | none | yes | 0 |  | pareto/point\_145.hsc |
| 149 | 288 | none | yes | 0 |  | pareto/point\_149.hsc |
| 151 | 289 | none | yes | 0 |  | pareto/point\_151.hsc |
| 153 | 290 | none | yes | 0 |  | pareto/point\_153.hsc |
| 155 | 291 | none | yes | 0 |  | pareto/point\_155.hsc |
| 156 | 292 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_156.hsc |
| 158 | 293 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_158.hsc |
| 159 | 294 | none | yes | 0 |  | pareto/point\_159.hsc |
| 160 | 295 | none | yes | 0 |  | pareto/point\_160.hsc |
| 162 | 296 | none | yes | 0 |  | pareto/point\_162.hsc |
| 163 | 297 | none | yes | 0 |  | pareto/point\_163.hsc |
| 164 | 298 | none | yes | 0 |  | pareto/point\_164.hsc |
| 165 | 299 | none | yes | 0 |  | pareto/point\_165.hsc |
| 166 | 300 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_166.hsc |
| 167 | 301 | none | yes | 0 |  | pareto/point\_167.hsc |
| 169 | 302 | none | yes | 0 |  | pareto/point\_169.hsc |
| 172 | 303 | none | yes | 0 |  | pareto/point\_172.hsc |
| 175 | 304 | none | yes | 0 |  | pareto/point\_175.hsc |
| 176 | 305 | none | yes | 0 |  | pareto/point\_176.hsc |
| 177 | 306 | none | yes | 0 |  | pareto/point\_177.hsc |
| 178 | 307 | none | yes | 0 |  | pareto/point\_178.hsc |
| 181 | 308 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_181.hsc |
| 183 | 309 | none | yes | 0 |  | pareto/point\_183.hsc |
| 184 | 310 | none | yes | 0 |  | pareto/point\_184.hsc |
| 185 | 311 | none | yes | 0 |  | pareto/point\_185.hsc |
| 187 | 312 | none | yes | 0 |  | pareto/point\_187.hsc |
| 188 | 313 | none | yes | 0 |  | pareto/point\_188.hsc |
| 190 | 314 | none | yes | 0 |  | pareto/point\_190.hsc |
| 191 | 315 | none | yes | 0 |  | pareto/point\_191.hsc |
| 193 | 316 | none | yes | 0 |  | pareto/point\_193.hsc |
| 200 | 317 | none | yes | 0 |  | pareto/point\_200.hsc |
| 202 | 318 | none | yes | 0 |  | pareto/point\_202.hsc |
| 203 | 319 | none | yes | 0 |  | pareto/point\_203.hsc |
| 204 | 320 | none | yes | 0 |  | pareto/point\_204.hsc |
| 206 | 321 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_206.hsc |
| 208 | 322 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_208.hsc |
| 209 | 323 | none | yes | 0 |  | pareto/point\_209.hsc |
| 211 | 324 | none | yes | 0 |  | pareto/point\_211.hsc |
| 212 | 325 | none | yes | 0 |  | pareto/point\_212.hsc |
| 213 | 326 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_213.hsc |
| 214 | 327 | none | yes | 0 |  | pareto/point\_214.hsc |
| 220 | 328 | none | yes | 0 |  | pareto/point\_220.hsc |
| 223 | 329 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_223.hsc |
| 224 | 330 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_224.hsc |
| 226 | 331 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_226.hsc |
| 227 | 332 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_227.hsc |
| 228 | 333 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_228.hsc |
| 229 | 334 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_229.hsc |
| 230 | 335 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_230.hsc |
| 231 | 336 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_231.hsc |
| 232 | 337 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_232.hsc |
| 233 | 338 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_233.hsc |
| 234 | 339 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_234.hsc |
| 235 | 340 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_235.hsc |
| 236 | 341 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_236.hsc |
| 240 | 342 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_240.hsc |
| 241 | 343 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_241.hsc |
| 242 | 344 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_242.hsc |
| 243 | 345 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_243.hsc |
| 244 | 346 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_244.hsc |
| 245 | 347 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_245.hsc |
| 246 | 348 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_246.hsc |
| 247 | 349 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_247.hsc |
| 248 | 350 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_248.hsc |
| 249 | 351 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_249.hsc |
| 250 | 352 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_250.hsc |
| 251 | 353 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_251.hsc |
| 257 | 354 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_257.hsc |
| 258 | 355 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_258.hsc |
| 259 | 356 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_259.hsc |
| 260 | 357 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_260.hsc |
| 261 | 358 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_261.hsc |
| 262 | 359 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_262.hsc |
| 263 | 360 | none | yes | 0 | CO2e is not lower than every TAC-minimal baseline. | pareto/point\_263.hsc |

Changed front membership. none.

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
| 104 | verified\_front |
| 105 | verified\_front |
| 106 | verified\_front |
| 107 | dominated |
| 108 | dominated |
| 109 | dominated |
| 110 | verified\_front |
| 111 | dominated |
| 112 | verified\_front |
| 113 | dominated |
| 114 | dominated |
| 115 | verified\_front |
| 116 | dominated |
| 117 | verified\_front |
| 118 | verified\_front |
| 119 | verified\_front |
| 120 | verified\_front |
| 122 | dominated |
| 123 | dominated |
| 124 | verified\_front |
| 125 | dominated |
| 126 | dominated |
| 127 | verified\_front |
| 128 | verified\_front |
| 129 | verified\_front |
| 130 | verified\_front |
| 131 | verified\_front |
| 132 | dominated |
| 133 | dominated |
| 134 | dominated |
| 135 | dominated |
| 136 | verified\_front |
| 137 | verified\_front |
| 138 | dominated |
| 139 | verified\_front |
| 140 | verified\_front |
| 141 | verified\_front |
| 142 | dominated |
| 143 | verified\_front |
| 144 | dominated |
| 145 | verified\_front |
| 146 | dominated |
| 148 | dominated |
| 149 | verified\_front |
| 150 | dominated |
| 151 | verified\_front |
| 152 | dominated |
| 153 | verified\_front |
| 154 | dominated |
| 155 | verified\_front |
| 156 | verified\_front |
| 157 | dominated |
| 158 | verified\_front |
| 159 | verified\_front |
| 160 | verified\_front |
| 161 | dominated |
| 162 | verified\_front |
| 163 | verified\_front |
| 164 | verified\_front |
| 165 | verified\_front |
| 166 | verified\_front |
| 167 | verified\_front |
| 168 | dominated |
| 169 | verified\_front |
| 170 | dominated |
| 171 | dominated |
| 172 | verified\_front |
| 174 | dominated |
| 175 | verified\_front |
| 176 | verified\_front |
| 177 | verified\_front |
| 178 | verified\_front |
| 179 | dominated |
| 180 | dominated |
| 181 | verified\_front |
| 182 | dominated |
| 183 | verified\_front |
| 184 | verified\_front |
| 185 | verified\_front |
| 186 | dominated |
| 187 | verified\_front |
| 188 | verified\_front |
| 189 | dominated |
| 190 | verified\_front |
| 191 | verified\_front |
| 192 | dominated |
| 193 | verified\_front |
| 194 | dominated |
| 195 | dominated |
| 196 | dominated |
| 197 | dominated |
| 198 | dominated |
| 200 | verified\_front |
| 201 | dominated |
| 202 | verified\_front |
| 203 | verified\_front |
| 204 | verified\_front |
| 205 | dominated |
| 206 | verified\_front |
| 207 | dominated |
| 208 | verified\_front |
| 209 | verified\_front |
| 210 | dominated |
| 211 | verified\_front |
| 212 | verified\_front |
| 213 | verified\_front |
| 214 | verified\_front |
| 215 | dominated |
| 216 | dominated |
| 217 | dominated |
| 218 | dominated |
| 219 | dominated |
| 220 | verified\_front |
| 221 | dominated |
| 222 | dominated |
| 223 | verified\_front |
| 224 | verified\_front |
| 226 | verified\_front |
| 227 | verified\_front |
| 228 | verified\_front |
| 229 | verified\_front |
| 230 | verified\_front |
| 231 | verified\_front |
| 232 | verified\_front |
| 233 | verified\_front |
| 234 | verified\_front |
| 235 | verified\_front |
| 236 | verified\_front |
| 237 | dominated |
| 238 | dominated |
| 239 | dominated |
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
| 250 | verified\_front |
| 251 | verified\_front |
| 252 | dominated |
| 253 | dominated |
| 254 | dominated |
| 255 | dominated |
| 256 | dominated |
| 257 | verified\_front |
| 258 | verified\_front |
| 259 | verified\_front |
| 260 | verified\_front |
| 261 | verified\_front |
| 262 | verified\_front |
| 263 | verified\_front |

## Plausibility checks

| Subject | Criterion | Input | Evidence | Source | Disposition |
| --- | --- | --- | --- | --- | --- |
| 2 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.6666666667, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 2 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 2 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 2 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 2 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 2 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 2 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 2 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 2 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 2 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 2 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 2 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 104 | variable at bound | variable = Feed\_cooler\_T\_out, value = 41.2443650814, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 104 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 104 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 104 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 104 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 104 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 104 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 104 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 104 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 104 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 104 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 104 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 105 | variable at bound | variable = Feed\_cooler\_T\_out, value = 39.0443650814, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 105 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 105 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 105 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 105 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 105 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 105 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 105 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 105 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 105 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 105 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 105 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 106 | variable at bound | variable = Feed\_cooler\_T\_out, value = 38.0823886987, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 106 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 106 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 106 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 106 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 106 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 106 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 106 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 106 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 106 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 106 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 106 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 110 | variable at bound | variable = Feed\_cooler\_T\_out, value = 38.1407753377, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 110 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 110 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 110 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 110 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 110 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 110 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 110 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 110 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 110 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 110 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 110 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 112 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.8233162462, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 112 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 112 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 112 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 112 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 112 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 112 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 112 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 112 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 112 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 112 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 112 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 115 | variable at bound | variable = Feed\_cooler\_T\_out, value = 38.1355218944, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 115 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 115 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 115 | variable at bound | variable = Feed\_heater\_T\_out, value = 109.972600509, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 115 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.9497676, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 115 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 115 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 115 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 115 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 115 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 115 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 115 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 117 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.9723886987, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 117 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 117 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 117 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 117 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 117 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 117 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 117 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 117 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 117 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 117 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 117 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 118 | variable at bound | variable = Feed\_cooler\_T\_out, value = 38.10517534, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 118 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 118 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 118 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 118 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 118 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 118 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 118 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 118 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 118 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 118 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 118 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 119 | variable at bound | variable = Feed\_cooler\_T\_out, value = 38.1089552966, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 119 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 119 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 119 | variable at bound | variable = Feed\_heater\_T\_out, value = 109.986300255, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 119 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.9748838, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 119 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 119 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 119 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 119 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 119 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 119 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 119 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 120 | variable at bound | variable = Feed\_cooler\_T\_out, value = 38.9233162462, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 120 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 120 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 120 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 120 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 120 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 120 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 120 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 120 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 120 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 120 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 120 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 124 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.7233162462, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 124 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 124 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 124 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 124 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 124 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 124 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 124 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 124 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 124 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 124 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 124 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 127 | variable at bound | variable = Feed\_cooler\_T\_out, value = 35.6233162473, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 127 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 127 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 127 | variable at bound | variable = Feed\_heater\_T\_out, value = 109.999870851, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 127 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 127 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 127 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 127 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 127 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 127 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 127 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 127 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 128 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.0676813304, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 128 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 128 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 128 | variable at bound | variable = Feed\_heater\_T\_out, value = 109.999666494, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 128 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 128 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 128 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 128 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 128 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 128 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 128 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 128 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 129 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.067735294, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 129 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 129 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 129 | variable at bound | variable = Feed\_heater\_T\_out, value = 106.999666498, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 129 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 129 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 129 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 129 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 129 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 129 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 129 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 129 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 130 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 130 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 130 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 130 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.00535959, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 130 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 130 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 130 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 130 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 130 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 130 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 130 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 130 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 131 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 131 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 131 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 131 | variable at bound | variable = Feed\_heater\_T\_out, value = 99.7627189028, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 131 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 131 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 131 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 131 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 131 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 131 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 131 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 131 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 136 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 136 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 136 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 136 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.394641466, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 136 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 136 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 136 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 136 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 136 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 136 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 136 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 136 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 137 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 137 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 137 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 137 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.173205218, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 137 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 137 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 137 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 137 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 137 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 137 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 137 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 137 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 139 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 139 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 139 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 139 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.694641466, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 139 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 139 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 139 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 139 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 139 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 139 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 139 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 139 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 140 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.1064595609, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 140 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 140 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 140 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.319141715, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 140 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 140 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 140 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 140 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 140 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 140 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 140 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 140 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 141 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.0726969381, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 141 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 141 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 141 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.619788611, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 141 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 141 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 141 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 141 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 141 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 141 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 141 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 141 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 143 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 143 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 143 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 143 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.4908571, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 143 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 143 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 143 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 143 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 143 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 143 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 143 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 143 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 145 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 145 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 145 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 145 | variable at bound | variable = Feed\_heater\_T\_out, value = 107.394641466, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 145 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 145 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 145 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 145 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 145 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 145 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 145 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 145 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 149 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 149 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 149 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 149 | variable at bound | variable = Feed\_heater\_T\_out, value = 101.394641466, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 149 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 149 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 149 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 149 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 149 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 149 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 149 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 149 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 151 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 151 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 151 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 151 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.003971668, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 151 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 151 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 151 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 151 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 151 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 151 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 151 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 151 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 153 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 153 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 153 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 153 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.066458368, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 153 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 153 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 153 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 153 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 153 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 153 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 153 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 153 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 155 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 155 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 155 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 155 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.555152088, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 155 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 155 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 155 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 155 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 155 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 155 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 155 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 155 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 156 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.11, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 156 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 156 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 156 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.394641466, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 156 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 156 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 156 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 156 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 156 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 156 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 156 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 156 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 158 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.055, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 158 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 158 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 158 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.394641466, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 158 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 158 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 158 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 158 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 158 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 158 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 158 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 158 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 159 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 159 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 159 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 159 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.306567572, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 159 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 159 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 159 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 159 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 159 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 159 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 159 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 159 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 160 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 160 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 160 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 160 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.336832323, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 160 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 160 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 160 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 160 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 160 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 160 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 160 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 160 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 162 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 162 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 162 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 162 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.262530625, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 162 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 162 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 162 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 162 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 162 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 162 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 162 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 162 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 163 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 163 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 163 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 163 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.200252977, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 163 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 163 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 163 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 163 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 163 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 163 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 163 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 163 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 164 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 164 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 164 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 164 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.112179083, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 164 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 164 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 164 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 164 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 164 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 164 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 164 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 164 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 165 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 165 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 165 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 165 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.987623787, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 165 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 165 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 165 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 165 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 165 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 165 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 165 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 165 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 166 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.0166255197, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 166 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 166 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 166 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.154870755, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 166 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 166 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 166 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 166 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 166 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 166 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 166 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 166 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 167 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 167 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 167 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 167 | variable at bound | variable = Feed\_heater\_T\_out, value = 104.148936762, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 167 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 167 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 167 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 167 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 167 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 167 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 167 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 167 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 169 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 169 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 169 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 169 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.762718903, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 169 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 169 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 169 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 169 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 169 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 169 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 169 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 169 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 172 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 172 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 172 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 172 | variable at bound | variable = Feed\_heater\_T\_out, value = 96.7627189028, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 172 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 172 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 172 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 172 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 172 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 172 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 172 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 172 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 175 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 175 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 175 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 175 | variable at bound | variable = Feed\_heater\_T\_out, value = 93.7627189028, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 175 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 175 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 175 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 175 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 175 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 175 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 175 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 175 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 176 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 176 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 176 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 176 | variable at bound | variable = Feed\_heater\_T\_out, value = 90.7627189028, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 176 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 176 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 176 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 176 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 176 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 176 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 176 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 176 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 177 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 177 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 177 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 177 | variable at bound | variable = Feed\_heater\_T\_out, value = 86.5200782157, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 177 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 177 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 177 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 177 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 177 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 177 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 177 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 177 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 178 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 178 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 178 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 178 | variable at bound | variable = Feed\_heater\_T\_out, value = 80.5200782157, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 178 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 178 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 178 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 178 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 178 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 178 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 178 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 178 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 181 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.1637199618, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 181 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 181 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 181 | variable at bound | variable = Feed\_heater\_T\_out, value = 81.9520802146, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 181 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 181 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 181 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 181 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 181 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 181 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 181 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 181 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 183 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 183 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 183 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 183 | variable at bound | variable = Feed\_heater\_T\_out, value = 83.5200782157, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 183 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 183 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 183 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 183 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 183 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 183 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 183 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 183 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 184 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 184 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 184 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 184 | variable at bound | variable = Feed\_heater\_T\_out, value = 80, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 184 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 184 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 184 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 184 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 184 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 184 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 184 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 184 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 185 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.0280668594, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 185 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 185 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 185 | variable at bound | variable = Feed\_heater\_T\_out, value = 80.2900701862, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 185 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 185 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 185 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 185 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 185 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 185 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 185 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 185 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 187 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 187 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 187 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 187 | variable at bound | variable = Feed\_heater\_T\_out, value = 80.2026979226, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 187 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 187 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 187 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 187 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 187 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 187 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 187 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 187 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 188 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.0140334297, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 188 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 188 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 188 | variable at bound | variable = Feed\_heater\_T\_out, value = 80.1450350931, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 188 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 188 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 188 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 188 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 188 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 188 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 188 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 188 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 190 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 190 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 190 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 190 | variable at bound | variable = Feed\_heater\_T\_out, value = 80.03, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 190 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 190 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 190 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 190 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 190 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 190 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 190 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 190 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 191 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.0028066859, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 191 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 191 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 191 | variable at bound | variable = Feed\_heater\_T\_out, value = 80.0290070186, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 191 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 191 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 191 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 191 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 191 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 191 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 191 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 191 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 193 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 193 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 193 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 193 | variable at bound | variable = Feed\_heater\_T\_out, value = 105.762718903, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 193 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 193 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 193 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 193 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 193 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 193 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 193 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 193 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 200 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 200 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 200 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 200 | variable at bound | variable = Feed\_heater\_T\_out, value = 101.262718903, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 200 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 200 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 200 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 200 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 200 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 200 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 200 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 200 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 202 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 202 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 202 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 202 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.012718903, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 202 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 202 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 202 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 202 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 202 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 202 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 202 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 202 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 203 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 203 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 203 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 203 | variable at bound | variable = Feed\_heater\_T\_out, value = 103.062718903, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 203 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 203 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 203 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 203 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 203 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 203 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 203 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 203 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 204 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 204 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 204 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 204 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.462718903, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 204 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 204 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 204 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 204 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 204 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 204 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 204 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 204 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 206 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.0670681837, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 206 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 206 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 206 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.224931706, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 206 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 206 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 206 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 206 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 206 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 206 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 206 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 206 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 208 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.102132436, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 208 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 208 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 208 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.574136106, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 208 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 208 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 208 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 208 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 208 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 208 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 208 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 208 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 209 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 209 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 209 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 209 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.569805837, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 209 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 209 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 209 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 209 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 209 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 209 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 209 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 209 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 211 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 211 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 211 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 211 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.387718903, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 211 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 211 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 211 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 211 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 211 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 211 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 211 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 211 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 212 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 212 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 212 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 212 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.281652886, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 212 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 212 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 212 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 212 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 212 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 212 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 212 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 212 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 213 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.0161602257, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 213 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 213 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 213 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.417215351, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 213 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 213 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 213 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 213 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 213 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 213 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 213 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 213 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 214 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 214 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 214 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 214 | variable at bound | variable = Feed\_heater\_T\_out, value = 102.334685894, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | inside bounds |
| 214 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 214 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 214 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 214 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 214 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 214 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 214 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 214 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 220 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 220 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 220 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 220 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 220 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 220 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 220 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 220 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 220 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 220 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 220 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 220 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 223 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | at bound |
| 223 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 223 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 223 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 223 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.971484551, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 223 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 223 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 223 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 223 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 223 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 223 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 223 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 224 | variable at bound | variable = Feed\_cooler\_T\_out, value = 35.6915408044, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 224 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 224 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 224 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 224 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 224 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 224 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 224 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 224 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 224 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 224 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 224 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 226 | variable at bound | variable = Feed\_cooler\_T\_out, value = 40.4706768445, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 226 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 226 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 226 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 226 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 226 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 226 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 226 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 226 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 226 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 226 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 226 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 227 | variable at bound | variable = Feed\_cooler\_T\_out, value = 35.5568981245, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 227 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 227 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 227 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 227 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 227 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 227 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 227 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 227 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 227 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 227 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 227 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 228 | variable at bound | variable = Feed\_cooler\_T\_out, value = 40.6082668801, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 228 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 228 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 228 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 228 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 228 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 228 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 228 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 228 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 228 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 228 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 228 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 229 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.8963484857, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 229 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 229 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 229 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 229 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 229 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 229 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 229 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 229 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 229 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 229 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 229 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 230 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.8989263145, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 230 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 230 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 230 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 230 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 230 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 230 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 230 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 230 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 230 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 230 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 230 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 231 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.9020392695, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 231 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 231 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 231 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 231 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 231 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 231 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 231 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 231 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 231 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 231 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 231 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 232 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.905623791, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 232 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 232 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 232 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 232 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.99277395, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 232 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 232 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 232 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 232 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 232 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 232 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 232 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 233 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.4980324821, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 233 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 233 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 233 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 233 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 233 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 233 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 233 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 233 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 233 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 233 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 233 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 234 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.4963045283, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 234 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 234 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 234 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 234 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 234 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 234 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 234 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 234 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 234 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 234 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 234 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 235 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.4973890692, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 235 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 235 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 235 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 235 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 235 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 235 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 235 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 235 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 235 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 235 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 235 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 236 | variable at bound | variable = Feed\_cooler\_T\_out, value = 38.7004823972, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 236 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 236 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 236 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 236 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 236 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 236 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 236 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 236 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 236 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 236 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 236 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 240 | variable at bound | variable = Feed\_cooler\_T\_out, value = 35.7786559694, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 240 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 240 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 240 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 240 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.985411354, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 240 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 240 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 240 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 240 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 240 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 240 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 240 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 241 | variable at bound | variable = Feed\_cooler\_T\_out, value = 35.7752117344, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 241 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 241 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 241 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 241 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.985376712, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 241 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 241 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 241 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 241 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 241 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 241 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 241 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 242 | variable at bound | variable = Feed\_cooler\_T\_out, value = 35.7445409372, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 242 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 242 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 242 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 242 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 242 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 242 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 242 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 242 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 242 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 242 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 242 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 243 | variable at bound | variable = Feed\_cooler\_T\_out, value = 40.043026863, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 243 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 243 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 243 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 243 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.985065851, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 243 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 243 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 243 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 243 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 243 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 243 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 243 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 244 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.0961922071, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 244 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 244 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 244 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 244 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 244 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 244 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 244 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 244 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 244 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 244 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 244 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 245 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.9419924808, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 245 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 245 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 245 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 245 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 245 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 245 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 245 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 245 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 245 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 245 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 245 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 246 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.9181710669, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 246 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 246 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 246 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 246 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.992587209, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 246 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 246 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 246 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 246 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 246 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 246 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 246 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 247 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.9425502903, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 247 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 247 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 247 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 247 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.992632447, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 247 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 247 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 247 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 247 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 247 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 247 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 247 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 248 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.9538483672, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 248 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 248 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 248 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 248 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 248 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 248 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 248 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 248 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 248 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 248 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 248 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 249 | variable at bound | variable = Feed\_cooler\_T\_out, value = 38.6737687569, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 249 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 249 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 249 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 249 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.996727071, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 249 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 249 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 249 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 249 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 249 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 249 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 249 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 250 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.494557518, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 250 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 250 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 250 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 250 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 250 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 250 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 250 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 250 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 250 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 250 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 250 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 251 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.5389890732, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 251 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 251 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 251 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 251 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.99632698, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 251 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 251 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 251 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 251 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 251 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 251 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 251 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 257 | variable at bound | variable = Feed\_cooler\_T\_out, value = 34.5767020586, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 257 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 257 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 257 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 257 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 257 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 257 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 257 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 257 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 257 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 257 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 257 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 258 | variable at bound | variable = Feed\_cooler\_T\_out, value = 35.7799930102, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 258 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 258 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 258 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 258 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 258 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 258 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 258 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 258 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 258 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 258 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 258 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 259 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.2106975044, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 259 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 259 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 259 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 259 | variable at bound | variable = Distillation\_column\_P\_top, value = 179.985952275, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | inside bounds |
| 259 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 259 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 259 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 259 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 259 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 259 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 259 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 260 | variable at bound | variable = Feed\_cooler\_T\_out, value = 39.7701022648, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 260 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 260 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 260 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 260 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 260 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 260 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 260 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 260 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 260 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 260 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 260 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 261 | variable at bound | variable = Feed\_cooler\_T\_out, value = 36.1937396091, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 261 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 261 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 261 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 261 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 261 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 261 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 261 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 261 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 261 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 261 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 261 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 262 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.0104689945, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 262 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 262 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 262 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 262 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 262 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 262 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 262 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 262 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 262 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 262 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 262 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 263 | variable at bound | variable = Feed\_cooler\_T\_out, value = 37.0128726952, unit = C, bounds = 34, 45 | With nominal 30 °C cooling water, 34 °C leaves a tight 4 K cold-end approach. Raising the outlet toward 45 °C can save exchanger area but leave more vapor for compression, increasing power use and emissions. | default:HX-07 | inside bounds |
| 263 | variable at bound | variable = Tee\_from\_V-102\_overhead\_split, value = 0.9, unit = -, bounds = 0.85, 0.95 | The 0.85–0.95 interval keeps flow in both branches. Hold the split at 0.90 because no branch delivery requirement or benefit is given to distinguish a process improvement from simply diverting gas. | derived:a1 Tee\_from\_V-102\_overhead\_split | inside bounds |
| 263 | variable at bound | variable = Gas\_compressors\_P\_out, value = 3000, unit = kPa, bounds = 2700, 3300 | Use a local ±10% interval because suction pressure and staging are unknown. Hold 3000 kPa: lowering discharge pressure could save power merely by reducing the pressure delivered to an unspecified destination. | derived:a1 Gas\_compressors\_P\_out | inside bounds |
| 263 | variable at bound | variable = Feed\_heater\_T\_out, value = 110, unit = C, bounds = 80, 110 | The 80–110 °C range tests less and more preheat while leaving at least 11 K approach to the listed low-pressure steam. More preheat requires feed-heater area but can reduce operating cost if it displaces higher-grade reboiler steam. | default:UT-01 | at bound |
| 263 | variable at bound | variable = Distillation\_column\_P\_top, value = 180, unit = kPa, bounds = 125, 180 | The 125–180 kPa range stays above atmospheric pressure; a tighter condenser-based bound would require the overhead composition. Higher pressure can reduce the required tower diameter by increasing vapor density, but it also raises the reboiling temperature and may require more costly steam. | derived:a1 Distillation\_column\_P\_top | at bound |
| 263 | variable at bound | variable = Distillation\_column\_Reflux\_Ratio, value = 2, unit = -, bounds = 1.8, 2.2 | Use a local 1.8–2.2 interval because TW-02 is a multiple of minimum reflux, which is not supplied. With stage count fixed and no purity or recovery target, hold reflux at 2.0 rather than crediting a duty saving that may come from poorer separation. | derived:a1 Distillation\_column\_Reflux\_Ratio | inside bounds |
| 263 | variable at bound | variable = Benzene\_product\_cooler\_T\_out, value = 35, unit = C, bounds = 34, 42 | The 34–42 °C interval leaves a positive cold-end approach to nominal 30 °C water. Hold the 35 °C delivery condition because warmer product would reduce both cooling duty and exchanger area without a stated penalty. | default:HX-07 | inside bounds |
| 263 | temperature approach | verified terminal temperatures | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | mapped threshold unavailable |
| 263 | energy-balance closure | Total inlet/outlet enthalpy and an approved closure tolerance. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 263 | compressor discharge temperature | Mapped compressor outlet and its approved temperature limit. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 263 | reflux ratio versus stage count | Verified reflux ratio, stage count and approved paired criterion. | unavailable | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |
| 263 | iteration count | Measured iteration count and a sourced reporting threshold. | Distillation column = yes | AGENT\_STRUCTURE\_PLAN §7.2 | criterion or required reading unavailable |

## Verified carbon and operating-cost breakdowns

Flow rates are those of the verified, production-scaled E2 calculation. Process CO₂ is the flowsheet contribution. The purge figure is conditional complete-oxidation potential and is excluded from the nominal scope 1 + 2 objective.

| Subject | Scope 1 fired (kg CO₂e/h) | Scope 1 steam (kg CO₂e/h) | Scope 2 electricity (kg CO₂e/h) | Process CO₂ (kg/h) | Conditional purge-combustion potential (kg CO₂/h) | Nominal CO₂e (kg/t product) | Annual CO₂e (t/y) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | 0 | 810.355279762 | 2731.88584531 | 0 | unavailable | 431.454461032 | 28337.9290006 |
| 104 | 0 | 805.163917438 | 2754.6902417 | 0 | unavailable | 433.599775778 | 28478.8332731 |
| 105 | 0 | 808.341091236 | 2740.09420294 | 0 | unavailable | 432.208927427 | 28387.4823534 |
| 106 | 0 | 809.743382912 | 2734.28682735 | 0 | unavailable | 431.672376402 | 28352.2416821 |
| 110 | 0 | 809.658257673 | 2734.62979373 | 0 | unavailable | 431.703782144 | 28354.3044112 |
| 112 | 0 | 810.126467501 | 2732.78550633 | 0 | unavailable | 431.536172208 | 28343.2957906 |
| 115 | 0 | 809.764097564 | 2735.00515964 | 0 | unavailable | 431.7623943 | 28358.1540576 |
| 117 | 0 | 809.901035619 | 2733.64268216 | 0 | unavailable | 431.613120314 | 28348.3497422 |
| 118 | 0 | 809.710157824 | 2734.42052977 | 0 | unavailable | 431.68461481 | 28353.0455007 |
| 119 | 0 | 809.75204592 | 2734.64497956 | 0 | unavailable | 431.717055478 | 28355.1762038 |
| 120 | 0 | 808.516847296 | 2739.34460164 | 0 | unavailable | 432.139031539 | 28382.8915915 |
| 124 | 0 | 811.728793182 | 2726.64312114 | 0 | unavailable | 430.983180794 | 28306.9753145 |
| 127 | 0 | 813.347647031 | 2720.92264721 | 0 | unavailable | 430.483592477 | 28274.1623539 |
| 128 | 0 | 815.653314035 | 2713.51221761 | 0 | unavailable | 429.861818714 | 28233.3242531 |
| 129 | 0 | 815.65441634 | 2713.49840283 | 0 | unavailable | 429.8602703 | 28233.2225533 |
| 130 | 0 | 815.754655995 | 2713.17931986 | 0 | unavailable | 429.833614598 | 28231.4718068 |
| 131 | 0 | 815.750602938 | 2713.15947975 | 0 | unavailable | 429.830704347 | 28231.2806615 |
| 136 | 0 | 815.751066609 | 2713.17962904 | 0 | unavailable | 429.833215061 | 28231.4455652 |
| 137 | 0 | 815.751289628 | 2713.18305137 | 0 | unavailable | 429.833659074 | 28231.474728 |
| 139 | 0 | 815.751162659 | 2713.18102021 | 0 | unavailable | 429.833396209 | 28231.457463 |
| 140 | 0 | 815.593403064 | 2713.65981627 | 0 | unavailable | 429.87249931 | 28234.0257547 |
| 141 | 0 | 815.646701439 | 2713.50972684 | 0 | unavailable | 429.8607099 | 28233.2514262 |
| 143 | 0 | 815.751097372 | 2713.18007462 | 0 | unavailable | 429.83327308 | 28231.4493759 |
| 145 | 0 | 815.755323677 | 2713.19514918 | 0 | unavailable | 429.835623978 | 28231.6037828 |
| 149 | 0 | 815.749980694 | 2713.16557661 | 0 | unavailable | 429.83137117 | 28231.3244584 |
| 151 | 0 | 815.752312683 | 2713.18316479 | 0 | unavailable | 429.8337975 | 28231.4838198 |
| 153 | 0 | 815.75467782 | 2713.17960284 | 0 | unavailable | 429.833651724 | 28231.4742453 |
| 155 | 0 | 815.754084958 | 2713.18156309 | 0 | unavailable | 429.833818277 | 28231.4851844 |
| 156 | 0 | 815.588159256 | 2713.67619704 | 0 | unavailable | 429.873855821 | 28234.1148503 |
| 158 | 0 | 815.669249595 | 2713.42729945 | 0 | unavailable | 429.853416449 | 28232.7723924 |
| 159 | 0 | 815.751038483 | 2713.17922167 | 0 | unavailable | 429.833162016 | 28231.4420812 |
| 160 | 0 | 815.751048144 | 2713.1793616 | 0 | unavailable | 429.833180237 | 28231.4432779 |
| 162 | 0 | 815.751024432 | 2713.17901816 | 0 | unavailable | 429.833135516 | 28231.4403407 |
| 163 | 0 | 815.751004575 | 2713.17873055 | 0 | unavailable | 429.833098067 | 28231.437881 |
| 164 | 0 | 815.750976522 | 2713.17832422 | 0 | unavailable | 429.833045158 | 28231.434406 |
| 165 | 0 | 815.754649542 | 2713.17923771 | 0 | unavailable | 429.833603806 | 28231.471098 |
| 166 | 0 | 815.729033431 | 2713.25442051 | 0 | unavailable | 429.839641162 | 28231.8676315 |
| 167 | 0 | 815.750988227 | 2713.17849375 | 0 | unavailable | 429.833067232 | 28231.4358558 |
| 169 | 0 | 815.750550676 | 2713.17215656 | 0 | unavailable | 429.832242051 | 28231.3816579 |
| 172 | 0 | 815.749699904 | 2713.14632271 | 0 | unavailable | 429.828991793 | 28231.1681809 |
| 175 | 0 | 815.749783046 | 2713.13443437 | 0 | unavailable | 429.827553887 | 28231.0737393 |
| 176 | 0 | 815.748822392 | 2713.12253443 | 0 | unavailable | 429.825987433 | 28230.9708546 |
| 177 | 0 | 815.746724112 | 2713.10620654 | 0 | unavailable | 429.823743076 | 28230.8234452 |
| 178 | 0 | 815.745175482 | 2713.08477633 | 0 | unavailable | 429.820944191 | 28230.6396145 |
| 181 | 0 | 815.50273062 | 2713.8298215 | 0 | unavailable | 429.882162256 | 28234.660417 |
| 183 | 0 | 815.745935206 | 2713.09529817 | 0 | unavailable | 429.822318316 | 28230.729867 |
| 184 | 0 | 815.745046484 | 2713.08299037 | 0 | unavailable | 429.820710944 | 28230.6242948 |
| 185 | 0 | 815.703362715 | 2713.21022595 | 0 | unavailable | 429.831131384 | 28231.3087093 |
| 187 | 0 | 815.74509667 | 2713.08368512 | 0 | unavailable | 429.820801679 | 28230.6302543 |
| 188 | 0 | 815.724204272 | 2713.14657835 | 0 | unavailable | 429.825917493 | 28230.966261 |
| 190 | 0 | 815.745053903 | 2713.08309309 | 0 | unavailable | 429.820724359 | 28230.6251759 |
| 191 | 0 | 815.740877683 | 2713.09570211 | 0 | unavailable | 429.821751497 | 28230.6926383 |
| 193 | 0 | 815.752566389 | 2713.18672877 | 0 | unavailable | 429.834262504 | 28231.5143613 |
| 200 | 0 | 815.74994085 | 2713.16498883 | 0 | unavailable | 429.831294724 | 28231.3194374 |
| 202 | 0 | 815.751326462 | 2713.16945157 | 0 | unavailable | 429.832007068 | 28231.3662242 |
| 203 | 0 | 815.750644738 | 2713.17351859 | 0 | unavailable | 429.832419406 | 28231.3933066 |
| 204 | 0 | 815.75124358 | 2713.17110079 | 0 | unavailable | 429.832197852 | 28231.3787549 |
| 206 | 0 | 815.651408554 | 2713.47216417 | 0 | unavailable | 429.856708005 | 28232.9885818 |
| 208 | 0 | 815.599356199 | 2713.63225831 | 0 | unavailable | 429.869867785 | 28233.8529161 |
| 209 | 0 | 815.751272892 | 2713.17158354 | 0 | unavailable | 429.832260224 | 28231.3828515 |
| 211 | 0 | 815.751223066 | 2713.17076307 | 0 | unavailable | 429.832154218 | 28231.3758891 |
| 212 | 0 | 815.751194076 | 2713.17028601 | 0 | unavailable | 429.832092581 | 28231.3718407 |
| 213 | 0 | 815.727188648 | 2713.24356853 | 0 | unavailable | 429.838094662 | 28231.7660574 |
| 214 | 0 | 815.75120857 | 2713.17052446 | 0 | unavailable | 429.83212339 | 28231.3738642 |
| 220 | 0 | 815.753996246 | 2713.20729144 | 0 | unavailable | 429.836941253 | 28231.6903015 |
| 223 | 0 | 815.812100599 | 2713.43873613 | 0 | unavailable | 429.872209102 | 28234.0066938 |
| 224 | 0 | 813.246986531 | 2721.26566858 | 0 | unavailable | 430.513112681 | 28276.1012409 |
| 226 | 0 | 806.280316261 | 2749.34449463 | 0 | unavailable | 433.084629829 | 28444.9984872 |
| 227 | 0 | 813.448438807 | 2720.59141681 | 0 | unavailable | 430.455524436 | 28272.318845 |
| 228 | 0 | 806.08196974 | 2750.27811498 | 0 | unavailable | 433.174188151 | 28450.8806778 |
| 229 | 0 | 811.474937 | 2727.5803224 | 0 | unavailable | 431.066414056 | 28312.4420752 |
| 230 | 0 | 811.471156585 | 2727.59436236 | 0 | unavailable | 431.067663696 | 28312.5241515 |
| 231 | 0 | 811.466591466 | 2727.6113199 | 0 | unavailable | 431.069173126 | 28312.6232909 |
| 232 | 0 | 811.478653773 | 2727.6907007 | 0 | unavailable | 431.080311141 | 28313.3548358 |
| 233 | 0 | 810.601789846 | 2730.92706684 | 0 | unavailable | 431.367704834 | 28332.2308535 |
| 234 | 0 | 810.604316867 | 2730.91729461 | 0 | unavailable | 431.366822348 | 28332.1728918 |
| 235 | 0 | 810.602730789 | 2730.92342798 | 0 | unavailable | 431.36737622 | 28332.2092701 |
| 236 | 0 | 808.840651284 | 2737.9788512 | 0 | unavailable | 432.01211967 | 28374.5560199 |
| 240 | 0 | 813.147965979 | 2721.82417988 | 0 | unavailable | 430.569079885 | 28279.7771669 |
| 241 | 0 | 813.153114957 | 2721.80700712 | 0 | unavailable | 430.567615356 | 28279.6809766 |
| 242 | 0 | 813.168811575 | 2721.53320483 | 0 | unavailable | 430.536177394 | 28277.6161312 |
| 243 | 0 | 806.924443119 | 2746.60951575 | 0 | unavailable | 432.82995845 | 28428.271671 |
| 244 | 0 | 811.182011685 | 2728.67559735 | 0 | unavailable | 431.164142391 | 28318.8608723 |
| 245 | 0 | 811.408007969 | 2727.82926348 | 0 | unavailable | 431.088583611 | 28313.8981716 |
| 246 | 0 | 811.460630604 | 2727.76061981 | 0 | unavailable | 431.086632206 | 28313.7700033 |
| 247 | 0 | 811.424791238 | 2727.89330863 | 0 | unavailable | 431.09842873 | 28314.544799 |
| 248 | 0 | 809.92808468 | 2733.53475982 | 0 | unavailable | 431.603269733 | 28347.702756 |
| 249 | 0 | 808.886010741 | 2737.84287355 | 0 | unavailable | 432.001082131 | 28373.8310744 |
| 250 | 0 | 810.606871761 | 2730.90741568 | 0 | unavailable | 431.365930261 | 28332.1142995 |
| 251 | 0 | 810.549246068 | 2731.18875794 | 0 | unavailable | 431.393179538 | 28333.9040321 |
| 257 | 0 | 814.897206972 | 2715.85177223 | 0 | unavailable | 430.05468687 | 28245.9918337 |
| 258 | 0 | 813.116531606 | 2721.71268204 | 0 | unavailable | 430.551670358 | 28278.6337091 |
| 259 | 0 | 812.518515813 | 2724.0473953 | 0 | unavailable | 430.763204764 | 28292.5272889 |
| 260 | 0 | 807.289442852 | 2744.70335661 | 0 | unavailable | 432.642241104 | 28415.9423957 |
| 261 | 0 | 812.507069204 | 2723.83826375 | 0 | unavailable | 430.736337754 | 28290.7626637 |
| 262 | 0 | 811.307627627 | 2728.20408509 | 0 | unavailable | 431.122011293 | 28316.0937017 |
| 263 | 0 | 811.304104524 | 2728.21727138 | 0 | unavailable | 431.123188295 | 28316.1710072 |

E2 subtracts fuel and by-product credits from utility and feed costs. OpEx can therefore be negative when the credited value exceeds those costs. A missing breakdown leaves that explanation unconfirmed for the affected subject.

| Subject | Utility total (MUSD/y) | Feed total (MUSD/y) | Credits (MUSD/y) | Utility + feed − credits (MUSD/y) | Verified OpEx (MUSD/y) |
| --- | --- | --- | --- | --- | --- |
| 2 | 4.06207667787 | 0 | 0 | 4.06207667787 | 4.06207667787 |
| 104 | 4.07479299979 | 0 | 0 | 4.07479299979 | 4.07479299979 |
| 105 | 4.06655775917 | 0 | 0 | 4.06655775917 | 4.06655775917 |
| 106 | 4.06337144834 | 0 | 0 | 4.06337144834 | 4.06337144834 |
| 110 | 4.06355818298 | 0 | 0 | 4.06355818298 | 4.06355818298 |
| 112 | 4.06256293924 | 0 | 0 | 4.06256293924 | 4.06256293924 |
| 115 | 4.06392021019 | 0 | 0 | 4.06392021019 | 4.06392021019 |
| 117 | 4.0630183574 | 0 | 0 | 4.0630183574 | 4.0630183574 |
| 118 | 4.06344421899 | 0 | 0 | 4.06344421899 | 4.06344421899 |
| 119 | 4.06364350214 | 0 | 0 | 4.06364350214 | 4.06364350214 |
| 120 | 4.06614296339 | 0 | 0 | 4.06614296339 | 4.06614296339 |
| 124 | 4.05926584239 | 0 | 0 | 4.05926584239 | 4.05926584239 |
| 127 | 4.05628006055 | 0 | 0 | 4.05628006055 | 4.05628006055 |
| 128 | 4.05254775617 | 0 | 0 | 4.05254775617 | 4.05254775617 |
| 129 | 4.05253950845 | 0 | 0 | 4.05253950845 | 4.05253950845 |
| 130 | 4.05237961218 | 0 | 0 | 4.05237961218 | 4.05237961218 |
| 131 | 4.05236211365 | 0 | 0 | 4.05236211365 | 4.05236211365 |
| 136 | 4.05237623321 | 0 | 0 | 4.05237623321 | 4.05237623321 |
| 137 | 4.05237877531 | 0 | 0 | 4.05237877531 | 4.05237877531 |
| 139 | 4.05237727237 | 0 | 0 | 4.05237727237 | 4.05237727237 |
| 140 | 4.0526128898 | 0 | 0 | 4.0526128898 | 4.0526128898 |
| 141 | 4.05254267767 | 0 | 0 | 4.05254267767 | 4.05254267767 |
| 143 | 4.05237656604 | 0 | 0 | 4.05237656604 | 4.05237656604 |
| 145 | 4.05239100392 | 0 | 0 | 4.05239100392 | 4.05239100392 |
| 149 | 4.05236552057 | 0 | 0 | 4.05236552057 | 4.05236552057 |
| 151 | 4.05237988635 | 0 | 0 | 4.05237988635 | 4.05237988635 |
| 153 | 4.05237982516 | 0 | 0 | 4.05237982516 | 4.05237982516 |
| 155 | 4.05238057141 | 0 | 0 | 4.05238057141 | 4.05238057141 |
| 156 | 4.05262104322 | 0 | 0 | 4.05262104322 | 4.05262104322 |
| 158 | 4.05249790119 | 0 | 0 | 4.05249790119 | 4.05249790119 |
| 159 | 4.05237592891 | 0 | 0 | 4.05237592891 | 4.05237592891 |
| 160 | 4.05237603344 | 0 | 0 | 4.05237603344 | 4.05237603344 |
| 162 | 4.0523757769 | 0 | 0 | 4.0523757769 | 4.0523757769 |
| 163 | 4.05237556207 | 0 | 0 | 4.05237556207 | 4.05237556207 |
| 164 | 4.05237525855 | 0 | 0 | 4.05237525855 | 4.05237525855 |
| 165 | 4.05237955023 | 0 | 0 | 4.05237955023 | 4.05237955023 |
| 166 | 4.05241565193 | 0 | 0 | 4.05241565193 | 4.05241565193 |
| 167 | 4.05237538518 | 0 | 0 | 4.05237538518 | 4.05237538518 |
| 169 | 4.05237065149 | 0 | 0 | 4.05237065149 | 4.05237065149 |
| 172 | 4.05235217646 | 0 | 0 | 4.05235217646 | 4.05235217646 |
| 175 | 4.05234434932 | 0 | 0 | 4.05234434932 | 4.05234434932 |
| 176 | 4.05233532946 | 0 | 0 | 4.05233532946 | 4.05233532946 |
| 177 | 4.05232211207 | 0 | 0 | 4.05232211207 | 4.05232211207 |
| 178 | 4.0523060377 | 0 | 0 | 4.0523060377 | 4.0523060377 |
| 181 | 4.0526746972 | 0 | 0 | 4.0526746972 | 4.0526746972 |
| 183 | 4.05231392856 | 0 | 0 | 4.05231392856 | 4.05231392856 |
| 184 | 4.05230469847 | 0 | 0 | 4.05230469847 | 4.05230469847 |
| 185 | 4.05236742631 | 0 | 0 | 4.05236742631 | 4.05236742631 |
| 187 | 4.05230521944 | 0 | 0 | 4.05230521944 | 4.05230521944 |
| 188 | 4.05233604113 | 0 | 0 | 4.05233604113 | 4.05233604113 |
| 190 | 4.0523047755 | 0 | 0 | 4.0523047755 | 4.0523047755 |
| 191 | 4.05231096256 | 0 | 0 | 4.05231096256 | 4.05231096256 |
| 193 | 4.05238255707 | 0 | 0 | 4.05238255707 | 4.05238255707 |
| 200 | 4.05236508196 | 0 | 0 | 4.05236508196 | 4.05236508196 |
| 202 | 4.05236959995 | 0 | 0 | 4.05236959995 | 4.05236959995 |
| 203 | 4.05237166891 | 0 | 0 | 4.05237166891 | 4.05237166891 |
| 204 | 4.05237052417 | 0 | 0 | 4.05237052417 | 4.05237052417 |
| 206 | 4.05251818054 | 0 | 0 | 4.05251818054 | 4.05251818054 |
| 208 | 4.05259735771 | 0 | 0 | 4.05259735771 | 4.05259735771 |
| 209 | 4.05237088086 | 0 | 0 | 4.05237088086 | 4.05237088086 |
| 211 | 4.05237027463 | 0 | 0 | 4.05237027463 | 4.05237027463 |
| 212 | 4.05236992212 | 0 | 0 | 4.05236992212 | 4.05236992212 |
| 213 | 4.05240605018 | 0 | 0 | 4.05240605018 | 4.05240605018 |
| 214 | 4.05237009832 | 0 | 0 | 4.05237009832 | 4.05237009832 |
| 220 | 4.05239793072 | 0 | 0 | 4.05239793072 | 4.05239793072 |
| 223 | 4.0526157515 | 0 | 0 | 4.0526157515 | 4.0526157515 |
| 224 | 4.05645677502 | 0 | 0 | 4.05645677502 | 4.05645677502 |
| 226 | 4.07174726891 | 0 | 0 | 4.07174726891 | 4.07174726891 |
| 227 | 4.05611265908 | 0 | 0 | 4.05611265908 | 4.05611265908 |
| 228 | 4.07227717866 | 0 | 0 | 4.07227717866 | 4.07227717866 |
| 229 | 4.05976237242 | 0 | 0 | 4.05976237242 | 4.05976237242 |
| 230 | 4.05976982536 | 0 | 0 | 4.05976982536 | 4.05976982536 |
| 231 | 4.05977882765 | 0 | 0 | 4.05977882765 | 4.05977882765 |
| 232 | 4.05984782094 | 0 | 0 | 4.05984782094 | 4.05984782094 |
| 233 | 4.0615601871 | 0 | 0 | 4.0615601871 | 4.0615601871 |
| 234 | 4.06155493224 | 0 | 0 | 4.06155493224 | 4.06155493224 |
| 235 | 4.06155823033 | 0 | 0 | 4.06155823033 | 4.06155823033 |
| 236 | 4.0653895349 | 0 | 0 | 4.0653895349 | 4.0653895349 |
| 240 | 4.05679516018 | 0 | 0 | 4.05679516018 | 4.05679516018 |
| 241 | 4.05678640478 | 0 | 0 | 4.05678640478 | 4.05678640478 |
| 242 | 4.05659481819 | 0 | 0 | 4.05659481819 | 4.05659481819 |
| 243 | 4.07024361659 | 0 | 0 | 4.07024361659 | 4.07024361659 |
| 244 | 4.06034507676 | 0 | 0 | 4.06034507676 | 4.06034507676 |
| 245 | 4.05989458564 | 0 | 0 | 4.05989458564 | 4.05989458564 |
| 246 | 4.05988556784 | 0 | 0 | 4.05988556784 | 4.05988556784 |
| 247 | 4.05995590492 | 0 | 0 | 4.05995590492 | 4.05995590492 |
| 248 | 4.06295976659 | 0 | 0 | 4.06295976659 | 4.06295976659 |
| 249 | 4.06532494328 | 0 | 0 | 4.06532494328 | 4.06532494328 |
| 250 | 4.06154962017 | 0 | 0 | 4.06154962017 | 4.06154962017 |
| 251 | 4.0617128668 | 0 | 0 | 4.0617128668 | 4.0617128668 |
| 257 | 4.05370792099 | 0 | 0 | 4.05370792099 | 4.05370792099 |
| 258 | 4.05668753092 | 0 | 0 | 4.05668753092 | 4.05668753092 |
| 259 | 4.05795818723 | 0 | 0 | 4.05795818723 | 4.05795818723 |
| 260 | 4.06912703795 | 0 | 0 | 4.06912703795 | 4.06912703795 |
| 261 | 4.05779182929 | 0 | 0 | 4.05779182929 | 4.05779182929 |
| 262 | 4.06009390866 | 0 | 0 | 4.06009390866 | 4.06009390866 |
| 263 | 4.06010092622 | 0 | 0 | 4.06010092622 | 4.06010092622 |

| Subject | Verified E2 cost term | Unit or stream | Recorded amount (MUSD/y) |
| --- | --- | --- | --- |
| 2 | Utility cost | C-101A/B | 0.180080315663 |
| 2 | Utility cost | E-102 | 1.6461025719 |
| 2 | Utility cost | E-103 | 0.171543878684 |
| 2 | Utility cost | E-105 | 0.0241661176093 |
| 2 | Utility cost | T-101/cond | 0.882735065898 |
| 2 | Utility cost | T-101/reb | 1.15744872811 |
| 2 | Feed cost | no entry recorded | unavailable |
| 2 | Fuel or by-product credit | no entry recorded | unavailable |
| 104 | Utility cost | C-101A/B | 0.184849572681 |
| 104 | Utility cost | E-102 | 1.65891688304 |
| 104 | Utility cost | E-103 | 0.164501532039 |
| 104 | Utility cost | E-105 | 0.0241658786306 |
| 104 | Utility cost | T-101/cond | 0.882599194194 |
| 104 | Utility cost | T-101/reb | 1.1597599392 |
| 104 | Feed cost | no entry recorded | unavailable |
| 104 | Fuel or by-product credit | no entry recorded | unavailable |
| 105 | Utility cost | C-101A/B | 0.181861929443 |
| 105 | Utility cost | E-102 | 1.65069298286 |
| 105 | Utility cost | E-103 | 0.168841325459 |
| 105 | Utility cost | E-105 | 0.0241659808956 |
| 105 | Utility cost | T-101/cond | 0.882679595601 |
| 105 | Utility cost | T-101/reb | 1.15831594491 |
| 105 | Feed cost | no entry recorded | unavailable |
| 105 | Fuel or by-product credit | no entry recorded | unavailable |
| 106 | Utility cost | C-101A/B | 0.180610781376 |
| 106 | Utility cost | E-102 | 1.64744215296 |
| 106 | Utility cost | E-103 | 0.170729591542 |
| 106 | Utility cost | E-105 | 0.02416603503 |
| 106 | Utility cost | T-101/cond | 0.882717396298 |
| 106 | Utility cost | T-101/reb | 1.15770549113 |
| 106 | Feed cost | no entry recorded | unavailable |
| 106 | Fuel or by-product credit | no entry recorded | unavailable |
| 110 | Utility cost | C-101A/B | 0.180685807953 |
| 110 | Utility cost | E-102 | 1.64763374923 |
| 110 | Utility cost | E-103 | 0.170615129652 |
| 110 | Utility cost | E-105 | 0.0241660327638 |
| 110 | Utility cost | T-101/cond | 0.882715074103 |
| 110 | Utility cost | T-101/reb | 1.15774238928 |
| 110 | Feed cost | no entry recorded | unavailable |
| 110 | Fuel or by-product credit | no entry recorded | unavailable |
| 112 | Utility cost | C-101A/B | 0.180279656295 |
| 112 | Utility cost | E-102 | 1.64660430038 |
| 112 | Utility cost | E-103 | 0.171237120109 |
| 112 | Utility cost | E-105 | 0.0241661117162 |
| 112 | Utility cost | T-101/cond | 0.882728740275 |
| 112 | Utility cost | T-101/reb | 1.15754701047 |
| 112 | Feed cost | no entry recorded | unavailable |
| 112 | Fuel or by-product credit | no entry recorded | unavailable |
| 115 | Utility cost | C-101A/B | 0.180706274914 |
| 115 | Utility cost | E-102 | 1.64786442861 |
| 115 | Utility cost | E-103 | 0.170570692104 |
| 115 | Utility cost | E-105 | 0.0241660317046 |
| 115 | Utility cost | T-101/cond | 0.882729517775 |
| 115 | Utility cost | T-101/reb | 1.15788326509 |
| 115 | Feed cost | no entry recorded | unavailable |
| 115 | Fuel or by-product credit | no entry recorded | unavailable |
| 117 | Utility cost | C-101A/B | 0.180469661196 |
| 117 | Utility cost | E-102 | 1.64708239071 |
| 117 | Utility cost | E-103 | 0.170945361578 |
| 117 | Utility cost | E-105 | 0.0241660243291 |
| 117 | Utility cost | T-101/cond | 0.88272155147 |
| 117 | Utility cost | T-101/reb | 1.15763336812 |
| 117 | Feed cost | no entry recorded | unavailable |
| 117 | Fuel or by-product credit | no entry recorded | unavailable |
| 118 | Utility cost | C-101A/B | 0.180640047495 |
| 118 | Utility cost | E-102 | 1.64751683906 |
| 118 | Utility cost | E-103 | 0.170684922666 |
| 118 | Utility cost | E-105 | 0.024166034147 |
| 118 | Utility cost | T-101/cond | 0.882716489302 |
| 118 | Utility cost | T-101/reb | 1.15771988631 |
| 118 | Feed cost | no entry recorded | unavailable |
| 118 | Fuel or by-product credit | no entry recorded | unavailable |
| 119 | Utility cost | C-101A/B | 0.180658455091 |
| 119 | Utility cost | E-102 | 1.64765268157 |
| 119 | Utility cost | E-103 | 0.170650252955 |
| 119 | Utility cost | E-105 | 0.0241660255252 |
| 119 | Utility cost | T-101/cond | 0.882723363825 |
| 119 | Utility cost | T-101/reb | 1.15779272318 |
| 119 | Feed cost | no entry recorded | unavailable |
| 119 | Fuel or by-product credit | no entry recorded | unavailable |
| 120 | Utility cost | C-101A/B | 0.181702695165 |
| 120 | Utility cost | E-102 | 1.65027260635 |
| 120 | Utility cost | E-103 | 0.16907925768 |
| 120 | Utility cost | E-105 | 0.024165986006 |
| 120 | Utility cost | T-101/cond | 0.882684241318 |
| 120 | Utility cost | T-101/reb | 1.15823817687 |
| 120 | Feed cost | no entry recorded | unavailable |
| 120 | Fuel or by-product credit | no entry recorded | unavailable |
| 124 | Utility cost | C-101A/B | 0.17889671758 |
| 124 | Utility cost | E-102 | 1.64318633142 |
| 124 | Utility cost | E-103 | 0.173388504236 |
| 124 | Utility cost | E-105 | 0.0241660698489 |
| 124 | Utility cost | T-101/cond | 0.88277277534 |
| 124 | Utility cost | T-101/reb | 1.15685544397 |
| 124 | Feed cost | no entry recorded | unavailable |
| 124 | Fuel or by-product credit | no entry recorded | unavailable |
| 127 | Utility cost | C-101A/B | 0.177553486845 |
| 127 | Utility cost | E-102 | 1.64002188091 |
| 127 | Utility cost | E-103 | 0.175532330204 |
| 127 | Utility cost | E-105 | 0.0241661055293 |
| 127 | Utility cost | T-101/cond | 0.882819997029 |
| 127 | Utility cost | T-101/reb | 1.15618626004 |
| 127 | Feed cost | no entry recorded | unavailable |
| 127 | Fuel or by-product credit | no entry recorded | unavailable |
| 128 | Utility cost | C-101A/B | 0.175717633245 |
| 128 | Utility cost | E-102 | 1.63595518575 |
| 128 | Utility cost | E-103 | 0.178552512308 |
| 128 | Utility cost | E-105 | 0.0241661572003 |
| 128 | Utility cost | T-101/cond | 0.882890321583 |
| 128 | Utility cost | T-101/reb | 1.15526594608 |
| 128 | Feed cost | no entry recorded | unavailable |
| 128 | Fuel or by-product credit | no entry recorded | unavailable |
| 129 | Utility cost | C-101A/B | 0.175716771481 |
| 129 | Utility cost | E-102 | 1.63594672457 |
| 129 | Utility cost | E-103 | 0.170814671002 |
| 129 | Utility cost | E-105 | 0.0241661655382 |
| 129 | Utility cost | T-101/cond | 0.882890384672 |
| 129 | Utility cost | T-101/reb | 1.16300479119 |
| 129 | Feed cost | no entry recorded | unavailable |
| 129 | Fuel or by-product credit | no entry recorded | unavailable |
| 130 | Utility cost | C-101A/B | 0.17563755501 |
| 130 | Utility cost | E-102 | 1.63577167358 |
| 130 | Utility cost | E-103 | 0.163282161062 |
| 130 | Utility cost | E-105 | 0.0241661692791 |
| 130 | Utility cost | T-101/cond | 0.882893470381 |
| 130 | Utility cost | T-101/reb | 1.17062858287 |
| 130 | Feed cost | no entry recorded | unavailable |
| 130 | Fuel or by-product credit | no entry recorded | unavailable |
| 131 | Utility cost | C-101A/B | 0.175636253494 |
| 131 | Utility cost | E-102 | 1.63575956654 |
| 131 | Utility cost | E-103 | 0.152521470218 |
| 131 | Utility cost | E-105 | 0.0241661585144 |
| 131 | Utility cost | T-101/cond | 0.882893082013 |
| 131 | Utility cost | T-101/reb | 1.18138558287 |
| 131 | Feed cost | no entry recorded | unavailable |
| 131 | Fuel or by-product credit | no entry recorded | unavailable |
| 136 | Utility cost | C-101A/B | 0.175637577184 |
| 136 | Utility cost | E-102 | 1.63577187987 |
| 136 | Utility cost | E-103 | 0.164275542523 |
| 136 | Utility cost | E-105 | 0.0241661511897 |
| 136 | Utility cost | T-101/cond | 0.882893149641 |
| 136 | Utility cost | T-101/reb | 1.1696319328 |
| 136 | Feed cost | no entry recorded | unavailable |
| 136 | Fuel or by-product credit | no entry recorded | unavailable |
| 137 | Utility cost | C-101A/B | 0.175637802018 |
| 137 | Utility cost | E-102 | 1.63577397134 |
| 137 | Utility cost | E-103 | 0.166264741302 |
| 137 | Utility cost | E-105 | 0.0241661498755 |
| 137 | Utility cost | T-101/cond | 0.882893173671 |
| 137 | Utility cost | T-101/reb | 1.16764293711 |
| 137 | Feed cost | no entry recorded | unavailable |
| 137 | Fuel or by-product credit | no entry recorded | unavailable |
| 139 | Utility cost | C-101A/B | 0.175637668525 |
| 139 | Utility cost | E-102 | 1.63577272955 |
| 139 | Utility cost | E-103 | 0.165041571836 |
| 139 | Utility cost | E-105 | 0.0241661511737 |
| 139 | Utility cost | T-101/cond | 0.882893160329 |
| 139 | Utility cost | T-101/reb | 1.16886599095 |
| 139 | Feed cost | no entry recorded | unavailable |
| 139 | Fuel or by-product credit | no entry recorded | unavailable |
| 140 | Utility cost | C-101A/B | 0.175760698733 |
| 140 | Utility cost | E-102 | 1.63603397744 |
| 140 | Utility cost | E-103 | 0.163874943486 |
| 140 | Utility cost | E-105 | 0.0241661512389 |
| 140 | Utility cost | T-101/cond | 0.882888161453 |
| 140 | Utility cost | T-101/reb | 1.16988895744 |
| 140 | Feed cost | no entry recorded | unavailable |
| 140 | Fuel or by-product credit | no entry recorded | unavailable |
| 141 | Utility cost | C-101A/B | 0.175721784622 |
| 141 | Utility cost | E-102 | 1.63595218562 |
| 141 | Utility cost | E-103 | 0.164708269598 |
| 141 | Utility cost | E-105 | 0.0241661672843 |
| 141 | Utility cost | T-101/cond | 0.882890103443 |
| 141 | Utility cost | T-101/reb | 1.1691041671 |
| 141 | Feed cost | no entry recorded | unavailable |
| 141 | Fuel or by-product credit | no entry recorded | unavailable |
| 143 | Utility cost | C-101A/B | 0.175637606439 |
| 143 | Utility cost | E-102 | 1.63577215201 |
| 143 | Utility cost | E-103 | 0.164521159414 |
| 143 | Utility cost | E-105 | 0.0241661511846 |
| 143 | Utility cost | T-101/cond | 0.882893153064 |
| 143 | Utility cost | T-101/reb | 1.16938634392 |
| 143 | Feed cost | no entry recorded | unavailable |
| 143 | Fuel or by-product credit | no entry recorded | unavailable |
| 145 | Utility cost | C-101A/B | 0.175638594515 |
| 145 | Utility cost | E-102 | 1.63578134335 |
| 145 | Utility cost | E-103 | 0.17196174108 |
| 145 | Utility cost | E-105 | 0.0241661672675 |
| 145 | Utility cost | T-101/cond | 0.88289354685 |
| 145 | Utility cost | T-101/reb | 1.16194961086 |
| 145 | Feed cost | no entry recorded | unavailable |
| 145 | Fuel or by-product credit | no entry recorded | unavailable |
| 149 | Utility cost | C-101A/B | 0.175636655161 |
| 149 | Utility cost | E-102 | 1.63576330297 |
| 149 | Utility cost | E-103 | 0.156647025457 |
| 149 | Utility cost | E-105 | 0.0241661452989 |
| 149 | Utility cost | T-101/cond | 0.882892930678 |
| 149 | Utility cost | T-101/reb | 1.177259461 |
| 149 | Feed cost | no entry recorded | unavailable |
| 149 | Fuel or by-product credit | no entry recorded | unavailable |
| 151 | Utility cost | C-101A/B | 0.175637808529 |
| 151 | Utility cost | E-102 | 1.63577403189 |
| 151 | Utility cost | E-103 | 0.165831980304 |
| 151 | Utility cost | E-105 | 0.0241661589102 |
| 151 | Utility cost | T-101/cond | 0.882893276975 |
| 151 | Utility cost | T-101/reb | 1.16807662973 |
| 151 | Feed cost | no entry recorded | unavailable |
| 151 | Fuel or by-product credit | no entry recorded | unavailable |
| 153 | Utility cost | C-101A/B | 0.17563757359 |
| 153 | Utility cost | E-102 | 1.63577184641 |
| 153 | Utility cost | E-103 | 0.163437972259 |
| 153 | Utility cost | E-105 | 0.0241661692788 |
| 153 | Utility cost | T-101/cond | 0.882893472078 |
| 153 | Utility cost | T-101/reb | 1.17047279154 |
| 153 | Feed cost | no entry recorded | unavailable |
| 153 | Fuel or by-product credit | no entry recorded | unavailable |
| 155 | Utility cost | C-101A/B | 0.175637702636 |
| 155 | Utility cost | E-102 | 1.63577304684 |
| 155 | Utility cost | E-103 | 0.164685129709 |
| 155 | Utility cost | E-105 | 0.0241661659673 |
| 155 | Utility cost | T-101/cond | 0.882893432035 |
| 155 | Utility cost | T-101/reb | 1.16922509422 |
| 155 | Feed cost | no entry recorded | unavailable |
| 155 | Fuel or by-product credit | no entry recorded | unavailable |
| 156 | Utility cost | C-101A/B | 0.175764822015 |
| 156 | Utility cost | E-102 | 1.63604294471 |
| 156 | Utility cost | E-103 | 0.164060743842 |
| 156 | Utility cost | E-105 | 0.0241661511276 |
| 156 | Utility cost | T-101/cond | 0.88288799969 |
| 156 | Utility cost | T-101/reb | 1.16969838184 |
| 156 | Feed cost | no entry recorded | unavailable |
| 156 | Fuel or by-product credit | no entry recorded | unavailable |
| 158 | Utility cost | C-101A/B | 0.175701146485 |
| 158 | Utility cost | E-102 | 1.63590704327 |
| 158 | Utility cost | E-103 | 0.164168174934 |
| 158 | Utility cost | E-105 | 0.0241661497917 |
| 158 | Utility cost | T-101/cond | 0.882890591712 |
| 158 | Utility cost | T-101/reb | 1.16966479499 |
| 158 | Feed cost | no entry recorded | unavailable |
| 158 | Fuel or by-product credit | no entry recorded | unavailable |
| 159 | Utility cost | C-101A/B | 0.175637550436 |
| 159 | Utility cost | E-102 | 1.63577163106 |
| 159 | Utility cost | E-103 | 0.164050761889 |
| 159 | Utility cost | E-105 | 0.0241661511944 |
| 159 | Utility cost | T-101/cond | 0.882893146511 |
| 159 | Utility cost | T-101/reb | 1.16985668782 |
| 159 | Feed cost | no entry recorded | unavailable |
| 159 | Fuel or by-product credit | no entry recorded | unavailable |
| 160 | Utility cost | C-101A/B | 0.175637559624 |
| 160 | Utility cost | E-102 | 1.63577171653 |
| 160 | Utility cost | E-103 | 0.16412799743 |
| 160 | Utility cost | E-105 | 0.0241661511928 |
| 160 | Utility cost | T-101/cond | 0.882893147586 |
| 160 | Utility cost | T-101/reb | 1.16977946108 |
| 160 | Feed cost | no entry recorded | unavailable |
| 160 | Fuel or by-product credit | no entry recorded | unavailable |
| 162 | Utility cost | C-101A/B | 0.175637537074 |
| 162 | Utility cost | E-102 | 1.63577150676 |
| 162 | Utility cost | E-103 | 0.163938390298 |
| 162 | Utility cost | E-105 | 0.0241661511967 |
| 162 | Utility cost | T-101/cond | 0.882893144947 |
| 162 | Utility cost | T-101/reb | 1.16996904662 |
| 162 | Feed cost | no entry recorded | unavailable |
| 162 | Fuel or by-product credit | no entry recorded | unavailable |
| 163 | Utility cost | C-101A/B | 0.175637518191 |
| 163 | Utility cost | E-102 | 1.63577133111 |
| 163 | Utility cost | E-103 | 0.163779494139 |
| 163 | Utility cost | E-105 | 0.0241661512001 |
| 163 | Utility cost | T-101/cond | 0.882893142737 |
| 163 | Utility cost | T-101/reb | 1.17012792469 |
| 163 | Feed cost | no entry recorded | unavailable |
| 163 | Fuel or by-product credit | no entry recorded | unavailable |
| 164 | Utility cost | C-101A/B | 0.175637491512 |
| 164 | Utility cost | E-102 | 1.63577108293 |
| 164 | Utility cost | E-103 | 0.163554823653 |
| 164 | Utility cost | E-105 | 0.0241661512048 |
| 164 | Utility cost | T-101/cond | 0.882893139615 |
| 164 | Utility cost | T-101/reb | 1.17035256963 |
| 164 | Feed cost | no entry recorded | unavailable |
| 164 | Fuel or by-product credit | no entry recorded | unavailable |
| 165 | Utility cost | C-101A/B | 0.175637549616 |
| 165 | Utility cost | E-102 | 1.63577162341 |
| 165 | Utility cost | E-103 | 0.163236936557 |
| 165 | Utility cost | E-105 | 0.0241661692785 |
| 165 | Utility cost | T-101/cond | 0.882893469874 |
| 165 | Utility cost | T-101/reb | 1.17067380149 |
| 165 | Feed cost | no entry recorded | unavailable |
| 165 | Fuel or by-product credit | no entry recorded | unavailable |
| 166 | Utility cost | C-101A/B | 0.175656784036 |
| 166 | Utility cost | E-102 | 1.63581267938 |
| 166 | Utility cost | E-103 | 0.163631078161 |
| 166 | Utility cost | E-105 | 0.0241661644049 |
| 166 | Utility cost | T-101/cond | 0.882892612897 |
| 166 | Utility cost | T-101/reb | 1.17025633305 |
| 166 | Feed cost | no entry recorded | unavailable |
| 166 | Fuel or by-product credit | no entry recorded | unavailable |
| 167 | Utility cost | C-101A/B | 0.175637502643 |
| 167 | Utility cost | E-102 | 1.63577118647 |
| 167 | Utility cost | E-103 | 0.163648583915 |
| 167 | Utility cost | E-105 | 0.0241661512028 |
| 167 | Utility cost | T-101/cond | 0.882893140918 |
| 167 | Utility cost | T-101/reb | 1.17025882003 |
| 167 | Feed cost | no entry recorded | unavailable |
| 167 | Fuel or by-product credit | no entry recorded | unavailable |
| 169 | Utility cost | C-101A/B | 0.175637086559 |
| 169 | Utility cost | E-102 | 1.63576731594 |
| 169 | Utility cost | E-103 | 0.160118674308 |
| 169 | Utility cost | E-105 | 0.0241661512736 |
| 169 | Utility cost | T-101/cond | 0.882893092213 |
| 169 | Utility cost | T-101/reb | 1.17378833119 |
| 169 | Feed cost | no entry recorded | unavailable |
| 169 | Fuel or by-product credit | no entry recorded | unavailable |
| 172 | Utility cost | C-101A/B | 0.175635389987 |
| 172 | Utility cost | E-102 | 1.63575153397 |
| 172 | Utility cost | E-103 | 0.14498163992 |
| 172 | Utility cost | E-105 | 0.0241661552571 |
| 172 | Utility cost | T-101/cond | 0.882892866482 |
| 172 | Utility cost | T-101/reb | 1.18892459084 |
| 172 | Feed cost | no entry recorded | unavailable |
| 172 | Fuel or by-product credit | no entry recorded | unavailable |
| 175 | Utility cost | C-101A/B | 0.175634608691 |
| 175 | Utility cost | E-102 | 1.63574426614 |
| 175 | Utility cost | E-103 | 0.137498785323 |
| 175 | Utility cost | E-105 | 0.0241661624907 |
| 175 | Utility cost | T-101/cond | 0.882893005529 |
| 175 | Utility cost | T-101/reb | 1.19640752115 |
| 175 | Feed cost | no entry recorded | unavailable |
| 175 | Fuel or by-product credit | no entry recorded | unavailable |
| 176 | Utility cost | C-101A/B | 0.175633827371 |
| 176 | Utility cost | E-102 | 1.63573699809 |
| 176 | Utility cost | E-103 | 0.130072679252 |
| 176 | Utility cost | E-105 | 0.0241661626089 |
| 176 | Utility cost | T-101/cond | 0.882892909725 |
| 176 | Utility cost | T-101/reb | 1.20383275242 |
| 176 | Feed cost | no entry recorded | unavailable |
| 176 | Fuel or by-product credit | no entry recorded | unavailable |
| 177 | Utility cost | C-101A/B | 0.175632755844 |
| 177 | Utility cost | E-102 | 1.63572703045 |
| 177 | Utility cost | E-103 | 0.119666825786 |
| 177 | Utility cost | E-105 | 0.0241661577447 |
| 177 | Utility cost | T-101/cond | 0.882892647118 |
| 177 | Utility cost | T-101/reb | 1.21423669512 |
| 177 | Feed cost | no entry recorded | unavailable |
| 177 | Fuel or by-product credit | no entry recorded | unavailable |
| 178 | Utility cost | C-101A/B | 0.17563134881 |
| 178 | Utility cost | E-102 | 1.63571394185 |
| 178 | Utility cost | E-103 | 0.105141722755 |
| 178 | Utility cost | E-105 | 0.0241661577625 |
| 178 | Utility cost | T-101/cond | 0.882892478596 |
| 178 | Utility cost | T-101/reb | 1.22876038793 |
| 178 | Feed cost | no entry recorded | unavailable |
| 178 | Fuel or by-product credit | no entry recorded | unavailable |
| 181 | Utility cost | C-101A/B | 0.175821160394 |
| 181 | Utility cost | E-102 | 1.63612102039 |
| 181 | Utility cost | E-103 | 0.108259045668 |
| 181 | Utility cost | E-105 | 0.0241661580422 |
| 181 | Utility cost | T-101/cond | 0.882885028209 |
| 181 | Utility cost | T-101/reb | 1.2254222845 |
| 181 | Feed cost | no entry recorded | unavailable |
| 181 | Fuel or by-product credit | no entry recorded | unavailable |
| 183 | Utility cost | C-101A/B | 0.175632039642 |
| 183 | Utility cost | E-102 | 1.63572036816 |
| 183 | Utility cost | E-103 | 0.112376392749 |
| 183 | Utility cost | E-105 | 0.0241661577131 |
| 183 | Utility cost | T-101/cond | 0.882892560545 |
| 183 | Utility cost | T-101/reb | 1.22152640976 |
| 183 | Feed cost | no entry recorded | unavailable |
| 183 | Fuel or by-product credit | no entry recorded | unavailable |
| 184 | Utility cost | C-101A/B | 0.175631231548 |
| 184 | Utility cost | E-102 | 1.63571285105 |
| 184 | Utility cost | E-103 | 0.103893178812 |
| 184 | Utility cost | E-105 | 0.024166157781 |
| 184 | Utility cost | T-101/cond | 0.882892464883 |
| 184 | Utility cost | T-101/reb | 1.2300088144 |
| 184 | Feed cost | no entry recorded | unavailable |
| 184 | Fuel or by-product credit | no entry recorded | unavailable |
| 185 | Utility cost | C-101A/B | 0.175663723519 |
| 185 | Utility cost | E-102 | 1.63578234479 |
| 185 | Utility cost | E-103 | 0.104532827453 |
| 185 | Utility cost | E-105 | 0.024166157058 |
| 185 | Utility cost | T-101/cond | 0.88289116636 |
| 185 | Utility cost | T-101/reb | 1.22933120713 |
| 185 | Feed cost | no entry recorded | unavailable |
| 185 | Fuel or by-product credit | no entry recorded | unavailable |
| 187 | Utility cost | C-101A/B | 0.175631277164 |
| 187 | Utility cost | E-102 | 1.63571327538 |
| 187 | Utility cost | E-103 | 0.104379594277 |
| 187 | Utility cost | E-105 | 0.0241661577734 |
| 187 | Utility cost | T-101/cond | 0.88289247021 |
| 187 | Utility cost | T-101/reb | 1.22952244463 |
| 187 | Feed cost | no entry recorded | unavailable |
| 187 | Fuel or by-product credit | no entry recorded | unavailable |
| 188 | Utility cost | C-101A/B | 0.175647474479 |
| 188 | Utility cost | E-102 | 1.63574758009 |
| 188 | Utility cost | E-103 | 0.104212934013 |
| 188 | Utility cost | E-105 | 0.0241661574197 |
| 188 | Utility cost | T-101/cond | 0.882891815529 |
| 188 | Utility cost | T-101/reb | 1.22967007961 |
| 188 | Feed cost | no entry recorded | unavailable |
| 188 | Fuel or by-product credit | no entry recorded | unavailable |
| 190 | Utility cost | C-101A/B | 0.175631238293 |
| 190 | Utility cost | E-102 | 1.63571291379 |
| 190 | Utility cost | E-103 | 0.103965154035 |
| 190 | Utility cost | E-105 | 0.0241661577799 |
| 190 | Utility cost | T-101/cond | 0.88289246567 |
| 190 | Utility cost | T-101/reb | 1.22993684593 |
| 190 | Feed cost | no entry recorded | unavailable |
| 190 | Fuel or by-product credit | no entry recorded | unavailable |
| 191 | Utility cost | C-101A/B | 0.175634479613 |
| 191 | Utility cost | E-102 | 1.63571979333 |
| 191 | Utility cost | E-103 | 0.103957118778 |
| 191 | Utility cost | E-105 | 0.0241661577088 |
| 191 | Utility cost | T-101/cond | 0.882892334944 |
| 191 | Utility cost | T-101/reb | 1.22994107819 |
| 191 | Feed cost | no entry recorded | unavailable |
| 191 | Fuel or by-product credit | no entry recorded | unavailable |
| 193 | Utility cost | C-101A/B | 0.175638042523 |
| 193 | Utility cost | E-102 | 1.63577620857 |
| 193 | Utility cost | E-103 | 0.167773488436 |
| 193 | Utility cost | E-105 | 0.024166158948 |
| 193 | Utility cost | T-101/cond | 0.882893305954 |
| 193 | Utility cost | T-101/reb | 1.16613535263 |
| 193 | Feed cost | no entry recorded | unavailable |
| 193 | Fuel or by-product credit | no entry recorded | unavailable |
| 200 | Utility cost | C-101A/B | 0.175636616571 |
| 200 | Utility cost | E-102 | 1.635762944 |
| 200 | Utility cost | E-103 | 0.156312891468 |
| 200 | Utility cost | E-105 | 0.0241661452879 |
| 200 | Utility cost | T-101/cond | 0.882892925933 |
| 200 | Utility cost | T-101/reb | 1.1775935587 |
| 200 | Feed cost | no entry recorded | unavailable |
| 200 | Fuel or by-product credit | no entry recorded | unavailable |
| 202 | Utility cost | C-101A/B | 0.175636908189 |
| 202 | Utility cost | E-102 | 1.63576565669 |
| 202 | Utility cost | E-103 | 0.158213941443 |
| 202 | Utility cost | E-105 | 0.0241661587021 |
| 202 | Utility cost | T-101/cond | 0.882893164418 |
| 202 | Utility cost | T-101/reb | 1.17569377051 |
| 202 | Feed cost | no entry recorded | unavailable |
| 202 | Fuel or by-product credit | no entry recorded | unavailable |
| 203 | Utility cost | C-101A/B | 0.175637175986 |
| 203 | Utility cost | E-102 | 1.63576814782 |
| 203 | Utility cost | E-103 | 0.160881557991 |
| 203 | Utility cost | E-105 | 0.0241661512606 |
| 203 | Utility cost | T-101/cond | 0.882893102689 |
| 203 | Utility cost | T-101/reb | 1.17302553316 |
| 203 | Feed cost | no entry recorded | unavailable |
| 203 | Fuel or by-product credit | no entry recorded | unavailable |
| 204 | Utility cost | C-101A/B | 0.175637016916 |
| 204 | Utility cost | E-102 | 1.63576666811 |
| 204 | Utility cost | E-103 | 0.159356317216 |
| 204 | Utility cost | E-105 | 0.0241661543971 |
| 204 | Utility cost | T-101/cond | 0.882893048263 |
| 204 | Utility cost | T-101/reb | 1.17455131926 |
| 204 | Feed cost | no entry recorded | unavailable |
| 204 | Fuel or by-product credit | no entry recorded | unavailable |
| 206 | Utility cost | C-101A/B | 0.175714475523 |
| 206 | Utility cost | E-102 | 1.63593090712 |
| 206 | Utility cost | E-103 | 0.158621194593 |
| 206 | Utility cost | E-105 | 0.0241661527487 |
| 206 | Utility cost | T-101/cond | 0.882889921968 |
| 206 | Utility cost | T-101/reb | 1.17519552859 |
| 206 | Feed cost | no entry recorded | unavailable |
| 206 | Fuel or by-product credit | no entry recorded | unavailable |
| 208 | Utility cost | C-101A/B | 0.175755164241 |
| 208 | Utility cost | E-102 | 1.63601841381 |
| 208 | Utility cost | E-103 | 0.15943948634 |
| 208 | Utility cost | E-105 | 0.0241661517789 |
| 208 | Utility cost | T-101/cond | 0.882888305766 |
| 208 | Utility cost | T-101/reb | 1.17432983578 |
| 208 | Feed cost | no entry recorded | unavailable |
| 208 | Fuel or by-product credit | no entry recorded | unavailable |
| 209 | Utility cost | C-101A/B | 0.175637048615 |
| 209 | Utility cost | E-102 | 1.63576696298 |
| 209 | Utility cost | E-103 | 0.159628361507 |
| 209 | Utility cost | E-105 | 0.0241661543737 |
| 209 | Utility cost | T-101/cond | 0.882893051717 |
| 209 | Utility cost | T-101/reb | 1.17427930166 |
| 209 | Feed cost | no entry recorded | unavailable |
| 209 | Fuel or by-product credit | no entry recorded | unavailable |
| 211 | Utility cost | C-101A/B | 0.175636994741 |
| 211 | Utility cost | E-102 | 1.63576646183 |
| 211 | Utility cost | E-103 | 0.159165830532 |
| 211 | Utility cost | E-105 | 0.0241661544133 |
| 211 | Utility cost | T-101/cond | 0.882893045845 |
| 211 | Utility cost | T-101/reb | 1.17474178727 |
| 211 | Feed cost | no entry recorded | unavailable |
| 211 | Fuel or by-product credit | no entry recorded | unavailable |
| 212 | Utility cost | C-101A/B | 0.175636963417 |
| 212 | Utility cost | E-102 | 1.63576617044 |
| 212 | Utility cost | E-103 | 0.158896503179 |
| 212 | Utility cost | E-105 | 0.0241661544359 |
| 212 | Utility cost | T-101/cond | 0.882893042426 |
| 212 | Utility cost | T-101/reb | 1.17501108822 |
| 212 | Feed cost | no entry recorded | unavailable |
| 212 | Fuel or by-product credit | no entry recorded | unavailable |
| 213 | Utility cost | C-101A/B | 0.175655672388 |
| 213 | Utility cost | E-102 | 1.63580619777 |
| 213 | Utility cost | E-103 | 0.159209113317 |
| 213 | Utility cost | E-105 | 0.0241661539988 |
| 213 | Utility cost | T-101/cond | 0.882892294738 |
| 213 | Utility cost | T-101/reb | 1.17467661797 |
| 213 | Feed cost | no entry recorded | unavailable |
| 213 | Fuel or by-product credit | no entry recorded | unavailable |
| 214 | Utility cost | C-101A/B | 0.175636979074 |
| 214 | Utility cost | E-102 | 1.63576631609 |
| 214 | Utility cost | E-103 | 0.159031157835 |
| 214 | Utility cost | E-105 | 0.0241661544246 |
| 214 | Utility cost | T-101/cond | 0.882893044135 |
| 214 | Utility cost | T-101/reb | 1.17487644676 |
| 214 | Feed cost | no entry recorded | unavailable |
| 214 | Fuel or by-product credit | no entry recorded | unavailable |
| 220 | Utility cost | C-101A/B | 0.175639392597 |
| 220 | Utility cost | E-102 | 1.63578876733 |
| 220 | Utility cost | E-103 | 0.178684499141 |
| 220 | Utility cost | E-105 | 0.0241661589237 |
| 220 | Utility cost | T-101/cond | 0.882893468724 |
| 220 | Utility cost | T-101/reb | 1.155225644 |
| 220 | Feed cost | no entry recorded | unavailable |
| 220 | Fuel or by-product credit | no entry recorded | unavailable |
| 223 | Utility cost | C-101A/B | 0.175654587682 |
| 223 | Utility cost | E-102 | 1.6359301161 |
| 223 | Utility cost | E-103 | 0.178694318055 |
| 223 | Utility cost | E-105 | 0.0241661661899 |
| 223 | Utility cost | T-101/cond | 0.882901826934 |
| 223 | Utility cost | T-101/reb | 1.15526873654 |
| 223 | Feed cost | no entry recorded | unavailable |
| 223 | Fuel or by-product credit | no entry recorded | unavailable |
| 224 | Utility cost | C-101A/B | 0.177635687969 |
| 224 | Utility cost | E-102 | 1.6402110697 |
| 224 | Utility cost | E-103 | 0.175399877947 |
| 224 | Utility cost | E-105 | 0.0241661034341 |
| 224 | Utility cost | T-101/cond | 0.882817010238 |
| 224 | Utility cost | T-101/reb | 1.15622702573 |
| 224 | Feed cost | no entry recorded | unavailable |
| 224 | Fuel or by-product credit | no entry recorded | unavailable |
| 226 | Utility cost | C-101A/B | 0.183778310216 |
| 226 | Utility cost | E-102 | 1.65589708092 |
| 226 | Utility cost | E-103 | 0.166030952132 |
| 226 | Utility cost | E-105 | 0.0241659321058 |
| 226 | Utility cost | T-101/cond | 0.882626840949 |
| 226 | Utility cost | T-101/reb | 1.15924815258 |
| 226 | Feed cost | no entry recorded | unavailable |
| 226 | Fuel or by-product credit | no entry recorded | unavailable |
| 227 | Utility cost | C-101A/B | 0.177473680474 |
| 227 | Utility cost | E-102 | 1.63983932797 |
| 227 | Utility cost | E-103 | 0.17566172571 |
| 227 | Utility cost | E-105 | 0.0241661214982 |
| 227 | Utility cost | T-101/cond | 0.882823133672 |
| 227 | Utility cost | T-101/reb | 1.15614866975 |
| 227 | Feed cost | no entry recorded | unavailable |
| 227 | Fuel or by-product credit | no entry recorded | unavailable |
| 228 | Utility cost | C-101A/B | 0.183967160936 |
| 228 | Utility cost | E-102 | 1.65642388024 |
| 228 | Utility cost | E-103 | 0.16575920763 |
| 228 | Utility cost | E-105 | 0.0241659255253 |
| 228 | Utility cost | T-101/cond | 0.882621898205 |
| 228 | Utility cost | T-101/reb | 1.15933910612 |
| 228 | Feed cost | no entry recorded | unavailable |
| 228 | Fuel or by-product credit | no entry recorded | unavailable |
| 229 | Utility cost | C-101A/B | 0.179111538101 |
| 229 | Utility cost | E-102 | 1.64370655759 |
| 229 | Utility cost | E-103 | 0.173050596805 |
| 229 | Utility cost | E-105 | 0.024166063864 |
| 229 | Utility cost | T-101/cond | 0.882765527948 |
| 229 | Utility cost | T-101/reb | 1.15696208811 |
| 229 | Feed cost | no entry recorded | unavailable |
| 229 | Fuel or by-product credit | no entry recorded | unavailable |
| 230 | Utility cost | C-101A/B | 0.179114745843 |
| 230 | Utility cost | E-102 | 1.64371435451 |
| 230 | Utility cost | E-103 | 0.173045561361 |
| 230 | Utility cost | E-105 | 0.0241660637741 |
| 230 | Utility cost | T-101/cond | 0.88276542033 |
| 230 | Utility cost | T-101/reb | 1.15696367955 |
| 230 | Feed cost | no entry recorded | unavailable |
| 230 | Fuel or by-product credit | no entry recorded | unavailable |
| 231 | Utility cost | C-101A/B | 0.179118619762 |
| 231 | Utility cost | E-102 | 1.64372377181 |
| 231 | Utility cost | E-103 | 0.173039480569 |
| 231 | Utility cost | E-105 | 0.0241660636654 |
| 231 | Utility cost | T-101/cond | 0.882765290386 |
| 231 | Utility cost | T-101/reb | 1.15696560146 |
| 231 | Feed cost | no entry recorded | unavailable |
| 231 | Fuel or by-product credit | no entry recorded | unavailable |
| 232 | Utility cost | C-101A/B | 0.179127065184 |
| 232 | Utility cost | E-102 | 1.64377113685 |
| 232 | Utility cost | E-103 | 0.173034687027 |
| 232 | Utility cost | E-105 | 0.0241660800357 |
| 232 | Utility cost | T-101/cond | 0.88276746793 |
| 232 | Utility cost | T-101/reb | 1.15698138391 |
| 232 | Feed cost | no entry recorded | unavailable |
| 232 | Fuel or by-product credit | no entry recorded | unavailable |
| 233 | Utility cost | C-101A/B | 0.179866648382 |
| 233 | Utility cost | E-102 | 1.64556829241 |
| 233 | Utility cost | E-103 | 0.171873946288 |
| 233 | Utility cost | E-105 | 0.0241661238514 |
| 233 | Utility cost | T-101/cond | 0.882741919815 |
| 233 | Utility cost | T-101/reb | 1.15734325636 |
| 233 | Feed cost | no entry recorded | unavailable |
| 233 | Fuel or by-product credit | no entry recorded | unavailable |
| 234 | Utility cost | C-101A/B | 0.179864463936 |
| 234 | Utility cost | E-102 | 1.6455628491 |
| 234 | Utility cost | E-103 | 0.171877327563 |
| 234 | Utility cost | E-105 | 0.0241661239148 |
| 234 | Utility cost | T-101/cond | 0.882741990294 |
| 234 | Utility cost | T-101/reb | 1.15734217743 |
| 234 | Feed cost | no entry recorded | unavailable |
| 234 | Fuel or by-product credit | no entry recorded | unavailable |
| 235 | Utility cost | C-101A/B | 0.17986583498 |
| 235 | Utility cost | E-102 | 1.64556626549 |
| 235 | Utility cost | E-103 | 0.171875205326 |
| 235 | Utility cost | E-105 | 0.024166123875 |
| 235 | Utility cost | T-101/cond | 0.882741946057 |
| 235 | Utility cost | T-101/reb | 1.15734285461 |
| 235 | Feed cost | no entry recorded | unavailable |
| 235 | Fuel or by-product credit | no entry recorded | unavailable |
| 236 | Utility cost | C-101A/B | 0.181410924109 |
| 236 | Utility cost | E-102 | 1.64950725538 |
| 236 | Utility cost | E-103 | 0.169517028699 |
| 236 | Utility cost | E-105 | 0.0241659952757 |
| 236 | Utility cost | T-101/cond | 0.882692854585 |
| 236 | Utility cost | T-101/reb | 1.15809547686 |
| 236 | Feed cost | no entry recorded | unavailable |
| 236 | Fuel or by-product credit | no entry recorded | unavailable |
| 240 | Utility cost | C-101A/B | 0.17774869298 |
| 240 | Utility cost | E-102 | 1.64052619706 |
| 240 | Utility cost | E-103 | 0.175235190331 |
| 240 | Utility cost | E-105 | 0.024166104516 |
| 240 | Utility cost | T-101/cond | 0.882817455651 |
| 240 | Utility cost | T-101/reb | 1.15630151965 |
| 240 | Feed cost | no entry recorded | unavailable |
| 240 | Fuel or by-product credit | no entry recorded | unavailable |
| 241 | Utility cost | C-101A/B | 0.177744548817 |
| 241 | Utility cost | E-102 | 1.64051673548 |
| 241 | Utility cost | E-103 | 0.175241908097 |
| 241 | Utility cost | E-105 | 0.0241661046321 |
| 241 | Utility cost | T-101/cond | 0.882817615856 |
| 241 | Utility cost | T-101/reb | 1.15629949189 |
| 241 | Feed cost | no entry recorded | unavailable |
| 241 | Fuel or by-product credit | no entry recorded | unavailable |
| 242 | Utility cost | C-101A/B | 0.177699645493 |
| 242 | Utility cost | E-102 | 1.64035867828 |
| 242 | Utility cost | E-103 | 0.175296704376 |
| 242 | Utility cost | E-105 | 0.0241661017957 |
| 242 | Utility cost | T-101/cond | 0.882814695183 |
| 242 | Utility cost | T-101/reb | 1.15625899306 |
| 242 | Feed cost | no entry recorded | unavailable |
| 242 | Fuel or by-product credit | no entry recorded | unavailable |
| 243 | Utility cost | C-101A/B | 0.183203985045 |
| 243 | Utility cost | E-102 | 1.65436105025 |
| 243 | Utility cost | E-103 | 0.16687973988 |
| 243 | Utility cost | E-105 | 0.0241659405636 |
| 243 | Utility cost | T-101/cond | 0.882646445157 |
| 243 | Utility cost | T-101/reb | 1.15898645569 |
| 243 | Feed cost | no entry recorded | unavailable |
| 243 | Fuel or by-product credit | no entry recorded | unavailable |
| 244 | Utility cost | C-101A/B | 0.17936086241 |
| 244 | Utility cost | E-102 | 1.64431511665 |
| 244 | Utility cost | E-103 | 0.17266011645 |
| 244 | Utility cost | E-105 | 0.0241660568243 |
| 244 | Utility cost | T-101/cond | 0.882757218459 |
| 244 | Utility cost | T-101/reb | 1.15708570597 |
| 244 | Feed cost | no entry recorded | unavailable |
| 244 | Fuel or by-product credit | no entry recorded | unavailable |
| 245 | Utility cost | C-101A/B | 0.179168367849 |
| 245 | Utility cost | E-102 | 1.64384481972 |
| 245 | Utility cost | E-103 | 0.172961431901 |
| 245 | Utility cost | E-105 | 0.0241660622682 |
| 245 | Utility cost | T-101/cond | 0.882763624281 |
| 245 | Utility cost | T-101/reb | 1.15699027962 |
| 245 | Feed cost | no entry recorded | unavailable |
| 245 | Fuel or by-product credit | no entry recorded | unavailable |
| 246 | Utility cost | C-101A/B | 0.179142785776 |
| 246 | Utility cost | E-102 | 1.64381005195 |
| 246 | Utility cost | E-103 | 0.173010238204 |
| 246 | Utility cost | E-105 | 0.0241660796522 |
| 246 | Utility cost | T-101/cond | 0.882766998857 |
| 246 | Utility cost | T-101/reb | 1.1569894134 |
| 246 | Feed cost | no entry recorded | unavailable |
| 246 | Fuel or by-product credit | no entry recorded | unavailable |
| 247 | Utility cost | C-101A/B | 0.179173124254 |
| 247 | Utility cost | E-102 | 1.6438837313 |
| 247 | Utility cost | E-103 | 0.172962596358 |
| 247 | Utility cost | E-105 | 0.0241660787964 |
| 247 | Utility cost | T-101/cond | 0.882765969186 |
| 247 | Utility cost | T-101/reb | 1.15700440502 |
| 247 | Feed cost | no entry recorded | unavailable |
| 247 | Fuel or by-product credit | no entry recorded | unavailable |
| 248 | Utility cost | C-101A/B | 0.180445931023 |
| 248 | Utility cost | E-102 | 1.64702214179 |
| 248 | Utility cost | E-103 | 0.170981692079 |
| 248 | Utility cost | E-105 | 0.0241660250444 |
| 248 | Utility cost | T-101/cond | 0.882722293203 |
| 248 | Utility cost | T-101/reb | 1.15762168345 |
| 248 | Feed cost | no entry recorded | unavailable |
| 248 | Fuel or by-product credit | no entry recorded | unavailable |
| 249 | Utility cost | C-101A/B | 0.181377844922 |
| 249 | Utility cost | E-102 | 1.64943242574 |
| 249 | Utility cost | E-103 | 0.169570547529 |
| 249 | Utility cost | E-105 | 0.0241659972222 |
| 249 | Utility cost | T-101/cond | 0.882694836142 |
| 249 | Utility cost | T-101/reb | 1.15808329172 |
| 249 | Feed cost | no entry recorded | unavailable |
| 249 | Fuel or by-product credit | no entry recorded | unavailable |
| 250 | Utility cost | C-101A/B | 0.179862255501 |
| 250 | Utility cost | E-102 | 1.64555734641 |
| 250 | Utility cost | E-103 | 0.171880746111 |
| 250 | Utility cost | E-105 | 0.0241661239789 |
| 250 | Utility cost | T-101/cond | 0.882742061555 |
| 250 | Utility cost | T-101/reb | 1.15734108662 |
| 250 | Feed cost | no entry recorded | unavailable |
| 250 | Fuel or by-product credit | no entry recorded | unavailable |
| 251 | Utility cost | C-101A/B | 0.179920442013 |
| 251 | Utility cost | E-102 | 1.6457156592 |
| 251 | Utility cost | E-103 | 0.171795003239 |
| 251 | Utility cost | E-105 | 0.0241661231516 |
| 251 | Utility cost | T-101/cond | 0.88274131208 |
| 251 | Utility cost | T-101/reb | 1.15737432712 |
| 251 | Feed cost | no entry recorded | unavailable |
| 251 | Fuel or by-product credit | no entry recorded | unavailable |
| 257 | Utility cost | C-101A/B | 0.176310375764 |
| 257 | Utility cost | E-102 | 1.63723460971 |
| 257 | Utility cost | E-103 | 0.177566417136 |
| 257 | Utility cost | E-105 | 0.0241661437658 |
| 257 | Utility cost | T-101/cond | 0.882866899778 |
| 257 | Utility cost | T-101/reb | 1.15556347484 |
| 257 | Feed cost | no entry recorded | unavailable |
| 257 | Fuel or by-product credit | no entry recorded | unavailable |
| 258 | Utility cost | C-101A/B | 0.177742475909 |
| 258 | Utility cost | E-102 | 1.64045772752 |
| 258 | Utility cost | E-103 | 0.175227682255 |
| 258 | Utility cost | E-105 | 0.0241661006946 |
| 258 | Utility cost | T-101/cond | 0.882813149263 |
| 258 | Utility cost | T-101/reb | 1.15628039528 |
| 258 | Feed cost | no entry recorded | unavailable |
| 258 | Fuel or by-product credit | no entry recorded | unavailable |
| 259 | Utility cost | C-101A/B | 0.17827397926 |
| 259 | Utility cost | E-102 | 1.64175484792 |
| 259 | Utility cost | E-103 | 0.174392937995 |
| 259 | Utility cost | E-105 | 0.0241661711231 |
| 259 | Utility cost | T-101/cond | 0.882799839386 |
| 259 | Utility cost | T-101/reb | 1.15657041154 |
| 259 | Feed cost | no entry recorded | unavailable |
| 259 | Fuel or by-product credit | no entry recorded | unavailable |
| 260 | Utility cost | C-101A/B | 0.182827646892 |
| 260 | Utility cost | E-102 | 1.65328235259 |
| 260 | Utility cost | E-103 | 0.167412977457 |
| 260 | Utility cost | E-105 | 0.0241659491411 |
| 260 | Utility cost | T-101/cond | 0.882652230641 |
| 260 | Utility cost | T-101/reb | 1.15878588123 |
| 260 | Feed cost | no entry recorded | unavailable |
| 260 | Fuel or by-product credit | no entry recorded | unavailable |
| 261 | Utility cost | C-101A/B | 0.178245249 |
| 261 | Utility cost | E-102 | 1.64163230944 |
| 261 | Utility cost | E-103 | 0.174421629846 |
| 261 | Utility cost | E-105 | 0.024166087534 |
| 261 | Utility cost | T-101/cond | 0.882795260721 |
| 261 | Utility cost | T-101/reb | 1.15653129275 |
| 261 | Feed cost | no entry recorded | unavailable |
| 261 | Fuel or by-product credit | no entry recorded | unavailable |
| 262 | Utility cost | C-101A/B | 0.17925375369 |
| 262 | Utility cost | E-102 | 1.64405305753 |
| 262 | Utility cost | E-103 | 0.172827641638 |
| 262 | Utility cost | E-105 | 0.0241660598608 |
| 262 | Utility cost | T-101/cond | 0.882760774861 |
| 262 | Utility cost | T-101/reb | 1.15703262108 |
| 262 | Feed cost | no entry recorded | unavailable |
| 262 | Fuel or by-product credit | no entry recorded | unavailable |
| 263 | Utility cost | C-101A/B | 0.179256753726 |
| 263 | Utility cost | E-102 | 1.64406038468 |
| 263 | Utility cost | E-103 | 0.172822944754 |
| 263 | Utility cost | E-105 | 0.024166059776 |
| 263 | Utility cost | T-101/cond | 0.882760674959 |
| 263 | Utility cost | T-101/reb | 1.15703410832 |
| 263 | Feed cost | no entry recorded | unavailable |
| 263 | Fuel or by-product credit | no entry recorded | unavailable |

| Subject | Carbon method and qualifications | Purge method and qualifications | OpEx flags | Price rows used |
| --- | --- | --- | --- | --- |
| 2 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14715.29230908007 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 104 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14828.321593071234 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 105 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14755.781800036551 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 106 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14727.107639178947 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 110 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14728.797634712824 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 112 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14719.717859260729 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 115 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14730.832381836699 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 117 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14723.934185547616 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 118 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14727.766415973354 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 119 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14728.964567609777 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 120 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14752.07382410394 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 124 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14689.568574952114 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 127 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14661.656194049438 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 128 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14625.785526653526 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 129 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14625.710966622462 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 130 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.166926521899 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 131 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.060038923497 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 136 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.168586553864 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 137 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.187023194048 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 139 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.176081185191 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 140 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14626.48047234304 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 141 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14625.759152349532 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 143 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.170986987227 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 145 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.252202902455 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 149 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.092880313927 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 151 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.18763702439 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 153 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.16845101551 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 155 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.179010425545 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 156 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14626.559568952545 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 158 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14625.360810694581 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 159 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.166391917604 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 160 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.167145771025 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 162 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.16529555559 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 163 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.16374615312 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 164 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.161557138425 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 165 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.16648395325 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 166 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.528583572797 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 167 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.162470415557 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 169 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.128330247087 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 172 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.989157272472 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 175 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.925113646479 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 176 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.86100538815 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 177 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.77304092226 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 178 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.657590363542 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 181 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14627.248312459938 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 183 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.714274473583 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 184 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.647968887784 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 185 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.260946317518 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 187 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.651711711265 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 188 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.954300303909 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 190 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.648522276442 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 191 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14623.709204051416 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 193 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.206837194191 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 200 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.089713791853 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 202 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.113759975398 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 203 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.135667843308 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 204 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.122643443427 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 206 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14625.571332724014 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 208 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14626.343194849043 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 209 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.125244193276 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 211 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.120824063664 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 212 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.118254032443 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 213 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.47131935468 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 214 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.119538615016 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 220 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14624.317614078895 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 223 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14625.56447398185 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 224 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14663.324954599933 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 226 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14801.685240347015 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 227 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14660.046088850582 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 228 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14806.331930370743 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 229 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14694.15728613131 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 230 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14694.226059701452 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 231 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14694.30912602397 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 232 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14694.727063704462 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 233 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14710.579639045383 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 234 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14710.531625763515 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 235 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14710.561760386972 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 236 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14745.322963989387 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 240 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14666.104610449978 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 241 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14666.021153673822 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 242 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14664.626952269295 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 243 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14788.136422950034 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 244 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14699.525147064747 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 245 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14695.37684221673 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 246 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14695.070319154394 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 247 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14695.72021579181 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 248 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14723.402753468881 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 249 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14744.662930340792 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 250 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14710.483088640342 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 251 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14711.879512725893 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 257 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14637.070829838645 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 258 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14665.500626926145 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 259 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14676.942768780638 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 260 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14778.621612629666 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 261 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14675.861155169392 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 262 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14697.213626304121 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |
| 263 | process CO2: 0, no CO2 among the components | not computed: the combustion potential of a purge needs a named purge stream and the carbon atoms of each component, which the chain takes from no source (amendment 19, 19.3, D6); scope 1+2 excludes this potential | feed\_cost\_excluded\_no\_price: 9 (feed\_9 has no price row; its cost is left out of OpEx at every point, amendment 3), uv\_capacity\_above\_x\_max: Refrigeration X = 14697.278256273388 &gt; 1000.0, uv\_fuel\_price: the fuel price enters b as stored (HHV), the article's basis not read | prices.natural\_gas, utilities.Electricity |

## Screening and initial-design diagnostics

The common cohort contains 37 of 56 current-base screening and initial-design rows. Stage 1 failed on 19, 0 lack finite readings and 0 have purity outside [0, 1]. 0 of these rows have both missing data and invalid purity. Measured constraint violations are included. Purity is maximized in the five-metric diagnostic. Every other metric is minimized.

| Metric | Metric | Spearman ρ |
| --- | --- | --- |
| CapEx (MUSD) | OpEx (MUSD/y) | 0.987671882409 |
| CapEx (MUSD) | CO₂e (kg/t product) | 0.987671882409 |
| CapEx (MUSD) | Energy (GJ/t product) | 0.987671882409 |
| CapEx (MUSD) | Product purity (mole fraction) | 0.772878141299 |
| OpEx (MUSD/y) | CO₂e (kg/t product) | 1 |
| OpEx (MUSD/y) | Energy (GJ/t product) | 1 |
| OpEx (MUSD/y) | Product purity (mole fraction) | 0.78307254623 |
| CO₂e (kg/t product) | Energy (GJ/t product) | 1 |
| CO₂e (kg/t product) | Product purity (mole fraction) | 0.78307254623 |
| Energy (GJ/t product) | Product purity (mole fraction) | 0.78307254623 |

Constant series and cohorts with fewer than two readings have no defined rank correlation.

Removing the two report-only metrics changed 517 of 666 labelled pair relations. Left and right identify the earlier and later ledger subjects.

| Five metrics | Three objectives | Pair count |
| --- | --- | --- |
| incomparable | incomparable | 22 |
| incomparable | left | 239 |
| incomparable | right | 278 |
| left | left | 57 |
| right | right | 70 |

## Hypervolume and plots

The CSV has one row per paid search evaluation. Each value uses the feasible archive and the frozen reference in native objective units. A missing reference leaves the value blank. Frozen reference and rule.

| Field | Recorded value |
| --- | --- |
| values | capex\_MUSD = 16.4082086006, opex\_MUSD\_y = 14.7219489345, co2e\_kg\_t = 2145.99606256 |
| rule | feasible |
| n\_rows | 38 |

[Hypervolume history](hv_history.csv) · [Verified-front plots](plots/fronts.html)

Renderer. self-contained local renderer.

## Sections left out for a base made by the chain

- Reactor shell costing comparison. Left out: it reads the modelling register's shell entries, and a base made by the chain carries no modelling register.
- Register entries of the basis. Left out: a base made by the chain carries no modelling register; the agents' choices are in the base folder's hand-over note (handover.json).
- Scenario sections. Left out: they read a case's hand-written register and its scenario study, which a base made by the chain does not have.
