# Reference list for the Sketch2Simulation optimization plan

Kept from the edits of 15 to 17 November 2026 (prepared on 17 November 2026; the other files of those edits are archived in `archive_v0.7_proposal/` and not adopted, W1) and checked entry by entry against registry and publisher records on 25 November 2026 (change list of 26 November 2026, [PROPOSED_CHANGES_v0.8.md](PROPOSED_CHANGES_v0.8.md), Part C): all 102 entries of that date exist; six were corrected and two trivial variants aligned. Added on 26 November 2026: the sources of the cs4 rate law (section 11; W12), the HYSYS Customization Guide (section 10) and the four methods of the engine (section 12; one of them COBYQA, which decision 14 removed). Added with decision 14 of the same day (plan section 9.6): four sources of its evidence, in sections 5 and 10. Added on 27 November 2026 with decision 15 (plan section 9.7): two sources of the heat data of its desk calculations and of the reactor module, in section 11 (Reid, Prausnitz and Poling; the NIST Chemistry WebBook). The list follows the literature digest of [AGENT_STRUCTURE_PLAN.md, section 10.2](AGENT_STRUCTURE_PLAN.md#102-literature-digest-research); section 8 and the SciPy, Cantera and IDAES entries of section 10 were compiled for the archived edits. An entry says that a work exists and how it is cited. Whether a source was read for the plan is marked in plan section 10.2, where “restated” marks a source that was not read at the source; the entries of section 11 carry their own read status.

This selected bibliography contains 124 references (125 since 27 November 2026, with the AspenTech knowledge-base mirror of section 10), grouped by topic. It includes the main research papers, textbooks and methodological sources; software and official documentation are identified separately. Internal probe logs, informal forum discussions and incidental links are not exhaustively reproduced. Published versions are used where confirmed; preprints and accepted author versions are labelled. Bibliographic details were checked against publisher, author, institutional and official records. Online documentation and undated repositories were accessed on 17 November 2026 unless an entry gives another date.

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
11. [HDA rate law and reactor basis](#hda-rate-law)
12. [Methods of the engine](#engine-methods)

<a id="llm-construction"></a>

## 1. LLM flowsheet construction and self-correction

- Bahamdan, A., et al. (2026). “Sketch2Simulation: Automating Flowsheet Generation via Multi Agent Large Language Models.” arXiv preprint. [arXiv:2603.24629](https://arxiv.org/abs/2603.24629).
- Zhang, Z., et al. (2026). “CRAFTS: Collaborative Role-Adaptive Fine-Tuning of LLM Agents for Chemical Process Simulation.” arXiv preprint. [arXiv:2608.01369](https://arxiv.org/abs/2608.01369).
- Tian, X., et al. (2026). “From Text to Simulation: A Multi-Agent LLM Workflow for Automated Chemical Process Design.” *Proceedings of the AAAI Conference on Artificial Intelligence*, 40(35), 29705–29713. [DOI:10.1609/aaai.v40i35.40215](https://doi.org/10.1609/aaai.v40i35.40215).
- Schäfer, P., et al. (2026). “Context is all you need: Toward autonomous model-based process design using agentic AI in flowsheet simulations.” *AIChE Journal*, 72(10), e70488 (online 24 June 2026). [DOI:10.1002/aic.70488](https://doi.org/10.1002/aic.70488). The plan cites the preprint, whose title has “Towards”: [arXiv:2603.12813](https://arxiv.org/abs/2603.12813).
- Laub, J.-F., Bosetti, L., and Bardow, A. (2026). “Text-to-flowsheet: an LLM-assisted pipeline for expert-level digitization and automated simulation of chemical processes.” *Digital Discovery*, 5(7), 2937–2951. [DOI:10.1039/D6DD00060F](https://doi.org/10.1039/D6DD00060F).
- Zeng, T., et al. (2025). “LLM-guided chemical process optimization with a multi-agent approach.” *Machine Learning: Science and Technology*, 6, 045067. [DOI:10.1088/2632-2153/ae2382](https://doi.org/10.1088/2632-2153/ae2382).
- Zhu, Q., Tong, S., and Ren, P. (2026). “Post-Edit Re-Verification in Simulator-Backed Engineering Agents: A Controlled Comparison of Verification-Cadence Guidance.” arXiv preprint. [arXiv:2608.28147](https://arxiv.org/abs/2608.28147).
- Gil de Avalle, G., et al. (2026). “FlowExtract: Procedural Knowledge Extraction from Maintenance Flowcharts.” APMS 2026; *IFIP Advances in Information and Communication Technology* (Springer), pp. 354–369 (online 21 September 2026; Springer dates the volume 2027 and the Crossref record gives no volume number). [DOI:10.1007/978-3-032-38594-9_24](https://doi.org/10.1007/978-3-032-38594-9_24). The plan cites the preprint: [arXiv:2604.06770](https://arxiv.org/abs/2604.06770).
- Pan, H., et al. (2024). “FlowLearn: Evaluating Large Vision-Language Models on Flowchart Understanding.” *ECAI 2024*, Frontiers in Artificial Intelligence and Applications, 392, 73–80. [DOI:10.3233/FAIA240473](https://doi.org/10.3233/FAIA240473).
- Huang, J., et al. (2024). “Large Language Models Cannot Self-Correct Reasoning Yet.” *ICLR 2024*. [arXiv:2310.01798](https://arxiv.org/abs/2310.01798).
- Shinn, N., et al. (2023). “Reflexion: Language Agents with Verbal Reinforcement Learning.” *Advances in Neural Information Processing Systems*, 36. [DOI:10.52202/075280-0377](https://doi.org/10.52202/075280-0377).
- Yue, L., et al. (2026). “Foam-Agent: A large language model-based multi-agent framework for automating computational fluid dynamics workflows.” *Computer Methods in Applied Mechanics and Engineering*, 461, 119271. [DOI:10.1016/j.cma.2026.119271](https://doi.org/10.1016/j.cma.2026.119271).

<a id="llm-optimization"></a>

## 2. LLMs in optimization and experimental design

- Yang, C., et al. (2024). “Large Language Models as Optimizers.” *ICLR 2024*. [arXiv:2309.03409](https://arxiv.org/abs/2309.03409).
- Huang, B., et al. (2025). “Evaluation of Large Language Models as Solution Generators in Complex Optimization.” *IEEE Computational Intelligence Magazine*, 20(4), 56–70. [DOI:10.1109/MCI.2025.3580520](https://doi.org/10.1109/MCI.2025.3580520). The plan cites the preprint, which has another title (same seven authors; the OpenAlex record lists it as the submitted version): “Exploring the True Potential: Evaluating the Black-box Optimization Capability of Large Language Models” (2024), [arXiv:2404.06290](https://arxiv.org/abs/2404.06290).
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
- Le Digabel, S., and Wild, S. M. (2024). “A taxonomy of constraints in black-box simulation-based optimization.” *Optimization and Engineering*, 25, 1125–1143. [DOI](https://doi.org/10.1007/s11081-023-09839-3) · [Original 2015 QRAK preprint, titled “A Taxonomy of Constraints in Simulation-Based Optimization”](https://arxiv.org/abs/1505.07881).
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
- Neussel, F., and Stein, O. (2025). *On image space transformations in multiobjective optimization*. Preprint, Optimization Online. [Paper](https://optimization-online.org/2025/04/on-image-space-transformations-in-multiobjective-optimization/). Published under a new title: “Efficiency-Preserving Transformations in Multiobjective Optimization: Characterizations and Effect on Trade-Off Bounds.” *Journal of Optimization Theory and Applications*, 211(1), article 4 (online 3 October 2026). [DOI:10.1007/s10957-026-03103-1](https://doi.org/10.1007/s10957-026-03103-1). The preprint stays first: the plan cites its Prop. 3.2 and Thm 3.8, and the numbering of the journal text was not compared.
- Rangaiah, G. P., Feng, Z., and Hoadley, A. F. (2020). Multi-Objective Optimization Applications in Chemical Process Engineering: Tutorial and Review. *Processes, 8*(5), 508. [DOI](https://doi.org/10.3390/pr8050508).
- Daulton, S., Balandat, M., and Bakshy, E. (2020). “Differentiable Expected Hypervolume Improvement for Parallel Multi-Objective Bayesian Optimization.” *Advances in Neural Information Processing Systems*, 33. [arXiv:2006.05078](https://arxiv.org/abs/2006.05078).
- Daulton, S., Balandat, M., and Bakshy, E. (2021). “Parallel Bayesian Optimization of Multiple Noisy Objectives with Expected Hypervolume Improvement.” *Advances in Neural Information Processing Systems*, 34. [arXiv:2105.08195](https://arxiv.org/abs/2105.08195).
- Ament, S., Daulton, S., Eriksson, D., Balandat, M., and Bakshy, E. (2023). “Unexpected Improvements to Expected Improvement for Bayesian Optimization.” *Advances in Neural Information Processing Systems*, 36. [arXiv:2310.20708](https://arxiv.org/abs/2310.20708).
- Daulton, S., Eriksson, D., Balandat, M., and Bakshy, E. (2022). “Multi-Objective Bayesian Optimization over High-Dimensional Search Spaces.” *UAI 2022*. [arXiv:2109.10964](https://arxiv.org/abs/2109.10964).
- Ngo, L., Ha, H., Chan, J., and Zhang, H. (2025). “MOBO-OSD: Batch Multi-Objective Bayesian Optimization via Orthogonal Search Directions.” *NeurIPS 2025*. [arXiv:2510.20872](https://arxiv.org/abs/2510.20872).
- Jiang, C., Huang, Y., and Li, M. (2026). “Converge Then Diversify: Decoupling Convergence and Diversity in Multi-Objective Bayesian Optimisation.” arXiv preprint. [arXiv:2609.13396](https://arxiv.org/abs/2609.13396).
- Bringmann, K., and Friedrich, T. (2010). “Approximating the volume of unions and intersections of high-dimensional geometric objects.” *Computational Geometry*, 43(6–7), 601–610. [DOI:10.1016/j.comgeo.2010.03.004](https://doi.org/10.1016/j.comgeo.2010.03.004).
- Watanabe, S. (2025). “Approximation of Box Decomposition Algorithm for Fast Hypervolume-Based Multi-Objective Optimization.” arXiv preprint. [arXiv:2512.05825](https://arxiv.org/abs/2512.05825).
- Brockhoff, D., and Zitzler, E. (2009). “Objective Reduction in Evolutionary Multiobjective Optimization: Theory and Applications.” *Evolutionary Computation*, 17(2), 135–166. [DOI:10.1162/evco.2009.17.2.135](https://doi.org/10.1162/evco.2009.17.2.135).
- Li, M., López-Ibáñez, M., and Yao, X. (2024). “Multi-Objective Archiving.” *IEEE Transactions on Evolutionary Computation*, 28(3), 696–717. [DOI:10.1109/TEVC.2023.3314152](https://doi.org/10.1109/TEVC.2023.3314152); [arXiv:2303.09685](https://arxiv.org/abs/2303.09685).
- Boyd, S., and Vandenberghe, L. (2004). *Convex Optimization*. Cambridge University Press. [Publisher](https://www.cambridge.org/highereducation/isbn/9780511804441) · [Authors' free edition](https://www.seas.ucla.edu/~vandenbe/cvxbook.html).
- Ehrgott, M., and Tenfelde-Podehl, D. (2003). “Computation of ideal and Nadir values and implications for their use in MCDM methods.” *European Journal of Operational Research*, 151(1), 119–139. [Publisher](https://www.sciencedirect.com/science/article/pii/S0377221702005957).
- Chankong, V., and Haimes, Y. Y. (1983). *Multiobjective Decision Making: Theory and Methodology*. North-Holland, New York. [Original edition](https://books.google.com/books/about/Multiobjective_Decision_Making.html?hl=en&id=ZIg-AQAAIAAJ&output=html_text) · [Author's institutional record](https://online-engineering.case.edu/about/faculty/vira-chankong).
- He, L., et al. (2021). “A Survey of Normalization Methods in Multiobjective Evolutionary Algorithms.” *IEEE Transactions on Evolutionary Computation*, 25(6), 1028–1048. [Publisher](https://ieeexplore.ieee.org/abstract/document/9419072) · [Author manuscript](https://hisaolab-sustech.github.io/pdf/A%20Survey%20of%20Normalization%20Methods%20in%20Multiobjectiv.pdf).
- Heidari, A., et al. (2025). “Knee Detection in Bayesian Multiobjective Optimization Using Thompson Sampling.” *IEEE Transactions on Evolutionary Computation*, 29(5), 1903–1912. [DOI](https://doi.org/10.1109/TEVC.2024.3455420) · [Institutional record](https://research.lancaster-university.uk/en/publications/knee-detection-in-bayesian-multi-objective-optimization-using-tho/).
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
- jinny1996 (2026). *aspen-llm-agent*. Software repository; accessed 17 November 2026. [GitHub](https://github.com/jinny1996/aspen-llm-agent).
- BoTorch contributors. (n.d.). *Multi-Objective Bayesian Optimization*. Documentation, unversioned page; accessed 25 November 2026, when the latest release was 0.18.1, the version the plan names. [Documentation](https://botorch.org/docs/multi_objective).
- Ax contributors. (n.d.). *Ax: Adaptive Experimentation Platform*. Software repository, main branch; accessed 25 November 2026 (`ax/api/utils/structs.py`, `ax/api/utils/generation_strategy_dispatch.py`, `ax/generators/torch/botorch_modular/utils.py`). [GitHub](https://github.com/facebook/Ax).
- pymoo contributors. (n.d.). *Multi-Criteria Decision Making (MCDM)*. Documentation. [Documentation](https://www.pymoo.org/mcdm/index.html).
- SciPy contributors. (n.d.). *scipy.integrate.solve_ivp*. SciPy reference manual. [Documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html).
- Cantera contributors. (n.d.). *Plug Flow Reactor*. Cantera science reference. [Documentation](https://cantera.org/stable/reference/reactors/pfr.html).
- IDAES contributors. (n.d.). *Plug Flow Reactor*. IDAES model-library reference. [Documentation](https://idaes-pse.readthedocs.io/en/stable/reference_guides/model_libraries/generic/unit_models/pfr.html).
- Aspen Technology, Inc. (2011). *Aspen HYSYS Customization Guide*, Version V7.3, March 2011. Burlington, MA. [Archived copy](https://archive.org/download/manualzz-id-1157209/1157209.pdf); opened on 25 November 2026.
- may3rd (n.d.). *AspentechKBs*. Dataset on Hugging Face: an unofficial collection of AspenTech knowledge-base articles, without article identifiers or dates. Read through the dataset viewer on 27 November 2026, for the diagnosis of probe 14's stall (facts file section 18); second-hand, so its claims are research, not verified. [Hugging Face](https://huggingface.co/datasets/may3rd/AspentechKBs).

<a id="hda-rate-law"></a>

## 11. HDA rate law and reactor basis

The sources behind the cs4 rate law and the basis of its reactor (change list of 26 November 2026, W12). Since decision 15 (1), approved on 26 November 2026 (plan section 9.7), the model of W12 and its thermal law are the register’s alternative of the reactor type, and the law of the optimization model of cs4 is the catalytic law of Turton’s Problem 13.11 (the last paragraph of this section). Each entry says how far the review of 25 and 26 November 2026 read it: read in full, abstract read, read as snippets (Google Books snippets, not whole pages) or not opened. The bibliographic details come from Crossref records for the six papers and for Luyben (2002), from Google Books records for the books of 1999, 2002 and 2008, from Turton’s reference list (4th ed., chapter 6, reference 2; checked in the full text on 26 November 2026) for Tarhan (1983), and from the title page for the thesis.

- Luyben, W. L. (2002). *Plantwide Dynamic Simulators in Chemical Processing and Control*. CRC Press (the publisher of the Crossref record). ISBN 9780824708016. [DOI:10.1201/9781482275803](https://doi.org/10.1201/9781482275803). Read as snippets: section 13.2.2, which prints the constants that cs4 codes and says that the reactor has no catalyst and that the pre-exponential factors were varied until the outlet flows of toluene and diphenyl were close to Douglas’s.
- Luyben, W. L., Tyréus, B. D., and Luyben, M. L. (1999). *Plantwide Process Control*. McGraw-Hill. Read as snippets: equations 10.3 and 10.4 (E/R = 25,616 K), which the book credits to Zimmerman and York (1964); Luyben (2002) cites them at page 295. No Crossref record was found for this book.
- Zimmerman, C. C., and York, R. (1964). “Thermal Demethylation of Toluene.” *Industrial & Engineering Chemistry Process Design and Development*, 3(3), 254–258. [DOI:10.1021/i260011a013](https://doi.org/10.1021/i260011a013). Not opened. Its conditions (a continuous flow reactor, 700–950 °C, 1 atm, no catalyst) and its rate law are known from the title and, read as snippets, from two abstracts of 1965 and from Roberts (2008). The temperature range is also in Turton’s Table 23.1 (4th ed., section 23.5.1), which credits this paper (his chapter 23, reference 1); the table’s constants (3.0 × 10¹⁰ and E/R = 25,164 K) differ from those quoted for the paper through Luyben, Tyréus and Luyben and through Roberts ([facts file](HYSYS_COM_OPTIMIZATION_FACTS.md) section 17.5, finding 8).
- Silsby, R. I., and Sawyer, E. W. (1956). “The dealkylation of alkyl aromatic hydrocarbons I. The kinetics and mechanism of toluene decomposition in the presence of hydrogen.” *Journal of Applied Chemistry*, 6(8), 347–356. [DOI:10.1002/jctb.5010060806](https://doi.org/10.1002/jctb.5010060806). Abstract read; the paper was not opened.
- Betts, W. D., Popper, F., and Silsby, R. I. (1957). “The dealkylation of alkyl aromatic hydrocarbons. II.—The dealkylation of coal tar naphthas.” *Journal of Applied Chemistry*, 7(9), 497–503. [DOI:10.1002/jctb.5010070904](https://doi.org/10.1002/jctb.5010070904). Abstract read; the paper was not opened.
- Tsuchiya, A., Hashimoto, A., Tominaga, H., and Masamune, S. (1959). “A Kinetic Study on the Hydrogenolytic Dealkylation of Toluene with High Pressure Flow Reactor.” *Bulletin of The Japan Petroleum Institute*, 1, 73–77. [DOI:10.1627/jpi1959.1.73](https://doi.org/10.1627/jpi1959.1.73). Read in full.
- Matsui, H., Amano, A., and Tokuhisa, H. (1959). “Kinetic Study of Hydrogenolytic Demethylation of Toluene.” *Bulletin of The Japan Petroleum Institute*, 1, 67–72. [DOI:10.1627/jpi1959.1.67](https://doi.org/10.1627/jpi1959.1.67). Read in full.
- Emets, S. V. (2003). *An Examination of Modified Hierarchical Design Structure for Chemical Processes*. M.S. thesis, Texas Tech University. [Repository record](https://hdl.handle.net/2346/21916). Read (the text of the repository’s copy): it reprints the rate expressions of Luyben, Tyréus and Luyben (1999), and the script of probe 10 names it as one of its two prints of that rate law.
- Kristanto, D., and Hermawan, Y. D. (2020). “Comparative Analysis Between PI Conventional and Cascade Control in Heater-PFR-Series.” *Reaktor*, 20(3), 129–137. [DOI:10.14710/reaktor.20.3.129-137](https://doi.org/10.14710/reaktor.20.3.129-137). Read in full: it prints the constants of Luyben (2002) and is the check case of probe 10.
- Roberts, G. W. (2008). *Chemical Reactions and Chemical Reactors*. John Wiley & Sons. ISBN 9780471742203. Read as snippets: a problem that restates the conditions and the rate law of Zimmerman and York (1964).
- Tarhan, M. O. (1983). *Catalytic Reactor Design*. McGraw-Hill, New York. Not opened: Turton (4th ed., section 6.4.1, Example 6.5) cites it for the activation energy of 148.1 kJ/mol, and that citation was checked in the full text.
- Reid, R. C., Prausnitz, J. M., and Poling, B. E. (1987). *The Properties of Gases and Liquids* (4th ed.). McGraw-Hill, New York. Not opened: the desk calculations of 25 and 26 November 2026 used its ideal-gas heat-capacity polynomials as the review’s agents recalled them (`desk_checks_2026-11-26/`, among them `turton_4th_edition_check/cat_bed.py`, one of the two desk calculations behind decision 15 (1)); they are the desk’s data, not checked at the source.
- National Institute of Standards and Technology. *NIST Chemistry WebBook*, NIST Standard Reference Database Number 69 (P. J. Linstrom and W. G. Mallard, eds.). [webbook.nist.gov](https://webbook.nist.gov/chemistry/). Read on 27 November 2026, the gas-phase thermochemistry of hydrogen, methane, benzene, toluene and biphenyl: the heat capacities (the Shomate coefficients of Chase 1998 for hydrogen and methane; the tables of the Thermodynamics Research Center 1997, Draeger 1985 and Dorofeeva 1997 for benzene, toluene and biphenyl) and the enthalpies of formation that desk model 3 used (`reactor_model_3_hysys_segments/vdata_nist.py`, the data of `turton_4th_edition_check/cat_segments.py`) and that the reactor module ships (`sketch2sim/optim/reactor.py`); every value matched the pages.

Turton’s own treatment of the reactor is in the 4th edition listed in section 6: section 6.4.1 with Table 6.6 (pp. 151–156) and section 23.5.1 with Table 23.1 (pp. 800–804). These sections and Tables 1.5 and 1.7 were checked in the full text on 26 November 2026, and the book’s index confirms the page ranges (change list of 26 November 2026, open point 10; [facts file](HYSYS_COM_OPTIMIZATION_FACTS.md) section 17). The check also found a catalytic rate law in Turton’s Problem 13.11, whose activation energy is the 148.1 kJ/mol of Example 6.5 (facts file section 17.5, finding 4).

<a id="engine-methods"></a>

## 12. Methods of the engine

Added on 26 November 2026: the four methods plan section 7.1 named for the engine and its baseline had no entry. Their records were confirmed in Crossref or arXiv by the review on 25 November 2026; none was read for this list.

- Morris, M. D. (1991). “Factorial Sampling Plans for Preliminary Computational Experiments.” *Technometrics*, 33(2), 161–174. [DOI:10.1080/00401706.1991.10484804](https://doi.org/10.1080/00401706.1991.10484804). The screening of phase 0.
- Sobol’, I. M. (1967). “On the Distribution of Points in a Cube and the Approximate Evaluation of Integrals.” *USSR Computational Mathematics and Mathematical Physics*, 7(4), 86–112. [DOI:10.1016/0041-5553(67)90144-9](https://doi.org/10.1016/0041-5553(67)90144-9). The initial design of phase 1.
- Ragonneau, T. M. (2022). *Model-Based Derivative-Free Optimization Methods and Software*. Ph.D. thesis, The Hong Kong Polytechnic University. [arXiv:2210.12018](https://arxiv.org/abs/2210.12018). COBYQA, the solver of the backbone runs, the old phase 2 of the engine, which decision 14 removed (plan section 9.6, 26 November 2026).
- Deb, K., Pratap, A., Agarwal, S., and Meyarivan, T. (2002). “A Fast and Elitist Multiobjective Genetic Algorithm: NSGA-II.” *IEEE Transactions on Evolutionary Computation*, 6(2), 182–197. [DOI:10.1109/4235.996017](https://doi.org/10.1109/4235.996017). The benchmark baseline of M6.

## Bibliographic notes

- Turton’s fourth and fifth editions are listed separately because the plan uses both; their author lists differ.
- The distillation paper that the plan linked as “Skogestad” in section 10.2 until v0.8 corrected it (change list of 26 November 2026, Part C) is by **Bonet et al. (2007)**; it is hosted in Skogestad’s conference archive. The citation above uses the paper’s authors.
- Daulton et al. (2020) is the qEHVI reference and Daulton et al. (2021) the qNEHVI reference; Ament et al. (2023) supplies the LogEI-family reference used for the logarithmic acquisition functions.
- The archived *Aspen HYSYS Customization Guide*, V7.3 (March 2011), was not retrieved when this list was prepared. On 25 November 2026 the plan’s archive.org link returned it, a PDF of 2,995,521 bytes whose text carries the title, the version and the date, so it is now an entry of section 10. The entry gives the archive’s download address, which served the same file as the plan’s link to one storage node, and it names the document itself, because the archive item (`manualzz-id-1157209`) is catalogued under another title. The single statements that the plan draws from the guide were not checked on that day.
