import csv, json, sys
cal, stats, out = sys.argv[1:4]
posts = list(csv.DictReader(open(cal, encoding="utf-8")))
st = json.load(open(stats, encoding="utf-8"))
card = {"bio": "Lena ✨ wirtualna stylistka AI z Krakowa | treści generowane przez AI", "trigger": "lnx_woman",
        "cechy": "shoulder-length copper hair; green eyes; light freckles",
        "miejsca": "Kraków Kazimierz café; Wisła boulevards; minimalist loft apartment; vintage shop on Józefa street",
        "stroje": "oversized beige knit sweater; black leather jacket and jeans; cream trench coat; chunky green cardigan",
        "emoji": "3", "zakazane": "polityka, dieta cud, kryptowaluty, porady medyczne i finansowe jako pewniki",
        "glos": "krótkie zdania, na ty, lekko ironiczna, ciepła; zwroty: serio, mały hack, no i pięknie",
        "nisza": "jesienno-zimowe stylizacje z second handów i małych polskich marek",
        "lejek": "link w bio do Wełniak.pl (afiliacja, kod LENA10 daje -10%)"}
j = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
html = open("template.html", encoding="utf-8").read().replace("__POSTS__", j(posts)).replace("__STATS__", j(st)).replace("__CARD__", j(card))
open(out, "w", encoding="utf-8").write(html)
print(out, len(html))
