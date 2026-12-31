"""Rozliczanie prognoz z raportów: co przewidziałem, a co zrobił rynek.

Uruchom:  python nauka/rozlicz.py nauka/prognozy.json
Każda prognoza wskazuje plik OHLCV (JSON w formacie kolumnowym z TradingView: t,o,h,l,c).

Zasady liczenia (konserwatywne, żeby nie oszukiwać samego siebie):
- liczą się tylko świece, które OTWORZYŁY się po publikacji raportu;
- plan warunkowy short: najpierw retest (high >= dolna granica strefy), potem zamknięcie
  świecy pod poziomem wyzwalacza; zlecenie limit na cenie wejścia może się wypełnić
  dopiero na świecy PO wyzwalaczu;
- gdy w jednej świecy padł i stop, i TP, zakładamy, że pierwszy był stop;
- warianty: "plan" (limit jak w raporcie) i "rynek" (wejście na otwarciu świecy po wyzwalaczu),
  oba z wejściem najpóźniej na ostatniej świecy otwartej do `wazne_do`;
- prognoza kierunku rozlicza się tylko na świecy D1, której zamknięcie potwierdza sam plik.
Long liczony lustrzanie.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path


D1 = 86400


def _ts(s: str) -> int:
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def _iso(t: int) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M")


def _manage(bars, start, side, entry, stop, tps):
    """Prowadzi pozycję od świecy start. Zwraca (wynik w R, opis)."""
    risk = abs(stop - entry)
    if risk == 0:
        return 0.0, "zerowe ryzyko"
    half = 1.0 / len(tps)
    filled_tp, r_total = [], 0.0
    sign = -1 if side == "short" else 1
    for i in range(start, len(bars["t"])):
        h, l = bars["h"][i], bars["l"][i]
        hit_stop = h >= stop if side == "short" else l <= stop
        if hit_stop:  # konserwatywnie: stop przed TP w tej samej świecy
            left = 1.0 - half * len(filled_tp)
            r_total += left * -1.0
            return r_total, f"stop {_iso(bars['t'][i])} po TP: {filled_tp or 'brak'}"
        for k, tp in enumerate(tps):
            if k in filled_tp:
                continue
            if (l <= tp) if side == "short" else (h >= tp):
                filled_tp.append(k)
                r_total += half * sign * (tp - entry) / risk
        if len(filled_tp) == len(tps):
            return r_total, f"wszystkie TP do {_iso(bars['t'][i])}"
    # pozycja otwarta na końcu danych: wycena po ostatnim zamknięciu
    left = 1.0 - half * len(filled_tp)
    r_total += left * sign * (bars["c"][-1] - entry) / risk
    return r_total, f"otwarta (wycena na {_iso(bars['t'][-1])}), TP: {filled_tp or 'brak'}"


def score(p: dict, bars: dict) -> dict:
    pub, end = _ts(p["opublikowano"]), _ts(p["wazne_do"])
    idx = [i for i, t in enumerate(bars["t"]) if pub <= t <= end]
    out = {"id": p["id"], "aktywo": p["aktywo"], "kierunek_planu": p["kierunek"]}
    if not idx:
        return {**out, "status": "brak danych"}
    first, last = idx[0], idx[-1]
    ref = p["cena_przy_publikacji"]
    hi = max(bars["h"][i] for i in idx)
    lo = min(bars["l"][i] for i in idx)
    out.update({
        "okno": f"{_iso(bars['t'][first])} .. {_iso(bars['t'][last])}",
        "zmiana_do_konca_okna_pct": round((bars["c"][last] / ref - 1) * 100, 2),
        "max_wzrost_pct": round((hi / ref - 1) * 100, 2),
        "max_spadek_pct": round((lo / ref - 1) * 100, 2),
    })
    side = p["kierunek"]
    zlo, zhi = p["strefa"]
    retest = trig = None
    for i in idx:
        h, c = bars["h"][i], bars["c"][i]
        if retest is None and ((h >= zlo) if side == "short" else (bars["l"][i] <= zhi)):
            retest = i
        if retest is not None and ((c < p["wyzwalacz"]) if side == "short" else (c > p["wyzwalacz"])):
            trig = i
            break
    out["retest"] = _iso(bars["t"][retest]) if retest is not None else "nie"
    out["wyzwalacz"] = _iso(bars["t"][trig]) if trig is not None else "nie"
    out["warunki_niesprawdzalne"] = p.get("niesprawdzalne", [])
    if trig is None:
        out["status"] = "plan się nie uruchomił"
        return out
    # wariant plan: limit na cenie wejścia od świecy po wyzwalaczu
    fill = next((i for i in range(trig + 1, last + 1)
                 if ((bars["h"][i] >= p["wejscie"]) if side == "short" else (bars["l"][i] <= p["wejscie"]))), None)
    if fill is None:
        out["plan"] = "limit się nie wypełnił"
    else:
        r, opis = _manage(bars, fill, side, p["wejscie"], p["stop"], p["tp"])
        out["plan"] = {"R": round(r, 2), "opis": opis}
    if trig + 1 <= last:  # po wazne_do nie wchodzimy, tak samo jak w wariancie plan
        e = bars["o"][trig + 1]
        rr = [abs(tp - e) / abs(p["stop"] - e) for tp in p["tp"]]
        r, opis = _manage(bars, trig + 1, side, e, p["stop"], p["tp"])
        out["rynek"] = {"wejscie": e, "RR_przy_wejsciu": [round(x, 2) for x in rr],
                        "spelnia_min_2R": sum(rr) / len(rr) >= 2.0, "R": round(r, 2), "opis": opis}
    out["status"] = "plan się uruchomił"
    return out


def _d1_domknieta(bars: dict, t: int) -> bool:
    """Czy plik dowodzi, że świeca D1 otwarta w t była zamknięta w chwili pobrania?

    Dowodem jest świeca z kolejnego dnia albo zapis "pobrane RRRR-MM-DD [ok.] GG:MM UTC" w polu
    `zrodlo`, nie wcześniejszy niż koniec świecy. Zegar i data pliku nie są dowodem: mówią,
    kiedy uruchomiono skrypt lub zrobiono checkout, a nie kiedy pobrano cenę."""
    koniec = t + D1
    if any(x >= koniec for x in bars["t"]):
        return True
    m = re.search(r"pobrane (\d{4}-\d\d-\d\d) (?:ok\. )?(\d\d:\d\d) UTC", bars.get("zrodlo", ""))
    return m is not None and _ts(f"{m[1]}T{m[2]}:00Z") >= koniec


def score_kierunek(p: dict, bars: dict | None) -> dict:
    """Prognoza kierunku: p_wzrost = szansa, że zamknięcie świecy D1 z t_rozstrzygniecia
    będzie wyższe niż cena_odniesienia. Ocena: Brier (niżej = lepiej) dla modelu,
    dla stopy bazowej (wszystkie stany) i dla rzutu monetą (0,5)."""
    out = {"id": p["id"], "aktywo": p["aktywo"], "typ": "kierunek"}
    t_res = _ts(p["rozstrzygniecie"])
    if bars is None or t_res not in bars["t"]:
        return {**out, "status": "czeka na dane"}
    if not _d1_domknieta(bars, t_res):
        return {**out, "status": "świeca niepotwierdzona",
                "powod": f"plik nie dowodzi, że świeca D1 z {_iso(t_res)} jest zamknięta; pobierz dane "
                         f"ponownie po {_iso(t_res + D1)} UTC razem ze świecą z następnego dnia"}
    c = bars["c"][bars["t"].index(t_res)]
    wynik = 1.0 if c > p["cena_odniesienia"] else 0.0
    b = lambda q: round((q - wynik) ** 2, 4)  # noqa: E731
    return {**out, "status": "rozliczona", "zamkniecie": c, "wzrost": bool(wynik),
            "brier_model": b(p["p_wzrost"]), "brier_baza": b(p["p_baza"]), "brier_moneta": b(0.5)}


def podsumuj(wyniki: list[dict]) -> dict:
    r = [w for w in wyniki if w.get("typ") == "kierunek" and w["status"] == "rozliczona"]
    if not r:
        return {"rozliczone_kierunkowe": 0}
    m = lambda k: round(sum(w[k] for w in r) / len(r), 4)  # noqa: E731
    return {"rozliczone_kierunkowe": len(r), "brier_model": m("brier_model"),
            "brier_baza": m("brier_baza"), "brier_moneta": m("brier_moneta"),
            "uwaga": "prognozy z tego samego tygodnia są silnie skorelowane; liczy się liczba tygodni"}


def main(path: str) -> None:
    base = Path(path).parent
    prognozy = json.loads(Path(path).read_text(encoding="utf-8"))
    wyniki = []
    for p in prognozy:
        f = base / p["dane"] if p.get("dane") else None
        bars = json.loads(f.read_text(encoding="utf-8")) if f and f.exists() else None
        w = score_kierunek(p, bars) if p.get("typ") == "kierunek" else score(p, bars)
        wyniki.append(w)
        print(json.dumps(w, ensure_ascii=False, indent=2))
    print(json.dumps({"podsumowanie": podsumuj(wyniki)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "nauka/prognozy.json")
