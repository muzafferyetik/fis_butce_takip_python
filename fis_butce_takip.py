import streamlit as st
import cv2
import numpy as np
import pytesseract
import pandas as pd
import re
import os
from datetime import datetime
from difflib import get_close_matches

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
ANA_DOSYA_ADI = "butce_takip.xlsx"

st.set_page_config(page_title="Bütçe Takip v3.1", page_icon="💰", layout="wide")

KESIN_YASAKLILAR = [
    "TOPLAM", "TOPKDV", "KDV", "TARİH", "SAAT", "FİŞ", "TEŞEKKÜR", "NO:", 
    "ARATOP", "ARA", "POS", "KART", "BANKA", "KASİYER", "ZRAPORU", 
    "SATIŞ", "KREDİ", "SLIP", "INFO", "TEMASSIZ", "KAMPANYA",
    "TUTAR", "TOPK", "TOP", "NAKİT", "PARA", "ÜSTÜ", "İNDİRİM", 
    "MATRAH", "ODENECEK", "KALAN", "MÜŞTERİ", "VERGİ", "KURUM", 
    "MERSIS", "SIRA", "ETTN", "BİLGİ", "FİYAT", "TUTARI", "SUBE",
    "TCKN", "VKN", "NİHAİ", "TÜKETİCİ", "BANKASI"
]

DUZELTME_SOZLUGU = {
    "SRIRACHALIMAYNZ": "SRIRACHA MAYONEZ",
    "SANDVIC": "SANDVIC", "CES": "CESITLERI", "POSET": "POSET",
    "ALISVERIS": "ALISVERIS", "MAYNZ": "MAYONEZ", "MEY.YOG": "MEYVELI YOGURT",
    "SOOG": "500G", "SYS": "SOS", "EAGOANA": "MANGO", "MANGODANA": "MANGO",
    "MILTEN": "MILKTEN", "LASNE": "LABNE", "KUS": "RUS", "SALATASI": "SALATASI",
    "KRUVASAN": "KRUVASAN", "SOSTS": "SOSIS", "SOSTSSG": "SOSIS"
}

def preprocess_standard(gray):
    scaled = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
    blurred = cv2.medianBlur(scaled, 3)
    thresh = cv2.adaptiveThreshold(blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 21, 10)
    return thresh

def preprocess_faint(gray):
    scaled = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
    filtered = cv2.bilateralFilter(scaled, 9, 75, 75)
    _, thresh = cv2.threshold(filtered, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    kernel = np.ones((2,2), np.uint8)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    return thresh

def preprocess_dark(gray):
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
    enhanced = clahe.apply(gray)
    scaled = cv2.resize(enhanced, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
    blurred = cv2.GaussianBlur(scaled, (5,5), 0)
    _, thresh = cv2.threshold(blurred, 127, 255, cv2.THRESH_BINARY)
    return thresh

def metni_duzelt(kelime):
    if kelime in DUZELTME_SOZLUGU: return DUZELTME_SOZLUGU[kelime]
    for hatali, duzgun in DUZELTME_SOZLUGU.items():
        if hatali in kelime: return kelime.replace(hatali, duzgun)
    match = get_close_matches(kelime, DUZELTME_SOZLUGU.keys(), n=1, cutoff=0.6)
    if match: return DUZELTME_SOZLUGU[match[0]]
    return kelime

def fiyati_parse_et(satir):
    match = re.search(r'[\*\s]*(\d{1,5}[.,]\d{2})\s*$', satir)
    if match:
        fiyat_str = match.group(1).replace(',', '.')
        try:
            fiyat = float(fiyat_str)
            if fiyat > 100:
                try:
                    olasi = float(str(fiyat)[1:])
                    if 0.5 < olasi < 400: return olasi
                except: pass
            if 0.25 <= fiyat <= 8000: return fiyat
        except: return None
    return None

def metni_temizle(satir, fiyat):
    match = re.search(r'[\*\s]*(\d{1,5}[.,]\d{2})\s*$', satir)
    if match: temiz = satir[:match.start()]
    else: temiz = satir.replace(str(fiyat), '')

    temiz = temiz.replace('*', '') 
    temiz = re.sub(r'\d+[gG]', '', temiz)
    temiz = re.sub(r'%[\d\.]+', '', temiz)
    temiz = re.sub(r'[^\w\s\.]', '', temiz)
    temiz = re.sub(r'\d+', '', temiz)
    
    kelimeler = temiz.split()
    yeni = [metni_duzelt(k.upper().strip()) for k in kelimeler if len(k) > 1]
    
    sonuc = " ".join(yeni)
    if not sonuc or len(sonuc) < 3: return None
    return sonuc

def ocr_islemi(image, config_psm):
    try: text = pytesseract.image_to_string(image, lang='tur+eng', config=config_psm)
    except: text = pytesseract.image_to_string(image, lang='eng', config=config_psm)
    satirlar = text.split('\n')
    veriler = []
    for satir in satirlar:
        satir = satir.strip()
        if not satir: continue
        if re.match(r'^\d', satir) and (re.search(r'\s[xX]\s', satir) or 'ad' in satir.lower()): continue
        if any(yasak in satir.upper() for yasak in KESIN_YASAKLILAR): continue
        if re.match(r'^%\d+', satir): continue 
        fiyat = fiyati_parse_et(satir)
        if fiyat:
            urun_adi = metni_temizle(satir, fiyat)
            if urun_adi:
                veriler.append({"Ürün Adı": urun_adi, "Fiyat": fiyat})
    return veriler

def akilli_analiz(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    modlar = [("Standart", preprocess_standard(gray)), ("Silik Yazı", preprocess_faint(gray)), ("Gölge", preprocess_dark(gray))]
    en_iyi_sonuc = []
    en_iyi_resim = None
    en_iyi_mod = ""
    
    for mod_adi, islenmis_img in modlar:
        sonuc = ocr_islemi(islenmis_img, r'--oem 3 --psm 6')
        if not sonuc: sonuc = ocr_islemi(islenmis_img, r'--oem 3 --psm 4')
        if len(sonuc) > len(en_iyi_sonuc):
            en_iyi_sonuc = sonuc
            en_iyi_resim = islenmis_img
            en_iyi_mod = mod_adi
    return en_iyi_sonuc, en_iyi_resim, en_iyi_mod

def ana_tabloyu_guncelle(yeni_df):
    if os.path.exists(ANA_DOSYA_ADI):
        try: 
            eski_df = pd.read_excel(ANA_DOSYA_ADI, sheet_name="Detaylar")
            if 'Tarih' in eski_df.columns:
                eski_df['Tarih'] = pd.to_datetime(eski_df['Tarih'], errors='coerce')
        except: 
            eski_df = pd.DataFrame(columns=["Tarih", "Dönem", "Ürün Adı", "Fiyat"])
    else: 
        eski_df = pd.DataFrame(columns=["Tarih", "Dönem", "Ürün Adı", "Fiyat"])
    
    yeni_df['Tarih'] = pd.to_datetime(yeni_df['Tarih'], errors='coerce')
    birlesmis_df = pd.concat([eski_df, yeni_df], ignore_index=True)
    birlesmis_df["Tarih"] = birlesmis_df["Tarih"].dt.strftime('%d.%m.%Y')

    ozet = birlesmis_df.groupby("Dönem")["Fiyat"].sum().reset_index()
    ozet.columns = ["Dönem", "Toplam Tutar"]
    toplam_satiri = pd.DataFrame({"Dönem": ["GENEL TOPLAM"], "Toplam Tutar": [birlesmis_df["Fiyat"].sum()]})
    ozet = pd.concat([ozet, toplam_satiri], ignore_index=True)
    
    try:
        with pd.ExcelWriter(ANA_DOSYA_ADI, engine='xlsxwriter') as writer:
            birlesmis_df.to_excel(writer, sheet_name="Detaylar", index=False)
            ozet.to_excel(writer, sheet_name="Özet Rapor", index=False)
            writer.sheets['Detaylar'].set_column('A:A', 15)
            writer.sheets['Detaylar'].set_column('C:C', 30)
            writer.book.add_format({'num_format': '#,##0.00 ₺'})
        return True, "Başarılı"
    except PermissionError: return False, "Dosya açık! Kapatıp tekrar deneyin."
    except Exception as e: return False, f"Hata: {str(e)}"

with st.sidebar:
    st.header("⚙️ Kontrol Paneli")
    secilen_tarih = st.date_input("Fiş Tarihi", datetime.now())
    debug_mode = st.checkbox("Debug Modu", value=True)
    
    if os.path.exists(ANA_DOSYA_ADI):
        with open(ANA_DOSYA_ADI, "rb") as f:
            st.download_button("📥 Excel İndir", f, file_name="butce_takip.xlsx")

st.title("🧾 Bütçe Takip v3.1")

uploaded_file = st.file_uploader("Fiş Görseli Yükle", type=['jpg', 'png', 'jpeg'])

if uploaded_file is not None:
    file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
    image = cv2.imdecode(file_bytes, 1)
    
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Orijinal")
        st.image(image, use_container_width=True)
    
    if st.button("🔍 Fişi Analiz Et", type="primary"):
        with st.spinner('Analiz yapılıyor...'):
            veriler, islenmis_img, secilen_mod = akilli_analiz(image)
            
            if debug_mode:
                with col2:
                    st.subheader(f"Mod: {secilen_mod}")
                    if islenmis_img is not None: st.image(islenmis_img, use_container_width=True)
            
            if not veriler:
                st.error("Veri okunamadı.")
            else:
                df = pd.DataFrame(veriler)
                df.insert(0, "Tarih", pd.to_datetime(secilen_tarih))
                df["Dönem"] = secilen_tarih.strftime("%Y-%m")
                st.session_state['yeni_veri'] = df
                st.success(f"✅ {len(df)} ürün bulundu.")

    if 'yeni_veri' in st.session_state:
        st.divider()
        edited_df = st.data_editor(
            st.session_state['yeni_veri'], 
            num_rows="dynamic", 
            use_container_width=True,
            column_config={
                "Tarih": st.column_config.DateColumn("Tarih", format="DD.MM.YYYY")
            }
        )
        
        if st.button("💾 Kaydet"):
            basari, msg = ana_tabloyu_guncelle(edited_df)
            if basari:
                st.success("Kaydedildi!")
                del st.session_state['yeni_veri']
            else:
                st.error(msg)