"""Metody wejścia i symulator. Te same reguły co w pine/laboratorium.pine.

Sygnał na zamknięciu świecy i, transakcja na otwarciu i+1. Stop liczony wewnątrz świecy,
przy luce po cenie otwarcia. Funding na perpetualach NIE jest liczony (brak danych).
"""
import math

import numpy as np

PROWIZJA = 0.001
POSLIZG = {"BTC": 0.0002, "ETH": 0.0002}
POSLIZG_ALT = 0.0005


def ema(x, n):
    """Jak ta.ema: start od SMA z pierwszych n wartości."""
    y = np.full(len(x), np.nan)
    if len(x) < n:
        return y
    y[n - 1] = np.mean(x[:n])
    a = 2 / (n + 1)
    for i in range(n, len(x)):
        y[i] = a * x[i] + (1 - a) * y[i - 1]
    return y


def rma(x, n):
    y = np.full(len(x), np.nan)
    if len(x) < n:
        return y
    y[n - 1] = np.mean(x[:n])
    for i in range(n, len(x)):
        y[i] = (x[i] + (n - 1) * y[i - 1]) / n
    return y


def atr(h, l, c, n):
    pc = np.concatenate([[np.nan], c[:-1]])
    tr = np.fmax(h - l, np.fmax(np.abs(h - pc), np.abs(l - pc)))
    return rma(tr, n)


def rsi(c, n=14):
    d = np.diff(c)
    up, dn = rma(np.maximum(d, 0), n), rma(np.maximum(-d, 0), n)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(dn == 0, 100.0, 100 - 100 / (1 + up / dn))
    r[np.isnan(up)] = np.nan
    return np.concatenate([[np.nan], r])


def supertrend(h, l, c, mnoznik=3.0, n=10):
    a = atr(h, l, c, n)
    src = (h + l + c) / 3
    st = np.ones(len(c), int)
    d = g = np.nan
    for i in range(len(c)):
        if np.isnan(a[i]):
            continue
        ds, gs = src[i] - mnoznik * a[i], src[i] + mnoznik * a[i]
        dp = ds if np.isnan(d) else d
        gp = gs if np.isnan(g) else g
        pc = c[i - 1] if i else np.nan
        sp = st[i - 1] if i else 1
        d = max(ds, dp) if pc > dp else ds
        g = min(gs, gp) if pc < gp else gs
        st[i] = 1 if sp == -1 and c[i] > gp else -1 if sp == 1 and c[i] < dp else sp
    gotowy = ~np.isnan(np.concatenate([[np.nan], a[:-1]]))
    pop = np.concatenate([[1], st[:-1]])
    return st, gotowy & (st != pop)


def _na_sto(v, lo, hi):
    return np.clip((v - lo) / (hi - lo) * 100, 0, 100)


def ocena(o, h, l, c, k):
    """Ocena odwrócenia 0-100 ze SuperTrend Flip Zones 2.0."""
    a, e34, e200 = atr(h, l, c, 10), ema(c, 34), ema(c, 200)
    z = np.maximum(h - l, 1e-12)
    pol = (c - l) / z if k == 1 else (h - c) / z
    kor = np.maximum(k * (c - o), 0) / z
    sw = 0.5 * _na_sto(pol, 0, 0.85) + 0.5 * _na_sto(kor, 0, 0.7)
    rez = np.where(np.isnan(e200), 50, _na_sto(k * (c - e200) / a, -2, 4))
    e5 = np.concatenate([np.full(5, np.nan), e34[:-5]])
    nach = np.where(np.isnan(e5), 0, (e34 - e5) / a)
    tr = np.where(np.isnan(e34), 50, _na_sto((k * (c - e34) / a + k * nach) * 0.5, -0.8, 0.8))
    return 0.4 * rez + 0.4 * tr + 0.2 * sw


def _kroczace(x, n, f):
    """Ekstremum z n POPRZEDNICH świec (bez bieżącej)."""
    y = np.full(len(x), np.nan)
    if len(x) > n:
        y[n:] = f(np.lib.stride_tricks.sliding_window_view(x, n), axis=1)[:-1]
    return y


def cel(metoda, sw, p):
    """Docelowa pozycja (-1, 0, 1) na zamknięciu każdej świecy."""
    o, h, l, c = (sw[:, k] for k in (1, 2, 3, 4))
    n = len(c)
    if metoda in ("st", "st_ocena"):
        st, flip = supertrend(h, l, c, p.get("mnoznik", 3.0))
        w = np.zeros(n, int)
        if metoda == "st_ocena":
            up, dn = ocena(o, h, l, c, 1), ocena(o, h, l, c, -1)
        akt = 0
        for i in range(n):
            if flip[i]:
                akt = int(st[i])
                if metoda == "st_ocena" and not (up[i] if akt == 1 else dn[i]) >= p.get("prog", 65):
                    akt = 0
            w[i] = akt
        return w
    if metoda == "donchian":
        hw, lw = _kroczace(h, p["we"], np.max), _kroczace(l, p["we"], np.min)
        hx, lx = _kroczace(h, p["wy"], np.max), _kroczace(l, p["wy"], np.min)
        w = np.zeros(n, int)
        akt = 0
        for i in range(n):
            akt = 1 if c[i] > hw[i] else -1 if c[i] < lw[i] else 0 if akt == 1 and c[i] < lx[i] \
                else 0 if akt == -1 and c[i] > hx[i] else akt
            w[i] = akt
        return w
    if metoda == "ema":
        s, d = ema(c, p["s"]), ema(c, p["w"])
        return np.where(np.isnan(d), 0, np.where(s > d, 1, -1))
    if metoda == "glos":
        suma = (cel("st", sw, {}) + cel("donchian", sw, {"we": 55, "wy": 20})
                + cel("ema", sw, {"s": 20, "w": 100}))
        return np.where(suma >= 2, 1, np.where(suma <= -2, -1, 0))
    if metoda == "rsi_cofniecie":
        r, e = rsi(c), ema(c, 200)
        w = np.zeros(n, int)
        akt = 0
        for i in range(1, n):
            if r[i] > 40 >= r[i - 1] and c[i] > e[i]:
                akt = 1
            elif r[i] < 60 <= r[i - 1] and c[i] < e[i]:
                akt = -1
            elif akt == 1 and (r[i] > 70 or c[i] < e[i]) or akt == -1 and (r[i] < 30 or c[i] > e[i]):
                akt = 0
            w[i] = akt
        return w
    if metoda == "momentum":
        # Większość znaków zwrotu z podanych okien (w świecach). Przed rozruchem najdłuższego okna: 0.
        glosy = np.zeros(n)
        for okno in p["okna"]:
            glosy[okno:] += np.sign(c[okno:] - c[:-okno])
        glosy[:max(p["okna"])] = 0
        return np.sign(glosy).astype(int)
    raise ValueError(f"nieznana metoda: {metoda}")


def symuluj(sw, cele, aktywo, kierunek="oba", ryzyko=0.01, stop_atr=3.0):
    """Zwraca (zwroty na świecę, ekspozycja, lista wyników transakcji jako % kapitału)."""
    o, h, l, c = (sw[:, k] for k in (1, 2, 3, 4))
    a = atr(h, l, c, 14)
    if kierunek == "long":
        cele = np.maximum(cele, 0)
    koszt = PROWIZJA + POSLIZG.get(aktywo, POSLIZG_ALT)
    kap, poz, stop, start_tr = 1.0, 0.0, 0.0, 1.0
    zw, eksp, tr = np.zeros(len(c)), np.zeros(len(c)), []

    def zamknij(cena, ref):
        nonlocal kap, poz
        kap += poz * (cena - ref) - abs(poz) * cena * koszt
        tr.append(kap / start_tr - 1)
        poz = 0.0

    for i in range(1, len(c)):
        przed, ref = kap, c[i - 1]
        zmiana = i >= 2 and cele[i - 1] != cele[i - 2]
        if zmiana:
            k = int(cele[i - 1])
            if poz and np.sign(poz) != k:
                zamknij(o[i], ref)
            if k and not poz and a[i - 1] > 0 and kap > 0:
                odl = a[i - 1] * stop_atr
                ile = min(kap * ryzyko / odl, 0.95 * kap / o[i])
                start_tr = kap
                kap -= ile * o[i] * koszt
                poz, stop, ref = k * ile, c[i - 1] - k * odl, o[i]
        if poz > 0 and l[i] <= stop:
            zamknij(min(o[i], stop), ref)
        elif poz < 0 and h[i] >= stop:
            zamknij(max(o[i], stop), ref)
        elif poz:
            kap += poz * (c[i] - ref)
        zw[i] = kap / przed - 1
        eksp[i] = poz * c[i] / kap
    return zw, eksp, tr


def t_stat(x):
    x = np.asarray(x, float)
    s = x.std(ddof=1) if len(x) > 2 else 0
    return float(x.mean() / s * math.sqrt(len(x))) if s > 0 else 0.0
