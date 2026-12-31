#!/bin/zsh
set -eu
cd "${0:A:h}"
export PATH="/opt/homebrew/bin:/usr/bin:/bin:$PATH"
umask 077
[[ -x ./metalview && ./metalview -nt Render.swift ]] || swiftc Render.swift -o metalview
[[ -x ./window && ./window -nt Window.swift ]] || swiftc Window.swift -o window
exec python3 pilot.py
