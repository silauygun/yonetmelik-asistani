"""Bütün maddeleri vektöre çevirip veri/vektorler.npz dosyasına kaydeder.

Çalıştırma:  python src/vektorle.py     (belgeler değişmedikçe bir kez yeter)
Yarıda kesilirse yeniden çalıştır: kaldığı yerden devam eder.
"""
import json
import sys

import numpy as np

from ara import VERI
from gemini import BOYUT, Gemini, anahtar


def main():
    if not anahtar():
        sys.exit("GEMINI_API_KEY bulunamadı. Proje klasöründeki .env dosyasını kontrol et.")
    parcalar = json.loads((VERI / "maddeler.json").read_text(encoding="utf-8"))
    ara_kayit = VERI / "vektorler_ara.npz"
    hazir = {}
    if ara_kayit.exists():
        d = np.load(ara_kayit)
        hazir = dict(zip(d["id"].tolist(), d["v"]))
    g = Gemini(anahtar())
    for i, p in enumerate(parcalar, 1):
        if p["id"] not in hazir:
            hazir[p["id"]] = g.madde_vektoru(p)
        if i % 20 == 0 or i == len(parcalar):
            np.savez(ara_kayit, id=list(hazir), v=np.array(list(hazir.values())))
            print(f"{i}/{len(parcalar)}")
    idler = [p["id"] for p in parcalar]
    np.savez_compressed(VERI / "vektorler.npz", id=idler,
                        v=np.array([hazir[k] for k in idler], dtype=np.float32).reshape(-1, BOYUT))
    ara_kayit.unlink()
    print("Kaydedildi: veri/vektorler.npz")


if __name__ == "__main__":
    main()
