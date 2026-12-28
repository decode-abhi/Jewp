import asyncio, json, os, asyncpg
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
async def main():
    c = await asyncpg.connect(os.environ["DATABASE_URL"])
    for f in ("schema.sql", "upgrade.sql"): await c.execute(Path(f).read_text())
    if not await c.fetchval("SELECT count(*) FROM categories") and Path("catalog.json").exists():
        for p in json.loads(Path("catalog.json").read_text()):
            slug = p["category"].lower().replace(" ", "-")
            k = await c.fetchval("SELECT id FROM categories WHERE slug=$1", slug) or await c.fetchval("INSERT INTO categories(name,slug) VALUES($1,$2) RETURNING id", p["category"], slug)
            await c.execute("INSERT INTO products(category_id,name,price,stock,description,image) VALUES($1,$2,$3,$4,$5,$6)", k, p["name"], p["price"], p["stock"], p["description"], p["image"])
    if not await c.fetchval("SELECT count(*) FROM categories"):
        for n in "Rings,Earrings,Necklaces,Pendants,Chains,Bracelets,Bangles,Mangalsutra,Anklets,Nose Pins".split(","):
            k = await c.fetchval("INSERT INTO categories(name,slug) VALUES($1,$2) RETURNING id", n, n.lower().replace(" ", "-"))
            for i, s in enumerate("Pearl,Solitaire,Emerald,Ruby,Classic,Twisted,Floral,Heart,Evil Eye,Minimal".split(",")):
                await c.execute("INSERT INTO products(category_id,name,price,stock,description,image) VALUES($1,$2,$3,20,'Demo piece for testing.',$4)", k, f"{s} {n.rstrip('s')}", 799 + i * 250 + k * 40, f"art-{n.lower().replace(' ', '-')}-{i % 5}.svg")
    print("Seeded"); await c.close()
asyncio.run(main())
