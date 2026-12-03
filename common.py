import argparse
import getpass
import hashlib
import json
import os
import platform
import resource
import subprocess
import time
from pathlib import Path
from statistics import median

STUDENT = {'name': 'Zhaksylyk Turadil', 'id': '230103081'}
WORKERS = (1, 2, 4, 8)

def local_seed():
    try:
        username = os.getlogin()
    except OSError:
        username = getpass.getuser()
    return hashlib.sha256(f'{os.uname().nodename}:{username}'.encode()).hexdigest()

def physical_cores():
    try:
        if platform.system() == 'Darwin':
            return int(subprocess.check_output(['sysctl', '-n', 'hw.physicalcpu'], text=True))
        pairs = set()
        for block in Path('/proc/cpuinfo').read_text().split('\n\n'):
            fields = dict(line.split(':', 1) for line in block.splitlines() if ':' in line)
            fields = {k.strip(): v.strip() for k, v in fields.items()}
            if 'physical id' in fields and 'core id' in fields:
                pairs.add((fields['physical id'], fields['core id']))
        if pairs:
            return len(pairs)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return os.cpu_count() or 1

def snapshot():
    r = resource.getrusage(resource.RUSAGE_SELF)
    return {'pid': os.getpid(), 'perf_counter_ns': time.perf_counter_ns(),
            'process_time_ns': time.process_time_ns(), 'nvcsw': r.ru_nvcsw, 'nivcsw': r.ru_nivcsw}

def span(start, end):
    return {'pid': start['pid'], 'start': start, 'end': end,
            'wall_ns': end['perf_counter_ns'] - start['perf_counter_ns'],
            'cpu_ns': end['process_time_ns'] - start['process_time_ns'],
            'nvcsw': end['nvcsw'] - start['nvcsw'], 'nivcsw': end['nivcsw'] - start['nivcsw']}

def merge_workers(acc, entries):
    for e in entries:
        pid = e['pid']
        if pid not in acc:
            acc[pid] = dict(e, calls=1)
        else:
            a = acc[pid]
            a['calls'] += 1
            for k in ('wall_ns', 'cpu_ns', 'nvcsw', 'nivcsw'):
                a[k] += e[k]
            if e['start']['perf_counter_ns'] < a['start']['perf_counter_ns']:
                a['start'] = e['start']
            if e['end']['perf_counter_ns'] > a['end']['perf_counter_ns']:
                a['end'] = e['end']

def bounds(n, p):
    return [(i*n//p, (i+1)*n//p) for i in range(p)]

def metrics(t1, tp, p):
    return {'T1': t1, 'Tp': tp, 'S': t1/tp, 'E': t1/tp/p,
            'e': (p*tp-t1)/(t1*(p-1)) if p > 1 else None}

def trial(task, mode, p, workload, run, baseline=None, **extra):
    start = snapshot()
    digest, workers = run()
    end = snapshot()
    parent = span(start, end)
    elapsed = parent['wall_ns']/1e9
    ref = elapsed if p == 1 else baseline
    return dict(student=STUDENT, task=task, mode=mode, p=p, workload=workload,
                kind='trial', elapsed=elapsed, timestamp_ns=time.time_ns(),
                hostname=platform.node(), seed=local_seed(), physical_cores=physical_cores(),
                logical_cores=os.cpu_count(), python=platform.python_version(),
                platform=platform.platform(), output_sha256=digest, parent=parent,
                worker_pids=sorted({x['pid'] for x in workers}), workers=workers,
                **metrics(ref, elapsed, p), **extra)

def emit(row):
    print(json.dumps(row, sort_keys=True), flush=True)

def status(msg):
    import sys
    print(msg, file=sys.stderr, flush=True)

def load(task):
    return [json.loads(x) for x in Path(f'logs/task{task}.jsonl').read_text().splitlines() if x.strip()]

def baseline(rows):
    return median(r['elapsed'] for r in rows)

def parser():
    p = argparse.ArgumentParser()
    p.add_argument('--smoke', action='store_true', help='Short development run; not for submission')
    return p
