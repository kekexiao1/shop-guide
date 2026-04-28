import json, hashlib, sys, os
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


def gen_chunk_id(sku_id: str, chunk_type: str, idx: int) -> str:
    raw = f"{sku_id}_{chunk_type}_{idx}"
    return hashlib.md5(raw.encode()).hexdigest()[:16]


def chunk_title(product: dict) -> list:
    return [{
        "chunk_id": gen_chunk_id(product["sku_id"], "title", 0),
        "sku_id": product["sku_id"],
        "chunk_type": "title",
        "content": product["title"],
    }]


def chunk_params(product: dict) -> list:
    chunks = []
    params = product.get("params", "")
    if not params:
        return chunks
    for i, item in enumerate(params.split("|")):
        item = item.strip()
        if not item:
            continue
        chunks.append({
            "chunk_id": gen_chunk_id(product["sku_id"], "param", i),
            "sku_id": product["sku_id"],
            "chunk_type": "param",
            "content": item,
        })
    return chunks


def chunk_detail(product: dict, max_chars: int = 200) -> list:
    chunks = []
    detail = product.get("detail", "")
    if not detail:
        return chunks
    start = 0
    idx = 0
    while start < len(detail):
        end = min(start + max_chars, len(detail))
        if end < len(detail) and detail[end] not in ("。", "！", "？", "；", "\n", " "):
            for pos in range(end, max(start, end - 40), -1):
                if detail[pos] in ("。", "！", "？", "；", "\n"):
                    end = pos + 1
                    break
        segment = detail[start:end].strip()
        if segment:
            chunks.append({
                "chunk_id": gen_chunk_id(product["sku_id"], "detail", idx),
                "sku_id": product["sku_id"],
                "chunk_type": "detail",
                "content": segment,
            })
            idx += 1
        start = end
    return chunks


def chunk_comments(product: dict) -> list:
    chunks = []
    comments = product.get("comments", "")
    if not comments:
        return chunks
    for i, comment in enumerate(comments.split("|")):
        comment = comment.strip()
        if not comment:
            continue
        chunks.append({
            "chunk_id": gen_chunk_id(product["sku_id"], "comment", i),
            "sku_id": product["sku_id"],
            "chunk_type": "comment",
            "content": comment,
        })
    return chunks


def chunk_product(product: dict) -> list:
    return (
        chunk_title(product)
        + chunk_params(product)
        + chunk_detail(product)
        + chunk_comments(product)
    )


def fetch_all_products() -> list:
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT sku_id, title, params, detail, comments FROM products")
            return cursor.fetchall()
    finally:
        conn.close()


def main():
    products = fetch_all_products()
    print(f"[读取] 从 MySQL 读取 {len(products)} 条商品")

    all_chunks = []
    for p in products:
        all_chunks.extend(chunk_product(p))

    output_path = "data_pipeline/chunks.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=2)

    print(f"[OK] 生成 {len(all_chunks)} 个 chunk，已保存到 {output_path}")

    type_stats = {}
    for c in all_chunks:
        type_stats[c["chunk_type"]] = type_stats.get(c["chunk_type"], 0) + 1
    print(f"[统计] 分块类型分布: {type_stats}")

    sample = all_chunks[0]
    print(f"[样例] chunk_id={sample['chunk_id']}, type={sample['chunk_type']}, content={sample['content'][:60]}")


if __name__ == "__main__":
    main()
