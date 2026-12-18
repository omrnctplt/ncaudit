# Design and Implementation of a Constraint-Aware Robustness Testing Tool for Network Intrusion Detection Systems

**Revised Graduation Project Proposal** · Ömer Necati Polat · Computer Engineering, 4th year · Sivas University of Science and Technology · December 2026

## 1. Summary

Machine-learning-based network intrusion detection systems (NIDS) can be evaded through small, deliberate changes to traffic features (adversarial attacks). Their robustness, however, is usually measured under the unrealistic assumption that an attacker can freely change every feature, which can overstate the threat. This project designs and implements a reusable, open-source software tool that tests a NIDS model under realistic attacker constraints. Given a model, a dataset and a declarative constraint specification, the tool runs unconstrained and constrained attacks, checks the validity of the generated examples, and produces a robustness report with statistical comparisons.

This revision responds to the feedback on the first proposal. Before revising, the main parts of the tool were implemented and evaluated, so the claims below are backed by results rather than plans.
- The tool was evaluated on two named datasets, UNSW-NB15 (Moustafa and Slay, 2015) and CTU-13 (García et al., 2014).
- It was evaluated with three model architectures, MLP, 1D-CNN and XGBoost, with 10 repetitions per configuration.
- After the constraint engine was frozen, the tool was run on a third dataset (NF-UNSW-NB15-v2) by writing only a new constraint specification file.

The project's contribution is framed narrowly: a NIDS-specific constraint layer that measures the gap between generic and domain-specific evaluation. It does not claim to compete with general-purpose constrained-attack tools.

## 2. Response to the Feedback

| Feedback item | Response | Section |
|---|---|---|
| 1. Why 42 of the 49 features? | The 49 raw columns contain 47 features and 2 labels. The official train/test split published by the dataset authors keeps 41 of the 47 raw features, drops 6 identifier and timestamp columns (source/destination address and port, start/end time) and adds one derived feature (`rate`). This gives 42 features, which the project uses unchanged. The column mapping was checked against the raw records at row level for TCP flows, where a unique matching key exists. | 3 |
| 2. Comparison with TabularBench | A generic constraint level (K_generic) built from TabularBench's constraint types was added between K1 and K2. The gap K1 → K_generic measures generic constraints. The gap K_generic → K2 measures NIDS-specific constraints. | 3, 8 |
| 3. Two more model architectures | Two architectures were added: a 1D-CNN (white-box) and XGBoost (Chen and Guestrin, 2016), which has no gradient and is attacked by transfer from the MLP. The effect of the constraint level is reported per model. | 5, 8 |
| 4. Name the second dataset; verify the "YAML only" claim | The second dataset is CTU-13 (Neris botnet scenario, TabularBench version). The constraint language was developed with UNSW-NB15 and CTU-13 together, and several general language features were added for CTU-13. The engine was then frozen. A third dataset not used during development, NF-UNSW-NB15-v2 (Sarhan et al., 2022), ran without any code change, using only a new specification file. | 7 |
| 5. Timeline | A Gantt chart with completed and remaining work packages is given. | 11 |

## 3. Problem Statement and Positioning

Most adversarial evaluations in the literature assume that every feature can be changed independently, including values produced by the server, protocol information and interdependent features (packet count, total bytes, duration). This assumption produces examples that cannot exist as real traffic (Apruzzese et al., 2022).

TabularBench is an open-source benchmarking platform for constrained tabular data. It provides constraint definitions, constraint repair and constrained attacks such as CAPGD, and it focuses on comparing models and defences on shared datasets (Simonetto et al., 2024a). The present project does not replace it.

Increase-only features, integer types and an upper packet-size bound already appear in TabularBench's CTU-13 constraints; here they form the generic level. The project adds the rules that require knowledge of attacker capability and protocols:
- a budget relative to the original flow (β)
- the zero rule
- protocol rules
- a lower packet-size bound
- recomputation of derived statistics from base quantities, an idea also used by Chernikova and Oprea (2022)

It then measures the effect of each level separately.

**Constraint levels.**

| Level | Content |
|---|---|
| K0 | Unconstrained: ε-ball and value range only |
| K1 | Modifiability mask, increase-only features, value bounds from training data |
| K_generic | K1 plus the constraint types that TabularBench applies to its NIDS dataset: integer types, exact inter-feature equalities that hold in the data, an upper packet-size bound |
| K2 | NIDS-specific: K_generic plus a relative budget β, the zero rule (a quantity that is zero cannot be created), protocol rules, a lower packet-size bound, and derived statistics recomputed only through repair |

Each level adds rules to the previous one, with two qualifications on UNSW-NB15:
- Two server-side timing features (dload, dinpkt) are fixed in K1 but may change in K2 as a consequence of a longer duration. K2 is therefore not a strict subset of K_generic.
- At the generic level, the training bounds of the mean packet size, together with its definition, already impose an approximate lower packet-size bound.

**Fairness of the generic level.** K_generic was not weakened to favour K2.
- On CTU-13 it uses TabularBench's own published constraints. TabularBench's published code does not enforce its increase-only rule; a variant built to match the code gives almost the same results (MLP 99.08% vs 99.06%, 1D-CNN 53.29% vs 53.01%).
- On UNSW-NB15 a rule is placed in K_generic if it follows from the data schema, holds in the clean training data, and has a rule of the same type in TabularBench's CTU-13 constraints. A rule goes to K2 only if it requires knowledge of attacker capability or protocols.

**42 / 49 features.** The tool uses the 42 features of the official split without removing or adding any. The 6 columns absent from the official split are identifiers and timestamps. A plausible reason for excluding them is that they would let a model learn the capture environment instead of traffic behaviour. The derived feature `rate` is present only in the official split. For the experiments, the official training and test parts are merged, exact duplicates are removed, and the data are re-split (60/10/30, stratified) for each of the 10 seeds. This makes repetitions possible and keeps the validation part separate from the test part.

## 4. Proposed Product

**Target users:** teams developing their own intrusion detection models, security researchers and students working in this area.

| Input | Description |
|---|---|
| Trained model | MLP and 1D-CNN (PyTorch, white-box); XGBoost (gradient-free, attacked by transfer) |
| Dataset | CSV file(s) with flow features |
| Constraint specification (YAML) | Modifiability of each feature, increase-only features, integer types, value bounds, relations checked by the validator, repair steps for derived features, attacker budget β |
| Experiment configuration (YAML) | Attack type (PGD or FGSM), ε, steps, restarts, repetitions (split seeds), constraint levels, transfer targets, parameter grid |

**Output:** an HTML report and CSV files with evasion rates, validity rates, number and size of changed features (L0, L2, L∞), changes in original units, and statistical comparisons across repetitions.

**Usage:** three command-line calls (validate a dataset specification, run an experiment, generate the report), or use as a Python library. The first proposal described a single call. Validation was separated so that a new specification can be checked before a long experiment is started.

**Core design principle:** supporting a new dataset requires only a new constraint specification file, not code changes.

## 5. System Architecture

The tool consists of six parts:
- a constraint engine (safe expression language, mask, projection, repair)
- an attack engine
- a validity checker
- an evaluation module
- a statistics module
- a report module

The attack engine calls the constraint engine at every step. No example is counted as an evasion unless it passes the validity checker of the level being evaluated.

- **Constraint engine.** Constraints are written in a restricted expression language that is parsed into a syntax tree and evaluated without `eval`. The same definition runs on NumPy (validation) and on PyTorch (differentiable repair, with a straight-through estimator for rounding). This lets the attack gradient account for the fact that derived features change together with their base features.
- **Attacks.**
  - PGD with repair at every step and multiple random restarts (Madry et al., 2017). The search stops for an example only when the model is evaded and the example is valid at the attacked level.
  - FGSM, a single-step attack (Goodfellow et al., 2015), used to check attack strength.
  - Penalised PGD for levels whose inequalities are enforced by the attack rather than by repair. The loss adds a constraint-violation penalty, as in CPGD and CAPGD (Simonetto et al., 2022; 2024b). Unlike CAPGD, it uses a fixed step size without momentum.
  - Transfer attacks from the MLP to the 1D-CNN and XGBoost.
- **Combined score.** All attack outputs produced against a model are pooled. An example counts as a valid evasion at a level if any output evades the model and passes that level's validator.
- **Statistics.**
  - Repetitions over 10 data-split seeds.
  - One-sided Wilcoxon signed-rank tests with Holm correction.
  - Hodges–Lehmann estimates with 95% confidence intervals, and per-seed sign counts.

**Design alternatives and decisions.**

| Decision point | Alternatives | Choice and rationale |
|---|---|---|
| Relation to existing tools | Implement everything from scratch / use TabularBench directly / NIDS-specific layer | NIDS-specific layer. TabularBench's constraint definitions are used as the generic level and its checker as a reference. One attack engine is used for all levels, so that level differences are not confounded with attack differences. |
| Defining constraints | Hard-coded rules / declarative YAML file | YAML: no code change for a new dataset; constraints can be reviewed and versioned. |
| When to repair | Once after the attack / at every attack step | Every step: in the pilot study, post-hoc repair and single-step attacks clearly understated the threat. |
| Derived features | Perturb independently / recompute from base features | Recompute: consistency rules are preserved by construction. |
| Budget definition | Scaled ε only / budget relative to the original flow (β) | Both: on wide-range features ε can correspond to physically meaningless magnitudes. |
| Distribution format | Web service / library and command-line tool | Library and CLI: easy to integrate into experiment workflows and CI pipelines. |

## 6. Requirements

| Functional requirements | Status |
|---|---|
| Read and validate constraints from a YAML file | Done |
| Generate attacks at K0, K1, K_generic and K2 levels | Done |
| For inputs that satisfy the level before the attack, 100% of K1 repair outputs are K1-valid; examples that violate K2 rules are never counted as valid evasions | Done. The repair guarantee is tested by property-based tests on a synthetic specification; validity counting is enforced in the attack and covered by attack tests. |
| Check attack strength with a saturation test (more steps and restarts) and an FGSM–PGD comparison | Done |
| Repeated experiments, statistical tests, HTML/CSV report | Done |

| Non-functional requirements | Status |
|---|---|
| Runs on a standard laptop without a GPU | Done: all experiments ran on CPU |
| Reproducibility: fixed seeds, versioned configuration, same input gives the same result | Done: pinned package versions; the configuration is copied into each result folder |
| Test coverage: unit and property-based tests for the constraint engine | Done |
| Portability: single-command setup with a Docker image | Done |
| Continuous integration | Configured (GitHub Actions); runs once the repository is published |
| Versioning | Semantic versioning; first tagged release with the graduation report |
| Documentation: user guide and a guide for adding new datasets | Done |

## 7. Verification and Test Plan

**Unit and regression tests:**
- mask, projection and repair functions
- the expression language and the specification schema
- data leakage checks: scalers and encoders are fitted on training data only
- independence checks against earlier code bases
- a regression test for each defect found during the experiments

**Property-based tests.** Hundreds of randomly generated original–perturbed pairs per property are used to check that:
- K1 repair outputs are always K1-valid
- K2 repair outputs are always K2-valid unless final clipping was needed
- immutable features never change, and increase-only features never decrease
- repair is idempotent

These tests check the engine, not the completeness of a specification. A rule missing from a specification file cannot be detected by them.

**Acceptance test.** The tool reproduces the pilot study with the same settings. Tolerance:
- clean metrics: exact (identical confusion matrices)
- valid evasion rates: within ±0.5 percentage points

Results:
- clean metrics: 6/6 identical
- largest deviation: 0.006 points for the pilot's K1 level (which included the budget β = 2) and 0.094 points for K2
- K0-PGD and K0-FGSM: identical in all three repetitions

**Generalisability.** The constraint engine was frozen after the two main datasets had been specified. A third dataset with a different feature schema, NF-UNSW-NB15-v2 (NetFlow v2, 2.39 million flows), was then specified with a new YAML file containing three levels and seven verified relations. It ran without any code change.

Separately, the CTU-13 generic level was checked against TabularBench's own constraint checker on 2,405 deliberately corrupted examples. The relation, bound, type and immutability components agreed on every example.

## 8. Case Study Results

**Setup:**
- datasets: UNSW-NB15 and CTU-13 (Neris)
- models: MLP (128-64), 1D-CNN, XGBoost; 10 data-split seeds each
- attack: ε = 0.15, 50 steps, 5 restarts, β = 2
- reported value: valid evasion rate = share of attack flows detected on clean data that are turned into valid evasions (UNSW-NB15: a random sample of 5,000 test attack flows per seed; CTU-13: all test attack flows)

| Dataset · model | Clean F1 | K0 | K1 | K_generic | K2 |
|---|---|---|---|---|---|
| UNSW-NB15 · MLP | 0.884 | 96.9 | 35.3 | 23.6 | 4.7 |
| UNSW-NB15 · 1D-CNN | 0.886 | 100.0 | 30.4 | 16.4 | 7.2 |
| CTU-13 · MLP | 0.969 | 100.0 | 100.0 | 99.1 | 0.3 |
| CTU-13 · 1D-CNN | 0.855† | 100.0 | 100.0 | 53.0* | 0.9 |

Values are mean valid evasion rates (%) over 10 seeds. Clean F1 of XGBoost: 0.907 (UNSW-NB15) and 0.975 (CTU-13).

†For CTU-13 1D-CNN, 8 of 10 seeds reach an F1 of 0.964–0.979. Seed 3 has a recall of 0.51, and seed 10 produced a degenerate model (F1 0.11, FPR 12%).

\*K_generic values for CTU-13 1D-CNN vary widely across seeds: four seeds 2.1–10.9%, two seeds about 55%, four seeds 93–100%.

**Hypothesis tests.** Eight one-sided tests were specified in an analysis plan frozen before the experiments (committed to the private development repository; the history of the public repository does not contain that record, see Appendix A):
- T1: K1 > K_generic, for each dataset × white-box model
- T2: K_generic > K2, for each dataset × white-box model

All 8 tests are significant after Holm correction, and in every test no seed went in the opposite direction. All 8 remain significant when seed 10 of CTU-13 1D-CNN is excluded (pre-registered validation rule), and when seeds 3 and 10 are excluded (exploratory).

| Test | Median paired difference (Hodges–Lehmann, points) [95% CI] |
|---|---|
| T1 UNSW · MLP | 12.1 [9.0, 13.8] |
| T1 UNSW · 1D-CNN | 14.4 [10.9, 17.2] |
| T2 UNSW · MLP | 19.4 [12.9, 24.4] |
| T2 UNSW · 1D-CNN | 8.8 [5.7, 12.5] |
| T1 CTU · MLP | 0.4 [0.0, 2.4] |
| T1 CTU · 1D-CNN | 46.7 [3.4, 90.6] |
| T2 CTU · MLP | 99.4 [97.5, 99.6] |
| T2 CTU · 1D-CNN | 52.1 [8.9, 93.4] |

T1 for CTU-13 · MLP is statistically significant but practically negligible: four seeds show no difference, and the estimate is 0.4 points.

**Consistency across models.** The ordering is the same for both white-box models on both datasets.

For the gradient-free XGBoost, transfer attacks from the MLP preserve the ordering K1 > K_generic > K2 in 7 of 10 seeds on UNSW-NB15 and 8 of 10 on CTU-13. Unconstrained transfer reaches 28.8% and 34.3%, but constrained transfer rates are low (K2: 1.8% and 0.1%), so XGBoost results are reported descriptively. Transfer results are a lower bound on XGBoost's vulnerability, because no gradient-free attack on XGBoost was run.

**Sensitivity to the budget.** For the MLP, the K2 rate for β = 1.5, 2, 5 and unlimited is 3.0%, 4.7%, 10.5% and 20.9% on UNSW-NB15, and 0.1%, 0.3%, 1.1% and 96.4% on CTU-13. β = 2 was chosen in the pilot study and fixed before the main experiments; it follows the idea of an attacker budget relative to the original traffic (Han et al., 2021).

**What makes the difference: rules or budget?** In an exploratory 2 × 2 design (rule set × budget; MLP, 10 seeds), all four cells were scored on the same attack outputs.

- **UNSW-NB15.**
  - Most of the K_generic → K2 gap comes from the relative budget β, about 15–17 points.
  - Under the same budget, the NIDS-specific rules add a further 3.7 points (Hodges–Lehmann; 95% CI 2.0–8.3), with all 10 seeds in the same direction.
  - Without the budget, the rule effect is smaller and uncertain: 2.8 points (95% CI −0.7 to 6.2), with 7 of 10 seeds in the same direction.
- **CTU-13.**
  - The budget alone reduces the rate to 0.3%, which leaves no room for a further reduction by the rules (a floor effect).
  - Without the budget, the rules reduce the rate by 1.8 points (95% CI 1.3–5.1), with 9 of 10 seeds in the same direction.

This is reported as a finding: on these datasets the attacker budget relative to the original flow is the most influential NIDS-specific constraint.

**Attack strength.**
- A saturation test reran the MLP with 200 steps and 10 restarts instead of 50 and 5 (one seed).
  - Saturated (change below 1 point): all levels on CTU-13, and K2 on UNSW-NB15.
  - Not saturated: K1 (+5.6 points) and K_generic (+7.2 points) on UNSW-NB15. These values are therefore lower bounds. Because K_generic rose more than K1, the UNSW-NB15 T1 difference is probably overstated and the T2 difference probably understated.
- FGSM compared with PGD in the pilot study:
  - At the consistency-checked level without a budget, single-step FGSM found 0.6% valid evasions, whereas PGD with repair at every step found 41.8% (one seed).
  - Even under the tighter budget β = 2, PGD found 4.6%.
  - The tool's FGSM reproduces the pilot's unconstrained FGSM results exactly.
- Two implementation defects were found during the experiments. Both were fixed and the affected experiments were re-run:
  - PGD stopped at the first evasion even when it was invalid.
  - On UNSW-NB15, four derived ratio features were not tied to their base features in the K2 validator.

  These two defects and two further deviations, together with the changes they caused, are reported in a deviation table (Appendix A) following Willroth and Atherton (2024). All 8 tests are significant in both versions.

## 9. Changes in Scope Compared with the First Proposal

| First proposal | Revised | Reason |
|---|---|---|
| CAPGD through a TabularBench connector | Penalised PGD with a constraint-violation penalty (as in CPGD/CAPGD). TabularBench is used as the source of the generic constraint level and as an independent reference for validating the checker. | (1) Using one attack engine for all levels keeps level differences from being confounded with attack differences. (2) The NIDS-specific rules (relative budget, repair of derived features) cannot be expressed in TabularBench's constraint format without extending it. (3) TabularBench requires a separate Python 3.8 environment. Running CAPGD as an external reference on CTU-13 remains a limitation. |
| One model (MLP) | MLP, 1D-CNN and XGBoost | Feedback item 3 |
| K0, K1 and K2 levels | K0, K1, K_generic and K2 | Feedback item 2 |
| Small demonstration on a second dataset | Full experiments on CTU-13, plus a portability check on a third dataset | Feedback item 4 |
| Pilot with 3 repetitions; number of repetitions not fixed | 10 data-split seeds, analysis plan frozen before the experiments, deviation table | Stronger statistical comparison |
| A single command-line call | Three calls (validate, run, report) | A new specification can be checked before a long run |
| Simple web interface (if time permits); adversarial training (if time permits) | Not implemented | Remaining time is reserved for the report. Adversarial training continues in the TÜBİTAK 2209-A study, as stated in the first proposal. |

## 10. Realistic Constraints and Ethics

**Economic:** only open-source software and public data; no licence or GPU cost.

**Ethics and security:** the tool generates attack examples and is therefore dual-use. It is designed only for defensive testing of one's own models. It does not generate or send real network packets and works only in feature space. An example that is valid in feature space is not necessarily producible as real traffic; for example, the acknowledgement packets that extra data packets would trigger on the other side are not modelled. This boundary is stated in the documentation and the licence notice.

**Sustainability:** automated tests, continuous integration, versioned configurations and semantic versioning.

**Standards:** RFC 9293 (TCP) for protocol assumptions (Eddy, 2022); Python packaging standards.

## 11. Work Packages and Timeline

| Work package | Dates (2026) | Status |
|---|---|---|
| WP0 Setup, data registration, 42/49 feature analysis, TabularBench installation test | 27–28 Nov | Done |
| WP1 YAML constraint engine; specifications for two datasets | 28 Nov | Done |
| WP2 Models: MLP, 1D-CNN (after Azizjon et al., 2020), XGBoost | 28 Nov | Done |
| WP3 Attacks: PGD, penalised PGD, transfer, FGSM | 28–29 Nov | Done |
| WP4 Acceptance test against the pilot study | 28 Nov | Done |
| Portability check on a third dataset (NF-UNSW-NB15-v2) | 28 Nov | Done |
| WP5 Experiments (2 datasets × 4 levels × 3 models × 10 seeds) | 28 Nov – 1 Dec | Done |
| WP6 Statistics, pre-registered analysis, report figures | 28 Nov – 1 Dec | Done |
| WP7 Audits, fixes and re-runs, documentation | 29 Nov – 1 Dec | Done |
| WP8 Revised proposal, deviation table, tests, CI, Docker, dataset guide | 1–3 Dec | In progress |
| WP9 Graduation report and presentation | 4–21 Dec | Planned |

![Gantt chart](gantt_en.png)

*Figure 1. Gantt chart of the work packages.*

## 12. Deliverables

1. Open-source tool: constraint engine, attack engine (PGD, FGSM, penalised PGD, transfer), validity checker, evaluation, statistics and report modules, command-line interface.
2. Constraint specification files for UNSW-NB15 and CTU-13, and a portability example for NF-UNSW-NB15-v2.
3. Automated test suite (unit, regression and property-based tests), CI configuration and Docker image.
4. User guide and a guide for adding new datasets.
5. Case study results, graduation report and presentation.

**Out of scope:** real network packet generation; adversarial training.

## Appendix

Appendix A lists the deviations from the analysis plan. Per-seed values and the results of both versions of the 8 tests for each defect will be given in the graduation report.

## References

- Apruzzese, G., Andreolini, M., Ferretti, L., Marchetti, M., Colajanni, M. 2022. Modeling Realistic Adversarial Attacks against Network Intrusion Detection Systems. Digital Threats: Research and Practice, 3(3), 1–19. DOI: 10.1145/3469659
- Azizjon, M., Jumabek, A., Kim, W. 2020. 1D CNN Based Network Intrusion Detection with Normalization on Imbalanced Data. 2020 International Conference on Artificial Intelligence in Information and Communication (ICAIIC), 218–224. DOI: 10.1109/ICAIIC48513.2020.9064976
- Chen, T., Guestrin, C. 2016. XGBoost: A Scalable Tree Boosting System. Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, 785–794. DOI: 10.1145/2939672.2939785
- Chernikova, A., Oprea, A. 2022. FENCE: Feasible Evasion Attacks on Neural Networks in Constrained Environments. ACM Transactions on Privacy and Security, 25(4), 1–34. DOI: 10.1145/3544746
- Eddy, W. (Ed.) 2022. Transmission Control Protocol (TCP). RFC 9293. DOI: 10.17487/RFC9293
- García, S., Grill, M., Stiborek, J., Zunino, A. 2014. An Empirical Comparison of Botnet Detection Methods. Computers & Security, 45, 100–123. DOI: 10.1016/j.cose.2014.05.011
- Goodfellow, I. J., Shlens, J., Szegedy, C. 2015. Explaining and Harnessing Adversarial Examples. International Conference on Learning Representations (ICLR). arXiv:1412.6572.
- Han, D., Wang, Z., Zhong, Y., Chen, W., Yang, J., Lu, S., Shi, X., Yin, X. 2021. Evaluating and Improving Adversarial Robustness of Machine Learning-Based Network Intrusion Detectors. IEEE Journal on Selected Areas in Communications, 39(8), 2632–2647. DOI: 10.1109/JSAC.2021.3087242
- Madry, A., Makelov, A., Schmidt, L., Tsipras, D., Vladu, A. 2017. Towards Deep Learning Models Resistant to Adversarial Attacks. arXiv:1706.06083.
- Moustafa, N., Slay, J. 2015. UNSW-NB15: A Comprehensive Data Set for Network Intrusion Detection Systems (UNSW-NB15 Network Data Set). 2015 Military Communications and Information Systems Conference (MilCIS), 1–6. DOI: 10.1109/MilCIS.2015.7348942
- Sarhan, M., Layeghy, S., Portmann, M. 2022. Towards a Standard Feature Set for Network Intrusion Detection System Datasets. Mobile Networks and Applications, 27(1), 357–370. DOI: 10.1007/s11036-021-01843-0
- Simonetto, T., Dyrmishi, S., Ghamizi, S., Cordy, M., Le Traon, Y. 2022. A Unified Framework for Adversarial Attack and Defense in Constrained Feature Space. Proceedings of the Thirty-First International Joint Conference on Artificial Intelligence (IJCAI), 1313–1319. DOI: 10.24963/ijcai.2022/183
- Simonetto, T. et al. 2024a. TabularBench: Benchmarking Adversarial Robustness for Tabular Deep Learning in Real-world Use-cases. NeurIPS 2024 Datasets and Benchmarks Track. arXiv:2408.07579.
- Simonetto, T., Ghamizi, S., Cordy, M. 2024b. Constrained Adaptive Attack: Effective Adversarial Attack Against Deep Neural Networks for Tabular Data. NeurIPS 2024, 27817–27849. arXiv:2406.00775.
- Willroth, E. C., Atherton, O. E. 2024. Best Laid Plans: A Guide to Reporting Preregistration Deviations. Advances in Methods and Practices in Psychological Science, 7(1). DOI: 10.1177/25152459231213802
