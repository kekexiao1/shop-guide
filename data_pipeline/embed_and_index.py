import json, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import pymysql
from backend.config import settings


MODEL_PATH = r"D:\my_models\embeddings\bge-large-zh-v1.5"
COLLECTION_NAME = "product_kb"
BATCH_SIZE = 128


def get_mysql_conn():
    return pymysql.connect(
        host=settings.mysql_host,
        port=settings.mysql_port,
        user=settings.mysql_user,
        password=settings.mysql_password,
        database=settings.mysql_db,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def load_sku_info() -> dict:
    conn = get_mysql_conn()
    info = {}
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT sku_id, price, brand FROM products")
            for row in cursor.fetchall():
                info[row["sku_id"]] = {
                    "price": float(row["price"]),
                    "brand": row["brand"],
                }
    finally:
        conn.close()
    print(f"[读取] {len(info)} 条商品价格/品牌信息")
    return info


def load_chunks() -> list:
    with open("data_pipeline/chunks.json", "r", encoding="utf-8") as f:
        chunks = json.load(f)
    print(f"[读取] {len(chunks)} 个 chunk")
    return chunks


def create_collection(client: QdrantClient):
    collections = client.get_collections().collections
    names = [c.name for c in collections]
    if COLLECTION_NAME in names:
        print(f"[跳过] 集合 {COLLECTION_NAME} 已存在")
        return
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=VectorParams(size=1024, distance=Distance.COSINE),
    )
    print(f"[创建] 集合 {COLLECTION_NAME} (dim=1024, COSINE)")


def main():
    t0 = time.time()

    print("[加载] BGE 模型...")
    model = SentenceTransformer(MODEL_PATH)
    t1 = time.time()
    print(f"  └ 模型加载耗时: {t1-t0:.1f}s")

    chunks = load_chunks()
    sku_info = load_sku_info()

    texts = [c["content"] for c in chunks]

    print("[编码] 向量化所有 chunk...")
    vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=True)
    t2 = time.time()
    print(f"  └ 编码 {len(vectors)} 条, 耗时: {t2-t1:.1f}s, 维度: {vectors.shape[1]}")

    client = QdrantClient(path="./qdrant_data")
    create_collection(client)

    print("[写入] 逐批写入 Qdrant...")
    points = []
    for i, chunk in enumerate(chunks):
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

    t3 = time.time()
    print(f"  └ 写入完成, 耗时: {t3-t2:.1f}s")

    count = client.count(collection_name=COLLECTION_NAME)
    print(f"[验证] Qdrant {COLLECTION_NAME} 集合点数: {count.count}")
    print(f"[完成] 总耗时: {t3-t0:.1f}s")


if __name__ == "__main__":
    main()
