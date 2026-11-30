"""Process high-water RSS for the four pinned, identically machine-tuned arms."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import sys
from bench import sha
from memory import run

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    arms = ('stock_default','fast_default','stock_balanced','fast_balanced')
    for key in (*arms,'table'):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    if sys.platform != 'darwin' and not sys.platform.startswith('linux'):
        parser.error('requires wait4 on Darwin or Linux')
    pins = json.loads((HERE/'tune-freeze.json').read_text())['sha256']
    if args.table.name != 'siqs.tuning' or sha(args.table) != pins['grid']:
        parser.error('supply the frozen grid as siqs.tuning')
    os.environ['TIFA_TUNING_DIR'] = str(args.table.resolve().parent)
    bins = {key: getattr(args,key).resolve() for key in arms}
    if any(sha(binary) != pins[key] for key,binary in bins.items()):
        parser.error('a service differs from the timed build')
    payload = (HERE/'tune-inputs.tsv').read_bytes()
    panel = list(csv.DictReader(io.StringIO(payload.decode()), delimiter='\t'))
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(('round','engine','verified','peak_rss_bytes'))
    for i in range(4):
        for key in arms[i:] + arms[:i]:
            writer.writerow((i,key,len(panel),run(bins[key],payload,panel)))


if __name__ == '__main__':
    main()
