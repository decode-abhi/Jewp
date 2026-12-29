<?php
foreach (is_file(__DIR__.'/.env') ? file(__DIR__.'/.env', FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES) : [] as $l)
    if (str_contains($l, '=') && $l[0] !== '#') { [$k, $v] = explode('=', trim($l), 2); if (getenv($k) === false) putenv("$k=$v"); }
function db(): PDO {
    static $pdo;
    if (!$pdo) {
        $u = parse_url(getenv('DATABASE_URL'));
        $pdo = new PDO("pgsql:host={$u['host']};port=".($u['port'] ?? 5432).";dbname=".ltrim($u['path'], '/'),
            urldecode($u['user']), urldecode($u['pass'] ?? ''),
            [PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION, PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC, PDO::ATTR_PERSISTENT => true]);
    }
    return $pdo;
}
function q(string $sql, array $a = []): array { $s = db()->prepare($sql); $s->execute($a); return $s->fetchAll(); }
function one(string $sql, array $a = []) { return q($sql, $a)[0] ?? null; }
