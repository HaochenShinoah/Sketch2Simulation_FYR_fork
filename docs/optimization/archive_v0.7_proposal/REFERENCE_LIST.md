# Reference list for the Sketch2Simulation optimization plan

Prepared 17 November 2026. Based primarily on the Evidence / Literature digest in [AGENT_STRUCTURE_PLAN.md, §10.2](AGENT_STRUCTURE_PLAN.md#102-literature-digest-research), with model-credibility sources from [MODEL_ADEQUACY_POLICY.md, §9](MODEL_ADEQUACY_POLICY.md#9-research-basis-and-limits-of-the-inference).

This selected bibliography contains 102 references, grouped by topic. It includes the main research papers, textbooks and methodological sources; software and official documentation are identified separately. Internal probe logs, informal forum discussions and incidental links are not exhaustively reproduced. Published versions are used where confirmed; preprints and accepted author versions are labelled. Bibliographic details were checked against publisher, author, institutional and official records. Online documentation and undated repositories were accessed on 17 November 2026.

## Contents

1. [LLM flowsheet construction and self-correction](#llm-construction)
2. [LLMs in optimization and experimental design](#llm-optimization)
3. [Numerical optimization, Bayesian optimization and simulator failures](#numerical-optimization)
4. [Tree search, learned partitions and reinforcement learning](#tree-search)
5. [Multiobjective optimization and decision making](#multiobjective)
6. [Process design, economics and degrees of freedom](#process-design)
7. [Utilities, energy and greenhouse-gas accounting](#energy-emissions)
8. [Model credibility, uncertainty and value of information](#model-credibility)
9. [Reproducibility, data organization and interoperability](#reproducibility)
10. [Software repositories and implementation documentation](#software)

<a id="llm-construction"></a>

## 1. LLM flowsheet construction and self-correction

- Bahamdan, A., et al. (2026). “Sketch2Simulation: Automating Flowsheet Generation via Multi Agent Large Language Models.” arXiv preprint. [arXiv:2603.24629](https://arxiv.org/abs/2603.24629).
- Zhang, Z., et al. (2026). “CRAFTS: Collaborative Role-Adaptive Fine-Tuning of LLM Agents for Chemical Process Simulation.” arXiv preprint. [arXiv:2608.01369](https://arxiv.org/abs/2608.01369).
- Tian, X., et al. (2026). “From Text to Simulation: A Multi-Agent LLM Workflow for Automated Chemical Process Design.” *Proceedings of the AAAI Conference on Artificial Intelligence*, 40(35), 29705–29713. [DOI:10.1609/aaai.v40i35.40215](https://doi.org/10.1609/aaai.v40i35.40215).
- Schäfer, P., et al. (2026). “Context is all you need: Towards autonomous model-based process design using agentic AI in flowsheet simulations.” arXiv preprint. [arXiv:2603.12813](https://arxiv.org/abs/2603.12813).
- Laub, J.-F., Bosetti, L., and Bardow, A. (2026). “Text-to-flowsheet: an LLM-assisted pipeline for expert-level digitization and automated simulation of chemical processes.” *Digital Discovery*, 5(7), 2937–2951. [DOI:10.1039/D6DD00060F](https://doi.org/10.1039/D6DD00060F).
- Zeng, T., et al. (2025). “LLM-guided chemical process optimization with a multi-agent approach.” *Machine Learning: Science and Technology*, 6, 045067. [DOI:10.1088/2632-2153/ae2382](https://doi.org/10.1088/2632-2153/ae2382).
- Zhu, Q., Tong, S., and Ren, P. (2026). “Post-Edit Re-Verification in Simulator-Backed Engineering Agents: A Controlled Comparison of Verification-Cadence Guidance.” arXiv preprint. [arXiv:2608.28147](https://arxiv.org/abs/2608.28147).
- Gil de Avalle, G., et al. (2026). “FlowExtract: Procedural Knowledge Extraction from Maintenance Flowcharts.” Accepted at APMS 2026; arXiv preprint. [arXiv:2604.06770](https://arxiv.org/abs/2604.06770).
- Pan, H., et al. (2024). “FlowLearn: Evaluating Large Vision-Language Models on Flowchart Understanding.” *ECAI 2024*, Frontiers in Artificial Intelligence and Applications, 392, 73–80. [DOI:10.3233/FAIA240473](https://doi.org/10.3233/FAIA240473).
- Huang, J., et al. (2024). “Large Language Models Cannot Self-Correct Reasoning Yet.” *ICLR 2024*. [arXiv:2310.01798](https://arxiv.org/abs/2310.01798).
- Shinn, N., et al. (2023). “Reflexion: Language Agents with Verbal Reinforcement Learning.” *Advances in Neural Information Processing Systems*, 36. [DOI:10.52202/075280-0377](https://doi.org/10.52202/075280-0377).
- Yue, L., et al. (2026). “Foam-Agent: A large language model-based multi-agent framework for automating computational fluid dynamics workflows.” *Computer Methods in Applied Mechanics and Engineering*, 461, 119271. [DOI:10.1016/j.cma.2026.119271](https://doi.org/10.1016/j.cma.2026.119271).

<a id="llm-optimization"></a>

## 2. LLMs in optimization and experimental design

- Yang, C., et al. (2024). “Large Language Models as Optimizers.” *ICLR 2024*. [arXiv:2309.03409](https://arxiv.org/abs/2309.03409).
- Huang, B., et al. (2024). “Exploring the True Potential: Evaluating the Black-box Optimization Capability of Large Language Models.” arXiv preprint. [arXiv:2404.06290](https://arxiv.org/abs/2404.06290).
- Liu, T., et al. (2024). “Large Language Models to Enhance Bayesian Optimization.” *ICLR 2024*. [arXiv:2402.03921](https://arxiv.org/abs/2402.03921).
- Gupta, R., Hartford, J., and Liu, B. (2025). “LLMs for Bayesian Optimization in Scientific Domains: Are We There Yet?” *Findings of the Association for Computational Linguistics: EMNLP 2025*, 15482–15510. [DOI:10.18653/v1/2025.findings-emnlp.838](https://doi.org/10.18653/v1/2025.findings-emnlp.838).
- Romera-Paredes, B., et al. (2024). “Mathematical discoveries from program search with large language models.” *Nature*, 625, 468–475. [DOI:10.1038/s41586-023-06924-6](https://doi.org/10.1038/s41586-023-06924-6).
- Liu, F., et al. (2024). “Evolution of Heuristics: Towards Efficient Automatic Algorithm Design Using Large Language Model.” *ICML 2024*, Proceedings of Machine Learning Research, 235, 32201–32223. [Proceedings](https://proceedings.mlr.press/v235/liu24bs.html); [arXiv:2401.02051](https://arxiv.org/abs/2401.02051).
- Pajak, E., et al. (2025). “Multi-Agent LLMs for Automating Sustainable Operational Decision-Making.” *Systems and Control Transactions*, 4, 1824–1829 (ESCAPE-35). [DOI:10.69997/sct.156776](https://doi.org/10.69997/sct.156776).

<a id="numerical-optimization"></a>

## 3. Numerical optimization, Bayesian optimization and simulator failures

- Neufang, M., et al. (2025). “Surrogate-based optimization techniques for process systems engineering.” In *Optimization in Chemical Engineering: Deterministic, Meta-Heuristic and Data-Driven Techniques*, Chapter 5, pp. 159–214. De Gruyter. [Publisher](https://www.degruyterbrill.com/document/doi/10.1515/9783111383439-005/html) · [Author manuscript](https://arxiv.org/abs/2412.13948).
- van de Berg, D., et al. (2022). “Data-driven optimization for process systems engineering applications.” *Chemical Engineering Science*, 248, 117135. [DOI](https://doi.org/10.1016/j.ces.2021.117135).
- Eriksson, D., et al. (2019). “Scalable Global Optimization via Local Bayesian Optimization.” *NeurIPS 2019*. **TuRBO.** [Paper](https://proceedings.neurips.cc/paper_files/paper/2019/file/6c990b7aca7bc7058f5e98ea909e924b-Paper.pdf).
- Eriksson, D., and Poloczek, M. (2021). “Scalable Constrained Bayesian Optimization.” *AISTATS*, PMLR 130, 730–738. **SCBO.** [Proceedings](https://proceedings.mlr.press/v130/eriksson21a.html).
- Gelbart, M. A., Snoek, J., and Adams, R. P. (2014). “Bayesian Optimization with Unknown Constraints.” *UAI 2014*. [Proceedings paper](https://www.auai.org/~w-auai/uai2014/proceedings/individuals/107.pdf).
- Bachoc, F., Helbert, C., and Picheny, V. (2020). “Gaussian process optimization with failures: classification and convergence proof.” *Journal of Global Optimization*, 78, 483–506. [DOI](https://doi.org/10.1007/s10898-020-00920-0).
- Stenger, D., and Abel, D. (2022). “Benchmark of Bayesian Optimization and Metaheuristics for Control Engineering Tuning Problems with Crash Constraints.” *arXiv preprint*, 2211.02571. [arXiv](https://arxiv.org/abs/2211.02571).
- Le Digabel, S., and Wild, S. M. (2024). “A taxonomy of constraints in simulation-based optimization.” *Optimization and Engineering*, 25, 1125–1143. [DOI](https://doi.org/10.1007/s11081-023-09839-3) · [Original 2015 QRAK preprint](https://arxiv.org/abs/1505.07881).
- Janus, T., and Engell, S. (2021). “Iterative Process Design with Surrogate-Assisted Global Flowsheet Optimization.” *Chemie Ingenieur Technik*, 93(12), 2019–2028. [Publisher](https://onlinelibrary.wiley.com/doi/full/10.1002/cite.202100095).
- Triantafyllou, N., Bernardi, A., and Papathanasiou, M. M. (2026). “Reduced-Space Multi-Fidelity Bayesian Optimization of Process Simulation Models.” Accepted at *LION 20*; corrected author version, arXiv:2609.17440. [arXiv](https://arxiv.org/abs/2609.17440).
- Eriksson, D., and Jankowiak, M. (2021). “High-dimensional Bayesian optimization with sparse axis-aligned subspaces.” *UAI*, PMLR 161, 493–503. **SAASBO.** [Proceedings](https://proceedings.mlr.press/v161/eriksson21a.html).
- Wilson, J. T. (2024). “Stopping Bayesian Optimization with Probabilistic Regret Bounds.” *NeurIPS 2024*, volume 37. [Proceedings](https://proceedings.neurips.cc/paper_files/paper/2024/hash/b204de7078301292a8876a762eed3dcb-Abstract-Conference.html).
- Turner, R., et al. (2021). “Bayesian Optimization is Superior to Random Search for Machine Learning Hyperparameter Tuning: Analysis of the Black-Box Optimization Challenge 2020.” *NeurIPS 2020 Competition and Demonstration Track*, PMLR 133, 3–26. [Proceedings](https://proceedings.mlr.press/v133/turner21a.html).

<a id="tree-search"></a>

## 4. Tree search, learned partitions and reinforcement learning

- Bubeck, S., et al. (2011). “X-Armed Bandits.” *Journal of Machine Learning Research*, 12(46), 1655–1695. **HOO.** [Journal](https://jmlr.org/papers/v12/bubeck11a.html).
- Munos, R. (2011). “Optimistic Optimization of a Deterministic Function without the Knowledge of its Smoothness.” *NIPS 2011*, volume 24. **DOO / SOO.** [Proceedings](https://proceedings.neurips.cc/paper/2011/hash/7e889fb76e0e07c11733550f2a6c7a5a-Abstract.html).
- Valko, M., Carpentier, A., and Munos, R. (2013). “Stochastic Simultaneous Optimistic Optimization.” *ICML*, PMLR 28(2), 19–27. **StoSOO.** [Proceedings](https://proceedings.mlr.press/v28/valko13.html).
- Wang, Z., et al. (2014). “Bayesian Multi-Scale Optimistic Optimization.” *AISTATS*, PMLR 33, 1005–1014. **BaMSOO.** [Proceedings](https://proceedings.mlr.press/v33/wang14d.html).
- Kawaguchi, K., Kaelbling, L. P., and Lozano-Pérez, T. (2015). “Bayesian Optimization with Exponential Convergence.” *NIPS 2015*, volume 28. **IMGPO.** [Proceedings](https://proceedings.neurips.cc/paper/2015/hash/0ebcc77dc72360d0eb8e9504c78d38bd-Abstract.html).
- Kim, B., et al. (2020). “Monte Carlo Tree Search in Continuous Spaces Using Voronoi Optimistic Optimization with Regret Bounds.” *Proceedings of the AAAI Conference on Artificial Intelligence*, 34(06), 9916–9924. **VOOT.** [Proceedings](https://ojs.aaai.org/index.php/AAAI/article/view/6546).
- Wang, L., Fonseca, R., and Tian, Y. (2020). “Learning Search Space Partition for Black-box Optimization using Monte Carlo Tree Search.” *NeurIPS 2020*, volume 33. **LA-MCTS.** [Proceedings](https://proceedings.neurips.cc/paper_files/paper/2020/hash/e2ce14e81dba66dbff9cbc35ecfdb704-Abstract.html).
- Zhao, Y., et al. (2022). “Multi-objective Optimization by Learning Space Partitions.” *ICLR 2022*. **LaMOO.** [Conference paper](https://openreview.net/pdf?id=FlwzVjfMryn).
- Song, L., et al. (2022). “Monte Carlo Tree Search based Variable Selection for High Dimensional Bayesian Optimization.” *NeurIPS 2022*. **MCTS-VS.** [Author manuscript](https://arxiv.org/abs/2210.01628).
- Zhai, Y., and Gao, S. (2022). “Monte Carlo Tree Descent for Black-Box Optimization.” *NeurIPS 2022*. **MCTD.** [Author manuscript](https://arxiv.org/abs/2211.00778).
- Wang, S., et al. (2024). “Monte Carlo Tree Search based Space Transfer for Black-box Optimization.” *NeurIPS 2024*. **MCTS-transfer.** [Author manuscript](https://arxiv.org/abs/2412.07186).
- Li, W., Wang, T., and Yoneki, E. (2024; revised 2025). “Navigating in High-Dimensional Search Space: A Hierarchical Bayesian Optimization Approach.” *arXiv preprint*, 2410.23148. **HiBO.** [arXiv](https://arxiv.org/abs/2410.23148).
- Göttl, Q., Grimm, D. G., and Burger, J. (2022). “Automated synthesis of steady-state continuous processes using reinforcement learning.” *Frontiers of Chemical Science and Engineering*, 16(2), 288–302. **SynGameZero.** [Publisher](https://journal.hep.com.cn/fcse/EN/10.1007/s11705-021-2055-9).
- Göttl, Q., et al. (2021). “Automated Flowsheet Synthesis Using Hierarchical Reinforcement Learning: Proof of Concept.” *Chemie Ingenieur Technik*, 93(12), 2010–2018. [DOI](https://doi.org/10.1002/cite.202100086).
- Göttl, Q., et al. (2025). “Deep reinforcement learning enables conceptual design of processes for separating azeotropic mixtures without prior knowledge.” *Computers & Chemical Engineering*, 194, 108975. [DOI](https://doi.org/10.1016/j.compchemeng.2024.108975).
- Stops, L., et al. (2023). “Flowsheet generation through hierarchical reinforcement learning and graph neural networks.” *AIChE Journal*, 69(1), e17938. [Publisher](https://aiche.onlinelibrary.wiley.com/doi/10.1002/aic.17938).
- Al-Sakkari, E. G., et al. (2024). “Learn-To-Design: Reinforcement Learning-Assisted Chemical Process Optimization.” *FOCAPD 2024 / Systems and Control Transactions*, 3, 245–252. [Publisher record](https://psecommunity.org/LAPSE:2024.1534v2).
- Gao, Q., and Schweidtmann, A. M. (2024). “Deep reinforcement learning for process design: Review and perspective.” *Current Opinion in Chemical Engineering*, 44, 101012. [Publisher](https://www.sciencedirect.com/science/article/pii/S2211339824000133).

<a id="multiobjective"></a>

## 5. Multiobjective optimization and decision making

- Das, I., and Dennis, J. E. (1997). A closer look at drawbacks of minimizing weighted sums of objectives for Pareto set generation in multicriteria optimization problems. *Structural Optimization, 14*, 63–69. [DOI](https://doi.org/10.1007/BF01197559).
- Ehrgott, M., and Ruzika, S. (2008). Improved ε-Constraint Method for Multiobjective Programming. *Journal of Optimization Theory and Applications, 138*, 375–396. [DOI](https://doi.org/10.1007/s10957-008-9394-2).
- Mavrotas, G. (2009). Effective implementation of the ε-constraint method in Multi-Objective Mathematical Programming problems. *Applied Mathematics and Computation, 213*(2), 455–465. [DOI](https://doi.org/10.1016/j.amc.2009.03.037).
- Laumanns, M., Thiele, L., and Zitzler, E. (2006). An efficient, adaptive parameter variation scheme for metaheuristics based on the epsilon-constraint method. *European Journal of Operational Research, 169*(3), 932–942. [DOI](https://doi.org/10.1016/j.ejor.2004.08.029).
- Deb, K., and Gupta, S. (2011). Understanding knee points in bicriteria problems and their implications as preferred solution principles. *Engineering Optimization, 43*(11), 1175–1204. [DOI](https://doi.org/10.1080/0305215X.2010.548863).
- Neussel, F., and Stein, O. (2025). *On image space transformations in multiobjective optimization*. Preprint, Optimization Online. [Paper](https://optimization-online.org/2025/04/on-image-space-transformations-in-multiobjective-optimization/).
- Rangaiah, G. P., Feng, Z., and Hoadley, A. F. (2020). Multi-Objective Optimization Applications in Chemical Process Engineering: Tutorial and Review. *Processes, 8*(5), 508. [DOI](https://doi.org/10.3390/pr8050508).
- Daulton, S., Balandat, M., and Bakshy, E. (2021). “Parallel Bayesian Optimization of Multiple Noisy Objectives with Expected Hypervolume Improvement.” *Advances in Neural Information Processing Systems*, 34. [arXiv:2105.08195](https://arxiv.org/abs/2105.08195).
- Ament, S., Daulton, S., Eriksson, D., Balandat, M., and Bakshy, E. (2023). “Unexpected Improvements to Expected Improvement for Bayesian Optimization.” *Advances in Neural Information Processing Systems*, 36. [arXiv:2310.20708](https://arxiv.org/abs/2310.20708).
- Daulton, S., Eriksson, D., Balandat, M., and Bakshy, E. (2022). “Multi-Objective Bayesian Optimization over High-Dimensional Search Spaces.” *UAI 2022*. [arXiv:2109.10964](https://arxiv.org/abs/2109.10964).
- Bringmann, K., and Friedrich, T. (2010). “Approximating the volume of unions and intersections of high-dimensional geometric objects.” *Computational Geometry*, 43(6–7), 601–610. [DOI:10.1016/j.comgeo.2010.03.004](https://doi.org/10.1016/j.comgeo.2010.03.004).
- Watanabe, S. (2025). “Approximation of Box Decomposition Algorithm for Fast Hypervolume-Based Multi-Objective Optimization.” arXiv preprint. [arXiv:2512.05825](https://arxiv.org/abs/2512.05825).
- Brockhoff, D., and Zitzler, E. (2009). “Objective Reduction in Evolutionary Multiobjective Optimization: Theory and Applications.” *Evolutionary Computation*, 17(2), 135–166. [DOI:10.1162/evco.2009.17.2.135](https://doi.org/10.1162/evco.2009.17.2.135).
- Li, M., López-Ibáñez, M., and Yao, X. (2024). “Multi-Objective Archiving.” *IEEE Transactions on Evolutionary Computation*, 28(3), 696–717. [DOI:10.1109/TEVC.2023.3314152](https://doi.org/10.1109/TEVC.2023.3314152); [arXiv:2303.09685](https://arxiv.org/abs/2303.09685).
- Boyd, S., and Vandenberghe, L. (2004). *Convex Optimization*. Cambridge University Press. [Publisher](https://www.cambridge.org/highereducation/isbn/9780511804441) · [Authors' free edition](https://www.seas.ucla.edu/~vandenbe/cvxbook.html).
- Ehrgott, M., and Tenfelde-Podehl, D. (2003). “Computation of ideal and Nadir values and implications for their use in MCDM methods.” *European Journal of Operational Research*, 151(1), 119–139. [Publisher](https://www.sciencedirect.com/science/article/pii/S0377221702005957).
- Chankong, V., and Haimes, Y. Y. (1983). *Multiobjective Decision Making: Theory and Methodology*. North-Holland, New York. [Original edition](https://books.google.com/books/about/Multiobjective_Decision_Making.html?hl=en&id=ZIg-AQAAIAAJ&output=html_text) · [Author's institutional record](https://online-engineering.case.edu/about/faculty/vira-chankong).
- He, L., et al. (2021). “A Survey of Normalization Methods in Multiobjective Evolutionary Algorithms.” *IEEE Transactions on Evolutionary Computation*, 25(6), 1028–1048. [Publisher](https://ieeexplore.ieee.org/abstract/document/9419072) · [Author manuscript](https://hisaolab-sustech.github.io/pdf/A%20Survey%20of%20Normalization%20Methods%20in%20Multiobjectiv.pdf).
- Heidari, A., et al. (2025). “Knee Detection in Bayesian Multi-Objective Optimization Using Thompson Sampling.” *IEEE Transactions on Evolutionary Computation*, 29(5), 1903–1912. [DOI](https://doi.org/10.1109/TEVC.2024.3455420) · [Institutional record](https://research.lancaster-university.uk/en/publications/knee-detection-in-bayesian-multi-objective-optimization-using-tho/).
- Wierzbicki, A. P. (1980). “The Use of Reference Objectives in Multiobjective Optimization.” In G. Fandel & T. Gal (Eds.), *Multiple Criteria Decision Making Theory and Application*, Lecture Notes in Economics and Mathematical Systems, 177, 468–486. Springer. [Publisher](https://link.springer.com/chapter/10.1007/978-3-642-48782-8_32).

<a id="process-design"></a>

## 6. Process design, economics and degrees of freedom

- Turton, R., Bailie, R. C., Whiting, W. B., Shaeiwitz, J. A., and Bhattacharyya, D. (2012). *Analysis, Synthesis, and Design of Chemical Processes* (4th ed.). Pearson. ISBN 9780132618120. [Publisher](https://www.informit.com/store/analysis-synthesis-and-design-of-chemical-processes-9780132618120).
- Turton, R., Shaeiwitz, J. A., Bhattacharyya, D., and Whiting, W. B. (2018). *Analysis, Synthesis, and Design of Chemical Processes* (5th ed.). Pearson. ISBN 9780134177403. [Publisher](https://www.informit.com/store/analysis-synthesis-and-design-of-chemical-processes-9780134177403).
- Douglas, J. M. (1988). *Conceptual Design of Chemical Processes*. McGraw-Hill. ISBN 9780070177628. [University library record](https://libguides.wits.ac.za/c.php?g=533778&p=10745568).
- Luyben, W. L. (2013). *Distillation Design and Control Using Aspen Simulation* (2nd ed.). John Wiley & Sons. [DOI](https://doi.org/10.1002/9781118510193).
- Towler, G., and Sinnott, R. (2013). *Chemical Engineering Design: Principles, Practice and Economics of Plant and Process Design* (2nd ed.). Butterworth-Heinemann. ISBN 9780080966595. [Publisher front matter](https://booksite.elsevier.com/samplechapters/9780080966595/Front_Matter.pdf).
- Smith, R. (2005). *Chemical Process Design and Integration*. John Wiley & Sons. ISBN 9780471486800. [Publisher excerpt](https://catalogimages.wiley.com/images/db/pdf/0471486809.excerpt.pdf).
- Seider, W. D., Lewin, D. R., Seader, J. D., Widagdo, S., Gani, R., and Ng, K. M. (2017). *Product and Process Design Principles: Synthesis, Analysis and Evaluation* (4th ed.). Wiley. ISBN 9781119282631. [Publisher companion site](https://bcs.wiley.com/he-bcs/Books?action=contents&bcsId=10310&itemId=1119257336).
- de Araújo, A. C. B., Govatsmark, M., and Skogestad, S. (2007). Application of plantwide control to the HDA process. I—steady-state optimization and self-optimizing control. *Control Engineering Practice, 15*(10), 1222–1237. [DOI](https://doi.org/10.1016/j.conengprac.2006.10.014).
- Bonet, J., Galan, M.-I., Costa, J., Meyer, X.-M., and Meyer, M. (2007). Multicomponent rectification: Representation of number of stages as function of reflux ratio. *Proceedings of the European Congress of Chemical Engineering (ECCE-6)*, Copenhagen, 16–20 September 2007. [Conference paper](https://skoge.folk.ntnu.no/prost/proceedings/ecce6_sep07/upload/399.pdf).

<a id="energy-emissions"></a>

## 7. Utilities, energy and greenhouse-gas accounting

- Ulrich, G. D., and Vasudevan, P. T. (2006). How to Estimate Utility Costs. *Chemical Engineering*, April, 66–69. [Publisher](https://www.chemengonline.com/articles.php?file=2006%2FEng%2FEng04012006_07.html).
- Gadalla, M. A., Olujic, Z., Jansens, P. J., Jobson, M., and Smith, R. (2005). Reducing CO2 emissions and energy consumption of heat-integrated distillation systems. *Environmental Science & Technology, 39*(17), 6860–6870. [DOI](https://doi.org/10.1021/es049795q).
- Intergovernmental Panel on Climate Change. (2006). Stationary Combustion. In *2006 IPCC Guidelines for National Greenhouse Gas Inventories*, Volume 2: Energy, Chapter 2. [Official chapter](https://www.ipcc-nggip.iges.or.jp/public/2006gl/pdf/2_Volume2/V2_2_Ch2_Stationary_Combustion.pdf).
- Department for Energy Security and Net Zero. (2025). *Greenhouse gas reporting: conversion factors 2025*. UK Government. [Official release](https://www.gov.uk/government/publications/greenhouse-gas-reporting-conversion-factors-2025).

<a id="model-credibility"></a>

## 8. Model credibility, uncertainty and value of information

- Halemane, K. P., and Grossmann, I. E. (1983). “Optimal process design under uncertainty.” *AIChE Journal*, 29(3), 425–433. [DOI:10.1002/aic.690290312](https://doi.org/10.1002/aic.690290312).
- Brynjarsdóttir, J., and O’Hagan, A. (2014). “Learning about physical parameters: the importance of model discrepancy.” *Inverse Problems*, 30(11), 114007. [DOI:10.1088/0266-5611/30/11/114007](https://doi.org/10.1088/0266-5611/30/11/114007); [author manuscript](https://www.tonyohagan.co.uk/academic/pdf/simmach.pdf).
- Olofsson, S., Schultz, E. S., Mhamdi, A., Mitsos, A., Deisenroth, M. P., and Misener, R. (2021). “Using Gaussian Processes to Design Dynamic Experiments for Black-Box Model Discrimination under Uncertainty.” arXiv preprint. [arXiv:2102.03782](https://arxiv.org/abs/2102.03782).
- Bernardo, F. P., Saraiva, P., and Pistikopoulos, E. N. (2000). “Inclusion of information costs in process design optimization under uncertainty.” *Computers & Chemical Engineering*, 24(2–7), 1695–1701. [DOI:10.1016/S0098-1354(00)00457-9](https://doi.org/10.1016/S0098-1354%2800%2900457-9).
- Hu, K. T. (2011). *Bayesian design of experiments for complex chemical systems*. Ph.D. thesis, Massachusetts Institute of Technology, Department of Chemical Engineering. [MIT repository](https://dspace.mit.edu/entities/publication/a6bf03f4-5768-40c9-b7a7-b5e75ea985b2).
- Smith, J. E., and Winkler, R. L. (2006). “The Optimizer’s Curse: Skepticism and Postdecision Surprise in Decision Analysis.” *Management Science*, 52(3), 311–322. [DOI:10.1287/mnsc.1050.0451](https://doi.org/10.1287/mnsc.1050.0451).
- National Aeronautics and Space Administration (2024). *Standard for Models and Simulations*. NASA-STD-7009B, 5 March 2024. [NASA standard](https://standards.nasa.gov/standard/NASA/NASA-STD-7009).
- U.S. Food and Drug Administration (2023). *Assessing the Credibility of Computational Modeling and Simulation in Medical Device Submissions*. Guidance for Industry and Food and Drug Administration Staff, 17 November 2023. [FDA guidance](https://www.fda.gov/media/154985/download).

<a id="reproducibility"></a>

## 9. Reproducibility, data organization and interoperability

- Broman, K. W., and Woo, K. H. (2018). “Data Organization in Spreadsheets.” *The American Statistician*, 72(1), 2–10. [DOI:10.1080/00031305.2017.1375989](https://doi.org/10.1080/00031305.2017.1375989).
- Sandve, G. K., et al. (2013). “Ten Simple Rules for Reproducible Computational Research.” *PLOS Computational Biology*, 9(10), e1003285. [DOI:10.1371/journal.pcbi.1003285](https://doi.org/10.1371/journal.pcbi.1003285).
- Moreau, L., and Missier, P. (eds.) (2013). *PROV-DM: The PROV Data Model*. W3C Recommendation, 30 April 2013. [W3C](https://www.w3.org/TR/2013/REC-prov-dm-20130430/).
- Modelica Association Project FMI (2022). *Functional Mock-up Interface Specification*, version 3.0, 10 May 2022. [FMI specification](https://fmi-standard.org/docs/3.0/).

<a id="software"></a>

## 10. Software repositories and implementation documentation

- Son, Y. W. (2026). *Aspen-MCP: schema-constrained tool-calling for Aspen Plus*, version 0.1.0. Software repository. [GitHub](https://github.com/EPEL-SNU/Aspen_Plus_MCP).
- jinny1996 (n.d.). *aspen-llm-agent*. Software repository; accessed 17 November 2026. [GitHub](https://github.com/jinny1996/aspen-llm-agent).
- BoTorch contributors. (n.d.). *Multi-Objective Bayesian Optimization*. Documentation, version 0.17.0. [Documentation](https://botorch.org/docs/v0.17.0/multi_objective).
- pymoo contributors. (n.d.). *Multi-Criteria Decision Making (MCDM)*. Documentation. [Documentation](https://www.pymoo.org/mcdm/index.html).
- SciPy contributors. (n.d.). *scipy.integrate.solve_ivp*. SciPy reference manual. [Documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html).
- Cantera contributors. (n.d.). *Plug Flow Reactor*. Cantera science reference. [Documentation](https://cantera.org/stable/reference/reactors/pfr.html).
- IDAES contributors. (n.d.). *Plug Flow Reactor*. IDAES model-library reference. [Documentation](https://idaes-pse.readthedocs.io/en/stable/reference_guides/model_libraries/generic/unit_models/pfr.html).

## Bibliographic notes

- Turton’s fourth and fifth editions are listed separately because the plan uses both; their author lists differ.
- The distillation paper linked as “Skogestad” in the Evidence section is by **Bonet et al. (2007)**; it is hosted in Skogestad’s conference archive. The citation above uses the paper’s authors.
- Daulton et al. (2021) is the qNEHVI reference; Ament et al. (2023) supplies the LogEI-family reference used for the logarithmic acquisition functions.
- The archived *Aspen HYSYS Customization Guide*, V7.3 (March 2011), could not be retrieved during this check and is not included as a verified entry. The plan’s [archived link](https://ia801808.us.archive.org/25/items/manualzz-id-1157209/1157209.pdf) is retained here for follow-up.
