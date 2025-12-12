from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import json
import time
import os

def get_session_id():
    print("🚀 Tarayıcı başlatılıyor...")
    options = webdriver.ChromeOptions()
    # options.add_argument("--headless") # GÖRSEL MODDA ÇALIŞMALI Kİ GİRİŞ YAPABİLİN

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    
    try:
        print("🌍 TradingView giriş sayfasına gidiliyor...")
        driver.get("https://www.tradingview.com/accounts/signin/")
        
        print("\n" + "="*50)
        print("⚠️  LÜTFEN TARAYICIDAN GİRİŞ YAPIN! (Google, Email vb.)")
        print("⚠️  Script 120 saniye boyunca giriş yapmanızı bekleyecek...")
        print("="*50 + "\n")
        
        # input("👉 Giriş yaptıysanız ENTER'a basın...") yerine döngü
        
        max_retries = 60 # 60 * 2 saniye = 120 saniye
        session_id = None
        
        for i in range(max_retries):
            cookies = driver.get_cookies()
            for cookie in cookies:
                if cookie['name'] == 'sessionid':
                    session_id = cookie['value']
                    break
            
            if session_id:
                break
            
            print(f"⏳ Bekleniyor... ({i*2}/{max_retries*2} sn) - Henüz giriş yapılmadı...")
            time.sleep(2)
        
        if session_id:
            print(f"✅ sessionid bulundu: {session_id[:10]}... (gizlendi)")
            
            # Tüm çerezleri requests formatına uygun sözlüğe çevir
            cookies_dict = {}
            for cookie in cookies:
                cookies_dict[cookie['name']] = cookie['value']
            
            # User-Agent bilgisini al
            user_agent = driver.execute_script("return navigator.userAgent;")
            
            # JSON dosyasına kaydet
            secrets = {
                "sessionid": session_id,
                "cookies": cookies_dict,
                "user_agent": user_agent
            }
            with open("secrets.json", "w") as f:
                json.dump(secrets, f)
            print("💾 'secrets.json' dosyasına (Tüm çerezler ve User-Agent ile) kaydedildi.")
        else:
            print("❌ Süre doldu. 'sessionid' çerezi bulunamadı.")
            
    except Exception as e:
        print(f"❌ Hata oluştu: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    if os.path.exists("secrets.json"):
        print("ℹ️  secrets.json zaten var. Yeniden oluşturmak istiyorsanız silin.")
        secim = input("Yeniden giriş yapmak istiyor musunuz? (e/h): ")
        if secim.lower() == 'e':
            get_session_id()
        else:
            print("İşlem iptal edildi.")
    else:
        get_session_id()
