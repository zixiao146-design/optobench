#!/bin/bash
# 从工作树根目录复核。只写本次新建的临时目录。
set -euo pipefail
export GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0 PIP_NO_INDEX=1 PYTHONNOUSERSITE=1
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
cd "$(git rev-parse --show-toplevel)"
root=$(pwd -P)
export PYTHONPATH="$root/src"
a=evaluations/microring_r31_audit
r3=evaluations/microring_physical_reasoning_r3
homebase="${OPTO_BASE:-$HOME/Desktop/光学设计agent}"
original="$homebase/optobench-physical-reasoning-r3"
python="${OPTO_PYTHON:-$homebase/optobench-microring-real-chips-r1/.venv-real/bin/python}"
if [[ ! -x "$python" ]]; then python=$(command -v python3.13); fi
work=$(mktemp -d /private/tmp/optobench-r31-verify.XXXXXXXX)
echo "本次输出 $work"
policy="(version 1)(allow default)(deny network*)(deny file-write* (subpath \"$root\") (subpath \"$original\"))"
case "${1:-}" in
    --public-only) args=(--public-only) ;;
    "")
        state="${OPTO_R3_STATE:-$original/.optobench-real-chips/r3}"
        state=$(cd "$state" && pwd -P)
        args=(--state "$state")
        policy="$policy(deny file-write* (subpath \"$state\"))"
        ;;
    *) echo "仅支持 --public-only 或无参数" >&2; exit 2 ;;
esac
offline_audit() {
    /usr/bin/sandbox-exec -p "$policy" "$python" -B "$@"
}
offline_audit -m evaluations.microring_physical_reasoning_r3.independent --out "$work/independent.json" > "$work/r3.log"
cmp "$work/independent.json" "$r3/results/independent.json"
offline_audit -m unittest -v evaluations.microring_r31_audit.test_audit
offline_audit -m evaluations.microring_r31_audit "${args[@]}" --out "$work/new"
offline_audit - "$a" "$work/new" <<'PY'
from pathlib import Path
from hashlib import sha256
import json
import sys

source,actual=map(Path,sys.argv[1:])
ref=json.loads((source/"verification.json").read_bytes())
new=json.loads((actual/"verification.json").read_bytes())
for key in ("archive","input_manifest","published_files","dev_choice","bootstrap"):
    if ref[key]!=new[key]:
        raise SystemExit("收据不同 "+key)
if new["scope"]=="全量" and (actual/"verification.json").read_bytes()!=(source/"verification.json").read_bytes():
    raise SystemExit("完整收据不一致")
if set(new["hashes"])!={p.name for p in actual.glob("*.csv")}:
    raise SystemExit("产物清单不完整")
for f,h in new["hashes"].items():
    data=(actual/f).read_bytes()
    if ref["hashes"][f]!=h or sha256(data).hexdigest()!=h or data!=(source/"tables"/f).read_bytes():
        raise SystemExit("逐字节核对失败 "+f)
print(new["scope"],"原版独立收据、单元测试和",len(new["hashes"]),"份 CSV 核对通过")
PY
