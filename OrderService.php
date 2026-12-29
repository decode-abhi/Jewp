<?php
class OrderError extends Exception {}
class OrderService {
    private function tx(callable $f) {
        db()->beginTransaction();
        try { $r = $f(); db()->commit(); return $r; } catch (Throwable $e) { db()->rollBack(); throw $e; }
    }
    public function place(array $o): array {
        $cart = array_filter(array_map(fn($n) => min((int)$n, 10), (array)($o['cart'] ?? [])), fn($n) => $n > 0);
        ksort($cart);
        foreach (['name', 'address'] as $f) if (!is_string($o[$f] ?? null) || trim($o[$f]) === '' || strlen($o[$f]) > 500) throw new OrderError("Please enter your $f");
        if (!preg_match('/^[0-9]{10}$/D', (string)($o['phone'] ?? ''))) throw new OrderError('Enter a 10 digit phone number');
        if (!$cart) throw new OrderError('Your cart is empty');
        return $this->tx(function () use ($cart, $o) {
            $total = 0; $items = [];
            foreach ($cart as $id => $qty) {
                $p = one('SELECT price,stock FROM products WHERE id=? AND active FOR UPDATE', [(int)$id]);
                if (!$p || $p['stock'] < $qty) throw new OrderError('An item is out of stock');
                q('UPDATE products SET stock=stock-? WHERE id=?', [$qty, $id]);
                $total += $p['price'] * $qty; $items[] = [$id, $qty, $p['price']];
            }
            $code = strtoupper(trim($o['coupon'] ?? '')); $discount = 0;
            if ($code !== '') {
                $k = one('SELECT percent FROM coupons WHERE code=? AND active', [$code]);
                if (!$k) throw new OrderError('Invalid coupon');
                $discount = (int)round($total * $k['percent'] / 100);
            }
            $total -= $discount; $taxable = round($total / 1.03, 2);
            $row = one("INSERT INTO orders(name,phone,address,state,method,status,total,coupon,discount,taxable,tax,token)
                VALUES(?,?,?,?,'cod','placed',?,?,?,?,?,?) RETURNING id,total,token",
                [$o['name'], $o['phone'], $o['address'], $o['state'] ?? 'Gujarat', $total, $code ?: null, $discount, $taxable, round($total - $taxable, 2), bin2hex(random_bytes(16))]);
            foreach ($items as $i) q('INSERT INTO order_items VALUES(?,?,?,?)', [$row['id'], ...$i]);
            return $row;
        });
    }
    public function setStatus(int $id, string $status): void {
        $this->tx(function () use ($id, $status) {
            $o = one('SELECT status FROM orders WHERE id=? FOR UPDATE', [$id]);
            if (!$o || $o['status'] === 'cancelled') return;
            if ($status === 'cancelled') q('UPDATE products p SET stock=p.stock+i.qty FROM order_items i WHERE i.order_id=? AND i.product_id=p.id', [$id]);
            q('UPDATE orders SET status=? WHERE id=?', [$status, $id]);
        });
    }
}
