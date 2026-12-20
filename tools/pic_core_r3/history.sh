set -e
out="$R/$A/history"
unset PYTHONPATH
cd "$T"
for dir in "$W" OptoBench-PIC-Core-*; do if test -d "$dir"; then (cd "$dir"; shasum -a 256 -c SHA256SUMS.txt > "$out/${dir##*/}.log"); fi;done
for n in 1 2; do
cd "$T"/OptoBench-PIC-Core-R${n}-*"/"
pkg=pic_core
if test $n = 2; then pkg=pic_models;fi
python3.13 -m venv "$T/r$n"
py="$T/r$n/bin/python"
"$py" -m pip install --no-index --require-hashes --find-links "$W" --find-links artifacts/pic_core_r1_1/wheels --find-links artifacts/pic_core_r2/wheels -r packages/$pkg/requirements.lock > "$out/pip$n.log"
"$py" -m pip check
cmd="tools/pic_core_r$n/verify_r$n.py"
"$py" -I "$cmd" --records --out "$out/r$n-published"
if test $n = 2;then "$py" -I "$cmd" --fresh --out "$out/r2-fresh"; "$py" -I tools/pic_core_r2/test_r2.py
else "$py" -I "$cmd" --out "$out/r1-fresh";fi
"$py" -I "$cmd" --records --source "$out/r$n-fresh" --out "$out/r$n-records"
done
