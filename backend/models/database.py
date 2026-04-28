import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pymysql
from backend.config import settings


class ProductDB:
    def __init__(self):
        self._connect()

    def _connect(self):
        self.conn = pymysql.connect(
            host=settings.mysql_host,
            port=settings.mysql_port,
            user=settings.mysql_user,
            password=settings.mysql_password,
            database=settings.mysql_db,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )

    def _execute(self, sql: str, params=None) -> list:
        try:
            with self.conn.cursor() as cursor:
                cursor.execute(sql, params or ())
                return cursor.fetchall()
        except pymysql.err.OperationalError:
            self._connect()
            with self.conn.cursor() as cursor:
                cursor.execute(sql, params or ())
                return cursor.fetchall()

    def close(self):
        self.conn.close()

    def get_product(self, sku_id: str) -> dict | None:
        rows = self._execute("SELECT * FROM products WHERE sku_id = %s", (sku_id,))
        return rows[0] if rows else None

    def search_by_keyword(self, query: str, limit: int = 50) -> list[dict]:
        import re
        conditions = []
        params = []

        patterns = {f"%{query}%", f"%{query.replace(' ', '')}%", f"%{query.replace(' ', '%')}%"}
        for word in query.split():
            if len(word) > 1:
                patterns.add(f"%{word}%")
        for token in re.findall(r"[\u4e00-\u9fff]+|[a-zA-Z0-9]+", query):
            if len(token) > 1:
                patterns.add(f"%{token}%")

        for p in patterns:
            conditions.append("(title LIKE %s OR params LIKE %s OR detail LIKE %s)")
            params.extend([p, p, p])

        sql = f"""
            SELECT sku_id, title, category, brand, price, params, detail, rating
            FROM products
            WHERE {' OR '.join(conditions)}
            LIMIT %s
        """
        params.append(limit)
        return self._execute(sql, params)

    def get_products_by_skus(self, sku_ids: list) -> list[dict]:
        if not sku_ids:
            return []
        placeholders = ",".join(["%s"] * len(sku_ids))
        sql = f"SELECT * FROM products WHERE sku_id IN ({placeholders})"
        return self._execute(sql, sku_ids)


if __name__ == "__main__":
    db = ProductDB()

    print("=== get_product 测试 ===")
    all_skus = db._execute("SELECT sku_id FROM products LIMIT 1")
    if all_skus:
        pid = all_skus[0]["sku_id"]
        prod = db.get_product(pid)
        print(f"sku_id={pid}")
        for k, v in prod.items():
            print(f"  {k}: {v}")
    else:
        print("  products 表为空")

    print("\n=== search_by_keyword 测试 ===")
    results = db.search_by_keyword("小米")
    print(f"搜索 '小米': 命中 {len(results)} 条")
    for r in results[:5]:
        print(f"  {r['sku_id'][:12]}... | {r['title'][:40]} | {r['price']}")

    print("\n=== get_products_by_skus 测试 ===")
    all_skus = db._execute("SELECT sku_id FROM products LIMIT 3")
    sku_ids = [r["sku_id"] for r in all_skus]
    prods = db.get_products_by_skus(sku_ids)
    print(f"查询 {len(sku_ids)} 个 sku: 返回 {len(prods)} 条")
    for p in prods:
        print(f"  {p['sku_id'][:12]}... | {p['title'][:40]} | {p['brand']} | {p['price']}")
