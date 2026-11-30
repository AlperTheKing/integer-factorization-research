"""Reconstruct the exact premeasurement analyzer and verify the observed-data hashes."""
from hashlib import sha256
import json
from pathlib import Path

here = Path(__file__).resolve().parent
info = json.loads((here / 'reduced_analysis-check.json').read_text())
text = (here / 'reduced_analyze.py').read_text()
start = text.index('                busy=')
stop = text.index('                pools[', start)
old = "                key['mean_block_busy_pct']=round(mean(float(b['host_busy_pct']) for b in group),3)\n"
assert sha256(text.encode()).hexdigest() == info['analysis_final']
assert sha256((text[:start] + old + text[stop:]).encode()).hexdigest() == info['analysis_at_measurement']
for name, digest in info['raw_and_summary'].items():
    assert sha256((here/name).read_bytes()).hexdigest() == digest, name
print('Both analyzer hashes and all five data archives verified.')
