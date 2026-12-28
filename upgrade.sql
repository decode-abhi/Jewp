ALTER TABLE orders ADD COLUMN IF NOT EXISTS state TEXT DEFAULT 'Gujarat', ADD COLUMN IF NOT EXISTS coupon TEXT,
 ADD COLUMN IF NOT EXISTS discount INT DEFAULT 0, ADD COLUMN IF NOT EXISTS shipping INT DEFAULT 0,
 ADD COLUMN IF NOT EXISTS taxable NUMERIC(12,2), ADD COLUMN IF NOT EXISTS tax NUMERIC(12,2), ADD COLUMN IF NOT EXISTS token TEXT;
UPDATE orders SET taxable=round(total/1.03,2), tax=total-round(total/1.03,2), token=md5(random()::text||id) WHERE token IS NULL;
CREATE TABLE IF NOT EXISTS coupons(code TEXT PRIMARY KEY, percent INT CHECK(percent BETWEEN 1 AND 90), active BOOLEAN DEFAULT true);
CREATE INDEX IF NOT EXISTS orders_created_idx ON orders(created);
CREATE INDEX IF NOT EXISTS orders_token_idx ON orders(token);
CREATE INDEX IF NOT EXISTS items_order_idx ON order_items(order_id);
