"""Freeze grouped IDs and aggregate counts before fitting; raw vote rows stay local."""
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ['Factual Lookup', 'Info Synthesis', 'Recommendation', 'Analysis']
VALID_VOTES = {'model_a', 'model_b', 'tie', 'tie (bothbad)'}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_once(path, value):
    text = json.dumps(value, separators=(',', ':')) + '\n'
    if path.exists() and path.read_text() != text:
        raise ValueError(f'Refusing to replace frozen artifact: {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def main():
    metadata = json.loads((ROOT / 'sources/acquisition-availability.json').read_text())
    path = ROOT / 'sources/projected/comparisons.parquet'
    if sha(path) != metadata['projected_file_sha256']:
        raise ValueError('Projection hash changed')
    models = metadata['model_identities']
    if len(models) != 13:
        raise ValueError('The frozen 13-model pool changed')
    all_rows = pq.read_table(path).to_pylist()
    eligible = [(index, row) for index, row in enumerate(all_rows)
                if row['winner'] in VALID_VOTES and row['primary_intent'] in GROUPS
                and row['languages'] is not None and len(row['languages']) == 1]
    keys = sorted({row['judge'] for _, row in eligible},
                  key=lambda key: hashlib.sha256(('ariel-v1:' + key).encode()).hexdigest())
    if len(keys) != 4235 or len(eligible) != 7694:
        raise ValueError('Availability no longer matches the frozen scope')
    split_by_key = {key: 'train' if index < 2541 else 'development' if index < 3388 else 'test'
                    for index, key in enumerate(keys)}
    public_key = {key: hashlib.sha256(('ariel-witness-v1:' + key).encode()).hexdigest() for key in keys}
    witnesses = [{'cluster_sha256': public_key[key], 'split': split_by_key[key]} for key in keys]
    rows = []
    for index, row in eligible:
        if row['model_a'] not in models or row['model_b'] not in models:
            raise ValueError('Unexpected model pair')
        rows.append({'source_row': index, 'cluster': public_key[row['judge']],
                     'split': split_by_key[row['judge']], 'group': GROUPS.index(row['primary_intent']),
                     'a': models.index(row['model_a']), 'b': models.index(row['model_b']),
                     'winner': row['winner'], 'timestamp': (row['timestamp'].replace(tzinfo=row['timestamp'].tzinfo or timezone.utc).timestamp()
                         if isinstance(row['timestamp'], datetime) else float(row['timestamp'])),
                     'turn': row['turn']})
    write_once(ROOT / 'derived/split-witnesses.json', {'selection': 'sha256(ariel-v1: + released judge key)',
                'clusters': witnesses, 'raw_identifiers_published': False})
    write_once(ROOT / 'data/local/rows.json', {'models': models, 'groups': GROUPS, 'rows': rows})
    aggregate = {'models': models, 'groups': GROUPS, 'splits': {}}
    for split in ['train', 'development', 'test']:
        subset = [row for row in rows if row['split'] == split]
        group_data = []
        for group in range(4):
            part = [row for row in subset if row['group'] == group]
            wins = [[0] * 13 for _ in range(13)]
            ties = [[0] * 13 for _ in range(13)]
            for row in part:
                a, b = row['a'], row['b']
                if row['winner'] == 'model_a':
                    wins[a][b] += 1
                elif row['winner'] == 'model_b':
                    wins[b][a] += 1
                else:
                    ties[a][b] += 1
                    ties[b][a] += 1
            group_data.append({'group': GROUPS[group], 'wins': wins, 'ties': ties,
                               'recorded_votes': len(part), 'decisive_votes': sum(map(sum, wins)),
                               'off_diagonal_decisive_votes': sum(map(sum, wins)) - sum(wins[i][i] for i in range(13)),
                               'self_comparisons': sum(r['a'] == r['b'] for r in part),
                               'decisive_clusters': len({r['cluster'] for r in part if r['winner'] in ['model_a', 'model_b']})})
        aggregate['splits'][split] = {'groups': group_data, 'clusters': sum(item['split'] == split for item in witnesses),
                                     'recorded_votes': len(subset), 'decisive_votes': sum(item['decisive_votes'] for item in group_data)}
    write_once(ROOT / 'derived/aggregate-counts.json', aggregate)
    report = {'source_rows': len(all_rows), 'retained_recorded_votes': len(rows),
              'decisive_votes': sum(row['winner'] in ['model_a', 'model_b'] for row in rows),
              'split_counts': {name: {key: value for key, value in item.items() if key != 'groups'}
                               for name, item in aggregate['splits'].items()},
              'projection_sha256': sha(path), 'witnesses_sha256': sha(ROOT / 'derived/split-witnesses.json'),
              'aggregate_counts_sha256': sha(ROOT / 'derived/aggregate-counts.json'),
              'local_rows_sha256': sha(ROOT / 'data/local/rows.json'),
              'model_outcome_rates_or_comparisons_scored': False}
    write_once(ROOT / 'derived/materialization-report.json', report)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
