<?php
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if (PHP_SAPI === 'cli-server' && $path !== '/' && is_file(__DIR__.$path)) return false;
if ($path === '/') { readfile(__DIR__.'/index.html'); exit; }
require __DIR__.'/../db.php'; require __DIR__.'/../OrderService.php';
function out($d, int $code = 200): never { http_response_code($code); header('Content-Type: application/json'); echo json_encode($d); exit; }
function fail(string $m, int $code = 400): never { out(['detail' => $m], $code); }
function session(): void { session_start(['cookie_httponly' => true, 'cookie_samesite' => 'Strict']); }
$route = $_SERVER['REQUEST_METHOD'].' '.$path;
try {
    if (str_starts_with($path, '/api/admin/')) {
        session();
        if ($route === 'POST /api/admin/login') {
            usleep(800000); $real = (string)getenv('ADMIN_PASSWORD');
            if ($real === '' || !hash_equals($real, $_POST['password'] ?? '')) fail('Wrong password', 401);
            session_regenerate_id(true); $_SESSION['admin'] = true; out(['ok' => true]);
        }
        if (empty($_SESSION['admin'])) fail('Login required', 401);
    }
    if (preg_match('#^GET /api/invoice/([\w-]+)$#', $route, $m)) {
        $o = one('SELECT * FROM orders WHERE token=?', [$m[1]]) ?? fail('Not found', 404);
        $o['items'] = q('SELECT p.name,i.qty,i.price FROM order_items i JOIN products p ON p.id=i.product_id WHERE order_id=?', [$o['id']]);
        out($o);
    }
    switch ($route) {
        case 'GET /api/categories': out(q('SELECT * FROM categories ORDER BY name'));
        case 'GET /api/products':
            $order = ['low' => 'p.price', 'high' => 'p.price DESC'][$_GET['sort'] ?? ''] ?? 'p.id DESC';
            $cat = $_GET['cat'] ?? ''; $s = $_GET['s'] ?? '';
            out(q("SELECT p.* FROM products p JOIN categories c ON c.id=p.category_id WHERE p.active AND (?='' OR c.slug=?)
                AND (?='' OR p.name ILIKE '%'||?||'%') AND p.price<=? ORDER BY $order LIMIT 24 OFFSET ?",
                [$cat, $cat, $s, $s, (int)($_GET['max'] ?? 0) ?: 2000000000, (max(1, (int)($_GET['page'] ?? 1)) - 1) * 24]));
        case 'POST /api/orders': out((new OrderService)->place(json_decode(file_get_contents('php://input'), true) ?: []));
        case 'GET /api/track':
            out(one('SELECT id,status,token FROM orders WHERE id=? AND phone=?', [(int)($_GET['id'] ?? 0), $_GET['phone'] ?? '']) ?? fail('No order matches these details', 404));
        case 'GET /api/admin/data': out([
            'orders' => q('SELECT id,name,phone,total,status FROM orders ORDER BY id DESC LIMIT 50'),
            'products' => q('SELECT * FROM products ORDER BY id DESC LIMIT 200'),
            'gst' => q("SELECT to_char(created,'YYYY-MM') AS month,count(*) orders,sum(taxable) taxable,sum(tax) tax,sum(total) total FROM orders WHERE status NOT IN ('cancelled','pending') GROUP BY 1 ORDER BY 1 DESC LIMIT 12")]);
        case 'POST /api/admin/product':
            $file = null; $f = $_FILES['image'] ?? null;
            if ($f && $f['error'] !== UPLOAD_ERR_NO_FILE) {
                $ext = $f['error'] === UPLOAD_ERR_OK ? (['image/jpeg' => 'jpg', 'image/png' => 'png', 'image/webp' => 'webp', 'video/mp4' => 'mp4'][mime_content_type($f['tmp_name'])] ?? null) : null;
                if (!$ext || $f['size'] > 50000000) fail('JPG, PNG, WEBP or MP4, within the upload limit');
                $file = bin2hex(random_bytes(16)).".$ext";
                if (!move_uploaded_file($f['tmp_name'], __DIR__."/media/$file")) fail('Could not save the file', 500);
            }
            $v = [$_POST['name'], (int)$_POST['category_id'], (int)$_POST['price'], (int)$_POST['stock'], $_POST['description'] ?? '', $_POST['active'] ?? 'true'];
            $id = (int)($_POST['id'] ?? 0);
            if ($id) q('UPDATE products SET name=?,category_id=?,price=?,stock=?,description=?,active=? WHERE id=?', [...$v, $id]);
            else $id = one('INSERT INTO products(name,category_id,price,stock,description,active) VALUES(?,?,?,?,?,?) RETURNING id', $v)['id'];
            if ($file) q('UPDATE products SET '.(str_ends_with($file, 'mp4') ? 'video' : 'image').'=? WHERE id=?', [$file, $id]);
            out(['id' => $id]);
        case 'POST /api/admin/category':
            q('INSERT INTO categories(name,slug) VALUES(?,?) ON CONFLICT DO NOTHING', [$_POST['name'], preg_replace('/[^a-z0-9]+/', '-', strtolower($_POST['name']))]); out(null);
        case 'POST /api/admin/order':
            if (!in_array($_POST['status'] ?? '', ['placed', 'paid', 'shipped', 'delivered', 'cancelled'], true)) fail('Bad status');
            (new OrderService)->setStatus((int)$_POST['id'], $_POST['status']); out(null);
        case 'POST /api/admin/coupon':
            q('INSERT INTO coupons VALUES(?,?,true) ON CONFLICT(code) DO UPDATE SET percent=excluded.percent', [strtoupper($_POST['code']), (int)$_POST['percent']]); out(null);
        default: fail('Not found', 404);
    }
} catch (OrderError $e) { fail($e->getMessage()); }
catch (Throwable $e) { error_log($e); fail('Server error', 500); }
