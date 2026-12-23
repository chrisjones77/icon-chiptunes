from config import party_root
import numpy as np, cv2 as cv
from functools import lru_cache

party = party_root()


def load(n):
    return cv.imread(
        str(party / ("encore" if n == "hall" else "regalia") / (n + ".png"))
    )


def text(a, s, x, y, z, col=(195, 237, 255)):
    font = cv.FONT_HERSHEY_DUPLEX
    w, h = cv.getTextSize(s, font, z, 1)[0]
    cv.putText(a, s, (x - w // 2, y + h // 2), font, z, col, 1, cv.LINE_AA)


def frame(im, z=1, x=0.5, y=0.5):
    h, w = im.shape[:2]
    tw = min(w, h * 16 / 9) / z
    th = tw * 9 / 16
    return cv.warpAffine(
        im,
        np.array(
            [
                [1600 / tw, 0, -x * (w - tw) * 1600 / tw],
                [0, 900 / th, -y * (h - th) * 900 / th],
            ]
        ),
        (1600, 900),
        flags=cv.INTER_CUBIC,
        borderMode=cv.BORDER_REPLICATE,
    )


def label(pic, s, x, y):
    cv.rectangle(pic, (x - 22, y - 10), (x + 22, y + 10), (24, 19, 14), -1)
    text(pic, s, x, y, 0.43, (159, 227, 255))


tile = cv.resize(load("display"), (300, 300), interpolation=cv.INTER_AREA)
# Perforated rack cheeks, blocking duplicated views through the bays.
for xx in (21, 253):
    cv.rectangle(tile, (xx, 15), (xx + 25, 268), (31, 26, 24), -1)
    for yy in range(19, 266, 6):
        cv.line(tile, (xx + 3, yy), (xx + 22, yy), (12, 10, 8), 3)
        cv.line(tile, (xx + 3, yy + 2), (xx + 22, yy + 2), (45, 43, 53), 1)


@lru_cache(None)
def steel():
    f = np.tile(tile, (3, 4, 1))
    for j in range(12):
        x = 300 * (j % 4)
        y = 300 * (j // 4)
        label(f, "%02d" % (j + 1), x + 150, y + 281)
    return f


def wings():
    bg = cv.GaussianBlur(frame(load("hall")), (31, 31), 7)
    for left in [True, False]:
        x = 114 if left else 1400
        cv.rectangle(bg, (x, 0), (x + 85, 900), (24, 19, 17), -1)
        for j in range(7):
            u = x + 10 + j * 11
            for w, col in [
                (10, (12, 11, 9)),
                (8, (88, 43, 16) if left else (53, 48, 41)),
                (3, (142, 83, 32) if left else (98, 87, 74)),
            ]:
                cv.line(bg, (u, 0), (u, 900), col, w)
        for y in range(28, 900, 100):
            cv.rectangle(bg, (x, y), (x + 85, y + 9), (68, 74, 84), -1)
            cv.line(bg, (x, y), (x + 85, y), (124, 165, 210), 2)
            for xx in [x + 4, x + 81]:
                cv.circle(bg, (xx, y + 5), 3, (20, 20, 16), -1)
    return bg


base = wings().copy()
base[:, 200:1400] = steel()


def cabinet(pic):
    f = base.copy()
    for j in range(12):
        x = j % 4
        y = j // 4
        src = pic[y * 240 : y * 240 + 240, x * 320 : x * 320 + 320]
        u, v = 200 + x * 300 + 76, y * 300 + 55
        f[v : v + 110, u : u + 147] = cv.resize(
            src, (147, 110), interpolation=cv.INTER_AREA
        )
    return f
