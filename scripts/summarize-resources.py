#!/usr/bin/env python3
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import statistics

ROOT=Path(__file__).resolve().parents[1]
rows=[json.loads(x) for x in (ROOT/'.local/resource-samples.jsonl').read_text().splitlines()]
services={'web','chrome','meilisearch'}
groups=defaultdict(dict)
peaks=defaultdict(lambda:{'memory_mib':0,'cpu_percent':0,'pids':0})

def memory(s):
    value,unit=re.fullmatch(r'([\d.]+)(\w+)',s.split(' / ')[0]).groups()
    return float(value)*{'B':1,'KiB':1024,'MiB':1024**2,'GiB':1024**3}[unit]/1024**2

for row in rows:
    if 'sample_error' in row:
        continue
    name=row['Name'].removeprefix('kk-lab-main-').removesuffix('-1')
    value={'memory_mib':memory(row['MemUsage']),'cpu_percent':float(row['CPUPerc'].rstrip('%')),'pids':int(row['PIDs'])}
    for field in value:
        peaks[name][field]=max(peaks[name][field],value[field])
    groups[(row['phase'],row['at'][:19])][name]=value

phases=defaultdict(list)
incomplete=0
for (phase,stamp),group in groups.items():
    if not services.issubset(group):
        incomplete+=1
        continue
    phases[phase].append({key:sum(group[name][key] for name in services)
                          for key in ['memory_mib','cpu_percent','pids']})

stamps=sorted({stamp for phase,stamp in groups})
gaps=[]
for previous,current in zip(stamps,stamps[1:]):
    seconds=(datetime.fromisoformat(current)-datetime.fromisoformat(previous)).total_seconds()
    if seconds>12:
        gaps.append({'from_utc':previous,'to_utc':current,'seconds':seconds})

summary={
    'created_utc':datetime.now(timezone.utc).isoformat(),
    'first_sample':rows[0]['at'],'last_sample':rows[-1]['at'],
    'measurement':'Docker stats working-set style memory; not process RSS; CPU 100% is one logical CPU',
    'scope':'main project only; web + chrome + meilisearch summed per complete one-second sample bucket',
    'interval':'approximately 5 seconds; short peaks may be missed',
    'sample_errors':sum('sample_error' in x for x in rows),
    'observed_sampling_gaps_over_12s':gaps,
    'incomplete_buckets_excluded':incomplete,
    'service_peaks':{name:{k:round(v,3) for k,v in values.items()} for name,values in peaks.items()},
    'phases':{phase:{'samples':len(values),**{field:{'min':round(min(v[field] for v in values),3),
                    'median':round(statistics.median(v[field] for v in values),3),
                    'max':round(max(v[field] for v in values),3)}
                    for field in ['memory_mib','cpu_percent']}} for phase,values in phases.items()}
}
(ROOT/'evidence/20261228-resources.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2))
