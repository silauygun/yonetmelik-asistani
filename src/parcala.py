"""Yönetmelikleri maddelerine ayırır ve veri/maddeler.json dosyasına yazar.

Çalıştırma:  python src/parcala.py

Uzun maddeler fıkra sınırlarından bölünür. Cümle ortasından kesilmediği için
her parça tek başına anlamlıdır ve cevapta "Madde 28" diye gösterilebilir.
"""
import json
import re
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
EN_UZUN = 1100  # karakter

ADRES = "https://idari.adu.edu.tr/db/ogrenciisleri/tr/"
BELGELER = [
    ("yonetmelik", "Ön Lisans ve Lisans Eğitimi Yönetmeliği", "on-lisans-lisans-yonetmeligi.pdf",
     "05.08.2024", ADRES + "onlisans-ve-lisans-egitimi-yonetmeligi-1175"),
    ("sinav", "Sınav Uygulama Yönergesi", "sinav-uygulama-yonergesi.pdf",
     "29.04.2026", ADRES + "sinav-uygulama-yonergesi-12361"),
    ("ime", "İşletmede Mesleki Eğitim Yönergesi", "isletmede-mesleki-egitim-yonergesi.pdf",
     "17.07.2025", ADRES + "isletmede-mesleki-egitim-yonergesi-12582"),
    ("staj", "Uygulamalı Eğitimler Yönergesi", "uygulamali-egitimler-yonergesi.txt",
     "23.12.2021", ADRES + "uygulamali-egitimler-yonergesi-1200"),
    ("yaz", "Yaz Okulu Yönergesi", "yaz-okulu-yonergesi.pdf",
     "20.08.2026", ADRES + "yaz-okulu-yonergesi-1191"),
]
MADDE = re.compile(r"^(GEÇİCİ MADDE|MADDE)\s*(\d+)\s*[-–—:]*\s*(.*)$")
YENI_PARAGRAF = re.compile(r"^(\(\d+\)|[a-zçğıöşü]{1,2}\)|\d{2,3}-\d{2,3} )")
ATLA = re.compile(r"^(Aydın Adnan Menderes Üniversitesi \| |\d{1,2}$)")
BOLUM = re.compile(r"^[A-ZÇĞİÖŞÜ]+ BÖLÜM$")


def oku(yol: Path) -> list[str]:
    if yol.suffix == ".txt":
        ham = yol.read_text(encoding="utf-8")
    else:
        import pymupdf  # yalnızca belgeler değişince gerekir
        with pymupdf.open(yol) as pdf:
            ham = "\n".join(s.get_text(sort=True) for s in pdf)
    satirlar = [re.sub(r"\s+", " ", s).strip() for s in ham.split("\n")]
    satirlar = [s for s in satirlar if s and not ATLA.match(s)]
    # "İKİNCİ BÖLÜM" satırını ve hemen altındaki bölüm adını çıkar
    return [s for i, s in enumerate(satirlar)
            if not BOLUM.match(s) and not (i and BOLUM.match(satirlar[i - 1]))]


def baslik_mi(satir: str) -> bool:
    return len(satir) < 90 and satir[-1] not in ".;,:" and not YENI_PARAGRAF.match(satir) \
        and not re.search(r"\d{2}[./]\d{2}[./]\d{4}", satir)


def maddelere_ayir(satirlar):
    maddeler, onceki, ek = [], "", ""
    for s in satirlar:
        m = MADDE.match(s)
        if m:
            # Başlık, "MADDE n" satırının hemen üstündedir; önceki maddeye eklenmişse geri al.
            baslik = ""
            if maddeler and maddeler[-1]["p"] and baslik_mi(onceki) and maddeler[-1]["p"][-1].endswith(onceki):
                baslik = onceki
                p = maddeler[-1]["p"][-1][: -len(onceki)].strip()
                maddeler[-1]["p"][-1:] = [p] if p else []
            elif not maddeler:
                baslik = onceki
            if maddeler and m[1] == "MADDE" and int(m[2]) == 1:
                ek = "Ek-1 Protokol, "  # numara başa döndü: yönergenin ekindeki protokol
            no = f"{ek}{'Geçici Madde' if m[1] != 'MADDE' else 'Madde'} {m[2]}"
            maddeler.append({"no": no, "baslik": baslik, "p": [m[3]] if m[3] else []})
        elif maddeler:
            p = maddeler[-1]["p"]
            if YENI_PARAGRAF.match(s) or not p:
                p.append(s)
            else:
                p[-1] += " " + s
        onceki = s
    return maddeler


def bol(paragraflar):
    """Paragrafları sırayı bozmadan en fazla EN_UZUN karakterlik gruplara toplar."""
    grup, boy = [], 0
    for p in paragraflar:
        if grup and boy + len(p) > EN_UZUN:
            yield "\n".join(grup)
            grup, boy = [], 0
        grup.append(p)
        boy += len(p)
    if grup:
        yield "\n".join(grup)


def main():
    parcalar = []
    for kod, ad, dosya, tarih, url in BELGELER:
        satirlar = oku(KOK / "belgeler" / dosya)
        # Formlar ve boş sözleşme taslakları arama sonucunu kirletir; metin orada biter.
        son = next((i for i, s in enumerate(satirlar) if s in ("KONTENJAN", "EK 2")), len(satirlar))
        maddeler = maddelere_ayir(satirlar[:son])
        for m in maddeler:
            for i, metin in enumerate(bol(m["p"])):
                parcalar.append({"id": f"{kod}-{m['no'].replace(' ', '')}-{i + 1}", "belge": ad, "kod": kod,
                                 "madde": m["no"], "baslik": m["baslik"], "metin": metin,
                                 "tarih": tarih, "url": url})
        print(f"{ad}: {len(maddeler)} madde")
    (KOK / "veri").mkdir(exist_ok=True)
    (KOK / "veri" / "maddeler.json").write_text(
        json.dumps(parcalar, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Toplam {len(parcalar)} parça")


if __name__ == "__main__":
    main()
