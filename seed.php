<?php
require __DIR__.'/db.php';
foreach (['schema.sql', 'upgrade.sql'] as $f) db()->exec(file_get_contents(__DIR__."/$f"));
if (!one('SELECT 1 FROM categories LIMIT 1')) {
    foreach (explode(',', 'Rings,Earrings,Necklaces,Pendants,Chains,Bracelets,Bangles,Mangalsutra,Anklets,Nose Pins') as $n) {
        $slug = str_replace(' ', '-', strtolower($n));
        $k = one('INSERT INTO categories(name,slug) VALUES(?,?) RETURNING id', [$n, $slug])['id'];
        foreach (explode(',', 'Pearl,Solitaire,Emerald,Ruby,Classic,Twisted,Floral,Heart,Evil Eye,Minimal') as $i => $s)
            q("INSERT INTO products(category_id,name,price,stock,description,image) VALUES(?,?,?,20,'Demo piece for testing.',?)",
              [$k, "$s ".rtrim($n, 's'), 799 + $i * 250 + $k * 40, "art-$slug-".($i % 5).'.svg']);
    }
}
echo "Seeded\n";
