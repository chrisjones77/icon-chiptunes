set -eu
cd build/synth
ffmpeg -v error -y -i stage/build/capture/band.flac -c:a aac -ar 44100 -b:a 192k -metadata title="The Pipe Says Who? (ICON2 Synth Edition)" -metadata artist="Wasi River Bluegrass" -movflags +faststart Pipe-Synth.m4a
ffmpeg -v error -y -ss 36 -i stage/build/capture/band.flac -t 24 -af 'afade=in:d=0.15,afade=out:st=23:d=1' -ar 44100 -c:a libmp3lame -b:a 192k Chorus.mp3
