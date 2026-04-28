"""一键初始化：建表 → 导入商品 → 分块 → 向量化 → 写入 Qdrant"""

import sys, os, argparse, time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql
from qdrant_client import QdrantClient
from backend.config import settings

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQL_PATH = os.path.join(PROJECT_ROOT, "data_pipeline", "init_mysql.sql")
RAW_JSON_PATH = os.path.join(PROJECT_ROOT, "data_pipeline", "raw_products.json")
CHUNKS_PATH = os.path.join(PROJECT_ROOT, "data_pipeline", "chunks.json")
COLLECTION_NAME = "product_kb"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}")


def step_mysql(force: bool):
    log("Step 1/4: 检查 MySQL 连接并建表...")
    try:
        conn = pymysql.connect(
            host=settings.mysql_host,
            port=settings.mysql_port,
            user=settings.mysql_user,
            password=settings.mysql_password,
            charset="utf8mb4",
        )
    except pymysql.err.OperationalError as e:
        log(f"  [失败] MySQL 连接失败: {e}")
        sys.exit(1)

    try:
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{settings.mysql_db}` DEFAULT CHARACTER SET utf8mb4")
            cursor.execute(f"USE `{settings.mysql_db}`")

            with open(SQL_PATH, "r", encoding="utf-8") as f:
                sql = f.read()
            for statement in sql.split(";"):
                s = statement.strip()
                if s:
                    cursor.execute(s + ";")
            conn.commit()
            log("  [OK] MySQL 表结构就绪")
    finally:
        conn.close()


def step_load_data(force: bool):
    log("Step 2/4: 检查商品数据...")
    conn = pymysql.connect(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        database=settings.mysql_db,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS cnt FROM products")
            count = cursor.fetchone()["cnt"]
    finally:
        conn.close()

    if count > 0 and not force:
        log(f"  [跳过] products 表已有 {count} 条数据 (使用 --force 重新导入)")
        return

    if force:
        log("  [强制] 清空 products 表...")
        conn = pymysql.connect(
            host=settings.mysql_host,
            port=settings.mysql_port,
            user=settings.mysql_user,
            password=settings.mysql_password,
            database=settings.mysql_db,
            charset="utf8mb4",
        )
        try:
            with conn.cursor() as cursor:
                cursor.execute("DELETE FROM product_chunks")
                cursor.execute("DELETE FROM products")
            conn.commit()
        finally:
            conn.close()

    from data_pipeline.load_to_mysql import load_products
    load_products(RAW_JSON_PATH)
    log("  [OK] 商品数据导入完成")


def step_chunk_and_index(force: bool):
    log("Step 3/4: 检查 Qdrant 集合状态...")
    local_path = os.path.join(PROJECT_ROOT, "qdrant_data")
    if os.path.isdir(local_path):
        client = QdrantClient(path=local_path)
    else:
        client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)

    try:
        names = [c.name for c in client.get_collections().collections]
    except Exception as e:
        log(f"  [失败] Qdrant 连接失败: {e}")
        sys.exit(1)

    exists = COLLECTION_NAME in names
    if exists and not force:
        info = client.get_collection(COLLECTION_NAME)
        log(f"  [跳过] 集合 {COLLECTION_NAME} 已存在，点数: {info.points_count} (使用 --force 重建)")
        return

    if force and exists:
        log("  [强制] 删除并重建集合...")
        client.delete_collection(COLLECTION_NAME)

    log("  [分块] 从 MySQL 读取商品并生成 chunk...")
    from data_pipeline.chunking import fetch_all_products, chunk_product
    import json

    products = fetch_all_products()
    all_chunks = []
    for p in products:
        all_chunks.extend(chunk_product(p))

    with open(CHUNKS_PATH, "w", encoding="utf-8") as f:
        json.dump(all_chunks, f, ensure_ascii=False, indent=2)
    log(f"  [OK] 生成 {len(all_chunks)} 个 chunk")

    log("  [向量化] 编码并写入 Qdrant...")
    from data_pipeline.embed_and_index import create_collection, load_sku_info
    from sentence_transformers import SentenceTransformer
    from qdrant_client.models import PointStruct

    model = SentenceTransformer(settings.embedding_model_path)
    sku_info = load_sku_info()

    texts = [c["content"] for c in all_chunks]
    vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=True)

    create_collection(client)
    log("  [写入] Qdrant...")

    BATCH_SIZE = 128
    points = []
    for i, chunk in enumerate(all_chunks):
        info = sku_info.get(chunk["sku_id"], {"price": 0.0, "brand": ""})
        points.append(PointStruct(
            id=hash(chunk["chunk_id"]) % (2**63),
            vector=vectors[i].tolist(),
            payload={
                "sku_id": chunk["sku_id"],
                "chunk_type": chunk["chunk_type"],
                "content": chunk["content"],
                "price": info["price"],
                "brand": info["brand"],
            },
        ))
        if len(points) >= BATCH_SIZE:
            client.upsert(collection_name=COLLECTION_NAME, points=points)
            points.clear()
    if points:
        client.upsert(collection_name=COLLECTION_NAME, points=points)

    count = client.count(collection_name=COLLECTION_NAME)
    log(f"  [OK] Qdrant 写入完成，集合点数: {count.count}")


def step_verify():
    log("Step 4/4: 最终验证...")
    conn = pymysql.connect(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        database=settings.mysql_db,
        cursorclass=pymysql.cursors.DictCursor,
    )
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) AS cnt FROM products")
            log(f"  MySQL products: {cursor.fetchone()['cnt']} 行")
    finally:
        conn.close()

    local_path = os.path.join(PROJECT_ROOT, "qdrant_data")
    if os.path.isdir(local_path):
        client = QdrantClient(path=local_path)
    else:
        client = QdrantClient(host=settings.qdrant_host, port=settings.qdrant_port)
    try:
        info = client.get_collection(COLLECTION_NAME)
        log(f"  Qdrant {COLLECTION_NAME}: {info.points_count} 点")
    except Exception:
        log("  Qdrant 集合不存在")

    log("  [OK] 初始化完成，可以启动 API: uvicorn backend.main:app --reload")


def main():
    parser = argparse.ArgumentParser(description="ShopGuide-RAG 一键初始化")
    parser.add_argument("--force", action="store_true", help="强制重新初始化（清空已有数据）")
    args = parser.parse_args()

    t0 = time.time()
    log("========== ShopGuide-RAG 初始化开始 ==========")
    step_mysql(args.force)
    step_load_data(args.force)
    step_chunk_and_index(args.force)
    step_verify()
    log(f"========== 总耗时: {time.time() - t0:.1f}s ==========")


if __name__ == "__main__":
    main()
