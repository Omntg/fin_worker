from isyatirimhisse import fetch_financials
import pandas as pd
from datetime import datetime
import time
import numpy as np

# 1. Hisse senedi sembollerini tanımla
symbols =  ['MAVI', 'EKGYO', 'TRGYO', 'RYSAS', 'BIMAS', 'ENKAI', 'KCHOL', 'TUPRS', 'ASELS', 'MPARK', 'THYAO', 'EREGL'
]
# 2. Mevcut yılı al
current_year = datetime.now().year

# 3. Finansal verileri çek (gruplar halinde)
print("Finansal veriler çekiliyor...")
all_data = pd.DataFrame()  # Tüm verileri tutmak için boş DataFrame
batch_size = 30  # Her seferde 30 hisse için veri çek
max_retries = 3  # Maksimum yeniden deneme sayısı

for i in range(0, len(symbols), batch_size):
    batch_symbols = symbols[i:i+batch_size]
    batch_name = f"{i+1}-{min(i+batch_size, len(symbols))}"
    print(f"Çekilen hisseler: {batch_name}/{len(symbols)}")
    
    retry_count = 0
    batch_data = None
    
    while retry_count < max_retries:
        try:
            # Grup halinde veri çek (sadece 2024 ve sonrası)
            batch_data = fetch_financials(
                symbols=batch_symbols,
                start_year=2023,  # Sadece 2024 ve sonrası
                end_year=current_year,
                exchange='TRY',
                financial_group='1'
            )
            
            # Veri kontrolü
            if isinstance(batch_data, pd.DataFrame) and not batch_data.empty:
                # Tüm verileri birleştir
                all_data = pd.concat([all_data, batch_data], ignore_index=True)
                print(f"✓ {len(batch_data)} kayıt eklendi. Toplam: {len(all_data)}")
                break
            else:
                print(f"⚠ {batch_symbols} için geçerli veri bulunamadı")
                break
                
        except Exception as e:
            retry_count += 1
            print(f"Hata ({batch_symbols}) - Deneme {retry_count}: {str(e)}")
            if retry_count < max_retries:
                wait_time = 10 * retry_count  # Her denemede bekleme süresini artır
                print(f"{wait_time} saniye bekleniyor...")
                time.sleep(wait_time)
            else:
                print(f"⚠ {batch_symbols} için veri çekilemedi")
    
    # Her grup arasında bekle
    time.sleep(10)  # 10 saniye bekle

# 4. Sonuçları işle
if not all_data.empty:
    print(f"\nToplam {len(all_data)} kayıt başarıyla çekildi")
    
    # CSV dosyasına yaz (düz metin formatında)
    print("\nCSV dosyasına yazılıyor...")
    all_data.to_csv('finansallar.csv', index=False)
    
    print(f"\n🎉 Veriler 'finansallar.csv' dosyasına başarıyla kaydedildi.")
    
    # Hisse başına veri sayısını göster
    if 'SYMBOL' in all_data.columns:
        symbol_counts = all_data['SYMBOL'].value_counts()
        print("\nHisse başına veri sayısı (ilk 20):")
        print(symbol_counts.head(20))
        
        if len(symbol_counts) > 20:
            print(f"... ve {len(symbol_counts) - 20} hisse daha")
    else:
        print("\nSymbol sütunu bulunamadı")
else:
    print("Hiçbir veri çekilemedi!")