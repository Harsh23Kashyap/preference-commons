"""Check frozen originals before packaging the new application."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1]
s=json.loads((R/'experiments/review-memo-v2/original-file-seals.json').read_text())
for f,h in s['files'].items():
 assert hashlib.sha256((R/f).read_bytes()).hexdigest()==h,f
p=json.loads((R/'website/data.json').read_text())
assert p['schema_version']==1
for k in ['paper','extension','ordinary','bt','elo','joint_envelope_secondary']:
 m=p['summary']['policies'][k]
 assert len(m['group_win_rates'])==4
 assert len(m['probability'])==13
 assert abs(sum(m['probability'])-1)<1e-8
print(f"Original {len(s['files'])} seals and six saved policy shapes verified.")
