set -eu
py(){ uv run --offline --with numpy --with scipy --with pillow python "$@"; }
cc -std=gnu89 -Wno-return-type -Wno-deprecated-non-prototype -I../icon/wrbg-pipe-release/qnx five/check.c -o build/five/check-art
build/five/check-art >build/five/art.raw
py five/audit.py
py five/audio.py
py five/movie.py
py train/mixer.py --lab --groove --five
py five/syslog.py >build/five/syslog.txt
"${BROWSER_PY:-python3}" train/test_train.py --lab --groove --five
