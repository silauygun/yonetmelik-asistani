"""Üretilen cevapları maddeyle karşılaştırıp puanlama ekranı.

Çalıştırma:  streamlit run src/degerlendir.py   (önce: python src/olc.py --cevap)
"""
import json

import pandas as pd
import streamlit as st

from ara import VERI
from olc import RAPOR

DOSYA = RAPOR / "cevaplar.csv"
st.set_page_config(page_title="Cevap değerlendirme", page_icon="✅")
if not DOSYA.exists():
    st.info("Önce terminalde şunu çalıştır: python src/olc.py --cevap")
    st.stop()

d = pd.read_csv(DOSYA, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
maddeler = {p["id"]: p for p in json.loads((VERI / "maddeler.json").read_text(encoding="utf-8"))}


ADLAR = {"dogru": "Doğru", "eksik": "Eksik", "yanlis": "Yanlış"}
n = len(d)

# Açılışta ilk değerlendirilmemiş cevaptan başla
if "sira" not in st.session_state:
    bos = d.index[d["cevap_dogru_mu"] == ""]
    st.session_state.sira = int(bos[0]) if len(bos) else n


def git(i):
    st.session_state.sira = max(0, min(i, n))


def isaretle(i, deger):
    d.loc[i, "cevap_dogru_mu"] = deger
    d.to_csv(DOSYA, sep=";", encoding="utf-8-sig", index=False)
    git(i + 1)


i = st.session_state.sira
biten = int((d["cevap_dogru_mu"] != "").sum())
st.title("Cevap değerlendirme")
st.progress(biten / n, text=f"{biten} / {n} değerlendirildi")

o, s = st.columns(2)
o.button("← Önceki", on_click=git, args=(i - 1,), disabled=i == 0, width="stretch")
s.button("Sonraki →", on_click=git, args=(i + 1,), disabled=i >= n, width="stretch")

if i < n:
    st.caption(f"Soru {i + 1}")
    st.subheader(d.loc[i, "soru"])
    st.write(d.loc[i, "cevap"])
    secim = d.loc[i, "cevap_dogru_mu"]
    if secim:
        st.info(f"Şu anki kararın: {ADLAR[secim]}. Değiştirmek için başka bir butona bas.")
    k1, k2, k3 = st.columns(3)
    for k, deger in zip((k1, k2, k3), ADLAR):
        k.button(ADLAR[deger], key=deger, on_click=isaretle, args=(i, deger), width="stretch",
                 type="primary" if secim == deger else "secondary")
    kaynaklar = [k for k in d.loc[i, "kaynaklar"].split(" | ") if k]
    for k in kaynaklar:
        p = maddeler[k]
        st.markdown(f"**{p['belge']}, {p['madde']}**")
        st.text(p["metin"])
    if not kaynaklar:
        st.caption("Asistan 'bulamadım' dedi. Bilgi gerçekten yönetmeliklerde yoksa bu doğru cevaptır.")
elif biten < n:
    atlanan = [int(x) for x in d.index[d["cevap_dogru_mu"] == ""]]
    st.warning(f"{len(atlanan)} cevap henüz değerlendirilmedi.")
    st.button("Eksik kalana git", on_click=git, args=(atlanan[0],))
else:
    say = d["cevap_dogru_mu"].value_counts()
    st.success("Bitti!")
    st.text(f"Doğru : {say.get('dogru', 0)} / {n}\nEksik : {say.get('eksik', 0)}\nYanlış: {say.get('yanlis', 0)}")
    st.dataframe(d.loc[d["cevap_dogru_mu"] != "dogru", ["soru", "cevap", "cevap_dogru_mu"]], hide_index=True)
