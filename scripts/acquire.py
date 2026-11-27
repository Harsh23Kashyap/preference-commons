"""Acquire only the frozen non-text comparison columns and inspect availability."""
import argparse
import fcntl
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
import pyarrow.parquet as pq
from probe_source import RangeFile, URL, SIZE

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ['model_a', 'model_b', 'winner', 'judge', 'turn', 'timestamp',
           'system_a_metadata.conv_id', 'system_b_metadata.conv_id', 'primary_intent', 'languages']


def identifier_profile(values):
    strings = [str(value) for value in values if value is not None and str(value)]
    counts = Counter(strings)
    return {'nonempty': len(strings), 'distinct': len(counts),
            'repeated_identities': sum(count > 1 for count in counts.values()),
            'maximum_rows_per_identity': max(counts.values(), default=0),
            'uuid_form': sum(bool(re.fullmatch(r'[0-9a-fA-F-]{32,36}', item)) for item in strings),
            'raw_values_printed': False}


def acquire():
    target = ROOT / 'sources/projected/comparisons.parquet'
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError('Existing acquisition is retained; do not silently replace it')
    source = RangeFile(URL, SIZE, limit=8 * 1024 * 1024 - 65536)
    parquet = pq.ParquetFile(source)
    table = parquet.read(columns=COLUMNS, use_threads=False)
    pq.write_table(table, target, compression='zstd')
    rows = table.to_pylist()
    judge = [row['judge'] for row in rows]
    a_id = [(row.get('system_a_metadata') or {}).get('conv_id') for row in rows]
    b_id = [(row.get('system_b_metadata') or {}).get('conv_id') for row in rows]
    report = {'source_url': URL, 'source_revision': 'fac8dcf86146c8773ef020095c5694c9b2bc98d7',
              'columns': COLUMNS, 'rows': len(rows), 'new_response_body_bytes': source.transferred,
              'prior_footer_probe_bytes': 65536, 'aggregate_body_bytes': source.transferred + 65536,
              'cap_bytes': 8 * 1024 * 1024, 'range_requests': source.requests,
              'projected_file_bytes': target.stat().st_size,
              'projected_file_sha256': hashlib.sha256(target.read_bytes()).hexdigest(),
              'winner_values': dict(Counter('missing' if row['winner'] is None else str(row['winner']) for row in rows)),
              'intent_availability': dict(Counter('missing' if row['primary_intent'] is None else str(row['primary_intent']) for row in rows)),
              'model_identities': sorted({str(row[key]) for row in rows for key in ['model_a', 'model_b']}),
              'judge_identity_profile': identifier_profile(judge), 'a_conversation_profile': identifier_profile(a_id),
              'b_conversation_profile': identifier_profile(b_id),
              'turn_values': dict(Counter(str(row['turn']) for row in rows)),
              'exact_pair_identity_repetitions': len(rows) - len(set(zip(a_id, b_id))),
              'outcome_rates_or_method_comparisons_scored': False}
    if report['aggregate_body_bytes'] > report['cap_bytes']:
        raise ValueError('Aggregate acquisition cap exceeded')
    (ROOT / 'sources/acquisition-availability.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    with (ROOT / 'sources/acquisition.lock').open('w') as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        acquire()
