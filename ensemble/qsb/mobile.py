"""Portrait edition with the same 5 Hz clock, original boot and nine DAC meters."""

import subprocess as sp
import textwrap
from PIL import Image, ImageDraw
from syslog_cut import (
    b,
    movie,
    panel,
    events,
    stamp,
    font,
    intro,
    length,
    navy,
    mid,
    ice,
    gold,
    mint,
    blue,
    dim,
    tips,
)


def mobile(f, wall):
    im = Image.new("RGB", (720, 1280), navy)
    im.paste(wall, (0, 0))
    d = ImageDraw.Draw(im)

    def text(x, y, s, c=ice, size=23, bold=0, edge=704):
        while font(size, bold).getlength(s) > edge - x:
            size -= 1
        assert size >= 16
        d.text((x, y), s, font=font(size, bold), fill=c, anchor="lt")

    d.rectangle((0, 270, 719, 273), fill=gold)
    text(17, 288, "QSB  /  5-BIT ICON VIDEO WALL", gold, 25, 1)
    text(579, 288, stamp(f), mint, 24, 1)
    p = panel(f)
    for dest, rect in [(325, (748, 9, 1321, 299)), (661, (1343, 9, 1910, 299))]:
        im.paste(p.crop(rect).resize((676, 321), Image.Resampling.LANCZOS), (22, dest))
    d.line((20, 652, 700, 652), fill=mid, width=3)
    d.rectangle((0, 987, 719, 1119), fill=mid)
    if f < 1110:
        text(18, 1000, "SYSLOG   /   RECONSTRUCTED", blue, 20, 1)
        for i, (t, src, msg) in enumerate([r for r in events if r[0] <= f][-3:]):
            y = 1029 + i * 30
            text(18, y, stamp(t), dim, 19)
            text(120, y, src, mint, 19, 1)
            text(217, y, msg, ice, 21)
    else:
        text(18, 1002, "POST-RUN   /   32 QNX RECEIPTS", mint, 22, 1)
        im.paste(p.crop((13, 108, 723, 194)).resize((685, 82)), (18, 1030))
    _, title, msg = next(r for r in reversed(tips) if f >= r[0] * 5)
    text(18, 1136, title, gold, 23, 1)
    lines = textwrap.wrap(msg, 47)
    assert len(lines) <= 3
    for i, line in enumerate(lines):
        text(18, 1171 + i * 32, line, ice, 24)
    return im


ff = ["ffmpeg", "-v", "error", "-y"]
decoder = ff + [
    "-i",
    movie,
    "-an",
    "-vf",
    "crop=1920:720:0:0,scale=720:270:flags=lanczos",
    "-pix_fmt",
    "rgb24",
    "-f",
    "rawvideo",
    "-",
]
# Make the silent lead-in explicit for players that ignore delayed audio tracks.
encoder = ff + [
    "-f",
    "rawvideo",
    "-pix_fmt",
    "rgb24",
    "-s",
    "720x1280",
    "-r",
    "5",
    "-i",
    "-",
    "-i",
    b / "QSB-5-Bit.mp4",
    "-map",
    "0:v",
    "-map",
    "1:a",
    "-af",
    "adelay=12000:all=1,atrim=duration=228.6",
    "-c:a",
    "aac",
    "-b:a",
    "128k",
    "-c:v",
    "libx264",
    "-profile:v",
    "main",
    "-level:v",
    "3.1",
    "-pix_fmt",
    "yuv420p",
    "-crf",
    "22",
    "-preset",
    "fast",
    "-g",
    "10",
    "-movflags",
    "+faststart",
    b / "QSB-Phone.mp4",
]
with sp.Popen(decoder, stdout=sp.PIPE) as src, sp.Popen(encoder, stdin=sp.PIPE) as dst:
    for f in range(length + intro):
        im = mobile(
            f, Image.frombytes("RGB", (720, 270), src.stdout.read(720 * 270 * 3))
        )
        if f == 69:
            im.save(b / "phone.png")
        dst.stdin.write(im.tobytes())
    dst.stdin.close()
    assert dst.wait() == src.wait() == 0
sp.run(
    ff
    + [
        "-i",
        movie,
        "-i",
        b / "QSB-Phone.mp4",
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-vf",
        "scale=960:540:flags=lanczos",
        "-c:v",
        "libx264",
        "-profile:v",
        "main",
        "-level:v",
        "3.1",
        "-crf",
        "22",
        "-preset",
        "fast",
        "-g",
        "10",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        b / "QSB-Wide.mp4",
    ],
    check=True,
)
