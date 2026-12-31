"""Świece 4H z oficjalnego publicznego archiwum Binance (Amazon S3), bez kluczy i bez konta.

Archiwum dzienne pojawia się z opóźnieniem około doby, więc służy do badań, nie do sygnałów na żywo.
Sygnały na żywo daje skrypt Pine `pine/straznik7.pine`.
"""
import io
import json
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

BAZA = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot"
AKTYWA = ["BTC", "ETH", "ZEC", "LINK", "BAT", "UNI", "SOL"]
CACHE = Path(__file__).parent / ".cache"
H4 = 4 * 3600


def _pobierz(url):
    for proba in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            blad = e
        except OSError as e:
            blad = e
        time.sleep(2 ** proba)
    raise RuntimeError(f"nie udało się pobrać {url}: {blad}")


def parsuj_zip(tresc):
    """Zwraca listę [t, o, h, l, c, v], t w sekundach. Od 2025 r. archiwum podaje mikrosekundy."""
    with zipfile.ZipFile(io.BytesIO(tresc)) as z:
        tekst = z.read(z.namelist()[0]).decode()
    wyn = []
    for w in tekst.splitlines():
        p = w.split(",")
        if not p[0].isdigit():
            continue
        t = int(p[0])
        t = t // 1_000_000 if t > 10 ** 14 else t // 1000
        wyn.append([t] + [float(x) for x in p[1:6]])
    return wyn


def _miesiace(od, do):
    r, m = od
    while (r, m) <= do:
        yield r, m
        r, m = (r + 1, 1) if m == 12 else (r, m + 1)


def odswiez(aktywo, od=(2020, 1), teraz=None):
    """Dociąga brakujące miesiące i dni do lokalnego cache. Zwraca świece."""
    teraz = teraz or datetime.now(timezone.utc)
    CACHE.mkdir(exist_ok=True)
    plik = CACHE / f"{aktywo}_4h.json"
    stare = json.loads(plik.read_text()) if plik.exists() else []
    par = f"{aktywo}USDT"
    if stare:
        ost = datetime.fromtimestamp(stare[-1][0], timezone.utc)
        od = (ost.year, ost.month)
    urle = []
    for r, m in _miesiace(od, (teraz.year, teraz.month)):
        urle.append((r, m, f"{BAZA}/monthly/klines/{par}/4h/{par}-4h-{r}-{m:02d}.zip"))
    with ThreadPoolExecutor(8) as ex:
        paczki = list(ex.map(lambda u: _pobierz(u[2]), urle))
    dni = []
    for (r, m, _), p in list(zip(urle, paczki))[-2:]:
        if p is None:
            d = datetime(r, m, 1, tzinfo=timezone.utc)
            while d.month == m and d.date() < teraz.date():
                dni.append(f"{BAZA}/daily/klines/{par}/4h/{par}-4h-{d:%Y-%m-%d}.zip")
                d += timedelta(days=1)
    with ThreadPoolExecutor(8) as ex:
        paczki += list(ex.map(_pobierz, dni))
    mapa = {w[0]: w for w in stare}
    for p in paczki:
        if p:
            for w in parsuj_zip(p):
                mapa[w[0]] = w
    wyn = [mapa[t] for t in sorted(mapa)]
    plik.write_text(json.dumps(wyn))
    return wyn


def wczytaj(aktywo):
    plik = CACHE / f"{aktywo}_4h.json"
    return json.loads(plik.read_text()) if plik.exists() else odswiez(aktywo)


def dzienne(swiece):
    """Składa 4H w D1 (UTC). Niepełne dni odrzuca, żeby nie liczyć na świecy w trakcie."""
    wyn, dzien = [], []
    for w in swiece + [None]:
        if dzien and (w is None or w[0] // 86400 != dzien[0][0] // 86400):
            if len(dzien) == 6:
                wyn.append([dzien[0][0], dzien[0][1], max(x[2] for x in dzien), min(x[3] for x in dzien),
                            dzien[-1][4], sum(x[5] for x in dzien)])
            dzien = []
        if w is not None:
            dzien.append(w)
    return wyn


if __name__ == "__main__":
    for a in AKTYWA:
        s = odswiez(a)
        f = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")
        luki = sum(1 for x, y in zip(s, s[1:]) if y[0] - x[0] != H4)
        print(f"{a}: {len(s)} świec, {f(s[0][0])} do {f(s[-1][0])} UTC, luk: {luki}")
