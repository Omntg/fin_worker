from tvDatafeed import TvDatafeed, Interval
import pandas as pd
import json
import requests
import re
import os

# --- ADIM 0: TEMİZLİK ---
# Eski dosyaları sil ki veri karışmasın
if os.path.exists("4s_data.csv"):
    os.remove("4s_data.csv")
    print("🗑️  Eski '4s_data.csv' silindi.")
if os.path.exists("1g_data.csv"):
    os.remove("1g_data.csv")
    print("🗑️  Eski '1g_data.csv' silindi.")

# --- ADIM 1: GİRİŞ YAPILANDIRMASI (Gelişmiş Session Yönetimi) ---
print("🚀 TradingView bağlantısı başlatılıyor...")

session_id = None
auth_token = None
cookies = {}
user_agent = 'Mozilla/5.0'

# 1. secrets.json'dan Verileri Oku
try:
    if os.path.exists("secrets.json"):
        with open("secrets.json", "r") as f:
            secrets = json.load(f)
            session_id = secrets.get("sessionid")
            cookies = secrets.get("cookies", {})
            user_agent = secrets.get("user_agent", user_agent)
            print("✅ 'secrets.json' dosyasından veriler okundu.")
    else:
        # GitHub Workflow ortamı için
        session_id = os.environ.get("TV_SESSION_ID")
        # GitHub ortamında cookies ve user_agent'ı env'den almak zor olabilir,
        # bu yüzden en azından session_id varsa basit cookie yapısı kuralım.
        if session_id:
            cookies = {'sessionid': session_id}
            print("✅ Ortam değişkenlerinden (ENV) Session ID okundu.")
except Exception as e:
    print(f"⚠️ Secrets okunurken hata: {e}")

# 2. Çerezleri kullanarak Auth Token al
if cookies:
    try:
        headers = {
            'User-Agent': user_agent,
            # 'Cookie' başlığını requests kütüphanesi 'cookies' parametresiyle halleder
        }
        print("🌍 Auth Token almak için TradingView'e bağlanılıyor...")
        response = requests.get("https://www.tradingview.com/", headers=headers, cookies=cookies, timeout=10)
        
        if response.status_code == 200:
            # HTML içinden auth_token'ı regex ile bul (Genişletilmiş Regex - IDE dostu)
            # Üçlü tırnak kullanarak hem tek hem çift tırnakları sorunsuz yakalarız
            match = re.search(r"""["']auth_token["']\s*:\s*["'](.*?)["']""", response.text)
            
            if match:
                auth_token = match.group(1)
                print("✅ Auth Token başarıyla çekildi.")
            else:
                print("❌ Auth Token HTML içinde bulunamadı.")
                # Hata ayıklama için HTML'i kaydet
                with open("debug.html", "w", encoding="utf-8") as f:
                    f.write(response.text)
                print("ℹ️  Sayfa kaynağı 'debug.html' dosyasına kaydedildi.")
                
                # Belki kullanıcı adı ile kontrol edelim (Giriş başarılı mı?)
                if "osmantguzel1905" in response.text:
                    print("✅ Kullanıcı adı sayfada bulundu (Giriş Başarılı), ancak token farklı bir yerde.")
                else:
                    print("⚠️ Kullanıcı adı sayfada bulunamadı (Giriş Başarısız Olabilir).")

        else:
            print(f"❌ TradingView bağlantı hatası: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Auth Token alma hatası: {e}")

# 3. TvDatafeed Nesnesini Başlat
tv = TvDatafeed() 

if auth_token:
    tv.token = auth_token
    print("🔓 Giriş Yapılmış Mod (Authenticated) aktif edildi.")
else:
    print("⚠️ UYARI: Auth Token alınamadı. Misafir modunda (Gecikmeli/Kısıtlı) çalışılacak.")

# --- ADIM 2: HİSSE SENEDİ LİSTESİ VE PARAMETRELER ---
# Verileri çekilecek hisse senetlerinin sembolleri
hisse_listesi =  ['MAVI', 'EKGYO', 'TRGYO', 'RYSAS', 'BIMAS', 'GARAN', 'ENKAI', 'KCHOL', 'TUPRS', 'ASELS', 'MPARK', 'THYAO', 'EREGL'
]

# Veri çekme parametreleri
borsa = 'BIST'
zaman_araligi = Interval.in_4_hour  # Sadece 4 saatlik veri çekilecek
bar_sayisi = 2300  # Her hisse için çekilecek veri sayısı

import time
import random

# --- ADIM 3: 4 SAATLİK VERİLERİ ÇEK VE BİRLEŞTİR ---
tum_veriler = []

print("\n--- 4 Saatlik veriler çekiliyor ---")
for sembol in hisse_listesi:
    print(f"İşleniyor: {sembol}...", end=" ", flush=True)
    
    basarili = False
    deneme_sayisi = 0
    max_deneme = 3

    while not basarili and deneme_sayisi < max_deneme:
        try:
            # Her hisse için veriyi çek
            df = tv.get_hist(symbol=sembol, exchange=borsa, interval=zaman_araligi, n_bars=bar_sayisi)

            # Veri boş değilse, işlemlere başla
            if df is not None and not df.empty:
                # Index'i (tarih) bir sütuna dönüştür
                df_sira = df.reset_index()

                # 1. Gerekli sütunları seçerek yeni bir DataFrame oluştur
                # Orijinal sütun isimlerini koru (sadece datetime -> date)
                df_yeni = df_sira[['datetime', 'open', 'high', 'low', 'close', 'volume']].copy()
                
                # 2. Hisse sembolünü içeren 'symbol' sütununu ekle.
                df_yeni['symbol'] = sembol

                # 3. Sütun adlarını sadeleştir (Veritabanı ile uyumlu)
                df_yeni.rename(columns={'datetime': 'date'}, inplace=True)

                # 4. Sütunları istenen sıraya getir
                df_yeni = df_yeni[['symbol', 'date', 'open', 'high', 'low', 'close', 'volume']]
                
                # Hazırlanan veriyi listeye ekle
                tum_veriler.append(df_yeni)
                print(f"✅")
                basarili = True # Döngüden çık
            else:
                deneme_sayisi += 1
                if deneme_sayisi < max_deneme:
                    print(f"⚠️ Veri boş, tekrar deneniyor ({deneme_sayisi}/{max_deneme})...", end=" ", flush=True)
                    time.sleep(2) # Kısa bekleme
                else:
                    print(f"❌ Başarısız (Veri Yok).")

        except Exception as e:
            deneme_sayisi += 1
            if deneme_sayisi < max_deneme:
                print(f"⚠️ Hata, tekrar deneniyor ({deneme_sayisi}/{max_deneme})...", end=" ", flush=True)
                time.sleep(3) # Hata durumunda biraz daha uzun bekle
            else:
                print(f"❌ Hata: {e}")
    
    # Her hisseden sonra sunucuyu yormamak için rastgele bekle
    time.sleep(random.uniform(1.5, 4.0))

# --- ADIM 4: KAYDETME VE GÜNLÜĞE ÇEVİRME ---
if tum_veriler:
    print("\nVeriler işleniyor...")
    # 1. 4 Saatlik veriyi birleştir
    df_4s = pd.concat(tum_veriler, ignore_index=True)

    try:
        # 4 Saatlik veriyi kaydet
        df_4s.to_csv('4s_data.csv', index=False)
        print(f"🎉 4 Saatlik veriler '4s_data.csv' dosyasına kaydedildi.")

        # 2. Günlük veriye dönüştür (Resample)
        print("Günlük veriler hesaplanıyor...")
        
        # Tarih sütununu datetime objesine çevir (garanti olsun)
        df_4s['date'] = pd.to_datetime(df_4s['date'])

        # Hisse bazında ve Günlük (D) frekanslarda grupla
        # High -> max, Low -> min, Close -> last (son kapanış), Volume -> sum
        df_gunluk = df_4s.groupby(['symbol', pd.Grouper(key='date', freq='D')]).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        })

        # Gruplama sonrası oluşan MultiIndex'i düzelt ve NaN (haftasonu vs) olanları temizle
        df_gunluk = df_gunluk.dropna().reset_index()

        # Sütun sırasını garantiye al
        df_gunluk = df_gunluk[['symbol', 'date', 'open', 'high', 'low', 'close', 'volume']]

        # Günlük veriyi kaydet
        df_gunluk.to_csv('1g_data.csv', index=False)
        print(f"🎉 Günlük veriler (türetilmiş) '1g_data.csv' dosyasına kaydedildi.")

        # --- ADIM 5: VERİ DOĞRULAMA (VALIDATION) ---
        print("\n🔍 Veri doğrulama yapılıyor...")
        
        # Dosyaları oku
        df_4s_check = pd.read_csv('4s_data.csv')
        df_1g_check = pd.read_csv('1g_data.csv')
        
        # Sembol listelerini al ve sırala
        symbols_4s = sorted(df_4s_check['symbol'].unique())
        symbols_1g = sorted(df_1g_check['symbol'].unique())
        
        # Karşılaştır
        if symbols_4s != symbols_1g:
            diff = set(symbols_4s) ^ set(symbols_1g) # Fark kümesi
            error_msg = f"❌ VERİ TUTARSIZLIĞI! 4S ve 1G sembolleri eşleşmiyor.\nFark: {diff}\n4S: {len(symbols_4s)}, 1G: {len(symbols_1g)}"
            print(error_msg)
            raise ValueError(error_msg)
        else:
            print(f"✅ Doğrulama BAŞARILI: Her iki dosyada da {len(symbols_4s)} adet aynı hisse var.")

    except Exception as e:
        print(f"❌ İşlem sırasında hata oluştu: {e}")
        # Hata varsa script'in başarısız sonlanmasını sağla (GitHub Actions için)
        exit(1)
else:
    print("\nHiçbir veri çekilemedi.")
    exit(1)

print("\n✅ Tüm işlemler tamamlandı.")