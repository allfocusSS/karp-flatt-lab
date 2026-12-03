import hashlib
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from common import *

MOD = 2147483647
MASK = (1 << 128) - 1

def prime_gaps(limit=4096):
    sieve=bytearray(b'\x01')*(limit+1)
    sieve[:2]=b'\x00\x00'
    for i in range(2,int(limit**0.5)+1):
        if sieve[i]:
            sieve[i*i::i]=b'\x00'*((limit-i*i)//i+1)
    primes=[i for i,v in enumerate(sieve) if v]
    return tuple(b-a for a,b in zip(primes,primes[1:]))

GAPS=prime_gaps()

def block(args):
    lo, hi, seed = args
    start = snapshot()
    total = 0
    hits = 0
    for i in range(lo, hi):
        raw = hashlib.sha256(f'{seed}:{i}'.encode()).digest()
        x = int.from_bytes(raw[:8], 'big') % MOD
        # Explicit Python square-and-multiply, rather than a large native pow call.
        exponent = 65537 + (raw[8] << 8) + raw[9] + GAPS[i % len(GAPS)]
        y = 1
        while exponent:
            if exponent & 1:
                y = y*x % MOD
            x = x*x % MOD
            exponent >>= 1
        total = (total + y + int.from_bytes(raw[16:], 'big')) & MASK
        hits += raw[0] == 0
    return total, hits, span(start, snapshot())

def run(n, p, mode, seed):
    executor = ThreadPoolExecutor if mode == 'threads' else ProcessPoolExecutor
    # More than one block per worker reduces accidental scheduling imbalance.
    start = snapshot()
    with executor(max_workers=p) as pool:
        results = list(pool.map(block, [(a,b,seed) for a,b in bounds(n, p*4)]))
    total = sum(x[0] for x in results) & MASK
    hits = sum(x[1] for x in results)
    acc = {}
    if mode == "threads":
        acc[os.getpid()] = dict(span(start, snapshot()), calls=len(results))
    else:
        merge_workers(acc, [x[2] for x in results])
    digest = hashlib.sha256(f'{n}:{total}:{hits}'.encode()).hexdigest()
    return digest, list(acc.values())

def measure(n, p, mode, seed, ref=None, **extra):
    return trial(1, mode, p, n, lambda: run(n,p,mode,seed), ref, **extra)

def main():
    args = parser().parse_args()
    seed = local_seed()
    n = 2000 if args.smoke else 100000
    if not args.smoke:
        # Probe, extrapolate, then validate the actual full single-worker run.
        for _ in range(8):
            start = time.perf_counter()
            run(n,1,'processes',seed)
            elapsed = time.perf_counter()-start
            status(f'Task 1 calibration: N={n:,}, measured={elapsed:.3f}s')
            if elapsed >= 2:
                n = max(1, int(n*810/elapsed)); break
            n *= 5
        for _ in range(5):
            row = measure(n,1,'processes',seed, scope='full-calibration', repetition=1, smoke=False)
            row['kind'] = 'calibration'
            emit(row)
            status(f'Full calibration N={n:,}: {row["elapsed"]:.2f}s')
            if 720 <= row['elapsed'] <= 900:
                break
            n = max(1,int(n*810/row['elapsed']))
        else:
            raise RuntimeError('Could not calibrate full baseline to 720–900 seconds')
    else:
        row = None
    sweep = n//4 if physical_cores() < 8 and not args.smoke else n
    bases = []
    for rep in range(1,4):
        if rep == 1 and row is not None and sweep == n:
            # Use the already measured full baseline without counting its duration twice.
            r = dict(row, kind='baseline_reference', scope='sweep', repetition=rep)
        else:
            r = measure(sweep,1,'processes',seed, scope='sweep', repetition=rep, smoke=args.smoke)
        bases.append(r); emit(r)
    t1 = baseline(bases)
    for mode in ('threads','processes'):
        for p in (2,4,8):
            for rep in range(1,4):
                status(f'Task 1 {mode} p={p}, trial {rep}/3')
                emit(measure(sweep,p,mode,seed,t1,scope='sweep',repetition=rep,smoke=args.smoke))

if __name__ == '__main__': main()
