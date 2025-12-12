import os
import sys
import pandas as pd
from tvDatafeed import TvDatafeed, Interval
import time
import random
import re
import requests
from upload_manager import upload_market_data

# --- AYARLAR ---
HISSE_LISTESI = [
    'MAVI', 'EKGYO', 'TRGYO', 'RYSAS', 'BIMAS', 'GARAN', 'ENKAI', 
    'KCHOL', 'TUPRS', 'ASELS', 'MPARK', 'THYAO', 'EREGL'
]

def get_tv_auth_local():
    """
    Sadece yerel secrets.json dosyasından kimlik bilgilerini okur.
    Bu script bir 'Sigorta' kodudur, sadece manuel ve bilinçli çalıştırılmalıdır.
    """
    if os.path.exists("secrets.json"):
        import json
        with open("secrets.json", "r") as f:
            secrets = json.load(f)
            print("✅ secrets.json dosyasından oturum bilgileri alındı.")
            return secrets.get("cookies", {'sessionid': secrets.get("sessionid")})
    
    print("❌ HATA: 'secrets.json' bulunamadı! Bu script sadece yerel ortamda çalışır.")
    sys.exit(1)

def fetch_full_history():
    """
    Tüm hisseler için geniş kapsamlı (5000 bar) tarihsel veri çeker.
    Hisse bölünmeleri ve temettü düzeltmeleri sonrası veritabanını tazelemek için kullanılır.
    """
    print("\n🚨 SİGORTA MODU: TAM TARİHÇE GÜNCELLEMESİ BAŞLATILIYOR 🚨")
    print("⚠️  Bu işlem uzun sürebilir ve veritabanındaki tüm geçmiş veriyi güncelleyecektir.\n")
    
    # 1. Temizlik
    if os.path.exists("4s_data_full.csv"): os.remove("4s_data_full.csv")
    if os.path.exists("1g_data_full.csv"): os.remove("1g_data_full.csv")

    # 2. Bağlantı
    cookies = get_tv_auth_local()
    tv = TvDatafeed()
    
    # Auth Token
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        resp = requests.get("https://www.tradingview.com/", headers=headers, cookies=cookies, timeout=10)
        match = re.search(r"['"]auth_token['"]\s*:\s*['"](.*?)['"]", resp.text)
        if match:
            tv.token = match.group(1)
            print("🔓 Authenticated Mod (Token Alındı).")
    except Exception as e:
        print(f"⚠️ Token alma hatası: {e}")

    # 3. Veri Çekme Döngüsü
    tum_veriler = []
    
    for sembol in HISSE_LISTESI:
        print(f"İşleniyor: {sembol} (FULL)...", end=" ", flush=True)
        basarili = False
        for i in range(3):
            try:
                # 5000 Bar:
                # 4 Saatlikte: ~3.5 Yıl
                # Günlükte: (Resample edileceği için) aynısı
                df = tv.get_hist(symbol=sembol, exchange='BIST', interval=Interval.in_4_hour, n_bars=5000)
                
                if df is not None and not df.empty:
                    df = df.reset_index()
                    df = df[['datetime', 'open', 'high', 'low', 'close', 'volume']].copy()
                    df['symbol'] = sembol
                    df.rename(columns={'datetime': 'date'}, inplace=True)
                    df = df[['symbol', 'date', 'open', 'high', 'low', 'close', 'volume']]
                    
                    tum_veriler.append(df)
                    print("✅")
                    basarili = True
                    break
                else:
                    print(f"⚠️ (Boş)", end=" ")
                    time.sleep(2)
            except Exception as e:
                print(f"❌ ({e})", end=" ")
                time.sleep(2)
        
        if not basarili:
            print("❌ BAŞARISIZ!")
        
        time.sleep(random.uniform(2, 5)) # Sunucuyu yormamak için daha uzun bekle

    if not tum_veriler:
        raise Exception("❌ Hiçbir veri çekilemedi!")

    # 4. Kaydetme
    print("\n💾 Full Veriler kaydediliyor...")
    df_4s = pd.concat(tum_veriler, ignore_index=True)
    df_4s.to_csv('4s_data_full.csv', index=False)
    print("✅ 4s_data_full.csv oluşturuldu.")

    # 5. Günlük Veri Hesaplama
    df_4s['date'] = pd.to_datetime(df_4s['date'])
    df_gunluk = df_4s.groupby(['symbol', pd.Grouper(key='date', freq='D')]).agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    })
    df_gunluk = df_gunluk.dropna().reset_index()
    df_gunluk = df_gunluk[['symbol', 'date', 'open', 'high', 'low', 'close', 'volume']]
    df_gunluk.to_csv('1g_data_full.csv', index=False)
    print("✅ 1g_data_full.csv oluşturuldu.")

def main():
    try:
        # 1. Veri Çek
        fetch_full_history()
        
        # 2. Onay İste (Çünkü veritabanına büyük yazma yapılacak)
        print("\n⚠️  DİKKAT: Veritabanına toplu yükleme yapılacak.")
        print("Bu işlem mevcut verileri GÜNCELLEYECEK (Upsert).")
        # Otomasyon olmadığı için input alabiliriz ama scripti direkt çalıştıran biliyordur.
        # Yine de 5 saniye bekleyelim, iptal şansı olsun.
        print("Yükleme 5 saniye içinde başlayacak... (İptal için CTRL+C)")
        time.sleep(5)

        # 3. Veritabanına Yükle
        print("\n🚀 Veritabanına yükleme başlıyor...")
        
        # Batch size'ı artıralım ki hızlı olsun
        upload_market_data(csv_path='1g_data_full.csv', table_name='market_data_1d', batch_size=2000)
        upload_market_data(csv_path='4s_data_full.csv', table_name='market_data_4h', batch_size=2000)
        
        print("\n✨ FULL GÜNCELLEME TAMAMLANDI ✨")

    except KeyboardInterrupt:
        print("\n🛑 İşlem kullanıcı tarafından iptal edildi.")
    except Exception as e:
        print(f"\n🛑 KRİTİK HATA: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
