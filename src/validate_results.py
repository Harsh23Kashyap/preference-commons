"""Recount published lottery metrics with separate native-Python arithmetic."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(condition, description):
    if not condition:
        raise AssertionError(description)


def close(a, b, description):
    require((a is None and b is None) or (a is not None and b is not None and abs(a - b) < 1e-8), description)


def recount(probability, split):
    models = len(probability)
    require(all(p >= -1e-8 for p in probability) and abs(sum(probability) - 1) < 1e-8, 'Simplex')
    group_values, exposures, group_sizes = [], [], []
    eligible = []
    for k, group in enumerate(split['groups']):
        wins = group['wins']
        size = sum(map(sum, wins))
        group_sizes.append(size)
        require(size == group['decisive_votes'], 'Group count')
        values, missing = [], []
        for opponent in range(models):
            value, absent = 0., 0.
            for model in range(models):
                if model == opponent:
                    continue
                count = wins[model][opponent] + wins[opponent][model]
                value += probability[model] * (wins[model][opponent] - wins[opponent][model]) / (count + 2)
                absent += probability[model] * (count == 0)
            values.append(value)
            missing.append(absent)
        group_values.append(values)
        exposures.append(missing)
        if size >= 100 and group['decisive_clusters'] >= 50:
            eligible.append(k)
    total = sum(group_sizes)
    pooled_values = [sum(size / total * values[j] for size, values in zip(group_sizes, group_values)) for j in range(models)]
    pooled_exposure = [sum(size / total * values[j] for size, values in zip(group_sizes, exposures)) for j in range(models)]
    opponents = [min(range(models), key=lambda j: values[j]) for values in group_values]
    pooled_opponent = min(range(models), key=lambda j: pooled_values[j])
    rates = [.5 + .5 * min(values) for values in group_values]
    return {'group_win_rates': rates, 'group_worst_opponent': opponents,
            'pooled_win_rate': .5 + .5 * min(pooled_values), 'eligible_groups': eligible,
            'worst_eligible_group_win_rate': min(rates[k] for k in eligible) if len(eligible) >= 2 else None,
            'worst_all_group_win_rate': min(rates),
            'group_missing_pair_exposure_at_worst_opponent': [exposures[k][j] for k, j in enumerate(opponents)],
            'group_maximum_missing_pair_exposure': [max(values) for values in exposures],
            'pooled_missing_pair_exposure_at_worst_opponent': pooled_exposure[pooled_opponent],
            'pooled_maximum_missing_pair_exposure': max(pooled_exposure)}


def compare_metrics(expected, observed):
    for field in ['pooled_win_rate', 'worst_eligible_group_win_rate', 'worst_all_group_win_rate',
                  'pooled_missing_pair_exposure_at_worst_opponent', 'pooled_maximum_missing_pair_exposure']:
        close(expected[field], observed[field], field)
    for field in ['group_win_rates', 'group_missing_pair_exposure_at_worst_opponent', 'group_maximum_missing_pair_exposure']:
        require(len(expected[field]) == len(observed[field]), 'Group shape')
        for a, b in zip(expected[field], observed[field]):
            close(a, b, field)
    require(expected['eligible_groups'] == observed['eligible_groups'], 'Eligibility changed')


def selection_reference(candidates, minimum_pooled):
    feasible = [c for c in candidates if c['development']['pooled_win_rate'] >= minimum_pooled - 1e-10]
    if not feasible:
        best_pool = max(c['development']['pooled_win_rate'] for c in candidates)
        feasible = [c for c in candidates if c['development']['pooled_win_rate'] >= best_pool - 1e-10]
    best_worst = max(c['development']['worst_all_group_win_rate'] for c in feasible)
    tied = [c for c in feasible if c['development']['worst_all_group_win_rate'] >= best_worst - 1e-10]
    best_pool = max(c['development']['pooled_win_rate'] for c in tied)
    tied = [c for c in tied if c['development']['pooled_win_rate'] >= best_pool - 1e-10]
    return min(tied, key=lambda c: (c['rho'], c['gamma']))


def validate():
    aggregate = json.loads((ROOT / 'derived/aggregate-counts.json').read_text())
    witnesses = json.loads((ROOT / 'derived/split-witnesses.json').read_text())['clusters']
    require(len(witnesses) == len({w['cluster_sha256'] for w in witnesses}) == 4235, 'Cluster witnesses')
    require([sum(w['split'] == name for w in witnesses) for name in ['train', 'development', 'test']] == [2541, 847, 847], 'Cluster split')
    for line in (ROOT / 'protocol-before-fit.sha256').read_text().splitlines():
        expected, name = line.split('  ', 1)
        path = ROOT / name
        if name.startswith('data/local/') and not path.exists():
            continue
        require(path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == expected, 'Frozen input: ' + name)
    fitted = json.loads((ROOT / 'results/development-selection.json').read_text())
    summary = json.loads((ROOT / 'results/summary.json').read_text())
    require(fitted['test_outcomes_used_for_selection'] is False, 'Selection boundary')
    require(summary['selection_sha256'] == hashlib.sha256((ROOT / 'results/development-selection.json').read_bytes()).hexdigest(), 'Selection hash')
    for candidate in fitted['candidates']:
        compare_metrics(recount(candidate['probability'], aggregate['splits']['development']), candidate['development'])
    nominal = next(c for c in fitted['candidates'] if c['rho'] == 0 and c['gamma'] == 0)
    minimum = nominal['development']['pooled_win_rate'] - .02
    paper = selection_reference([c for c in fitted['candidates'] if c['gamma'] == 0], minimum)
    extension = selection_reference([c for c in fitted['candidates'] if c['gamma'] > 0 and c['rho'] == paper['rho']], minimum)
    require((fitted['paper']['rho'], fitted['extension']['rho'], fitted['extension']['gamma']) ==
            (paper['rho'], paper['rho'], extension['gamma']), 'Development choice')
    for item in summary['policies'].values():
        compare_metrics(recount(item['probability'], aggregate['splits']['test']), item)
    for item in summary['curves']:
        compare_metrics(recount(item['probability'], aggregate['splits']['test']), item['test'])
    left, right = summary['policies']['paper'], summary['policies']['extension']
    worst = None if left['worst_eligible_group_win_rate'] is None else right['worst_eligible_group_win_rate'] - left['worst_eligible_group_win_rate']
    pooled = right['pooled_win_rate'] - left['pooled_win_rate']
    close(worst, summary['primary']['worst_group_difference'], 'Primary worst difference')
    close(pooled, summary['primary']['pooled_difference'], 'Primary pooled difference')
    conditions = {'worst_group_gain_at_least_1pp': worst is not None and worst >= .01 - 1e-10,
                  'pooled_loss_at_most_1pp': pooled >= -.01 - 1e-10,
                  'development_gate_passed': fitted['extension_development_gate_passed']}
    require(conditions == summary['primary']['success_conditions'], 'Success conditions')
    expected_status = 'inconclusive' if worst is None else 'met' if all(conditions.values()) else 'missed'
    require(summary['primary']['status'] == expected_status, 'Success status')
    report = {'status': 'passed', 'independent_native_metric_recount': True,
              'development_candidates': len(fitted['candidates']), 'test_curves': len(summary['curves']),
              'test_policies': len(summary['policies']), 'cluster_witnesses': len(witnesses),
              'private_row_source_available': (ROOT / 'data/local/rows.json').exists(),
              'upstream_model_outputs_downloaded': False}
    (ROOT / 'results/validation.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    validate()
