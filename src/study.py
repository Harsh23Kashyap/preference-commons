"""Train/development selection is frozen to disk before test matrices are scored."""
import hashlib
import json
import sys
from pathlib import Path
from time import perf_counter
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.lotteries import solve_tv, uncertain_payoffs, optimal_face_ranges
from src.preferences import matrices, bt_fit, elo_fit, cluster_counts, score_lottery

RADII = [index / 10 for index in range(11)]
STRENGTHS = [0, .25, .5, 1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False, default=lambda value: value.tolist()) + '\n')


def arrays(split):
    wins = np.asarray([group['wins'] for group in split['groups']], float)
    ties = np.asarray([group['ties'] for group in split['groups']], float)
    return wins, ties


def ranking(scores):
    return sorted(range(len(scores)), key=lambda index: (-scores[index], index))


def ranked_distance(left, right):
    x = {model: index for index, model in enumerate(left)}
    y = {model: index for index, model in enumerate(right)}
    models = len(left)
    return sum((x[i] - x[j]) * (y[i] - y[j]) < 0 for i in range(models) for j in range(i + 1, models)) / (models * (models - 1) / 2)


def best_candidate(candidates, minimum_pooled):
    feasible = [item for item in candidates if item['development']['pooled_win_rate'] >= minimum_pooled - 1e-10]
    gate = bool(feasible)
    if not gate:
        violation = min(minimum_pooled - item['development']['pooled_win_rate'] for item in candidates)
        feasible = [item for item in candidates if minimum_pooled - item['development']['pooled_win_rate'] <= violation + 1e-10]
    best = feasible[0]
    for item in feasible[1:]:
        a, b = item['development'], best['development']
        if a['worst_all_group_win_rate'] > b['worst_all_group_win_rate'] + 1e-10:
            best = item
        elif abs(a['worst_all_group_win_rate'] - b['worst_all_group_win_rate']) <= 1e-10:
            if a['pooled_win_rate'] > b['pooled_win_rate'] + 1e-10:
                best = item
            elif abs(a['pooled_win_rate'] - b['pooled_win_rate']) <= 1e-10 and (item['rho'], item['gamma']) < (best['rho'], best['gamma']):
                best = item
    return best, gate


def fit(train, development, training_rows):
    wins, _ = arrays(train)
    margin, counts, weights = matrices(wins)
    dev_wins, _ = arrays(development)
    dev_margin, dev_counts, dev_weights = matrices(dev_wins)
    candidates = []
    for strength in STRENGTHS:
        payoffs = uncertain_payoffs(margin, counts, strength)
        for radius in RADII:
            result = solve_tv(payoffs, weights, radius)
            candidates.append({'rho': radius, 'gamma': strength, 'probability': result['probability'].tolist(),
                               'training_robust_value': result['value'], 'solver_seconds': result['solve_seconds'],
                               'primal_residual': result['maximum_primal_violation'],
                               'development': score_lottery(result['probability'], dev_margin, dev_weights,
                                                             dev_counts, development['groups'])})
    nominal = next(item for item in candidates if item['rho'] == 0 and item['gamma'] == 0)
    minimum_pooled = nominal['development']['pooled_win_rate'] - .02
    paper, paper_gate = best_candidate([item for item in candidates if item['gamma'] == 0], minimum_pooled)
    extension, extension_gate = best_candidate([item for item in candidates if item['gamma'] > 0 and item['rho'] == paper['rho']], minimum_pooled)
    envelope, envelope_gate = best_candidate([item for item in candidates if item['gamma'] > 0], minimum_pooled)
    bt_score = bt_fit(wins)
    elo_score = elo_fit(training_rows, wins.shape[1])
    references = {'bt': {'ranking': ranking(bt_score), 'scores': bt_score.tolist()},
                  'elo': {'ranking': ranking(elo_score), 'scores': elo_score.tolist()}}
    for item in references.values():
        probability = np.zeros(wins.shape[1]); probability[item['ranking'][0]] = 1
        item['probability'] = probability.tolist()
        item['development'] = score_lottery(probability, dev_margin, dev_weights, dev_counts, development['groups'])
    return {'candidates': candidates, 'ordinary': nominal, 'paper': paper, 'extension': extension,
            'joint_envelope_secondary_only': envelope, 'reference_rankings': references,
            'minimum_development_pooled_score': minimum_pooled,
            'paper_development_gate_passed': paper_gate, 'extension_development_gate_passed': extension_gate,
            'envelope_development_gate_passed': envelope_gate, 'training_group_weights': weights.tolist(),
            'test_outcomes_used_for_selection': False}


def bootstrap_test(test_rows, test_clusters, left, right, eligible, samples=1000, seed=2718):
    grouped = cluster_counts(test_rows, test_clusters)
    rng = np.random.default_rng(seed)
    resamples = rng.multinomial(len(test_clusters), np.full(len(test_clusters), 1 / len(test_clusters)), size=samples)
    draws = (resamples @ grouped.reshape(len(test_clusters), -1)).reshape(samples, *grouped.shape[1:])
    differences = {'pooled_win_rate': [], 'worst_eligible_group_win_rate': []}
    for wins in draws:
        if wins.sum() == 0:
            continue
        margin, counts, weights = matrices(wins)
        raw = np.stack([np.einsum('i,kij->kj', probability, margin) for probability in [left, right]])
        pooled = .5 + .5 * np.einsum('k,bkj->bj', weights, raw).min(axis=1)
        differences['pooled_win_rate'].append(float(pooled[1] - pooled[0]))
        if len(eligible) >= 2 and all(wins[group].sum() > 0 for group in eligible):
            worst = .5 + .5 * raw[:, eligible, :].min(axis=(1, 2))
            differences['worst_eligible_group_win_rate'].append(float(worst[1] - worst[0]))
    return {name: {'lower_95': float(np.quantile(values, .025)) if values else None,
                   'upper_95': float(np.quantile(values, .975)) if values else None,
                   'defined_draws': len(values), 'omitted_draws': samples - len(values)}
            for name, values in differences.items()}


def training_stability(rows, clusters, fitted, samples=200, seed=1729):
    grouped = cluster_counts(rows, clusters)
    rng = np.random.default_rng(seed)
    resamples = rng.multinomial(len(clusters), np.full(len(clusters), 1 / len(clusters)), size=samples)
    draws = (resamples @ grouped.reshape(len(clusters), -1)).reshape(samples, *grouped.shape[1:])
    cluster_rows = {key: [] for key in clusters}
    for row in rows:
        cluster_rows[row['cluster']].append(row)
    output = {'paper': [], 'extension': [], 'bt_rank_distance': [], 'elo_rank_distance': []}
    for weights, wins in zip(resamples, draws):
        margin, counts, mixture = matrices(wins)
        for method in ['paper', 'extension']:
            choice = fitted[method]
            payoff = uncertain_payoffs(margin, counts, choice['gamma'])
            result = solve_tv(payoff, mixture, choice['rho'])
            output[method].append(result['probability'].tolist())
        output['bt_rank_distance'].append(ranked_distance(fitted['reference_rankings']['bt']['ranking'], ranking(bt_fit(wins))))
        sampled_rows = [row for key, multiplicity in zip(clusters, weights) for _ in range(int(multiplicity)) for row in cluster_rows[key]]
        output['elo_rank_distance'].append(ranked_distance(fitted['reference_rankings']['elo']['ranking'], ranking(elo_fit(sampled_rows, wins.shape[1]))))
    for method in ['paper', 'extension']:
        probabilities = np.asarray(output[method])
        distance = np.abs(probabilities - fitted[method]['probability']).sum(axis=1)
        output[method + '_summary'] = {'l1_median': float(np.median(distance)),
                                      'l1_10th': float(np.quantile(distance, .1)), 'l1_90th': float(np.quantile(distance, .9)),
                                      'mass_mean': probabilities.mean(axis=0).tolist(), 'mass_sd': probabilities.std(axis=0).tolist()}
    return output


def run():
    started = perf_counter()
    for line in (ROOT / 'protocol-before-fit.sha256').read_text().splitlines():
        expected, name = line.split('  ', 1)
        if sha(ROOT / name) != expected:
            raise ValueError('A pre-fit frozen artifact changed: ' + name)
    aggregate = json.loads((ROOT / 'derived/aggregate-counts.json').read_text())
    local = json.loads((ROOT / 'data/local/rows.json').read_text())
    witnesses = json.loads((ROOT / 'derived/split-witnesses.json').read_text())['clusters']
    split_rows = {split: [row for row in local['rows'] if row['split'] == split] for split in ['train', 'development', 'test']}
    split_clusters = {split: [item['cluster_sha256'] for item in witnesses if item['split'] == split] for split in split_rows}
    fitted = fit(aggregate['splits']['train'], aggregate['splits']['development'], split_rows['train'])
    selection_path = ROOT / 'results/development-selection.json'
    if selection_path.exists():
        raise ValueError('Preserve the existing selection rather than retuning')
    save(selection_path, fitted)
    save(ROOT / 'results/selection-freeze.json', {'sha256': sha(selection_path), 'test_scored': False,
                                                'protocol_sha256': sha(ROOT / 'PROTOCOL.md'),
                                                'amendments_sha256': sha(ROOT / 'AMENDMENTS.md')})
    # Test outcomes enter only after selection has been serialized and hash-frozen.
    test = aggregate['splits']['test']
    wins, ties = arrays(test)
    margin, counts, weights = matrices(wins)
    references = fitted['reference_rankings']
    policies = {'ordinary': fitted['ordinary']['probability'], 'paper': fitted['paper']['probability'],
                'extension': fitted['extension']['probability'], 'joint_envelope_secondary': fitted['joint_envelope_secondary_only']['probability'],
                'bt': references['bt']['probability'], 'elo': references['elo']['probability']}
    scores = {name: score_lottery(probability, margin, weights, counts, test['groups']) for name, probability in policies.items()}
    curves = [{**{key: value for key, value in item.items() if key != 'development'},
               'test': score_lottery(item['probability'], margin, weights, counts, test['groups'])} for item in fitted['candidates']]
    left, right = scores['paper'], scores['extension']
    difference = None if left['worst_eligible_group_win_rate'] is None else right['worst_eligible_group_win_rate'] - left['worst_eligible_group_win_rate']
    pooled_difference = right['pooled_win_rate'] - left['pooled_win_rate']
    criteria = {'worst_group_gain_at_least_1pp': difference is not None and difference >= .01 - 1e-10,
                'pooled_loss_at_most_1pp': pooled_difference >= -.01 - 1e-10,
                'development_gate_passed': fitted['extension_development_gate_passed']}
    paired = bootstrap_test(split_rows['test'], split_clusters['test'], policies['paper'], policies['extension'], left['eligible_groups'])
    neutral_margin, neutral_counts, neutral_weights = matrices(wins, ties)
    tie_scores = {name: score_lottery(p, neutral_margin, neutral_weights, neutral_counts, test['groups'], left['eligible_groups']) for name, p in policies.items()}
    mixtures = []
    for focus in range(4):
        shifted = np.full(4, .2 / 3); shifted[focus] = .8
        mixtures.append({'focus': focus, 'weights': shifted.tolist(),
                         'scores': {name: score_lottery(p, margin, shifted, counts, test['groups']) for name, p in policies.items()}})
    train_wins, _ = arrays(aggregate['splits']['train'])
    train_margin, train_counts, train_weights = matrices(train_wins)
    face = {}
    for method in ['paper', 'extension']:
        choice = fitted[method]
        payoff = uncertain_payoffs(train_margin, train_counts, choice['gamma'])
        face[method] = optimal_face_ranges(payoff, train_weights, choice['rho'], choice['training_robust_value']).tolist()
    stability = training_stability(split_rows['train'], split_clusters['train'], fitted)
    save(ROOT / 'results/training-stability.json', stability)
    order_sensitivity = [{'seed': seed, 'ranking': ranking(elo_fit(split_rows['train'], len(aggregate['models']), seed))} for seed in range(32)]
    save(ROOT / 'results/elo-order-sensitivity.json', order_sensitivity)
    summary = {'scope': 'One identity-clustered SearchArena application of the paper LP and a count-based interval extension; no full four-benchmark replication.',
               'models': aggregate['models'], 'groups': aggregate['groups'],
               'split_counts': {name: {key: value for key, value in part.items() if key != 'groups'} for name, part in aggregate['splits'].items()},
               'test_group_counts': [{key: value for key, value in group.items() if key not in ['wins', 'ties']} for group in test['groups']],
               'primary': {'rho': fitted['paper']['rho'], 'gamma': fitted['extension']['gamma'],
                           'worst_group_difference': difference, 'pooled_difference': pooled_difference,
                           'success_conditions': criteria, 'status': 'inconclusive' if difference is None else 'met' if all(criteria.values()) else 'missed',
                           'paired_cluster_bootstrap_95': paired},
               'policies': scores, 'curves': curves, 'tie_sensitivity': tie_scores, 'mixture_stress': mixtures,
               'optimal_face_ranges_tolerance_1e_8': face,
               'training_stability_summary': {key: value for key, value in stability.items() if key.endswith('_summary')},
               'elo_order_sensitivity': order_sensitivity,
               'source_boundaries': ['No raw prompt/output text was acquired.', 'Released judge hashes define clusters, not independently verified unique people.',
                                     'Missing pairs receive zero estimated margin but are not known ties.', 'Intervals are uncertainty allowances, not calibrated confidence bands.',
                                     'Reported preference win rate is empirical worst-opponent performance, not classification accuracy.'],
               'selection_sha256': sha(selection_path), 'aggregate_input_sha256': sha(ROOT / 'derived/aggregate-counts.json'),
               'runtime_seconds': perf_counter() - started}
    save(ROOT / 'results/summary.json', summary)
    print(json.dumps({'primary': summary['primary'], 'runtime_seconds': summary['runtime_seconds']}, indent=2), flush=True)


if __name__ == '__main__':
    run()
