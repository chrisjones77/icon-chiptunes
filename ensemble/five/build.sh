set -eu
umask 077
: "${SOCKET:?Set SOCKET to a logged-in private compiler guest}"
: "${BASE:?Set BASE to an unmounted disk with no /pipe directory}"
base=$(cd "$(dirname "$BASE")" && pwd)/$(basename "$BASE")
tools="$PWD/../../icon-emu/target/release"
cd build/five
test ! -e "$1.img" && test ! -L "$1.img" || { echo "Choose a fresh disk name" >&2; exit 1; }
ci(){ "$tools/icon-ci" --socket "$SOCKET" "$@"; }
ci floppy-new
for file in hw.a display.h ../../../icon/wrbg-pipe-release/qnx/font.h ../../five/art.h ../../five/marq.c; do
 name=$(basename "$file")
 ci put fd "$file" "/$name" --text
 ci run "copy 2:/$name /tmp/$name"
done
ci run 'cd /tmp'
ci run --timeout 420 'cc /tmp/hw.a -core'
ci run --timeout 420 'cc /tmp/marq.c -core'
ci run --timeout 420 'cc /tmp/marq.o /tmp/hw.o s=4096 c=/tmp/marq'
ci run 'copy /tmp/marq 2:/marq'
ci get fd /marq marq
(set -C; cat "$base" > "$1.img")
disk(){ "$tools/icon-cli" disk "$1.img" "${@:2}"; }
disk "$1" mkdir /pipe
disk "$1" put marq /pipe/marq
disk "$1" chmod /pipe/marq rwaem r--e- r--e-
disk "$1" get /pipe/marq check
cmp marq check
disk "$1" check
