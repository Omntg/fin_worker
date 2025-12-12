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
] # İleride burayı genişletebilirsin.

def get_tv_auth():
    """
    TradingView yetkilendirme bilgilerini (Environment veya secrets.json) alır.
    """
    session_id = os.environ.get("TV_SESSION_ID")
    if session_id:
        print("✅ TV_SESSION_ID ortam değişkeninden alındı.")
        return {'sessionid': session_id}
    
    # Yerel secrets.json kontrolü
    if os.path.exists("secrets.json"):
        import json
        with open("secrets.json", "r") as f:
            secrets = json.load(f)
            print("✅ secrets.json dosyasından sessionid alındı.")
            return secrets.get("cookies", {'sessionid': secrets.get("sessionid")})
            
    print("⚠️ UYARI: Hiçbir kimlik bilgisi bulunamadı! Misafir modunda çalışılacak.")
    return None

def fetch_data():
    """
    TradingView'den 4 saatlik verileri çeker, 1 günlüğe dönüştürür ve CSV olarak kaydeder.
    """
    print("\n🚀 Veri çekme işlemi başlatılıyor...")
    
    # 1. Temizlik
    if os.path.exists("4s_data.csv"): os.remove("4s_data.csv")
    if os.path.exists("1g_data.csv"): os.remove("1g_data.csv")

    # 2. Bağlantı
    cookies = get_tv_auth()
    tv = TvDatafeed()
    
    # Auth Token alma denemesi (Opsiyonel ama iyi olur)
    if cookies:
        try:
            headers = {'User-Agent': 'Mozilla/5.0'}
            resp = requests.get("https://www.tradingview.com/", headers=headers, cookies=cookies, timeout=10)
            # Regex düzeltmesi: Üçlü tırnak kullanımı
            match = re.search(r"""['"]auth_token['"]\s*:\s*['"](.*?)['"]""", resp.text)
            if match:
                tv.token = match.group(1)
                print("🔓 Authenticated Mod (Token Alındı).")
        except Exception as e:
            print(f"⚠️ Token alma hatası: {e}")

    # 3. Veri Çekme Döngüsü
    tum_veriler = []
    
    for sembol in HISSE_LISTESI:
        print(f"İşleniyor: {sembol}...", end=" ", flush=True)
        basarili = False
        for i in range(3): # 3 Deneme hakkı
            try:
                # Incremental güncelleme için son 10 bar yeterlidir.
                df = tv.get_hist(symbol=sembol, exchange='BIST', interval=Interval.in_4_hour, n_bars=10)
                if df is not None and not df.empty:
                    df = df.reset_index()
                    # Sütunları düzenle
                    df = df[['datetime', 'open', 'high', 'low', 'close', 'volume']].copy()
                    df['symbol'] = sembol
                    df.rename(columns={'datetime': 'date'}, inplace=True)
                    # Sıralama: symbol, date, open, high, low, close, volume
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
        
        time.sleep(random.uniform(1, 3))

    if not tum_veriler:
        raise Exception("❌ Hiçbir veri çekilemedi! İşlem durduruluyor.")

    # 4. Kaydetme
    print("\n💾 Veriler kaydediliyor...")
    df_4s = pd.concat(tum_veriler, ignore_index=True)
    df_4s.to_csv('4s_data.csv', index=False)
    print("✅ 4s_data.csv oluşturuldu.")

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
    df_gunluk.to_csv('1g_data.csv', index=False)
    print("✅ 1g_data.csv oluşturuldu.")

def main():
    try:
        # 1. Veri Çek
        fetch_data()
        
        # 2. Veri Doğrulama
        print("\n🔍 Veri doğrulama...")
        df4 = pd.read_csv('4s_data.csv')
        df1 = pd.read_csv('1g_data.csv')
        s4 = set(df4['symbol'].unique())
        s1 = set(df1['symbol'].unique())
        
        if s4 != s1:
            raise ValueError(f"❌ Tutarsızlık! 4S: {len(s4)}, 1G: {len(s1)} hisse.")
        print("✅ Veri tutarlılığı doğrulandı.")

        # 3. Veritabanına Yükle
        print("\n🚀 Veritabanına yükleme başlıyor...")
        # (upload_manager.py içindeki fonksiyonları kullanıyoruz)
        upload_market_data(csv_path='1g_data.csv', table_name='market_data_1d')
        upload_market_data(csv_path='4s_data.csv', table_name='market_data_4h')
        
        print("\n✨ WORKFLOW BAŞARIYLA TAMAMLANDI ✨")

    except Exception as e:
        print(f"\n🛑 KRİTİK HATA: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
