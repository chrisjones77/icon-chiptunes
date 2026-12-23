from fixture import cabinet, cv, np
from pathlib import Path
import subprocess as sp, sys, json

d = Path(sys.argv[1])
dest = Path("render")
dest.mkdir(exist_ok=True)
audit = json.loads((d / "audit.json").read_text())
assert (
    audit["spread_us"] < 2000
    and len(audit["cells"]) == 12
    and all(not x["unknown"] for x in audit["cells"])
)
offset = audit["first_frame"]
wall = np.memmap(d / "wall.rgb", "u1", "r", shape=(1540, 720, 1280, 3))[
    offset : offset + 1500
]


def openvideo(label, size):
    return sp.Popen(
        "ffmpeg -n -v error -f rawvideo -pix_fmt bgr24 -s".split()
        + [size]
        + ["-r", "10", "-i", "-", "-i", str(d / "live.wav")]
        + "-map 0:v -map 1:a -c:v libx264 -preset veryfast -crf 14 -pix_fmt yuv420p -c:a aac -b:a 112k -movflags +faststart".split()
        + [dest / ("Leave-the-Light-On-" + label + ".mp4")],
        stdin=sp.PIPE,
    )


a = openvideo("ICON2-Cabinet", "1600x900")
b = openvideo("ICON2-Grid", "1280x720")
for k, pic in enumerate(wall):
    f = cv.cvtColor(pic, cv.COLOR_RGB2BGR)
    g = cabinet(f)
    if k in (5, 215, 735, 948):
        cv.imwrite(str(dest / f"Cabinet-{k}.png"), g)
    a.stdin.write(g.tobytes())
    b.stdin.write(f.tobytes())
for enc in [a, b]:
    enc.stdin.close()
    assert enc.wait() == 0
