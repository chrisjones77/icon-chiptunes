set -eu
work=build/train
if [ "${1:-}" = --lab ]; then work=build/lab; fi
run_python() {
    uv run --offline --with numpy --with scipy --with pillow python "$@"
}
run_python train/take.py "$@" >"$work/take.log" 2>&1
run_python train/plates.py "$@" >"$work/plates.log" 2>&1
run_python train/mixer.py "$@" >"$work/mix.log" 2>&1
if [ "$work" = build/lab ]; then
    sh train/mux.sh lab Lab >"$work/mux.log" 2>&1
    run_python wall/verify.py --lab >"$work/verify.log" 2>&1
    run_python lab/verify.py --lab >>"$work/verify.log" 2>&1
    exit 0
fi
sh train/mux.sh >"$work/mux.log" 2>&1
run_python wall/verify.py --train >"$work/verify.log" 2>&1
