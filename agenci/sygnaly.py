"""Zamienia odpowiedź strażnika (run-pine-indicator, format columns) na listę zmian trendu.

  python -m agenci.sygnaly odpowiedz.json [ile_ostatnich_zamknietych_swiec]

Ostatni słupek odpowiedzi jest w trakcie, ale strażnik sam cofa się o jedną świecę ([1]),
więc jego wartości opisują ostatnią ZAMKNIĘTĄ świecę. Pilnuje tego plot czas_swiecy.
"""
import json
import sys
import time
from datetime import datetime, timezone

H4 = 4 * 3600
NAZWY = {1: "BUY", -1: "SELL", 2: "KONIEC LONGA", -2: "KONIEC SHORTA"}
MONETY = ["BTC", "ETH", "ZEC", "LINK", "BAT", "UNI", "SOL"]


def odczytaj(odp, ile=1, teraz=None):
    teraz = teraz or time.time()
    nazwa = {p["title"]: p["id"] for p in odp["metainfo"]["plots"]}
    v = {t: odp["values"]["plots"][i] for t, i in nazwa.items()}
    czasy = v["czas_swiecy"]
    # Ten sam symbol bywa powtórzony przy opóźnionej świecy: bierzemy każdą świecę raz.
    ostatnia = czasy[-1] / 1000
    if teraz < ostatnia + H4:
        raise ValueError("ostatnia świeca nie jest zamknięta, sygnał byłby przedwczesny")
    if teraz > ostatnia + 3 * H4:
        raise ValueError("dane są nieświeże, nie wysyłaj powiadomienia")
    wyn = []
    for k in range(len(czasy) - ile, len(czasy)):
        zamk = datetime.fromtimestamp(czasy[k] / 1000 + H4, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        for m in MONETY:
            s, e = int(v[f"{m}_syg"][k] or 0), int(v[f"{m}_emasyg"][k] or 0)
            if s:
                wyn.append({"moneta": m, "sygnal": NAZWY[s], "zrodlo": "Flip Zones", "cena": v[f"{m}_cena"][k], "zamkniecie": zamk})
            if e:
                wyn.append({"moneta": m, "sygnal": "BUY" if e > 0 else "SELL", "zrodlo": "EMA 20/100", "cena": v[f"{m}_cena"][k], "zamkniecie": zamk})
    return wyn


if __name__ == "__main__":
    w = odczytaj(json.load(open(sys.argv[1])), int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    for x in w:
        print(f"{x['sygnal']} {x['moneta']} {x['cena']} ({x['zrodlo']}, 4H, {x['zamkniecie']})")
    if not w:
        print("BRAK ZMIAN")
