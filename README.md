# ADÜ Yönetmelik Asistanı

Aydın Adnan Menderes Üniversitesi öğrencilerinin yönetmelik sorularını cevaplayan, her cevapta dayandığı maddeyi gösteren bir RAG uygulaması. Cevap belgelerde yoksa tahmin etmek yerine "bulamadım" der.

**Canlı demo:** _yayınladıktan sonra bağlantıyı buraya ekle_

> Öğrenci projesidir, üniversitenin resmî hizmeti değildir.

## Nasıl çalışıyor?

1. **Bölme:** 5 belge, cümle ortasından değil madde ve fıkra sınırlarından 222 parçaya ayrılır.
2. **Arama:** Soru ve maddeler vektöre çevrilir (Gemini embedding), soruya anlamca en yakın 6 parça bulunur.
3. **Cevap:** Dil modeli yalnızca bu parçalara dayanarak cevap yazar ve kullandığı maddeleri bildirir.
4. **Denetim:** Modelin gösterdiği kaynak gerçekten verilen parçalar arasında değilse cevap reddedilir.

## Sonuçlar

Test kümesi 45 sorudan oluşuyor: 38'inin cevabı belgelerde var, 7'sinin yok.

**Cevaplar** (elle, dayandığı maddeyle karşılaştırılarak değerlendirildi)

| | Sonuç |
|---|---|
| Doğru | 42 / 45 |
| Eksik | 3 / 45 |
| Yanlış | 0 / 45 |
| Cevabı olmayan soruda "bulamadım" deme | 7 / 7 |

**Arama** (doğru maddenin sonuçlardaki yeri, 38 soru)

| Yöntem | İlk sırada | İlk 3'te | İlk 6'da |
|---|---|---|---|
| Kelime (BM25) | %55 | %74 | %84 |
| Birleşik (RRF) | %74 | %87 | %95 |
| **Anlam (embedding)** | **%95** | **%97** | **%100** |

## Bulgular

- **Birleşik arama beklenenin aksine kazanmadı.** İlk tasarım iki aramayı birleştiriyordu. Ölçümde anlam araması tek başına daha iyi çıktı; zayıf kalan kelime araması sonucu aşağı çekiyordu. Belgelere bakmadan yazılmış yeni sorularda da aynı sonuç alınınca tasarım değiştirildi.
- **Gerçek öğrenci dili daha zor.** 3 eksik cevabın üçü de öğrencinin belgelere bakmadan yazdığı 10 sorudan geldi. Kelime araması da bu sorularda belirgin biçimde zorlandı; örneğin "büte kaç puanla kalınıyor?" sorusunda doğru maddeyi bulamadı.
- **Eksik cevaplar tek maddeyle cevaplanamayan sorularda çıkıyor.** Seçmeli dersten kalmanın süreye etkisi birkaç maddeye dağılmış durumda, yatay geçiş şartları ise başka bir yönetmelikte.

## Bilinen sınırlar

- Test kümesi küçük. Soruların 35'i belgelere bakılarak, 10'u bakılmadan yazıldı; değerlendirmeyi tek kişi yaptı.
- Arama yöntemi aynı sorularla seçildiği için gerçek kullanımda başarı biraz daha düşük olabilir.
- Uygulamalı Eğitimler Yönergesi taranmış belgeydi; metni OCR ile çıkarılıp bozuk satırlar aslına bakılarak düzeltildi. Küçük yazım hataları kalmış olabilir.
- Belgeler 26.12.2026'da indirildi. Sonraki değişiklikler yansımaz.
- Akademik takvim gibi her yıl değişen bilgiler kapsam dışıdır.

## Çalıştırma

```bash
pip install -r requirements.txt
# .env.ornek dosyasını .env adıyla kopyala, Gemini API anahtarını yaz
python src/vektorle.py        # maddeleri vektöre çevirir (bir kez)
python src/olc.py --cevap     # ölçüm
streamlit run app.py
```

Belgeler değişirse önce `python src/parcala.py`. Testler: `pip install pytest`, sonra `python -m pytest`.

## Belgeler

ADÜ Öğrenci İşleri Daire Başkanlığı'nın [mevzuat sayfasından](https://idari.adu.edu.tr/db/ogrenciisleri/tr/yonergeler-693) alındı.
