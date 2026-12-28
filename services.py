import secrets
from decimal import Decimal, ROUND_HALF_UP

class OrderError(Exception): pass

class OrderService:
    def __init__(self, pool): self.pool = pool

    async def place(self, o):
        cart = {int(k): min(int(v), 10) for k, v in o.cart.items() if int(v) > 0}
        if not cart: raise OrderError("Your cart is empty")
        async with self.pool.acquire() as c, c.transaction():
            total, items = 0, []
            for pid in sorted(cart):
                p = await c.fetchrow("SELECT * FROM products WHERE id=$1 AND active FOR UPDATE", pid)
                if not p or p["stock"] < cart[pid]: raise OrderError("An item is out of stock")
                await c.execute("UPDATE products SET stock=stock-$2 WHERE id=$1", pid, cart[pid])
                total += p["price"] * cart[pid]; items.append((pid, cart[pid], p["price"]))
            discount, code = 0, o.coupon.strip().upper()
            if code:
                pct = await c.fetchval("SELECT percent FROM coupons WHERE code=$1 AND active", code)
                if not pct: raise OrderError("Invalid coupon")
                discount = round(total * pct / 100)
            total -= discount
            taxable = (Decimal(total) / Decimal("1.03")).quantize(Decimal("0.01"), ROUND_HALF_UP)
            row = await c.fetchrow("""INSERT INTO orders(name,phone,address,state,method,status,total,coupon,discount,taxable,tax,token)
              VALUES($1,$2,$3,$4,'cod','placed',$5,$6,$7,$8,$9,$10) RETURNING id,total,token""",
              o.name, o.phone, o.address, o.state, total, code or None, discount, taxable, total - taxable, secrets.token_urlsafe(24))
            await c.executemany("INSERT INTO order_items VALUES($1,$2,$3,$4)", [(row["id"], *i) for i in items])
            return dict(row)

    async def set_status(self, oid, status):
        async with self.pool.acquire() as c, c.transaction():
            old = await c.fetchval("SELECT status FROM orders WHERE id=$1 FOR UPDATE", oid)
            if not old or old == "cancelled": return
            if status == "cancelled":
                await c.execute("UPDATE products p SET stock=p.stock+i.qty FROM order_items i WHERE i.order_id=$1 AND i.product_id=p.id", oid)
            await c.execute("UPDATE orders SET status=$2 WHERE id=$1", oid, status)
