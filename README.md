# Empirical Scalability & Karp-Flatt Metric Analysis

**Student:** Zhaksylyk Turadil  
**ID:** 230103081  
**Instructor:** Sufyan Mustafa

## Run on your own machine (macOS/Linux)

Use standard CPython 3.9+ with the GIL enabled and Git. No third-party packages.

```bash
git init -b main
git config user.name 'Zhaksylyk Turadil'
git config user.email 'YOUR_REAL_GIT_EMAIL'
bash run_lab.sh
```

On macOS use `caffeinate -i bash run_lab.sh` instead of the last command to prevent idle sleep. The runner initializes the repository, commits each phase immediately, and saves the verification output (six commits minimum). It skips completed committed phases on restart. If interrupted, preserve the incomplete log outside the repository and rerun that phase. Never edit logs or Git timestamps.

## Experiments

1. GIL: deterministic SHA-256 proof-of-work and explicit Python modular exponentiation using prime gaps from a deterministic sieve. Full baseline calibrated to 720–900 seconds. On fewer than eight physical cores, sweep uses N/4 with a new matching baseline. Three shared one-worker process baselines and three trials per thread/process configuration at p=2,4,8 give 21 sweep trials. Calibration adds actual measured runs. Thread workers share one PID; their CPU and context-switch telemetry is collected once for the process, not summed as per-thread CPU time.
2. IPC: periodic 1D bytearray stencil, 500 steps, contiguous partitions and ghost cells exchanged via Pool.map. Target baseline 300s. Three trials per p=1,2,4,8.
3. SHM: same stencil and initial grid, two SharedMemory buffers, explicit barrier per step. Three trials per p=1,2,4,8. Every digest must match Task 2. Reports measured median Karp-Flatt differences.
4. Granularity: skewed Collatz work items, target baseline 240s, four baseline trials and six static/medium/fine configurations at p=4,8. Pool workers dynamically pull chunks; ordered output preserves hashes. Extra real trials if needed to reach 7000 seconds.

## Metrics

S(p)=T1/Tp; E(p)=S(p)/p; e(p)=(p*Tp-T1)/(T1*(p-1)), undefined for p=1. Parallel trials use the median of matching one-worker sweep trials. Baseline rows use their own elapsed times. Constant e suggests an algorithmic bottleneck; increasing e suggests overhead/imbalance; decreasing e may reflect cache effects or amortization. Actual trends are hardware-dependent.

JSONL records contain parent and worker PIDs, wall and CPU clocks, context switches, hardware metadata and deterministic SHA-256 output digests. Reused calibration baselines are explicitly marked and counted only once. The hash verifies output consistency, not cryptographic proof of hardware origin. The verifier checks trial counts, hashes, parity, metrics, telemetry structure and duration. The specified repetitions and per-trial times can substantially exceed the nominal 120-minute estimate. No artificial sleeps are used.

## Submission

After `VERIFICATION: PASS`, create an empty remote repository named `karp-flatt-lab` in your Git hosting account:

```bash
git remote add origin YOUR_REPOSITORY_URL
git push -u origin main
git log --oneline --reverse
```

Submit the remote URL, not this ZIP. `RESULTS.txt` is captured directly from the verifier. Development-only `--smoke` runs must be done in a separate disposable copy; normal verification rejects smoke logs. No logs are pre-generated in the delivered archive.
