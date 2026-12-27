"""The title capture is shared. Keep each performance and mix isolated."""
from pathlib import Path
import sys
build=Path(__file__).resolve().parents[1]/'build'
synth='--synth' in sys.argv
title=build/'five'
out=build/'synth' if synth else title
capture=(build/('synth' if synth else 'groove'))/'stage/build/capture'
music=out/('mix.flac' if synth else 'mix.wav')
song=capture/('band.flac' if synth else 'Pipe-Ten.wav')
