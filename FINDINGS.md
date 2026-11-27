# What the study found

The count-aware extension did not meet the frozen improvement target. It increased the weakest eligible group's empirical preference score from **25.2726% to 26.0355%**, a gain of **0.7628 percentage points**. The pooled score increased from **42.0158% to 42.2082%**, or **0.1923 points**. The 1-point weakest-group requirement was missed; the pooled-loss and development-feasibility conditions passed.

These scores are ½ + ½ times the lowest empirical pairwise margin against a single pure rival. They are neither classification accuracy nor the probability that a generated answer is correct. In a finite sparse preference game, a selector may score below 50% against its worst rival; this does not mean the models answered a corresponding fraction of questions incorrectly.

## The comparison was fixed before test scoring

The paper baseline selected total-variation radius ρ = 0.9 on development data, subject to a pooled-score feasibility gate. The positive extension strength γ = 0.25 was then selected at that same radius using the same gate. Training group frequencies, not test frequencies, define the ambiguity set. All test policies and every sensitivity curve use these frozen training fits. The input/code hash ledgers and saved selection file precede held-out scoring.

The extension's off-diagonal lower payoffs are Lᵏᵢⱼ = max(−1, Mᵏᵢⱼ − γ/√(nᵏᵢⱼ + 1)); every diagonal remains exactly zero. L is an opponent-column payoff bound, not a claimed skew-symmetric preference matrix. For a fixed pure opponent, its column can be attained by a coherent skew matrix in the interval set. Minimizing over matrices and pure opponents therefore permits the same TV dual on those lower columns. Tests compare this reduction with a separate direct skew-matrix LP.

| Frozen primary quantity | Paper TV lottery | Count-aware lottery | Difference |
|---|---:|---:|---:|
| Weakest eligible group | 25.2726% | 26.0355% | +0.7628 pp |
| Pooled test score | 42.0158% | 42.2082% | +0.1923 pp |
| Models with positive allocation | 3 | 4 | +1 |

The 1,000 paired whole-test-cluster bootstrap draws give a 95% percentile interval of **−0.6807 to +2.0865 points** for the weakest-group difference and **−0.5168 to +1.0725 points** pooled. All draws were defined. Both intervals include zero; the point estimate does not establish a reliable improvement. Hyperparameters were held fixed within this bootstrap.

| Search intent | Paper | Count-aware | Difference | Off-diagonal decisive test votes |
|---|---:|---:|---:|---:|
| Factual Lookup | 40.6702% | 40.3491% | −0.3211 pp | 318 |
| Info Synthesis | 35.4907% | 36.4689% | +0.9781 pp | 283 |
| Recommendation | 33.3333% | 33.0121% | −0.3212 pp | 175 |
| Analysis | 25.2726% | 26.0355% | +0.7628 pp | 139 |

All four intents satisfy the frozen eligibility conditions. There are 951 decisive test votes including self-comparisons, of which 915 are off-diagonal. Self-comparisons remain in category frequencies but supply no off-diagonal margins; BT and Elo skip self-updates. Their separate counts are published. They do not change which groups qualify here.

## Baselines and descriptive checks

| Rule | Weakest eligible group | Pooled test score | Positive allocations |
|---|---:|---:|---:|
| Ordinary maximal lottery | 20.0000% | 43.4280% | 1 |
| Bradley–Terry top model | 20.0000% | 43.4280% | 1 |
| Chronological Elo top model | 25.0000% | 33.2808% | 1 |
| Paper TV lottery, primary | 25.2726% | 42.0158% | 3 |
| Count-aware lottery, primary | 26.0355% | 42.2082% | 4 |
| Joint-radius/strength envelope, secondary | 29.8709% | 43.4029% | 3 |

The joint envelope changes the radius as well as the allowance. It is a separately disclosed secondary analysis, not a replacement for the fair same-radius primary comparison. The website and JSON retain all 44 saved radius/allowance settings so that no favorable point is substituted after observing the test set.

With all frozen policies held fixed, treating recorded ties as neutral comparisons changes the primary weakest-group scores to 31.8857% and 32.7332%. That secondary convention is not the decisive-only primary result. Four additional 80/20 intent mixtures are in `results/summary.json`; these recombine the same observed group matrices rather than collecting new shifted-population data.

Across 200 whole-training-cluster resamples, median allocation L1 change was **0.9713** for the paper rule and **0.8864** for the extension; 10th–90th percentiles were 0.5692–1.5210 and 0.5259–1.3542. Both policies changed substantially. The selected hyperparameters stayed fixed, so this is a fit-stability check, not a second model-selection exercise. Under 32 independently shuffled Elo orders, four different models appeared at the top. Those order checks are descriptive and do not replace chronological Elo.

At the primary optimum, coordinate ranges within 10⁻⁸ objective tolerance were narrow. This distinguishes solver nonuniqueness from sampling variation. The paper's clone property concerns a set of optima and its projection: an arbitrary chosen vector can split an exact clone family's mass differently without contradicting that theorem. The browser simulator exposes these ranges rather than presenting one split as unique.

Missing comparisons are not known ties. In each test group the exposure to missing off-diagonal pairs is Σᵢ pᵢ 1[nᵢⱼ = 0, i ≠ j], reported both at the score's worst opponent and maximized over all opponents. The denominator remains the full allocation mass. The full values are in every saved metric object, even when exposure at the worst opponent happens to be zero.

## What was and was not reproduced

This is an independent implementation of the paper's TV-robust optimization and a bounded study on its public Search Arena source. It uses the declared 13-model pool and four largest fixed intent categories. It introduces a grouped train/development/test split and a new count-allowance experiment. It does not reproduce every paper figure, HUMAINE demographic experiment, proprietary solver run, theoretical proof or original bootstrap pipeline.

The complete 32-page paper was read through its extracted text, including appendix proofs and figure labels/captions. The selected Search Arena notebook was read to EOF. The checked software tree declares no code license; none of its code was executed or copied into this implementation. Full source coverage and material source mismatches are recorded separately.

The released dataset contains 24,069 rows, not 24,069 independent labelled votes. Fixed filters retain 7,694 recorded votes across 4,235 released identifier clusters. Only non-text columns were acquired, in 2,910,634 total response-body bytes including the earlier footer probe. Released identifiers support grouping but are not independently verified unique people. No raw record or identifier is published.

## The next useful question

Can held-out pairwise comparisons calibrate uncertainty widths well enough to improve the weakest-group score without destabilizing the policy? That requires a new calibration/evaluation design with an independent preference set, equal data and tuning budgets, and explicit missing-pair coverage. The present count heuristic is an initial negative experiment, not evidence of a successful deployed router.
