# Preference Commons: frozen study protocol

Prepared on 28 November 2026 after source reading and structural data checks, before any model win rates, fitted lotteries, method comparisons or heldout scores. The final ID and code freeze will be recorded before fitting. A positive result is not required.

## Question and reproduction boundary

Does an explicit allowance for uncertainty in sparse pairwise comparisons improve a robust lottery's heldout worst-group win rate, without an excessive loss in pooled performance?

We read all 32 pages of *Robust AI Evaluation through Maximal Lotteries* and all 529 extracted code lines of its selected SearchArena notebook. The original Theorem 6 LP, ordinary maximal lottery and the group-mixture total-variation ambiguity set are the baseline. Our independent SciPy/HiGHS implementation will be checked against separately enumerated ambiguity-set vertices and exact cyclic/Condorcet examples.

This is one grouped, saved-data SearchArena study plus clearly separate authored algorithm tests. It is not a reproduction of the paper's four-benchmark headline results, proprietary-solver execution, bootstrap-first split, cost frontier or a new social-choice theorem. The original code has no declared licence in the checked repository and will not be copied, executed or redistributed.

## Source, records and fixed split

Use the pinned dataset, selected non-text columns and byte limits in ACQUISITION_PLAN.md. The acquired projection contains 24,069 conversation records. It has 12,652 recorded votes, including 2,502 ties and 1,537 both-bad ties; 11,417 records have no vote. These availability counts are not model win rates.

Fix the 13 model identities named in the source notebook. Fix the four paper intent groups: Factual Lookup, Info Synthesis, Recommendation and Analysis. As in the selected notebook, retain only records with exactly one language label. Among these four groups there are 7,694 recorded votes, including 5,280 decisive votes. No model is removed because of its accuracy or lottery weight.

The released `judge` field contains repeated 64-character hexadecimal identifiers. Treat identical values as clusters, without claiming that this independently verifies unique individuals. Both conversation-ID fields are unique per row and do not establish multi-turn thread identity. Sort the 4,235 eligible recorded-vote cluster keys by SHA-256 of `ariel-v1:` plus the released key. Assign the first 2,541 to training, the next 847 to development and the remaining 847 to test. All records associated with a key stay together, including ties and later turns. Save hash-only split witnesses before fitting.

The primary comparison uses decisive votes only, matching the selected notebook's margin estimator. Ties and missing votes do not become invented preferences. Secondary tie-aware sensitivity analysis uses all recorded votes, assigning neutral ties half a win to each side. No raw prompt/output text is acquired, so duplicate prompts across distinct released cluster identifiers cannot be checked; prompt-disjointness and independence of every human vote are not claimed. Split isolation is at the observed cluster-key level.

## Baseline margins and methods

For each group and unordered model pair, count decisive wins in each direction. With smoothing eta = 1, use M_ij = (wins_ij - wins_ji) / (wins_ij + wins_ji + 2), set M_ji = -M_ij and diagonal zero. A pair with no decisive observations has estimated margin zero; always report its count rather than calling it an established tie. The reference group weights are training decisive-vote frequencies.

Compare:

1. Bradley–Terry maximum likelihood on training decisive counts with one pseudowin per direction for each pair, a fixed score anchor, and deterministic model-ID tie breaking. Report its full ordering and its top model as a deterministic lottery.
2. Sequential Elo with initial score 1,000, update constant 32, and training votes ordered by timestamp then immutable source-row index. Report the ordering/top model and a separately fixed 32-order seed sensitivity check; no best Elo order is selected.
3. Ordinary maximal lottery, equivalent to the paper LP at rho = 0.
4. Paper robust lotteries over the total-variation ball W(w_train, rho), with rho in [0, 0.1, ..., 1].
5. The sparse-comparison interval extension below, using the same source groups, split, estimator, solver, model pool and rho grid.

The guarantee score is 0.5 + 0.5 times the minimum margin against a pure opponent. It is an empirical worst-opponent preference win rate, not classification accuracy. Missing-pair zero imputation and finite sample coverage limit its interpretation. Report per-group pair counts, fraction of missing pairs and the selected lottery's probability mass exposed to missing pairs alongside every primary score.

## Proposed extension

For group k and distinct models i,j, let n_kij be the number of training decisive votes. Define an uncertainty width u_kij = 1 / sqrt(n_kij + 1). For gamma in [0.25, 0.5, 1], place the true skew-symmetric margin in the clipped interval [Mhat_ij - gamma*u_kij, Mhat_ij + gamma*u_kij]. The diagonal remains zero. The gamma-0 ablation is the paper baseline. These are deliberately count-based uncertainty allowances, not calibrated confidence intervals or a new population guarantee.

For a fixed pure opponent j and nonnegative lottery p, the worst column is its entrywise lower bound L_ij = max(-1, Mhat_ij - gamma*u_kij). It is compatible with a skew-symmetric matrix in the interval set because the counterpart entries can be set by antisymmetry. Thus the exact inner worst-case payoff against j is sum_i p_i L_ij. The two minimizations over the interval set and the pure opponent commute. Applying the paper's TV-weight dual LP to these lower-bound payoff columns solves this explicitly expanded ambiguity problem. L itself is not presented as a preference margin matrix.

The extension is an instance and stress test of the paper's general ambiguity-set definition, not a claim to have invented robust lotteries. Its practical hypothesis is that penalizing poorly observed pairwise edges can reduce the instability hidden by neutral imputation.

## Development selection and primary endpoint

Training alone fits counts, BT/Elo scores, margins and interval widths. Development chooses all operating points. Test matrices and vote outcomes never select rho, gamma, a model pool, a threshold or a display default.

Choose the paper rho maximizing development worst-group empirical win rate, subject to pooled development win rate being no more than 2 percentage points below the ordinary maximal lottery. Rho = 0 supplies a feasible fallback. Break ties within 1e-10 by higher pooled score, then smaller rho.

At that same selected rho, choose positive gamma by the same development criterion and pooled-loss constraint. If no positive gamma is feasible, choose the one with least pooled-constraint violation, then higher worst-group score, then smaller gamma, and flag development-gate failure. Record all rho/gamma candidates; the gamma-0 ablation is retained. A separately labelled joint rho/gamma envelope is descriptive only and does not replace this primary comparison.

The untouched test primary comparison is the selected paper robust lottery versus the selected interval extension. Success requires all of: at least +1 percentage point in the worst eligible group score, at most 1 point loss in pooled score, and no development-gate failure. Each eligible test group must have at least 100 decisive votes and 50 distinct released cluster keys. List every excluded group; if fewer than two groups qualify, the primary result is inconclusive rather than a fabricated score. Report a negative result if any condition fails. No alternative subgroup or radius becomes the primary endpoint after test scoring.

Pooled test evaluation uses the empirical test group weights, shared across all methods. Every method is evaluated against the same fixed model pool and smoothed test matrices. Report the minimum group score, pooled score, per-group scores, support size/mass, worst opponent, missing-pair exposure and solver time. No historical API price or live-model latency is inferred.

## Frozen secondary analyses

- Reweight the observed test groups so each named group receives 80% weight in turn and the remainder share 20%. Keep the trained lottery fixed. This is a controlled mixture stress, not unseen-task deployment.
- Recompute the test margins with neutral half-win ties, using the same frozen policies and parameters. Show the sensitivity and actual tie counts; do not retune on this alternative score.
- Resample whole training cluster keys 200 times, seed 1729, with rho/gamma held fixed. Report lottery L1 movement, support-mass variation and BT/Elo ordering instability. These are stability descriptions, not independent test sets.
- For the primary test difference, use 1,000 paired whole-test-cluster bootstrap draws, seed 2718. Hold policies fixed and recompute the same empirical matrices/weights. Keep the original eligible-group set fixed, omit and count undefined draws. Intervals are conditional on the fitted policies and this dataset's estimator; they are not population coverage guarantees.
- Check authored Condorcet/cyclic games, exact-clone and weaker-clone expansions, label permutations, rho = 0/1 limits, and the paper's mixture-inconsistency example. Tests use explicit authored matrices, not invented human observations.
- In clone/nonunique games, compare projected optimal value and attainable coordinate/support ranges. Arbitrary solver-selected lottery vectors can differ within an optimal face; that is not evidence against the paper's set-valued theorem. Report optimal-face ranges for the primary learned lotteries at tolerance 1e-8.

## Validation, application and publication

Validate the TV dual against an independent vertex-constrained LP on small games; verify pure-opponent interval minimization, monotonic ambiguity values, simplex constraints, primal/dual residuals, finite scores and all fixed-data hashes. A separate result validator recomputes exported headline values and selection eligibility without importing the study scorer. Preserve every method, all failures and excluded counts.

Build Preference Commons as a distinct interactive application: a preference graph and moving probability mass, radius/method controls, real source coverage and worst-opponent inspection, signed group tradeoffs, and a separate authored three-model exact-game sandbox. The sandbox is labelled synthetic; the research panels read saved real results. Probability mass is an allocation over models, not a probability that a model is correct. No live models run.

Use current UI/Unslop/Clean Slop/Humanizer guidance and the validated shared text/source tools, including the owned stylesheet ID, mobile header wrapping and nonshrinking icons. Check all controls, named chart tables, empty/error states, keyboard, axe, 390/768/1440 widths, 200% text, reduced motion and actual screenshots through CUA. Publish only independently written code, hash witnesses, aggregate counts/matrices/results and licensed assets after the public allowlist review. Original source notebooks/PDF, projected rows, anonymous raw identifiers and all private portfolio/outreach/resume files remain local. No professor email is sent.
