import os, re, uuid, asyncio, secrets
from contextlib import asynccontextmanager
from pathlib import Path
import asyncpg
from dotenv import load_dotenv
from fastapi import FastAPI, Request, UploadFile, Form, Depends, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware
from services import OrderService, OrderError

load_dotenv()
ROOT = Path(__file__).parent; UP = ROOT / "uploads"; S = {}

@asynccontextmanager
async def life(app):
    UP.mkdir(exist_ok=True)
    S["db"] = await asyncpg.create_pool(os.environ["DATABASE_URL"], min_size=2, max_size=10)
    S["orders"] = OrderService(S["db"])
    yield
    await S["db"].close()

app = FastAPI(lifespan=life, docs_url=None)
app.add_middleware(SessionMiddleware, secret_key=os.environ["SESSION_SECRET"], same_site="strict")

async def q(sql, *a): return [dict(r) for r in await S["db"].fetch(sql, *a)]
def admin(r: Request):
    if not r.session.get("admin"): raise HTTPException(401, "Login required")

class Order(BaseModel):
    cart: dict[int, int]
    name: str = Field(min_length=1, max_length=100)
    phone: str = Field(pattern=r"^[0-9]{10}$")
    address: str = Field(min_length=3, max_length=500)
    state: str = "Gujarat"
    coupon: str = ""

@app.exception_handler(OrderError)
async def bad(r, e): return JSONResponse({"detail": str(e)}, 400)

@app.get("/api/categories")
async def categories(): return await q("SELECT * FROM categories ORDER BY name")

@app.get("/api/products")
async def products(cat: str = "", s: str = "", sort: str = "", max: int = 2000000000, page: int = 1):
    order = {"low": "p.price", "high": "p.price DESC"}.get(sort, "p.id DESC")
    return await q(f"""SELECT p.* FROM products p JOIN categories c ON c.id=p.category_id WHERE p.active
      AND ($1='' OR c.slug=$1) AND ($2='' OR p.name ILIKE '%'||$2||'%') AND p.price<=$3 ORDER BY {order} LIMIT 24 OFFSET $4""",
      cat, s, max, (page - 1 if page > 1 else 0) * 24)

@app.post("/api/orders")
async def place(o: Order): return await S["orders"].place(o)

@app.get("/api/invoice/{token}")
async def invoice(token: str):
    o = await q("SELECT * FROM orders WHERE token=$1", token)
    if not o: raise HTTPException(404, "Not found")
    items = await q("SELECT p.name,i.qty,i.price FROM order_items i JOIN products p ON p.id=i.product_id WHERE order_id=$1", o[0]["id"])
    return {**o[0], "items": items}

@app.get("/api/track")
async def track(id: int, phone: str):
    o = await q("SELECT id,status,token FROM orders WHERE id=$1 AND phone=$2", id, phone)
    if not o: raise HTTPException(404, "No order matches these details")
    return o[0]

@app.post("/api/admin/login")
async def login(r: Request, password: str = Form()):
    await asyncio.sleep(0.8)
    real = os.getenv("ADMIN_PASSWORD", "")
    if not real or not secrets.compare_digest(password.encode(), real.encode()): raise HTTPException(401, "Wrong password")
    r.session["admin"] = True; return {"ok": True}

@app.get("/api/admin/data", dependencies=[Depends(admin)])
async def data():
    return {"orders": await q("SELECT id,name,phone,total,status FROM orders ORDER BY id DESC LIMIT 50"),
      "products": await q("SELECT * FROM products ORDER BY id DESC LIMIT 200"),
      "gst": await q("""SELECT to_char(created,'YYYY-MM') AS month,count(*) orders,sum(taxable) taxable,sum(tax) tax,sum(total) total
        FROM orders WHERE status NOT IN ('cancelled','pending') GROUP BY 1 ORDER BY 1 DESC LIMIT 12""")}

@app.post("/api/admin/product", dependencies=[Depends(admin)])
async def save(name: str = Form(), category_id: int = Form(), price: int = Form(), stock: int = Form(),
               description: str = Form(""), active: bool = Form(True), id: int = Form(0), image: UploadFile | None = None):
    file = None
    if image and image.filename:
        ext = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "video/mp4": ".mp4"}.get(image.content_type)
        body = await image.read(50_000_001)
        if not ext or len(body) > 50_000_000: raise HTTPException(400, "JPG, PNG, WEBP or MP4 up to 50 MB")
        file = uuid.uuid4().hex + ext; (UP / file).write_bytes(body)
    col = "video" if file and file.endswith(".mp4") else "image"
    args = [name, category_id, price, stock, description, active]
    if not id:
        id = await S["db"].fetchval("INSERT INTO products(name,category_id,price,stock,description,active) VALUES($1,$2,$3,$4,$5,$6) RETURNING id", *args)
    else:
        await S["db"].execute("UPDATE products SET name=$1,category_id=$2,price=$3,stock=$4,description=$5,active=$6 WHERE id=$7", *args, id)
    if file: await S["db"].execute(f"UPDATE products SET {col}=$2 WHERE id=$1", id, file)
    return {"id": id}

@app.post("/api/admin/category", dependencies=[Depends(admin)])
async def category(name: str = Form()):
    await S["db"].execute("INSERT INTO categories(name,slug) VALUES($1,$2) ON CONFLICT DO NOTHING", name, re.sub(r"[^a-z0-9]+", "-", name.lower()))

@app.post("/api/admin/order", dependencies=[Depends(admin)])
async def status(id: int = Form(), status: str = Form()):
    if status not in {"placed", "paid", "shipped", "delivered", "cancelled"}: raise HTTPException(400, "Bad status")
    await S["orders"].set_status(id, status)

@app.post("/api/admin/coupon", dependencies=[Depends(admin)])
async def coupon(code: str = Form(), percent: int = Form()):
    await S["db"].execute("INSERT INTO coupons VALUES($1,$2,true) ON CONFLICT(code) DO UPDATE SET percent=$2", code.upper(), percent)

@app.get("/media/{name}")
async def media(name: str):
    path = UP / Path(name).name
    if not path.is_file(): raise HTTPException(404)
    return FileResponse(path, headers={"Cache-Control": "max-age=86400"})

app.mount("/static", StaticFiles(directory=ROOT / "static"))
@app.get("/")
async def index(): return FileResponse(ROOT / "static/index.html")
