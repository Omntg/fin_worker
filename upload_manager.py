import pandas as pd
import numpy as np
import time
from database_manager import get_supabase_client

# Supabase Client'ı başlat
supabase = get_supabase_client()

def execute_upsert(table_name, records, max_retries=5):
    """
    Supabase 'upsert' işlemini retry (yeniden deneme) mekanizmasıyla yürütür.
    Hata durumunda 'exponential backoff' (artan bekleme süresi) uygular.
    Başarısız olursa Exception fırlatır ve işlemi durdurur.
    """
    for attempt in range(max_retries):
        try:
            supabase.table(table_name).upsert(records).execute()
            return True # Başarılı
        except Exception as e:
            wait_time = (2 ** attempt) # 1, 2, 4, 8, 16 saniye
            print(f"⚠️ Hata (Tablo: {table_name}) - Deneme {attempt + 1}/{max_retries}: {e}")
            print(f"⏳ {wait_time} saniye bekleniyor...")
            time.sleep(wait_time)
    
    # Döngü biterse başarısız olmuştur
    raise Exception(f"❌ {table_name} tablosuna veri yüklenemedi! İşlem durduruldu.")

def upload_market_data(csv_path='1g_data.csv', table_name='market_data_1d', batch_size=1000):
    """
    Piyasa verilerini (OHLCV) belirtilen Supabase tablosuna yükler.
    """
    print(f"\n🚀 Market verileri yükleniyor: {csv_path} -> Tablo: {table_name}")
    
    try:
        # 1. CSV'yi oku
        df = pd.read_csv(csv_path)
        if df.empty:
            print("⚠️ CSV dosyası boş, işlem atlanıyor.")
            return

        # 2. Veri Ön İşleme
        df = df.replace({np.nan: None})
        total_rows = len(df)
        print(f"📦 Toplam {total_rows} satır işlenecek.")

        # 3. Batch (Paket) halinde yükle
        records = []
        for index, row in df.iterrows():
            # ID Oluşturma
            # CSV'den gelen tarih: "2024-02-15" veya "2024-02-15 13:00:00"
            clean_date = str(row['date']).replace(" ", "_")
            record_id = f"{row['symbol']}_{clean_date}"

            record = {
                "id": record_id,
                "symbol": row['symbol'],
                "date": row['date'],
                "open": row['open'],
                "high": row['high'],
                "low": row['low'],
                "close": row['close'],
                "volume": row['volume']
            }
            records.append(record)

            if len(records) >= batch_size or index == total_rows - 1:
                # Güvenli Yükleme Fonksiyonunu Çağır
                execute_upsert(table_name, records)
                print(f"✅ {len(records)} kayıt yüklendi. (İlerleme: {index + 1}/{total_rows})")
                
                records = []
                time.sleep(0.1)

        print(f"🎉 {table_name} verileri EKSİKSİZ tamamlandı.")

    except FileNotFoundError:
        print(f"⚠️ Dosya bulunamadı: {csv_path}")
    except KeyError as e:
        print(f"❌ Sütun Hatası (KeyError): {e} - CSV dosyasındaki sütun isimlerini kontrol edin.")
        raise
    except Exception as e:
        print(f"❌ KRİTİK HATA ({table_name}): {e}")
        raise # Hatayı yukarı fırlat ki çağıran bilsin

def upload_financials(csv_path='finansallar.csv', batch_size=500):
    """
    Temel analiz verilerini (Bilanço) Supabase 'financials' tablosuna yükler.
    """
    print(f"\n🚀 Finansal raporlar yükleniyor: {csv_path}")
    
    try:
        # 1. CSV'yi oku
        df = pd.read_csv(csv_path)
        if df.empty:
            print("⚠️ CSV dosyası boş.")
            return

        # 2. Veri Dönüşümü (Wide to Long)
        fixed_cols = ['FINANCIAL_ITEM_CODE', 'FINANCIAL_ITEM_NAME_TR', 'FINANCIAL_ITEM_NAME_EN', 'SYMBOL']
        period_cols = [col for col in df.columns if col not in fixed_cols]
        
        print(f"📅 Tespit edilen dönemler: {period_cols}")
        
        df_melted = df.melt(
            id_vars=fixed_cols, 
            value_vars=period_cols, 
            var_name='PERIOD', 
            value_name='VALUE'
        )
        
        df_melted = df_melted.dropna(subset=['VALUE'])
        total_rows = len(df_melted)
        print(f"📦 Dönüştürülen toplam veri sayısı: {total_rows}")

        # 3. Yükleme Döngüsü
        records = []
        count = 0
        
        for index, row in df_melted.iterrows():
            unique_id = f"{row['SYMBOL']}_{row['FINANCIAL_ITEM_CODE']}_{row['PERIOD']}"
            
            record = {
                "id": unique_id,
                "symbol": row['SYMBOL'],
                "item_code": row['FINANCIAL_ITEM_CODE'],
                "item_name": row['FINANCIAL_ITEM_NAME_TR'],
                "period": row['PERIOD'],
                "value": row['VALUE']
            }
            records.append(record)
            count += 1

            if len(records) >= batch_size or count == total_rows:
                # Güvenli Yükleme
                execute_upsert("financials", records)
                print(f"✅ {len(records)} bilanço kalemi yüklendi. ({count}/{total_rows})")
                
                records = []
                time.sleep(0.1)

        print("🎉 Finansal veriler EKSİKSİZ tamamlandı.")

    except FileNotFoundError:
        print(f"⚠️ Dosya bulunamadı: {csv_path}")
    except Exception as e:
        print(f"❌ KRİTİK HATA (Financials): {e}")
        raise

if __name__ == "__main__":
    try:
        # 1. Günlük Veriler -> market_data_1d
        upload_market_data(csv_path='1g_data.csv', table_name='market_data_1d')

        # 2. 4 Saatlik Veriler -> market_data_4h
        upload_market_data(csv_path='4s_data.csv', table_name='market_data_4h')
        
        # 3. Temel Analiz Verileri
        upload_financials()
        
        print("\n✨ TÜM YÜKLEMELER SORUNSUZ TAMAMLANDI.")
        
    except Exception as e:
        print("\n🛑 PROGRAM DURDURULDU. YÜKLEME YARIM KALDI.")
        exit(1) # Hata koduyla çıkış yap
