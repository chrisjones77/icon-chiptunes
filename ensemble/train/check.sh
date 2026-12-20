set -eu
cc -O2 -std=gnu89 -Wno-return-type -Wno-deprecated-non-prototype -Wno-implicit-function-declaration -Wl,-dead_strip -Ibuild/train -I../icon/wrbg-pipe-release/qnx train/check.c -o build/train/check-unit
