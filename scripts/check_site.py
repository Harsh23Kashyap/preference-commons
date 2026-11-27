"""Check the published application's saved-data boundary and owned source styles."""
import json
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
site = ROOT / 'website'
data = json.loads((site / 'data.json').read_text())
summary = json.loads((ROOT / 'results/summary.json').read_text())
counts = json.loads((ROOT / 'derived/aggregate-counts.json').read_text())
assert data['summary'] == summary and data['counts'] == counts
assert data['schema_version'] == 1 and len(data['summary']['curves']) == 44
assert len(data['summary']['models']) == 13
forbidden = {'prompt', 'response', 'conversation', 'judge', 'timestamp', 'source_row', 'cluster'}
def inspect(value):
    if isinstance(value, dict):
        assert not (set(value) & forbidden), set(value) & forbidden
        for item in value.values(): inspect(item)
    elif isinstance(value, list):
        for item in value: inspect(item)
inspect(data)
html = (site / 'index.html').read_text()
class StyleCounter(HTMLParser):
    count = 0
    def handle_starttag(self, tag, attrs):
        if tag == 'style' and dict(attrs).get('id') == 'ui-page-styles':
            self.count += 1
parser = StyleCounter()
parser.feed(html)
assert parser.count == 1
assert 'Target missed' in html and '−0.68 to +2.09 pp' in html
assert 'querySelector("head > style")' not in html
assert 'aria-describedby="editor-help"' in html
assert 'if (e.key === "Tab" && !e.shiftKey)' in html
assert (site / 'fonts/syne/syne-normal-400-800-latin.woff2').exists()
assert (site / 'fonts/public-sans/public-sans-normal-100-900-latin.woff2').exists()
print('Site data, 44 saved candidates, privacy keys and owned source styles: passed')
