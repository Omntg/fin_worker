import pandas as pd
from database_manager import get_supabase_client
from datetime import datetime, timedelta

# Beklenen Hisse Listesi (Referans)
EXPECTED_SYMBOLS = sorted([
    'MAVI', 'EKGYO', 'TRGYO', 'RYSAS', 'BIMAS', 'GARAN', 'ENKAI', 
    'KCHOL', 'TUPRS', 'ASELS', 'MPARK', 'THYAO', 'EREGL'
])

supabase = get_supabase_client()

def check_table_health(table_name, date_col='date'):
    print(f"\n🔍 --- Tablo Kontrolü: {table_name} ---")
    
    try:
        # 1. Toplam Kayıt Sayısı
        # Supabase count işlemi (head=True ile sadece sayıyı alırız)
        response = supabase.table(table_name).select(date_col, count='exact', head=True).execute()
        total_count = response.count
        print(f"📦 Toplam Kayıt: {total_count}")

        if total_count == 0:
            print("❌ HATA: Tablo boş!")
            return

        # 2. En Güncel ve En Eski Tarih
        # Supabase sıralama ile ilk ve son kaydı çek
        last_rec = supabase.table(table_name).select(date_col).order(date_col, desc=True).limit(1).execute()
        first_rec = supabase.table(table_name).select(date_col).order(date_col, desc=False).limit(1).execute()
        
        last_date = last_rec.data[0][date_col] if last_rec.data else "Yok"
        first_date = first_rec.data[0][date_col] if first_rec.data else "Yok"
        
        print(f"📅 Veri Aralığı: {first_date} -> {last_date}")
        
        # Güncellik Kontrolü
        last_dt = datetime.fromisoformat(last_date.replace('T', ' ').split('+')[0])
        now = datetime.now()
        diff = now - last_dt
        
        if diff.days > 3: # Hafta sonu dahil 3 gün tolerans
            print(f"⚠️ UYARI: Veri güncel değil! Son veri {diff.days} gün önce.")
        else:
            print(f"✅ Veri güncel (Son {diff.days} gün içinde).")

        # 3. Hisse Bazlı Dağılım ve Eksik Kontrolü
        # Not: Supabase'de 'groupby' doğrudan API ile sınırlıdır. 
        # Tüm sembolleri çekip Python'da saymak büyük veride yavaştır.
        # Bu yüzden RPC (Remote Procedure Call) en iyisidir ama şu an RPC yok.
        # Alternatif: Sadece 'symbol' sütununu çekip (distinct olmadan) sayabiliriz ama çok veri çeker.
        # Pratik Çözüm: Beklenen listedeki her hisse için son tarihe bakmak.
        
        print("\n📊 Hisse Bazlı Kontrol:")
        missing_symbols = []
        
        for symbol in EXPECTED_SYMBOLS:
            # Her hisse için son kaydı çek
            res = supabase.table(table_name)\
                .select(date_col)\
                .eq('symbol', symbol)\
                .order(date_col, desc=True)\
                .limit(1)\
                .execute()
            
            if res.data:
                sym_last_date = res.data[0][date_col]
                # print(f"  - {symbol}: {sym_last_date}") # Detay istenirse açılabilir
            else:
                print(f"  ❌ {symbol}: VERİ YOK!")
                missing_symbols.append(symbol)
        
        if not missing_symbols:
            print("✅ Tüm beklenen hisseler mevcut.")
        else:
            print(f"❌ Eksik Hisseler: {missing_symbols}")

    except Exception as e:
        print(f"❌ Kontrol sırasında hata: {e}")

def check_financials_health():
    print(f"\n🔍 --- Tablo Kontrolü: financials ---")
    try:
        # Sayı
        response = supabase.table('financials').select('id', count='exact', head=True).execute()
        print(f"📦 Toplam Kayıt: {response.count}")
        
        # Hisse Kontrolü
        # Finansallar için 'symbol' sütununu distinct almak zor, manuel kontrol edelim.
        # En son hangi dönem var?
        last_rec = supabase.table('financials').select('period').limit(1).execute()
        # Bu tablo yapısı farklı olduğu için derin analize girmiyorum, sadece varlık kontrolü.
        if response.count > 0:
            print("✅ Tablo dolu ve erişilebilir.")
        else:
            print("❌ Tablo boş!")

    except Exception as e:
        print(f"❌ Kontrol sırasında hata: {e}")

if __name__ == "__main__":
    print("🏥 SİSTEM SAĞLIK KONTROLU BAŞLIYOR...\n")
    
    check_table_health('market_data_1d')
    check_table_health('market_data_4h')
    check_financials_health()
    
    print("\n🏁 Kontrol Tamamlandı.")
