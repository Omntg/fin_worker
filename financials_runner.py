import pandas as pd
from isyatirimhisse import fetch_financials
from datetime import datetime
import time
import sys
import os
from upload_manager import upload_financials

# --- AYARLAR ---
HISSE_LISTESI = [
    'MAVI', 'EKGYO', 'TRGYO', 'RYSAS', 'BIMAS', 'GARAN', 'ENKAI', 
    'KCHOL', 'TUPRS', 'ASELS', 'MPARK', 'THYAO', 'EREGL'
]

def fetch_financial_data():
    """
    İş Yatırım'dan finansal tabloları çeker ve CSV olarak kaydeder.
    """
    print("\n🚀 Finansal veri çekme işlemi başlatılıyor...")
    
    current_year = datetime.now().year
    all_data = pd.DataFrame()
    batch_size = 30
    max_retries = 3

    for i in range(0, len(HISSE_LISTESI), batch_size):
        batch_symbols = HISSE_LISTESI[i:i+batch_size]
        print(f"İşlenen grup: {batch_symbols}")
        
        retry_count = 0
        while retry_count < max_retries:
            try:
                # Sadece son 2 yılın verisini çekelim (Yeterli ve hızlı)
                batch_data = fetch_financials(
                    symbols=batch_symbols,
                    start_year=current_year - 1,
                    end_year=current_year,
                    exchange='TRY',
                    financial_group='1'
                )
                
                if isinstance(batch_data, pd.DataFrame) and not batch_data.empty:
                    all_data = pd.concat([all_data, batch_data], ignore_index=True)
                    print(f"✅ {len(batch_data)} kayıt çekildi.")
                    break
                else:
                    print(f"⚠️ Veri boş döndü.")
                    retry_count += 1
                    time.sleep(2)
            
            except Exception as e:
                print(f"❌ Hata (Deneme {retry_count+1}): {e}")
                retry_count += 1
                time.sleep(5)
        
        time.sleep(2)

    if all_data.empty:
        raise Exception("❌ Hiçbir finansal veri çekilemedi!")

    # CSV Kaydet
    print("\n💾 Finansal veriler kaydediliyor...")
    # Sütun adını düzeltelim: Symbol -> SYMBOL (Büyük harf uyumu için, gerekirse)
    if 'Symbol' in all_data.columns:
        all_data.rename(columns={'Symbol': 'SYMBOL'}, inplace=True)
        
    all_data.to_csv('finansallar.csv', index=False)
    print("✅ finansallar.csv oluşturuldu.")

def main():
    try:
        # 1. Veri Çek
        fetch_financial_data()
        
        # 2. Veritabanına Yükle
        print("\n🚀 Veritabanına yükleme başlıyor...")
        upload_financials(csv_path='finansallar.csv')
        
        print("\n✨ FİNANSAL GÜNCELLEME BAŞARIYLA TAMAMLANDI ✨")

    except Exception as e:
        print(f"\n🛑 KRİTİK HATA: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
