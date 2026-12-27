set -eu
work=build/synth
py(){ uv run --offline --with numpy --with scipy --with pillow python "$@" --synth; }
py train/take.py --lab --groove >"$work/take.log" 2>&1
py synth/check.py
py five/audio.py
py five/movie.py
py train/mixer.py --lab --groove --five
py five/syslog.py >"$work/syslog.txt"
"${BROWSER_PY:-python3}" train/test_train.py --lab --groove --five --synth
py five/verify.py
