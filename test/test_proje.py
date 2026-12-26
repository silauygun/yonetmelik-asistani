import csv
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "src"))
from ara import Arayici, kelimeler  # noqa: E402
from gemini import denetle  # noqa: E402

a = Arayici()


def test_turkce_kok():
    assert kelimeler("Devamsızlığı")[0] == kelimeler("DEVAMSIZLIK")[0] == "devam"


def test_kritik_sayilar_metinde():
    """Belge yanlış okunursa asistan yanlış bilgi verir; önemli değerleri sabitle."""
    metin = {}
    for p in a.parcalar:
        anahtar = f"{p['kod']}-{p['madde']}"
        metin[anahtar] = metin.get(anahtar, "") + " " + p["metin"]
    assert "%70" in metin["yonetmelik-Madde 28"] and "%80" in metin["yonetmelik-Madde 28"]
    assert "70 işgünü" in metin["ime-Ek-1 Protokol, Madde 3"]
    assert "20 iş gününden az" in metin["staj-Madde 15"]
    assert "en fazla üç ders" in metin["yaz-Madde 6"]


def test_beklenen_maddeler_var():
    with open(KOK / "test" / "sorular.csv", encoding="utf-8-sig") as f:
        for q in csv.DictReader(f, delimiter=";"):
            for b in q["beklenen"].split("|"):
                assert b == "YOK" or any(p["id"].startswith(b + "-") for p in a.parcalar), b


def test_kelime_aramasi():
    assert a.bul("tek ders sınavı", "kelime")[0]["id"].startswith("yonetmelik-Madde31-")


def test_uydurma_kaynak_elenir():
    p = a.parcalar[:2]
    c = denetle({"bulundu": True, "cevap": "x", "kaynaklar": ["uydurma-Madde99-1"]}, p)
    assert c["bulundu"] is False and c["kaynaklar"] == []
    c = denetle({"bulundu": True, "cevap": "x", "kaynaklar": [p[0]["id"], "uydurma"]}, p)
    assert c["bulundu"] is True and c["kaynaklar"] == [p[0]["id"]]
