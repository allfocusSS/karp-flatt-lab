import hashlib
import multiprocessing as mp
from multiprocessing.shared_memory import SharedMemory
from common import *
from task2_ipc import initial, relax

def worker(names,n,a,b,steps,barrier,conn):
    start=snapshot()
    blocks=[SharedMemory(name=x) for x in names]
    try:
        for step in range(steps):
            src=blocks[step%2].buf; dst=blocks[1-step%2].buf
            relax(src,dst,a+1,b+1)
            if a==0: dst[n+1]=dst[1]
            if b==n: dst[0]=dst[n]
            barrier.wait(timeout=600)
        conn.send(span(start,snapshot()))
    except BaseException:
        barrier.abort(); raise
    finally:
        conn.close()
        for block in blocks: block.close()

def run(n,p,steps):
    ctx=mp.get_context('spawn'); blocks=[]; procs=[]; readers=[]
    try:
        for _ in range(2): blocks.append(SharedMemory(create=True,size=n+2))
        grid=initial(n); blocks[0].buf[:]=grid[-1:]+grid+grid[:1]
        barrier=ctx.Barrier(p)
        for a,b in bounds(n,p):
            recv,send=ctx.Pipe(duplex=False)
            proc=ctx.Process(target=worker,args=([x.name for x in blocks],n,a,b,steps,barrier,send))
            proc.start();send.close();procs.append(proc);readers.append(recv)
        results=[]
        for recv in readers:
            if not recv.poll(7200): raise RuntimeError('Worker timeout')
            results.append(recv.recv())
        for proc in procs:
            proc.join()
            if proc.exitcode: raise RuntimeError(f'Worker exit {proc.exitcode}')
        return hashlib.sha256(blocks[steps%2].buf[1:n+1]).hexdigest(),results
    finally:
        for recv in readers: recv.close()
        for proc in procs:
            if proc.is_alive(): proc.terminate()
            proc.join()
        for block in blocks: block.close();block.unlink()

def main():
    args=parser().parse_args()
    ipc=[r for r in load(2) if r['kind'] in ('trial','baseline_reference')]
    if not ipc or any(r['smoke']!=args.smoke for r in ipc): raise RuntimeError('Run matching Task 2 first')
    n,steps=ipc[0]['workload'],ipc[0]['steps']; expected=ipc[0]['output_sha256']
    if any(r['output_sha256']!=expected for r in ipc): raise RuntimeError('Task 2 output mismatch')
    def one(p,rep,t1=None):
        status(f'Task 3 p={p}, trial {rep}/3')
        row=trial(3,'shm',p,n,lambda:run(n,p,steps),t1,steps=steps,smoke=args.smoke,repetition=rep)
        if row['output_sha256']!=expected: raise RuntimeError('Shared-memory output differs from Task 2')
        emit(row); return row
    bases=[one(1,rep) for rep in range(1,4)]; t1=baseline(bases)
    for p in (2,4,8):
        group=[one(p,rep,t1) for rep in range(1,4)]
        old=median(r['e'] for r in ipc if r['p']==p); new=median(r['e'] for r in group)
        status(f'p={p}: IPC e={old:.6f}, SHM e={new:.6f}, reduction={old-new:+.6f}')

if __name__=='__main__':main()
