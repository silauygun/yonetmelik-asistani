"""Soruya en yakın maddeleri bulur: kelime araması, anlam araması ve ikisinin birleşimi."""
import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np

# Uygulamanın kullandığı arama yöntemi: "kelime", "anlam" veya "birlesik"
YONTEM = "anlam"

VERI = Path(__file__).resolve().parent.parent / "veri"

DURAK = set("""ve veya ile bir bu şu o da de için ki mi mı mu mü ne nasıl kaç hangi olan olarak ben benim bana
var yok gibi daha en çok her ise ya diye olur oluyor olabilir miyim mıyım acaba şey bi""".split())


def kelimeler(metin: str) -> list[str]:
    """Küçük harfe çevirir, kelimelerin ilk 5 harfini alır.

    Türkçe sondan eklemeli olduğu için ilk 5 harf basit bir kök bulma yöntemidir:
    "devamsızlık", "devamsızlığı" -> "devam".
    """
    metin = metin.replace("I", "ı").replace("İ", "i").lower()
    return [k[:5] for k in re.findall(r"[a-zçğıöşüâîû0-9]+", metin) if k not in DURAK]


class BM25:
    """Klasik kelime araması: nadir kelimeye çok, uzun belgeye az puan verir."""

    def __init__(self, metinler, k1=1.5, b=0.75):
        self.belge = [Counter(kelimeler(m)) for m in metinler]
        self.boy = np.array([sum(c.values()) for c in self.belge])
        self.k1, self.b = k1, b
        gecen = Counter(k for c in self.belge for k in c)
        n = len(metinler)
        self.idf = {k: math.log(1 + (n - s + 0.5) / (s + 0.5)) for k, s in gecen.items()}

    def skor(self, soru):
        s = np.zeros(len(self.belge))
        norm = self.k1 * (1 - self.b + self.b * self.boy / self.boy.mean())
        for k in set(kelimeler(soru)):
            if k in self.idf:
                tf = np.array([c[k] for c in self.belge])
                s += self.idf[k] * tf * (self.k1 + 1) / (tf + norm)
        return s


class Arayici:
    def __init__(self):
        self.parcalar = json.loads((VERI / "maddeler.json").read_text(encoding="utf-8"))
        self.bm25 = BM25([f"{p['belge']} {p['baslik']} {p['baslik']} {p['metin']}" for p in self.parcalar])
        self.vektor = None
        yol = VERI / "vektorler.npz"
        if yol.exists():
            d = np.load(yol)
            if list(d["id"]) == [p["id"] for p in self.parcalar]:
                self.vektor = d["v"]

    def bul(self, soru, yontem="birlesik", adet=6, soru_vektoru=None):
        """yontem: 'kelime', 'anlam' veya 'birlesik'."""
        if yontem != "kelime" and (self.vektor is None or soru_vektoru is None):
            yontem = "kelime"
        siralar = []
        if yontem in ("kelime", "birlesik"):
            s = self.bm25.skor(soru)
            siralar.append([i for i in np.argsort(-s, kind="stable")[:30] if s[i] > 0])
        if yontem in ("anlam", "birlesik"):
            siralar.append(list(np.argsort(-(self.vektor @ soru_vektoru), kind="stable")[:30]))
        # Reciprocal Rank Fusion: puanları değil sıraları toplar,
        # çünkü BM25 puanı ile kosinüs benzerliği aynı ölçekte değildir.
        puan = Counter()
        for sira in siralar:
            for r, i in enumerate(sira):
                puan[int(i)] += 1 / (60 + r)
        return [self.parcalar[i] for i, _ in puan.most_common(adet)]
