#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ ! -d .git ]]; then git init -b main; fi
git config user.name 'Zhaksylyk Turadil'
if ! git config user.email >/dev/null; then echo 'Set real Git email: git config user.email "YOUR_EMAIL"' >&2; exit 1; fi
if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
  git add .gitignore README.md common.py task*.py verify_lab.py run_lab.sh logs/.gitkeep
  git commit -m 'Initialize Karp-Flatt scalability laboratory'
fi
mkdir -p logs
scripts=(task1_gil.py task2_ipc.py task3_shm.py task4_granularity.py)
for i in 1 2 3 4; do
  f="logs/task${i}.jsonl"
  if git ls-files --error-unmatch "$f" >/dev/null 2>&1; then
    if ! git diff --quiet HEAD -- "$f"; then echo "Committed log changed: $f" >&2; exit 1; fi
    echo "Task $i already committed; skipping"; continue
  fi
  if [[ -e "$f" ]]; then echo "Uncommitted log $f exists. Preserve it outside the repo before restarting this phase." >&2; exit 1; fi
  python3 -u "${scripts[$((i-1))]}" | tee "$f"
  git add "$f"
  git commit -m "Complete task $i with measured telemetry"
done
python3 verify_lab.py | tee RESULTS.txt
git add RESULTS.txt
git diff --cached --quiet || git commit -m 'Verify measured scaling and save results'
git log --oneline --reverse
