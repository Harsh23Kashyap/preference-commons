"""Shared count conventions and baseline rankings from training comparisons."""
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit


def matrices(wins, ties=None):
    wins = np.asarray(wins, float)
    counts = wins + wins.transpose(0, 2, 1)
    group_sizes = wins.sum(axis=(1, 2))
    if ties is not None:
        ties = np.asarray(ties, float)
        counts = counts + ties
        group_sizes = group_sizes + ties.sum(axis=(1, 2)) / 2
    margin = (wins - wins.transpose(0, 2, 1)) / (counts + 2)
    index = np.arange(wins.shape[1])
    margin[:, index, index] = 0
    if group_sizes.sum() <= 0:
        raise ValueError('No preference votes in this sample')
    return margin, counts, group_sizes / group_sizes.sum()


def bt_fit(wins):
    total = np.asarray(wins, float).sum(axis=0)
    models = len(total)
    pairs = [(i, j) for i in range(models) for j in range(i + 1, models)]
    left, right = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
    success, failure = total[left, right] + 1, total[right, left] + 1

    def objective(parameters):
        score = np.r_[parameters, 0.]
        difference = score[left] - score[right]
        loss = np.sum(success * np.logaddexp(0, -difference) + failure * np.logaddexp(0, difference))
        residual = (success + failure) * expit(difference) - success
        gradient = np.zeros(models)
        np.add.at(gradient, left, residual)
        np.add.at(gradient, right, -residual)
        return float(loss), gradient[:-1]

    result = minimize(objective, np.zeros(models - 1), jac=True, method='L-BFGS-B',
                      options={'maxiter': 2000, 'ftol': 1e-12, 'gtol': 1e-8})
    if not result.success:
        raise ValueError(f'BT optimization failed: {result.message}')
    scores = np.r_[result.x, 0.]
    return scores - scores.mean()


def elo_fit(rows, models, order_seed=None):
    selected = [row for row in rows if row['winner'] in ['model_a', 'model_b'] and row['a'] != row['b']]
    if order_seed is None:
        selected.sort(key=lambda row: (row['timestamp'], row['source_row']))
    else:
        indices = np.random.default_rng(order_seed).permutation(len(selected))
        selected = [selected[index] for index in indices]
    score = np.full(models, 1000.)
    for row in selected:
        a, b = row['a'], row['b']
        expected = expit((score[a] - score[b]) * np.log(10) / 400)
        change = 32 * ((row['winner'] == 'model_a') - expected)
        score[a] += change
        score[b] -= change
    return score


def cluster_counts(rows, clusters, groups=4, models=13):
    positions = {key: index for index, key in enumerate(clusters)}
    wins = np.zeros((len(clusters), groups, models, models))
    for row in rows:
        if row['winner'] == 'model_a':
            wins[positions[row['cluster']], row['group'], row['a'], row['b']] += 1
        elif row['winner'] == 'model_b':
            wins[positions[row['cluster']], row['group'], row['b'], row['a']] += 1
    return wins


def score_lottery(probability, margins, weights, counts, group_stats, eligible=None):
    probability = np.asarray(probability, float)
    margins, weights, counts = np.asarray(margins, float), np.asarray(weights, float), np.asarray(counts, float)
    if np.any(probability < -1e-8) or not np.isclose(probability.sum(), 1):
        raise ValueError('Invalid lottery')
    group_payoffs = np.einsum('i,kij->kj', probability, margins)
    opponent = np.argmin(group_payoffs, axis=1)
    group_score = .5 + .5 * group_payoffs.min(axis=1)
    pooled_payoffs = weights @ group_payoffs
    pooled_opponent = int(np.argmin(pooled_payoffs))
    models = len(probability)
    missing = (counts == 0) & ~np.eye(models, dtype=bool)[None]
    exposure = np.einsum('i,kij->kj', probability, missing)
    pooled_exposure = weights @ exposure
    if eligible is None:
        eligible = [index for index, item in enumerate(group_stats)
                    if item['decisive_votes'] >= 100 and item['decisive_clusters'] >= 50]
    worst = float(min(group_score[index] for index in eligible)) if len(eligible) >= 2 else None
    return {'group_win_rates': group_score.tolist(), 'group_worst_opponent': opponent.tolist(),
            'pooled_win_rate': float(.5 + .5 * pooled_payoffs[pooled_opponent]),
            'pooled_worst_opponent': pooled_opponent, 'worst_eligible_group_win_rate': worst,
            'worst_all_group_win_rate': float(group_score.min()), 'eligible_groups': list(eligible),
            'group_missing_pair_exposure_at_worst_opponent': exposure[np.arange(len(margins)), opponent].tolist(),
            'group_maximum_missing_pair_exposure': exposure.max(axis=1).tolist(),
            'pooled_missing_pair_exposure_at_worst_opponent': float(pooled_exposure[pooled_opponent]),
            'pooled_maximum_missing_pair_exposure': float(pooled_exposure.max()),
            'group_missing_pair_fraction': (missing.sum(axis=(1, 2)) / (models * (models - 1))).tolist(),
            'group_missing_pair_counts': missing.sum(axis=(1, 2)).astype(int).tolist(),
            'support_size': int(np.sum(probability > 1e-8)), 'probability': probability.tolist()}
