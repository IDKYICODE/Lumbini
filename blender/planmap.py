"""Brochure plan pixels -> metres, with extra width and depth inserted at chosen plan lines (the enlarged house).
Each band (a, b, add) lies where no door or window jamb falls, so openings keep their size and rooms grow.
MX / MY move a position measured in the original (brochure-size) house to the same spot in the enlarged one."""
SX, SY = .3048 / 21.3, .3048 / 22.7
BX = ((96, 104, .4), (310, 330, .8), (511, 519, .5), (713, 721, 1.0), (735, 850, 1.9))
BY = ((195, 228, 1.4), (724, 740, .6), (1112, 1150, 1.2))
clip = lambda t: max(0., min(1., t))
def X(px): return round((px - 20) * SX + sum(w * clip((px - a) / (b - a)) for a, b, w in BX), 4)
def Y(py): return round((1330 - py) * SY + sum(w * clip((b - py) / (b - a)) for a, b, w in BY), 4)
def MX(x): return X(x / SX + 20)
def MY(y): return Y(1330 - y / SY)
def PY(y):
    """Plan pixel of a height y in metres (inverse of Y)."""
    lo, hi = 0., 1400.
    for _ in range(50): m = (lo + hi) / 2; lo, hi = (m, hi) if Y(m) > y else (lo, m)
    return (lo + hi) / 2
