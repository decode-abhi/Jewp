"""Run once: saves product photos from your own store into uploads/ and writes catalog.json."""
import json, re, html, urllib.request
from pathlib import Path
SITE = "https://happyjewellers.com"
COLLECTIONS = {"rings": "Rings", "earring": "Earrings", "necklace-set": "Necklace Sets", "pendants": "Pendants",
               "mangalsutra": "Mangalsutra", "bracelets": "Bracelets", "chain": "Chains", "gifting-item": "Gifts"}
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()
Path("uploads").mkdir(exist_ok=True)
catalog, seen = [], set()
for handle, category in COLLECTIONS.items():
    try:
        found = json.loads(get(f"{SITE}/collections/{handle}/products.json?limit=30"))["products"]
    except Exception as e:
        print(category, "skipped:", e); continue
    for p in found:
        price = round(float(p["variants"][0]["price"]))
        if p["id"] in seen or not price or not p["images"]: continue
        src = p["images"][0]["src"]
        name = f"hj-{p['id']}" + Path(src.split("?")[0]).suffix
        try:
            Path("uploads", name).write_bytes(get(src + ("&" if "?" in src else "?") + "width=900"))
        except Exception as e:
            print(p["title"], "image failed:", e); continue
        seen.add(p["id"])
        catalog.append({"category": category, "name": p["title"], "price": price, "image": name,
                        "stock": 1 if p["variants"][0]["available"] else 0,
                        "description": html.unescape(re.sub("<[^>]*>", " ", p["body_html"] or "")).strip()})
    print(category, len(found), "found")
Path("catalog.json").write_text(json.dumps(catalog, indent=1))
print("Saved", len(catalog), "products")
