from film import cv, np, wall, d

times = [
    0,
    5,
    11,
    16,
    22,
    25,
    30,
    34,
    38,
    42,
    46,
    51,
    55,
    58,
    63,
    66,
    74,
    78,
    82,
    86,
    91,
    95,
    100,
    107,
    110,
    115,
    119,
    122,
    126,
    130,
    135,
    139,
    141,
    149,
]
samples = [wall[10 * i, 240:480, ::1, ::-1] for i in times]
grid = [cv.resize(a, (512, 96), interpolation=cv.INTER_AREA) for a in samples]
cv.imwrite(
    str(d / "scenes.jpg"), np.hstack([np.vstack(grid[:17]), np.vstack(grid[17:])])
)
tiles = wall[:, 240:476:4, ::4].reshape(1500, 59, 4, 80, 3).astype("int16")
for j in range(4):
    for k in range(j):
        diff = np.abs(tiles[:, :, j] - tiles[:, :, k]).mean(axis=(1, 2, 3))
        print(j, k, round(diff.min(), 2), sum(diff < 5))
        assert not (diff < 5).any()
