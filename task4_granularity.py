import hashlib
import multiprocessing as mp
import struct
from common import *

def collatz_item(args):
    i,m=args; start=snapshot()
    if i < m*8//10: repeats=12
    elif i < m*95//100: repeats=100
    elif i < m*99//100: repeats=800
    else: repeats=4000
    total=0
    for j in range(repeats):
        x=10000 + ((i*7919+j*104729)%1000000)
        while x!=1:
            x=x//2 if x%2==0 else 3*x+1; total+=1
    return i,total,span(start,snapshot())

def chunks(m,p,mode):
    return {'static':max(1,m//p),'medium':max(1,m//(8*p)), 'fine':1,'baseline':m}[mode]

def run(m,p,mode):
    digest=hashlib.sha256(); acc={}
    with mp.get_context('spawn').Pool(p) as pool:
        for i,total,t in pool.imap(collatz_item,((i,m) for i in range(m)),chunksize=chunks(m,p,mode)):
            digest.update(struct.pack('>QQ',i,total)); merge_workers(acc,[t])
    return digest.hexdigest(),list(acc.values())

def main():
    args=parser().parse_args(); m=32 if args.smoke else 800; recorded=0.0
    if not args.smoke:
        recorded=sum(r['elapsed'] for t in (1,2,3) for r in load(t) if r['kind']!='baseline_reference')
        start=time.perf_counter();run(m,1,'baseline');elapsed=time.perf_counter()-start
        m=max(128,round(m*240/elapsed/8)*8)
        for _ in range(3):
            row=trial(4,'baseline',1,m,lambda:run(m,1,'baseline'),smoke=False,repetition=0,chunksize=m)
            row['kind']='calibration';emit(row);recorded+=row['elapsed']
            if 192<=row['elapsed']<=288:break
            m=max(128,round(m*240/row['elapsed']/8)*8)
        else: m=row['workload'];status('Baseline outside tolerance; retaining measured workload.')
    else:row=None
    def save(r):
        nonlocal recorded
        emit(r)
        if r['kind']!='baseline_reference':recorded+=r['elapsed']
    bases=[]
    for rep in range(1,5):
        status(f'Task 4 p=1 trial {rep}/4')
        r=dict(row,kind='baseline_reference',repetition=rep) if rep==1 and row is not None else trial(4,'baseline',1,m,lambda:run(m,1,'baseline'),smoke=args.smoke,repetition=rep,chunksize=m)
        bases.append(r);save(r)
    t1=baseline(bases)
    rep=1
    while True:
        for p in (4,8):
            for mode in ('static','medium','fine'):
                status(f'Task 4 p={p} {mode}, trial {rep}')
                save(trial(4,mode,p,m,lambda:run(m,p,mode),t1,smoke=args.smoke,repetition=rep,chunksize=chunks(m,p,mode)))
        if args.smoke or recorded>=7000:break
        status(f'Recorded {recorded:.1f}s; repeating real Task 4 trials to meet minimum');rep+=1

if __name__=='__main__':main()
