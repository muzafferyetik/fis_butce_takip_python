# 🧾 ReceiptOCR: Akıllı Bütçe Takip ve Fiş Okuma Sistemi

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-red)
![OpenCV](https://img.shields.io/badge/OpenCV-Image%20Processing-green)
![Tesseract](https://img.shields.io/badge/Tesseract-OCR-yellow)

Bu proje, market alışveriş fişlerini görüntü işleme ve OCR (Optik Karakter Tanıma) teknikleriyle dijital veriye dönüştüren ve Excel tabanlı bir bütçe takip sistemi oluşturan Python uygulamasıdır.

Geleneksel bütçe takibindeki "tek tek elle girme" zahmetini ortadan kaldırmayı hedefler. Fişin fotoğrafını yüklemeniz yeterlidir; sistem ürünleri ve fiyatları otomatik olarak ayıklar.

## 🚀 Özellikler

-   **Akıllı Görüntü İşleme (Smart Preprocessing):**
    -   Fişin durumuna göre (silik, gölgeli veya net) 3 farklı görüntü işleme algoritmasını (`Standart`, `Silik Yazı`, `Gölge`) otomatik dener ve en yüksek başarı oranına sahip sonucu seçer.
-   **Gelişmiş Veri Temizleme:**
    -   Regex ile fiyat ve ürün adı ayrıştırma.
    -   "KDV", "TOPLAM", "TARİH" gibi gereksiz fiş bilgilerini filtreleme.
    -   OCR hatalarını düzelten yerleşik "Düzeltme Sözlüğü" (Örn: `MAYNZ` -> `MAYONEZ`).
-   **Kullanıcı Dostu Arayüz (Streamlit):**
    -   Verileri Excel'e kaydetmeden önce `st.data_editor` ile interaktif olarak düzenleme imkanı.
    -   Orijinal ve işlenmiş görüntüyü yan yana kıyaslama.
-   **Excel Raporlama:**
    -   Verileri tarih bazlı olarak `Detaylar` sekmesine ekler.
    -   `Özet Rapor` sekmesinde dönem bazlı toplam harcamaları otomatik hesaplar.

## 🛠️ Kurulum

Projeyi yerel makinenizde çalıştırmak için aşağıdaki adımları izleyin.

### Ön Gereksinimler

1.  **Python 3.8+**
2.  **Tesseract OCR:** Bu proje metin okuma motoru olarak Tesseract kullanır.
    -   **Windows:** [Buradan](https://github.com/UB-Mannheim/tesseract/wiki) indirin ve kurun.
    -   *Önemli:* Kurulum sırasında "Language Data" adımında **Turkish (Türkçe)** dil paketini seçmeyi unutmayın.
