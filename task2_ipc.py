import hashlib
import multiprocessing as mp
import random
from common import *

STEPS = 500

def initial(n):
    rng = random.Random(230103081)
    return bytearray(rng.getrandbits(8) for _ in range(n))

def relax(src, dst, start, stop, offset=0):
    for i in range(start,stop):
        dst[i-offset] = (src[i-1] + 2*src[i] + src[i+1]) // 4

def piece(payload):
    start = snapshot()
    halo = payload
    out = bytearray(len(halo)-2)
    relax(halo,out,1,len(halo)-1,1)
    return out, span(start,snapshot())

def run(n,p,steps=STEPS):
    grid = initial(n)
    cuts = bounds(n,p)
    acc = {}
    with mp.get_context('spawn').Pool(p) as pool:
        for _ in range(steps):
            padded = grid[-1:] + grid + grid[:1]
            # The parent sends each contiguous slice plus two periodic ghost cells.
            results = pool.map(piece,[padded[a:b+2] for a,b in cuts],chunksize=1)
            grid = bytearray().join(x[0] for x in results)
            merge_workers(acc,[x[1] for x in results])
    return hashlib.sha256(grid).hexdigest(),list(acc.values())

def main():
    args = parser().parse_args()
    steps = 12 if args.smoke else STEPS
    n = 1024 if args.smoke else 100000
    if not args.smoke:
        start = time.perf_counter(); run(n,1,25); elapsed = time.perf_counter()-start
        n = max(1024,int(n*300/(elapsed*STEPS/25)))
        status(f'Task 2 estimated grid size: {n:,}')
        # Validate the estimate; calibration trials are recorded separately.
        for _ in range(3):
            r = trial(2,'ipc',1,n,lambda:run(n,1,steps),steps=steps,smoke=False,repetition=0)
            r['kind']='calibration'; emit(r)
            if 240 <= r['elapsed'] <= 360: break
            n = max(1024,int(n*300/r['elapsed']))
        else:
            n = r['workload']; status('Baseline outside tolerance; retaining measured grid size.')
    else: r = None
    bases=[]
    for rep in range(1,4):
        if rep==1 and r is not None:
            row=dict(r,kind='baseline_reference',repetition=rep)
        else:
            row=trial(2,'ipc',1,n,lambda:run(n,1,steps),steps=steps,smoke=args.smoke,repetition=rep)
        bases.append(row);emit(row)
    t1=baseline(bases)
    for p in (2,4,8):
        for rep in range(1,4):
            status(f'Task 2 p={p} trial {rep}/3')
            emit(trial(2,'ipc',p,n,lambda:run(n,p,steps),t1,steps=steps,smoke=args.smoke,repetition=rep))

if __name__=='__main__':main()
