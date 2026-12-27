import json
from film import d, cv, np, sp, P, wall, mode, cabinet
import hashlib

movie = d / "Christmas-Wall-Syslog.mp4"
cap = cv.VideoCapture(str(movie))
assert cap.get(7) == 1600 and cap.get(5) == 10


def tag(i):
    i = i * 2 if i < 100 else i + 100
    if i < 22:
        return "title"
    if i < 85:
        return "boot"
    if i < 115:
        return "shell"
    if i < 140:
        return "launch"
    if i < 200:
        return "sync"
    return mode(i - 200)


cuts = [i for i in range(1600) if i == 0 or tag(i) != tag(i - 1)]
pics = []
markers = [
    5,
    55,
    78,
    90,
    105,
    114,
    132,
    138,
    155,
    191,
    204,
    257,
    318,
    325,
    335,
    411,
    450,
    702,
    945,
    970,
    1146,
    1378,
    1575,
    1665,
]
markers = [i // 2 if i < 200 else i - 100 for i in markers]
errs = []
near = []
new = 0
prev = None
for i in range(1600):
    ok, img = cap.read()
    assert ok and img.shape == (900, 1600, 3)
    small = cv.resize(img, (400, 225), interpolation=cv.INTER_AREA)
    if i in markers:
        pics.append(small)
    if i:
        delta = cv.absdiff(small, prev).mean()
        if delta > 1:
            new += 1
    prev = small
    if i >= 100:
        if tag(i) == "grid":
            ref = cv.resize(wall[i - 100], (1600, 900), interpolation=cv.INTER_NEAREST)
            roi = img
        elif tag(i) == "cabinet":
            ref = cabinet(wall[i - 100, :, :, ::-1])[:, :, ::-1]
            roi = img
        else:
            ref = cv.resize(wall[i - 100], (944, 531), interpolation=cv.INTER_AREA)
            roi = img[150:681, 40:984]
        errs.append(cv.absdiff(ref, roi[:, :, ::-1]).mean())
        if i in [225 + j * 125 for j in range(11)]:
            near.append(
                cv.resize(img[125:780, 1000:], (240, 262), interpolation=cv.INTER_AREA)
            )
    if i in [57, 69, 94, 225, 235, 605, 1475]:
        cv.imwrite(str(d / f"frame{i}.jpg"), img)
cv.imwrite(
    str(d / "sheet.jpg"),
    np.vstack([np.hstack(pics[i : i + 4]) for i in range(0, len(pics), 4)]),
)
cv.imwrite(
    str(d / "handoffs.jpg"),
    np.vstack(
        [
            np.hstack((near + [np.zeros_like(near[0])])[i : i + 4])
            for i in range(0, 12, 4)
        ]
    ),
)
audio = np.frombuffer(
    sp.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            movie,
            "-vn",
            "-ar",
            "22050",
            "-f",
            "f32le",
            "-",
        ]
    ),
    "f",
)[220500 : 220500 + 3307500]
ref = np.fromfile("take/live.wav", "<i2", offset=44)
corr = np.corrcoef(audio, ref)[0, 1]
h = lambda p: hashlib.sha256(P(p).read_bytes()).hexdigest()
res = dict(
    movie=h(movie),
    audio_source=h("take/live.wav"),
    frames=1600,
    segments=[(i, tag(i)) for i in cuts],
    changes=new,
    max_screen_mae=max(errs),
    corr=float(corr),
    shots=markers,
)
(d / "check.json").write_text(json.dumps(res, indent=2))
print(len(cuts), new, max(errs), corr)
assert len(near) == 11 and corr > 0.99 and max(errs) < 12
