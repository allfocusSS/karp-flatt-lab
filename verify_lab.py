import math
import re
import sys
from collections import Counter
from common import *

def main():
    args=parser().parse_args(); errors=[]; groups={}; all_rows=[]; elapsed=0
    expected={1:{('processes',1):3,**{(mode,p):3 for mode in ('threads','processes') for p in (2,4,8)}},2:{('ipc',p):3 for p in WORKERS},3:{('shm',p):3 for p in WORKERS},4:{('baseline',1):4,**{(mode,p):1 for mode in ('static','medium','fine') for p in (4,8)}}}
    print('KARP-FLATT LAB | Zhaksylyk Turadil | ID 230103081')
    print('DEVELOPMENT SMOKE TEST (not submission)' if args.smoke else 'Full benchmark verification')
    print(f'{"Task":<5} {"Mode":<12} {"p":>2} {"Trial":>5} {"T1 (s)":>10} {"Tp (s)":>10} {"S(p)":>9} {"E(p)":>9} {"e(p)":>10}')
    print('-'*82)
    for t in (1,2,3,4):
        try: rows=load(t)
        except (OSError,ValueError) as exc:errors.append(f'Task {t}: {exc}');continue
        all_rows.extend(rows); selected=[r for r in rows if r['kind'] in ('trial','baseline_reference')]; groups[t]=selected
        seen=set(); counts=Counter((r['mode'],r['p']) for r in selected)
        for k,n in expected[t].items():
            if counts[k]<n:errors.append(f'Task {t}: {k} missing trials')
        for r in rows:
            try:
                assert r['task']==t and r['student']==STUDENT and r['smoke']==args.smoke
                assert re.fullmatch(r'[a-f0-9]{64}',r['output_sha256'])
                par=r['parent']; assert par['wall_ns']>0 and math.isclose(r['elapsed'],par['wall_ns']/1e9)
                assert par['end']['perf_counter_ns']-par['start']['perf_counter_ns']==par['wall_ns']
                assert r['worker_pids'] and set(r['worker_pids'])=={x['pid'] for x in r['workers']}
                for item in [par]+r['workers']:
                    for snap in (item['start'],item['end']):assert all(k in snap for k in ('pid','perf_counter_ns','process_time_ns','nvcsw','nivcsw'))
                    assert item['cpu_ns']>=0 and item['nvcsw']>=0 and item['nivcsw']>=0
                key=(par['pid'],par['start']['perf_counter_ns'],par['end']['perf_counter_ns'])
                if r['kind']=='baseline_reference':
                    assert any(x['kind']=='calibration' and x['parent']==par and x['output_sha256']==r['output_sha256'] and x['workload']==r['workload'] for x in rows)
                else:
                    assert key not in seen; seen.add(key);elapsed+=r['elapsed']
            except (AssertionError,KeyError,TypeError,ValueError) as exc:errors.append(f'Task {t}: invalid telemetry {exc}')
        for r in selected:
            if t in (2,3) and r['steps']!=(12 if args.smoke else 500):errors.append(f'Task {t}: wrong step count')
            bases=[x for x in selected if x['p']==1 and x['workload']==r['workload'] and x.get('steps')==r.get('steps')]
            if not bases or any(x['output_sha256']!=r['output_sha256'] for x in bases):errors.append(f'Task {t}: hash mismatch');continue
            ref=r['elapsed'] if r['p']==1 else baseline(bases); m=metrics(ref,r['elapsed'],r['p'])
            for k,v in m.items():
                if (v is None and r[k] is not None) or (v is not None and not math.isclose(v,r[k],rel_tol=1e-8,abs_tol=1e-10)):errors.append(f'Task {t}: metric mismatch {k}')
            e='N/A' if m['e'] is None else f'{m["e"]:.6f}'
            print(f'{t:<5} {r["mode"]:<12} {r["p"]:>2} {r["repetition"]:>5} {ref:>10.3f} {r["elapsed"]:>10.3f} {m["S"]:>9.4f} {m["E"]:>9.4f} {e:>10}')
    if all_rows and len({(r['seed'],r['hostname']) for r in all_rows})!=1:errors.append('Machine/seed mismatch')
    if not args.smoke:
        if not any(r['task']==1 and r['kind']=='calibration' and 720<=r['elapsed']<=900 for r in all_rows):errors.append('Missing Task 1 720–900s baseline')
        if elapsed<7000:errors.append(f'Runtime {elapsed:.2f}s < 7000s')
    if groups.get(2) and groups.get(3):
        hashes={(r['workload'],r['steps'],r['output_sha256']) for t in (2,3) for r in groups[t]}
        if len(hashes)!=1:errors.append('IPC/SHM grid parity FAILED')
        else:print('\nIPC/SHM output parity: PASS')
        for p in (2,4,8):
            a=[r['e'] for r in groups[2] if r['p']==p];b=[r['e'] for r in groups[3] if r['p']==p]
            if a and b:print(f'p={p}: median IPC e={median(a):.6f}; SHM e={median(b):.6f}; reduction={median(a)-median(b):+.6f}')
    print(f'\nTotal recorded wall time (unique runs): {elapsed:.3f} seconds')
    for e in errors:print('FAIL:',e)
    print('VERIFICATION:', 'FAIL' if errors else ('SMOKE PASS' if args.smoke else 'PASS'))
    return int(bool(errors))

if __name__=='__main__':sys.exit(main())
