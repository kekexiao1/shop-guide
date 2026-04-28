import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql
from backend.config import settings


def get_connection():
    return pymysql.connect(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        database=settings.mysql_db,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def load_products(json_path: str = "data_pipeline/raw_products.json"):
    with open(json_path, "r", encoding="utf-8") as f:
        products = json.load(f)

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO products (sku_id, title, category, brand, price, params, detail, comments, rating, source)
                VALUES (%(sku_id)s, %(title)s, %(category)s, %(brand)s, %(price)s, %(params)s, %(detail)s, %(comments)s, %(rating)s, %(source)s)
                ON DUPLICATE KEY UPDATE
                    title = VALUES(title),
                    category = VALUES(category),
                    brand = VALUES(brand),
                    price = VALUES(price),
                    params = VALUES(params),
                    detail = VALUES(detail),
                    comments = VALUES(comments),
                    rating = VALUES(rating),
                    source = VALUES(source)
            """
            cursor.executemany(sql, products)
            conn.commit()
            print(f"[OK] 写入 {len(products)} 条商品数据到 MySQL `products` 表")
    finally:
        conn.close()


def verify():
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS cnt FROM products")
            row = cursor.fetchone()
            print(f"[验证] products 表共 {row['cnt']} 条记录")

            cursor.execute("SELECT sku_id, title, brand, price FROM products LIMIT 3")
            for r in cursor.fetchall():
                print(f"  - {r['sku_id']} | {r['title']} | {r['brand']} | {r['price']}")
    finally:
        conn.close()


if __name__ == "__main__":
    load_products()
    verify()
