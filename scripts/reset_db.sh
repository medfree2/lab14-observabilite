#!/usr/bin/env bash
set -euo pipefail
# Cette base est exclusivement réservée aux essais du laboratoire.
[[ "${CONFIRM_RESET:-}" == "products_db" ]] || { echo 'Définir CONFIRM_RESET=products_db pour confirmer la remise à zéro du jeu de test.' >&2; exit 1; }
docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysql -ulab_user products_db' <<'SQL'
DELETE FROM products;
ALTER TABLE products AUTO_INCREMENT=1;
INSERT INTO products(name,price) VALUES ('Produit A',10.99),('Produit B',15.49),('Produit C',7.25);
SQL
