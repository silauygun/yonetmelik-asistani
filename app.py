import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))
from ara import YONTEM, Arayici  # noqa: E402
from gemini import Gemini, anahtar  # noqa: E402

st.set_page_config(page_title="ADÜ Yönetmelik Asistanı", page_icon="📘")
SORU_SINIRI = 15  # oturum başına; ücretsiz API kotasını korur


def anahtar_bul():
    try:
        k = st.secrets["GEMINI_API_KEY"]
    except Exception:  # secrets dosyası yoksa .env dosyasına bak
        return anahtar()
    # Sık yapılan yapıştırma hatalarını düzelt: baştaki "GEMINI_API_KEY=", boşluk, fazladan tırnak
    return k.split("=", 1)[-1].strip().strip("\"'“”") if k.strip().startswith("GEMINI_API_KEY") \
        else k.strip().strip("\"'“”")


def hata_aciklamasi(h):
    """Kullanıcıya gösterilecek kısa neden. Hata metninin tamamı ekrana yazılmaz."""
    kod = getattr(h, "code", None)
    if kod == 429:
        return "Ücretsiz kullanım kotası doldu, biraz sonra tekrar dene."
    if kod in (400, 401, 403):
        return f"API anahtarı kabul edilmedi (kod {kod})."
    return f"Cevap servisine şu an ulaşılamıyor (kod {kod or type(h).__name__})."


@st.cache_resource
def kur():
    k = anahtar_bul()
    return Arayici(), (Gemini(k) if k else None)


@st.cache_data(max_entries=500, show_spinner=False)
def cevapla(soru):
    a, g = kur()
    v = g.soru_vektoru(soru) if a.vektor is not None else None
    parcalar = a.bul(soru, YONTEM, 6, v)
    if not parcalar:
        return {"bulundu": False, "cevap": "Bununla ilgili bir madde bulamadım.", "kaynaklar": []}, []
    return g.cevapla(soru, parcalar), parcalar


def madde_goster(p):
    with st.expander(f"{p['madde']}: {p['baslik'] or 'Başlıksız'} ({p['belge']})"):
        st.text(p["metin"])
        st.caption(f"Belgenin son değişiklik/kabul tarihi: {p['tarih']}")
        st.link_button("Resmî belge", p["url"])


a, g = kur()
st.title("ADÜ Yönetmelik Asistanı")
st.write("Aydın Adnan Menderes Üniversitesi'nin beş yönetmelik ve yönergesinden cevap verir, dayandığı maddeyi gösterir.")

ORNEK = ["Devamsızlık sınırı kaç?", "Mezuniyetime tek ders kaldı ne yapabilirim?",
         "İşletmede mesleki eğitim kaç iş günü sürüyor?"]
secilen = st.pills("Örnek sorular", ORNEK, label_visibility="collapsed")
with st.form("soru", border=False):
    yazilan = st.text_input("Sorun", placeholder="Örneğin: Sınav notuma nasıl itiraz ederim?", max_chars=300)
    gonder = st.form_submit_button("Sor", type="primary")
soru = (yazilan.strip() if gonder else "") or (secilen or "")

if soru:
    st.subheader(soru)
    adet = st.session_state.setdefault("sorulan", set())
    if g is None:
        st.info("API anahtarı tanımlı değil. Şimdilik yalnızca ilgili maddeler gösteriliyor.")
        for p in a.bul(soru, "kelime", 4):
            madde_goster(p)
    elif soru not in adet and len(adet) >= SORU_SINIRI:
        st.warning("Bu oturumdaki soru sınırına ulaştın. Daha sonra tekrar deneyebilirsin.")
    else:
        try:
            with st.spinner("Maddeler taranıyor..."):
                c, parcalar = cevapla(soru)
            adet.add(soru)
            if c["bulundu"]:
                st.write(c["cevap"])
                st.markdown("**Dayandığı maddeler**")
                for p in (p for p in parcalar if p["id"] in c["kaynaklar"]):
                    madde_goster(p)
            else:
                st.warning(c["cevap"])
        except Exception as h:
            print("Hata:", type(h).__name__, h, file=sys.stderr, flush=True)
            st.error(hata_aciklamasi(h) + " İlgili olabilecek maddeler aşağıda.")
            for p in a.bul(soru, "kelime", 4):
                madde_goster(p)

st.divider()
st.caption("Öğrenci projesidir, üniversitenin resmî hizmeti değildir. Yapay zeka hata yapabilir; "
           "karar vermeden önce maddeyi oku ve Öğrenci İşleri'ne danış. Kişisel bilgilerini yazma.")
