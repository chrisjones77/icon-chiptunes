#!/bin/sh
set -eu
src=$(CDPATH= cd "$(dirname "$0")" && pwd)
cd "$src"
mkdir -p build
cd build
for edition in blister riot dam; do python "$src/$edition.py"; done
for title in Blistering Lodge-Riot Dam-Overdrive; do
  ffmpeg -nostdin -y -v error -i "$title.flac" -c:a aac -b:a 224k -movflags +faststart "$title.m4a"
done
for stage in lodge damstage paddles river; do python "$src/$stage.py"; done
python "$src/verify.py"
