"""Sistemi test sorularıyla ölçer.

python src/olc.py            -> yalnızca arama (anahtar yoksa kelime araması)
python src/olc.py --cevap    -> cevapları da üretir, raporlar/cevaplar.csv'ye yazar
"""
import csv
import json
import sys
import time
from pathlib import Path

from ara import YONTEM, Arayici
from gemini import Gemini, anahtar

KOK = Path(__file__).resolve().parent.parent
RAPOR = KOK / "raporlar"


def dogru_sira(sonuclar, beklenen):
    """Beklenen maddenin sonuçlardaki sırası (1'den başlar), yoksa None."""
    hedef = tuple(b + "-" for b in beklenen.split("|"))
    return next((i for i, p in enumerate(sonuclar, 1) if p["id"].startswith(hedef)), None)


def arama_olcumu(a, sorular, vektorler):
    yontemler = ["kelime"] + (["anlam", "birlesik"] if vektorler else [])
    sonuc = {}
    for y in yontemler:
        s = [dogru_sira(a.bul(q["soru"], y, 6, vektorler.get(q["soru"])), q["beklenen"]) for q in sorular]
        n = len(s)
        sonuc[y] = {"ilk1": sum(x == 1 for x in s) / n, "ilk3": sum(bool(x and x <= 3) for x in s) / n,
                    "ilk6": sum(bool(x) for x in s) / n, "mrr": sum(1 / x for x in s if x) / n}
        print(f"{y:9} ilk 1: %{100 * sonuc[y]['ilk1']:.0f}  ilk 3: %{100 * sonuc[y]['ilk3']:.0f}  "
              f"ilk 6: %{100 * sonuc[y]['ilk6']:.0f}  MRR: {sonuc[y]['mrr']:.2f}")
        for q, x in zip(sorular, s):
            if not x:
                print("     bulunamadı:", q["soru"])
    return sonuc


def cevap_olcumu(a, g, sorular, vektorler):
    satirlar = []
    for i, q in enumerate(sorular, 1):
        p = a.bul(q["soru"], YONTEM, 6, vektorler.get(q["soru"]))
        c = g.cevapla(q["soru"], p, deneme=6)
        yok = q["beklenen"] == "YOK"
        kaynak_tamam = not c["bulundu"] if yok else any(
            k.startswith(tuple(b + "-" for b in q["beklenen"].split("|"))) for k in c["kaynaklar"])
        satirlar.append({"soru": q["soru"], "beklenen": q["beklenen"], "cevap": c["cevap"],
                         "kaynaklar": " | ".join(c["kaynaklar"]), "kaynak_dogru": int(kaynak_tamam),
                         "cevap_dogru_mu": ""})
        print(f"{i}/{len(sorular)} {'+' if kaynak_tamam else '-'} {q['soru']}")
        time.sleep(4)  # ücretsiz katmanın dakikalık sınırını aşmamak için
    with open(RAPOR / "cevaplar.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, satirlar[0].keys(), delimiter=";")
        w.writeheader()
        w.writerows(satirlar)
    var = [s for s in satirlar if s["beklenen"] != "YOK"]
    yok = [s for s in satirlar if s["beklenen"] == "YOK"]
    sonuc = {"dogru_kaynak": f"{sum(s['kaynak_dogru'] for s in var)}/{len(var)}",
             "bilmiyorum_diyebilme": f"{sum(s['kaynak_dogru'] for s in yok)}/{len(yok)}"}
    print("\nDoğru maddeyi kaynak gösterme:", sonuc["dogru_kaynak"])
    print("Cevabı olmayan soruda 'bulamadım' deme:", sonuc["bilmiyorum_diyebilme"])
    print("Şimdi cevapları kendin oku: streamlit run src/degerlendir.py")
    return sonuc


def main():
    with open(KOK / "test" / "sorular.csv", encoding="utf-8-sig") as f:
        sorular = list(csv.DictReader(f, delimiter=";"))
    cevaplanabilir = [q for q in sorular if q["beklenen"] != "YOK"]
    a, k = Arayici(), anahtar()
    g = Gemini(k) if k else None
    vektorler = {}
    if g and a.vektor is not None:
        vektorler = {q["soru"]: g.soru_vektoru(q["soru"], deneme=6) for q in sorular}
    else:
        print("Vektörler ya da API anahtarı yok, yalnızca kelime araması ölçülüyor.\n")
    RAPOR.mkdir(exist_ok=True)
    sonuc = {"soru_sayisi": len(cevaplanabilir), "arama": arama_olcumu(a, cevaplanabilir, vektorler)}
    ogrenci = [q for q in cevaplanabilir if q["yazan"] == "ogrenci"]
    if ogrenci:
        print(f"\nYalnızca öğrencinin yazdığı {len(ogrenci)} soru:")
        sonuc["arama_ogrenci"] = arama_olcumu(a, ogrenci, vektorler)
    if "--cevap" in sys.argv:
        if not g:
            sys.exit("Cevap ölçümü için GEMINI_API_KEY gerekli.")
        print(f"\nCevaplar üretiliyor (arama: {YONTEM})")
        sonuc["yontem"] = YONTEM
        sonuc["cevap"] = cevap_olcumu(a, g, sorular, vektorler)
    (RAPOR / "sonuclar.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
