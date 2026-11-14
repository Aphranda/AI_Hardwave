"""分布距离：KS / Wasserstein-1 / Jensen-Shannon（纯 Python，无第三方依赖）。"""

from __future__ import annotations

import math


def ks(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    xs = sorted(set(a) | set(b))
    d = 0.0
    for x in xs:
        fa = sum(1 for v in a if v <= x) / len(a)
        fb = sum(1 for v in b if v <= x) / len(b)
        d = max(d, abs(fa - fb))
    return round(d, 4)


def wasserstein(a: list[float], b: list[float]) -> float:
    if not a or not b:
        return 0.0
    sa, sb = sorted(a), sorted(b)
    n = max(len(sa), len(sb))
    va = _quantiles(sa, n)
    vb = _quantiles(sb, n)
    return round(sum(abs(x - y) for x, y in zip(va, vb)) / n, 4)


def _quantiles(xs: list[float], n: int) -> list[float]:
    if len(xs) == 1:
        return [xs[0]] * n
    out = []
    for i in range(n):
        pos = i * (len(xs) - 1) / (n - 1)
        lo = int(math.floor(pos))
        hi = min(lo + 1, len(xs) - 1)
        frac = pos - lo
        out.append(xs[lo] * (1 - frac) + xs[hi] * frac)
    return out


def js(a: list[float], b: list[float], bins: int = 8) -> float:
    if not a or not b:
        return 0.0
    lo = min(min(a), min(b))
    hi = max(max(a), max(b))
    if hi - lo < 1e-12:
        return 0.0

    def hist(xs):
        h = [0] * bins
        for x in xs:
            i = min(bins - 1, int((x - lo) / (hi - lo) * bins))
            h[i] += 1
        tot = sum(h) or 1
        return [c / tot for c in h]

    pa, pb = hist(a), hist(b)
    pm = [(x + y) / 2 for x, y in zip(pa, pb)]

    def kl(p, q):
        return sum(x * math.log(x / y, 2) for x, y in zip(p, q) if x > 0 and y > 0)

    return round(0.5 * kl(pa, pm) + 0.5 * kl(pb, pm), 4)
