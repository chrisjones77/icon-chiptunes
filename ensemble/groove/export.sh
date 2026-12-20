set -eu
work=build/groove
py() { uv run --offline --with numpy --with scipy --with pillow python "$@"; }
py train/take.py --lab --groove >"$work/take.log" 2>&1
py groove/render.py >"$work/render.log" 2>&1
py train/mixer.py --lab --groove >"$work/mixer.log" 2>&1
sh train/mux.sh groove Lab >"$work/mux.log" 2>&1
py wall/verify.py --lab --groove >"$work/verify.log" 2>&1
py lab/verify.py --lab --groove >>"$work/verify.log" 2>&1
"${BROWSER_PY:-python3}" train/test_train.py --lab --groove >"$work/browser.log" 2>&1
