import os
import re
import requests
from bs4 import BeautifulSoup

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_ID = os.environ.get("CHAT_ID", "")

DEFAULT_PRODUCTS = [
    {
        "name": "Oversize yarasa kollu ceket - Bershka",
        "url": "https://www.bershka.com/tr/c0p226931531.html?colorId=800",
    },
    {
        "name": "Suni süet tokalı çanta - Bershka",
        "url": "https://www.bershka.com/tr/c0p242989284.html?colorId=600",
    },
    {
        "name": "Suni süet dik yaka ceket - Bershka",
        "url": "https://www.bershka.com/tr/c0p226926593.html?colorId=717",
    },
    {
        "name": "Nefes alabilen ve hızlı kuruyan teknik kumaşlı askılı tişört - Bershka",
        "url": "https://www.bershka.com/tr/c0p228309027.html?colorId=249",
    },
    {
        "name": "Fermuarlı, kapüşonlu, suni kürk görünümlü hırka - Bershka (712)",
        "url": "https://www.bershka.com/tr/c0p234047705.html?colorId=712",
    },
    {
        "name": "Fermuarlı, kapüşonlu, suni kürk görünümlü hırka - Bershka (802)",
        "url": "https://www.bershka.com/tr/c0p234047705.html?colorId=802",
    },
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}


def get_products() -> list[dict]:
    env_urls = [
        u.strip()
        for u in os.environ.get("PRODUCT_URLS", "").split(",")
        if u.strip()
    ]
    if env_urls:
        return [{"name": f"Ürün {i + 1}", "url": u} for i, u in enumerate(env_urls)]
    return DEFAULT_PRODUCTS


def send_telegram(message: str) -> None:
    if not BOT_TOKEN or not CHAT_ID:
        print("BOT_TOKEN veya CHAT_ID eksik; mesaj gönderilemedi.")
        return
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    resp = requests.post(
        url,
        json={"chat_id": CHAT_ID, "text": message, "disable_web_page_preview": True},
        timeout=20,
    )
    print(f"Telegram yanıtı: {resp.status_code}")


def check_page(item: dict) -> tuple[str, bool]:
    url = item["url"]
    name = item["name"]
    try:
        resp = requests.get(url, headers=HEADERS, timeout=25)
    except requests.RequestException as exc:
        return f"İstek hatası | {name}: {exc}", False

    if resp.status_code in (401, 403, 429):
        return f"Engellendi ({resp.status_code}) | {name}", False

    if resp.status_code != 200:
        return f"HTTP {resp.status_code} | {name}", False

    soup = BeautifulSoup(resp.text, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else name
    text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).lower()

    hints = [
        kw
        for kw in ["stokta", "tükendi", "sold out", "out of stock", "in stock", "sepete ekle", "add to cart"]
        if kw in text
    ]
    summary = ", ".join(hints) if hints else "belirsiz/dinamik yükleniyor"
    return f"{title} | İpuçları: {summary} | {url}", True


def main() -> None:
    products = get_products()
    results = []
    valid_count = 0

    for item in products:
        line, ok = check_page(item)
        results.append(line)
        print(line)
        if ok:
            valid_count += 1

    if valid_count == 0:
        print("Tüm ürünler engellendi veya hata verdi; Telegram bildirimi atlandı.")
        return

    send_telegram("Stok Kontrol Özeti:\n" + "\n".join(results))


if __name__ == "__main__":
    main()