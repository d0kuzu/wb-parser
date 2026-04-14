import requests
import pandas as pd
import time
import json
import os

def get_basket_num(nm_id):
    vol = nm_id // 100000
    if 0 <= vol <= 143: return "01"
    elif 144 <= vol <= 287: return "02"
    elif 288 <= vol <= 431: return "03"
    elif 432 <= vol <= 719: return "04"
    elif 720 <= vol <= 1007: return "05"
    elif 1008 <= vol <= 1061: return "06"
    elif 1062 <= vol <= 1115: return "07"
    elif 1116 <= vol <= 1169: return "08"
    elif 1170 <= vol <= 1313: return "09"
    elif 1314 <= vol <= 1601: return "10"
    elif 1602 <= vol <= 1655: return "11"
    elif 1656 <= vol <= 1919: return "12"
    elif 1920 <= vol <= 2045: return "13"
    elif 2046 <= vol <= 2189: return "14"
    elif 2190 <= vol <= 2405: return "15"
    elif 2406 <= vol <= 2621: return "16"
    elif 2622 <= vol <= 2837: return "17"
    elif 2838 <= vol <= 3053: return "18"
    elif 3054 <= vol <= 3269: return "19"
    elif 3270 <= vol <= 3485: return "20"
    elif 3486 <= vol <= 3701: return "21"
    elif 3702 <= vol <= 3917: return "22"
    elif 3918 <= vol <= 4133: return "23"
    elif 4134 <= vol <= 4349: return "24"
    elif 4350 <= vol <= 4565: return "25"
    elif 4566 <= vol <= 4781: return "26"
    elif 4782 <= vol <= 4997: return "27"
    elif 4998 <= vol <= 5213: return "28"
    else: return "29"

def fetch_products(query, pages=1):
    url = "https://search.wb.ru/exactmatch/ru/common/v5/search"
    products = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
    for page in range(1, pages + 1):
        params = {"ab_testing": "false", "appType": "1", "curr": "rub", "dest": "-1257786", "query": query, "resultset": "catalog", "sort": "popular", "spp": "30", "suppressSpellcheck": "false", "page": page}
        try:
            r = requests.get(url, params=params, headers=headers, timeout=10)
            if r.status_code == 200:
                data = r.json()
                items = data.get("data", {}).get("products", [])
                if not items: items = data.get("products", [])
                if not items: break
                products.extend(items)
            time.sleep(1)
        except: break
    return products

def get_details(nm_id):
    basket = get_basket_num(nm_id)
    vol, part = nm_id // 100000, nm_id // 1000
    url = f"https://basket-{basket}.wbbasket.ru/vol{vol}/part{part}/{nm_id}/info/ru/card.json"
    try:
        r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=5)
        if r.status_code == 200: return r.json()
    except: pass
    return {}

def run():
    query = "пальто из натуральной шерсти"
    raw_products = fetch_products(query)
    
    # Path for cached use in case of rate limits (assistant use)
    if not raw_products and os.path.exists("search_cache.json"):
        with open("search_cache.json", "r", encoding="utf-8") as f:
            raw_products = json.load(f)

    data = []
    for p in raw_products[:50]: # First 50 for stability
        nm_id = p["id"]
        det = get_details(nm_id)
        
        price = p.get("sizes", [{}])[0].get("price", {}).get("product", 0) / 100
        if price == 0: price = p.get("priceU", 0) / 100
        
        opts = det.get("options", [])
        char_str = "\n".join([f"{o.get('name')}: {o.get('value')}" for o in opts])
        country = next((o.get("value") for o in opts if o.get("name") == "Страна производства"), "Неизвестно")
        
        basket = get_basket_num(nm_id)
        vol, part = nm_id // 100000, nm_id // 1000
        img_count = det.get("media", {}).get("photos", 3)
        images = [f"https://basket-{basket}.wbbasket.ru/vol{vol}/part{part}/{nm_id}/images/big/{i}.webp" for i in range(1, img_count + 1)]
        
        item = {
            "Ссылка на товар": f"https://www.wildberries.ru/catalog/{nm_id}/detail.aspx",
            "Артикул": nm_id,
            "Название": p.get("name"),
            "Цена": price,
            "Описание": det.get("description", ""),
            "Ссылки на изображения через запятую": ", ".join(images),
            "Все характеристики с сохранением их структуры": char_str,
            "Название селлера": p.get("supplier", "Unknown"),
            "Ссылка на селлера": f"https://www.wildberries.ru/seller/{p.get('supplierId')}" if p.get('supplierId') else "",
            "Размеры товара через запятую": ", ".join([str(s.get("name")) for s in p.get("sizes", [])]),
            "Остатки по товару (число)": p.get("totalQuantity", 0),
            "Рейтинг": p.get("reviewRating", 0),
            "Количество отзывов": p.get("feedbacks", 0),
            "Country": country
        }
        data.append(item)
        time.sleep(0.2)
        
    df = pd.DataFrame(data)
    if not df.empty:
        df.drop(columns=["Country"]).to_excel("full_catalog.xlsx", index=False)
        mask = (df["Рейтинг"] >= 4.5) & (df["Цена"] <= 10000) & (df["Country"] == "Россия")
        df[mask].drop(columns=["Country"]).to_excel("filtered_catalog.xlsx", index=False)

if __name__ == "__main__":
    run()
