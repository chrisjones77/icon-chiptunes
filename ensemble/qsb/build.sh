#!/bin/bash
# Run from ensemble with a dedicated guest compiler and fresh runtime disk.
set -eu
umask 077
: "${tools:?}" "${BASE:?}" "${SOCKET:?}"
test ! -e build/qsb/live.img || { echo 'Preserve the previous build first' >&2; exit 1; }
python3 qsb/prepare.py
uv run --offline --with numpy python qsb/lists.py
cd build/qsb
ci(){ "$tools/icon-ci" --socket "$SOCKET" "$@"; }
compile(){
    local log
    log=$(ci run --timeout 420 "$1")
    printf '%s\n' "$log"
    [[ "$log" == *"$2"* ]] && ! grep -Eiq 'error|fatal|failed' <<<"$log"
}
ci floppy-new
tag=$(python3 -c 'import secrets;print(secrets.token_hex(3))')
for f in hw.a display.h ../../../icon/wrbg-pipe-release/qnx/font.h pitch.h sizes.h ../../qsb/pages.h sync.h blue.c; do
    n=$(basename "$f")
    case "$n" in hw.a) n=h$tag.a;; blue.c) n=m$tag.c;; esac
    ci put fd "$f" "/$n" --text
    ci run "copy 2:/$n /tmp/$n"
done
ci run 'cd /tmp'
compile "cc /tmp/h$tag.a -core" 'Assembling'
compile "cc /tmp/m$tag.c -core" 'Assembling'
compile "cc /tmp/m$tag.o /tmp/h$tag.o s=4096 c=/tmp/m$tag" 'Total size is'
ci run "copy /tmp/m$tag 2:/blue"
ci get fd /blue blue.$tag
test -s blue.$tag
disk(){ "$tools/icon-cli" disk live.$tag.img "$@"; }
cp "$BASE" live.$tag.img
disk mkdir /blue
disk put blue.$tag /blue/show
disk chmod /blue/show rwaem r--e- r--e-
for f in p{0..8} d*x[0-3]; do disk put "$f" /blue/$f; done
disk get /blue/show verify.$tag
cmp blue.$tag verify.$tag
disk check
mv live.$tag.img live.img
