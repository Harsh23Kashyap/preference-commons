# Pre-fit clarifications

28 November 2026, after protocol review and before fitting or scoring any method:

- The interval lower payoff diagonal L_kjj stays exactly zero. The uncertainty width and clipping apply only to distinct alternatives. Tests cover this explicitly.
- For group k and a reported opponent j, missing-pair exposure is E_kj(p) = sum over i != j of p_i times 1[n_kij = 0]. Report this value at the group's score-minimizing opponent, and also max_j E_kj(p). Self-comparisons are excluded and the denominator remains the full unit lottery mass; there is no post-hoc renormalization.
- For the pooled score, use the evaluation mixture weights to average the same E_kj(p), reporting exposure at the pooled score-minimizing opponent and its maximum over opponents. Opponent ties follow the fixed source-model order; group ties follow the fixed four-intent order.

- Structural materialization found 392 same-model comparison records in the frozen scope, including 202 decisive votes. They remain assigned to their frozen clusters and contribute to group-frequency counts, as observed category records. They provide no off-diagonal preference information; all fitted margins, uncertainty payoffs and scores keep the diagonal zero. BT/Elo skip self-pair updates. Report total decisive votes and off-diagonal decisive votes separately.
- Arrow timestamps are datetime values. A timezone-naive timestamp is assigned UTC only to make chronological ordering deterministic across machines; no source-timezone interpretation is inferred.

- Clone checks for the interval method expand the uncertainty set coherently: known exact copies inherit the existing lower-payoff rows/columns, and interactions within the exact-copy family are fixed at zero. Re-estimating an added, unobserved candidate with independent unknown edges creates a different uncertainty set and is not an exact-clone test. No automatic preservation of every paper axiom under arbitrary count/data augmentation is claimed.
