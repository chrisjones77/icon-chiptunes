#!/bin/bash
# Run inside a fresh, private build directory with show.img and p0..p11.
set -eu
umask 077
here=$(cd "$(dirname "$0")" && pwd)
player="$here/../target/release/christmas"
: "${QNX_USER:?}" "${QNX_PASS:?}" "${ROM:?use an absolute path}"
test -x "$player" && test -f show.img && test -f "$ROM" || exit 1
test ! -e boot && test ! -e startup.log || exit 1
mkdir take
"$player" "$ROM" show.img startup > startup.log
(cd take && "$player" "$ROM" ../show.img performance > run.log)
