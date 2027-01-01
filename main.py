import json
import os
import re
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

# Kategori bazlı hedef beden filtreleri
SIZE_FILTERS = {
    "ust_giyim": ["XS", "S", "M"],
    "alt_giyim": ["32", "34"],
    "aksesuar": [],  # Beden filtresi uygulanmaz
}

# Ürün listesi - Site bazlı gruplanmış
products = {
    "Bershka": [
        {
            "name": "Oversize yarasa kollu ceket - Bershka",
            "url": "https://www.bershka.com/tr/c0p226931531.html?colorId=800",
            "category": "ust_giyim",
        },
        {
            "name": "Suni süet tokalı çanta - Bershka",
            "url": "https://www.bershka.com/tr/c0p242989284.html?colorId=600",
            "category": "aksesuar",
        },
        {
            "name": "Suni süet dik yaka ceket - Bershka",
            "url": "https://www.bershka.com/tr/c0p226926593.html?colorId=717",
            "category": "ust_giyim",
        },
        {
            "name": "Nefes alabilen ve hızlı kuruyan teknik kumaşlı askılı tişört - Bershka",
            "url": "https://www.bershka.com/tr/c0p228309027.html?colorId=249",
            "category": "ust_giyim",
        },
        {
            "name": "Fermuarlı, kapüşonlu, suni kürk görünümlü hırka - Bershka (712)",
            "url": "https://www.bershka.com/tr/c0p234047705.html?colorId=712",
            "category": "ust_giyim",
        },
        {
            "name": "Fermuarlı, kapüşonlu, suni kürk görünümlü hırka - Bershka (802)",
            "url": "https://www.bershka.com/tr/c0p234047705.html?colorId=802",
            "category": "ust_giyim",
        },
    ],
    "Zara": [],
}

OUT_OF_STOCK_WORDS = [
    "tükendi",
    "stokta yok",
    "out of stock",
    "outofstock",
    "sold out",
    "gelince haber ver",
    "back soon",
    "unavailable",
    "disabled",
]


def send_telegram_message(message):
    if not TELEGRAM_BOT_TOKEN or not CHAT_ID:
        print("Hata: TELEGRAM_BOT_TOKEN veya CHAT_ID eksik.")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
    }
    try:
        resp = requests.post(url, json=payload, timeout=15)
        if resp.status_code != 200:
            print(f"Telegram hatası ({resp.status_code}): {resp.text}")
    except Exception as e:
        print(f"Telegram mesajı gönderilemedi: {e}")


def get_target_sizes(item):
    if "sizes" in item and item["sizes"] is not None:
        return [str(s).strip().upper() for s in item["sizes"]]
    category = item.get("category", "aksesuar")
    return [str(s).strip().upper() for s in SIZE_FILTERS.get(category, [])]


def normalize_size(text):
    return re.sub(r"\s+", " ", str(text).strip()).upper()


def is_element_out_of_stock(el):
    classes = " ".join(el.get("class", [])).lower()
    attrs = " ".join(str(v) for v in el.attrs.values()).lower()
    text = el.get_text(" ", strip=True).lower()
    if el.has_attr("disabled") or el.get("aria-disabled") == "true":
        return True
    combined = f"{classes} {attrs} {text}"
    return any(word in combined for word in OUT_OF_STOCK_WORDS)


def extract_sizes_from_jsonld(soup, target_set):
    available = []
    for script in soup.find_all("script", type="application/ld+json"):
        if not script.string:
            continue
        try:
            data = json.loads(script.string)
        except Exception:
            continue
        nodes = data if isinstance(data, list) else [data]
        for node in nodes:
            offers = node.get("offers", []) if isinstance(node, dict) else []
            if isinstance(offers, dict):
                offers = [offers]
            for offer in offers:
                if not isinstance(offer, dict):
                    continue
                size_raw = offer.get("name") or offer.get("size") or offer.get("sku")
                availability = str(offer.get("availability", "")).lower()
                if not size_raw:
                    continue
                size_norm = normalize_size(size_raw)
                if size_norm in target_set and "instock" in availability:
                    if size_norm not in available:
                        available.append(size_norm)
    return available


def extract_sizes_from_html(soup, target_set):
    available = []
    candidates = soup.find_all(["button", "li", "label", "option", "span", "div"])
    for el in candidates:
        text_norm = normalize_size(el.get_text(" ", strip=True))
        data_size = normalize_size(el.get("data-size", ""))
        matched = None
        if text_norm in target_set:
            matched = text_norm
        elif data_size in target_set:
            matched = data_size
        if matched and not is_element_out_of_stock(el):
            if matched not in available:
                available.append(matched)
    return available


def check_stock():
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    for site, items in products.items():
        if not items:
            continue
        print(f"Kontrol edilen site: {site}")
        for item in items:
            name = item["name"]
            url = item["url"]
            target_sizes = get_target_sizes(item)
            try:
                response = requests.get(url, headers=headers, timeout=15)
                if response.status_code != 200:
                    print(f"Sayfa yüklenemedi: {url} (Durum: {response.status_code})")
                    continue

                soup = BeautifulSoup(response.text, "html.parser")

                # Aksesuar gibi beden filtresi olmayan ürünler
                if not target_sizes:
                    page_text = soup.get_text(" ", strip=True).lower()
                    if "tükendi" in page_text or "out of stock" in page_text:
                        print(f"{name} - Stokta yok.")
                    else:
                        print(f"{name} - STOKTA OLABİLİR!")
                        send_telegram_message(
                            f"📢 {name} ({site}) stokta olabilir!\nLink: {url}"
                        )
                    continue

                # Beden filtresi olan ürünler (ust_giyim: XS/S/M, alt_giyim: 32/34)
                target_set = set(target_sizes)
                in_stock_sizes = extract_sizes_from_jsonld(soup, target_set)
                if not in_stock_sizes:
                    in_stock_sizes = extract_sizes_from_html(soup, target_set)

                if in_stock_sizes:
                    sizes_str = ", ".join(in_stock_sizes)
                    print(f"{name} - HEDEF BEDEN STOKTA: {sizes_str}")
                    send_telegram_message(
                        f"📢 {name} ({site}) hedef bedende stokta!\n"
                        f"Stoktaki bedenler: {sizes_str}\n"
                        f"Link: {url}"
                    )
                else:
                    print(
                        f"{name} - Hedef bedenler ({', '.join(target_sizes)}) stokta değil "
                        "veya sayfa dinamik/korumalı olduğu için okunamadı."
                    )
            except Exception as e:
                print(f"Hata oluştu ({name}): {e}")


if __name__ == "__main__":
    check_stock()