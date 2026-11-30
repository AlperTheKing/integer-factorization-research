"""Reduce factor-verified search results to per-arm wall, CPU, cold-start and memory tables."""
from collections import defaultdict
import csv
import gzip
from pathlib import Path
import statistics as stats
import sys


def emit(path,fields,rows):
    with path.open('x') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(fields.split()); w.writerows(rows)


def main(prefix):
    def file(name):return Path(str(prefix)+'-'+name)
    warm=defaultdict(lambda:defaultdict(list))
    with gzip.open(file('cases.tsv.gz'),'rt') as src:
        for r in csv.DictReader(src,delimiter='\t'):
            key=r['panel'],r['class'],r['arm']
            warm[key][r['n_hex']].append(tuple(int(r[k]) for k in ('wall_ns','cpu_ns','hit','rescue')))
    table=[]
    for (panel,group,arm),by_n in sorted(warm.items()):
        cpu=[];wall=[];over=[];hits=0;rescue=0
        for n,rows in by_n.items():
            if len(rows)!=16 or len({r[2] for r in rows})!=1:raise ValueError('missing or unstable observation')
            midwall=stats.median(r[0] for r in rows)/1e3
            wall.append(midwall);cpu.append(stats.median(r[1] for r in rows)/1e3)
            hits+=rows[0][2];rescue+=sum(r[3] for r in rows)
            if not rows[0][2]:
                base=stats.median(r[0] for r in warm[panel,group,'tifa'][n])/1e3
                over.append(midwall-base)
        table.append((panel,group,arm,len(by_n),hits,rescue,f'{stats.mean(wall):.3f}',f'{stats.mean(cpu):.3f}',
                      f'{stats.mean(over):.3f}' if over else ''))
    emit(file('arms.tsv'),'panel class arm inputs early_hits emergency_completions mean_wall_us mean_cpu_us mean_excess_on_misses_vs_direct_us',table)
    cold=defaultdict(lambda:defaultdict(list));setup=defaultdict(list)
    with file('runs.tsv').open() as src:
        for r in csv.DictReader(src,delimiter='\t'):
            if r['phase']=='cold':cold[r['class'],r['arm']][r['n_hex']].append(r)
            else:setup[r['arm']].append(r)
    table=[]
    for (group,arm),inputs in sorted(cold.items()):
        if len(inputs)!=6 or any(len(v)!=8 for v in inputs.values()):raise ValueError('incomplete cold sample')
        def mean_per_input(k,scale):
            return stats.mean(stats.median(int(row[k]) for row in v) for v in inputs.values())/scale
        table.append((group,arm,len(inputs),f'{mean_per_input("process_wall_ns",1e6):.3f}',
                      f'{mean_per_input("process_cpu_ns",1e6):.3f}',f'{mean_per_input("peak_rss_bytes",2**20):.3f}'))
    emit(file('cold.tsv'),'class arm distinct_inputs first_process_wall_ms first_process_cpu_ms peak_rss_mib',table)
    table=[]
    for arm,rows in sorted(setup.items()):
        memory={r['table_bytes'] for r in rows}
        if len(memory)!=1 or len(rows)!=32:raise ValueError('incomplete shared setup')
        def med(k,scale):return stats.median(int(r[k]) for r in rows)/scale
        table.append((arm,len(rows),memory.pop(),f'{med("setup_wall_ns",1e3):.3f}',f'{med("setup_cpu_ns",1e3):.3f}',
                      f'{med("peak_rss_bytes",2**20):.3f}'))
    emit(file('setup.tsv'),'arm fresh_processes logical_shared_table_bytes median_setup_wall_us median_setup_cpu_us median_warm_peak_rss_mib',table)


if __name__=='__main__':
    main(Path(sys.argv[1]))
