import os
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

def send_telegram_message(message):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message
    }
    try:
        requests.post(url, json=payload)
    except Exception as e:
        print(f"Telegram mesajı gönderilemedi: {e}")

# Ürün listesi - Site bazlı gruplanmış
products = {
    "Zara": [
        {"name": "Örnek Ürün", "url": "https://www.zara.com/tr/tr/ornek-urun-p01234567.html"}
    ],
    "Bershka": [
        {"name": "Örnek Ürün", "url": "https://www.bershka.com/tr/ornek-urun-c0p123456789.html"}
    ]
}

def check_stock():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    for site, items in products.items():
        print(f"Kontrol edilen site: {site}")
        for item in items:
            try:
                response = requests.get(item["url"], headers=headers)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Basit bir stok kelimesi kontrolü veya İnditex özel yapısı eklenebilir
                    # Burada varsayılan olarak sayfada "tükenmiştir" veya benzeri bir ibare olup olmadığına bakılır
                    page_text = soup.get_text().lower()
                    
                    if "tükendi" in page_text or "out of stock" in page_text:
                        print(f"{item['name']} - Stokta yok.")
                    else:
                        print(f"{item['name']} - STOKTA OLABİLİR!")
                        send_telegram_message(f"📢 {item['name']} ({site}) stokta olabilir! Link: {item['url']}")
                else:
                    print(f"Sayfa yüklenemedi: {item['url']} (Durum: {response.status_code})")
            except Exception as e:
                print(f"Hata oluştu: {e}")

if __name__ == "__main__":
    check_stock()
