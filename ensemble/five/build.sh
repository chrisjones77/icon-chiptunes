set -eu
umask 077
: "${SOCKET:?Set SOCKET to a logged-in private compiler guest}"
: "${BASE:?Set BASE to an unmounted disk with no /pipe directory, or the choir show image for MIXED=1}"
base=$(cd "$(dirname "$BASE")" && pwd)/$(basename "$BASE")
tools="$PWD/../../icon-emu/target/release"
if [[ ${MIXED:-0} == 1 ]]; then
 mkdir -p build/encore
 cp build/synth/{hw.a,display.h} build/encore/
 cd build/encore
else
 cd build/five
fi
test ! -e "$1.img" && test ! -L "$1.img" || { echo "Choose a fresh disk name" >&2; exit 1; }
ci(){ "$tools/icon-ci" --socket "$SOCKET" "$@"; }

# A returned shell prompt does not imply guest command success. Use fresh
# object and executable names even on a previously used compiler guest.
tag=$(python3 -c 'import secrets;print(secrets.token_hex(3))')
compile(){
 local output
 output=$(ci run --timeout 420 "$1")
 printf '%s\n' "$output"
 if [[ "$output" != *"$2"* ]] || grep -Eiq 'error|fatal|failed' <<<"$output"; then
  echo "Guest tool failed: $1" >&2
  exit 1
 fi
}
ci floppy-new
for file in hw.a display.h ../../../icon/wrbg-pipe-release/qnx/font.h ../../five/art.h ../../five/marq.c; do
 name=$(basename "$file")
 case "$name" in hw.a) name="h$tag.a";; marq.c)
   name="m$tag.c"
   if [[ ${MIXED:-0} == 1 ]]; then
    { echo '#define MIXED 1'; cat "$file"; } > mixed.c
    file=mixed.c
   fi;; esac
 ci put fd "$file" "/$name" --text
 ci run "copy 2:/$name /tmp/$name"
done
ci run 'cd /tmp'
compile "cc /tmp/h$tag.a -core" 'Assembling'
compile "cc /tmp/m$tag.c -core" 'Assembling'
compile "cc /tmp/m$tag.o /tmp/h$tag.o s=4096 c=/tmp/m$tag" 'Total size is'
ci run "copy /tmp/m$tag 2:/marq"
ci get fd /marq "marq.$tag"
test -s "marq.$tag"
mv "marq.$tag" marq
(set -C; cat "$base" > "$1.img")
disk(){ "$tools/icon-cli" disk "$1.img" "${@:2}"; }
if [[ ${MIXED:-0} != 1 ]]; then disk "$1" mkdir /pipe; fi
disk "$1" put marq /pipe/marq
disk "$1" chmod /pipe/marq rwaem r--e- r--e-
disk "$1" get /pipe/marq check
cmp marq check
disk "$1" check
