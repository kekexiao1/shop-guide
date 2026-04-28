"""ShopGuide-RAG 检索评估脚本"""

import json, time, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.retriever import ProductRetriever


def load_queries(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def keyword_match(text: str, keywords: list[str]) -> bool:
    if not text:
        return False
    text_lower = text.lower()
    return any(k.lower() in text_lower for k in keywords)


def eval_query(retriever: ProductRetriever, q: dict) -> dict:
    query = q["query"]
    expected_kw = q.get("expected", [])
    min_expected = q.get("min_expected", 1)

    t0 = time.time()
    results = retriever.retrieve(query, top_k=10)
    elapsed = time.time() - t0

    total = len(results)
    relevant = 0
    matched_skus = []
    for r in results:
        title = r.get("title", "")
        brand = r.get("brand", "")
        category = r.get("category", "")
        params = r.get("params", "")
        detail = r.get("detail", "")
        combined = f"{title} {brand} {category} {params} {detail}"
        if keyword_match(combined, expected_kw):
            relevant += 1
            matched_skus.append(r["sku_id"])

    precision = relevant / total if total > 0 else 0.0
    hit = relevant >= min_expected

    return {
        "query": query,
        "expected_keywords": expected_kw,
        "total": total,
        "relevant": relevant,
        "precision": round(precision, 3),
        "latency_s": round(elapsed, 3),
        "hit": hit,
        "matched_skus": matched_skus,
    }


def generate_report(results: list[dict], output_path: str):
    total_q = len(results)
    total_hit = sum(1 for r in results if r["hit"])
    avg_precision = sum(r["precision"] for r in results) / total_q
    avg_latency = sum(r["latency_s"] for r in results) / total_q
    avg_recall = sum(r["relevant"] for r in results) / total_q
    avg_total = sum(r["total"] for r in results) / total_q
    hit_rate = total_hit / total_q * 100

    lines = []
    lines.append("# ShopGuide-RAG 检索评估报告")
    lines.append("")
    lines.append(f"**评估时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**测试查询数**: {total_q}")
    lines.append("")
    lines.append("## 汇总指标")
    lines.append("")
    lines.append(f"| 指标 | 数值 |")
    lines.append(f"|------|------|")
    lines.append(f"| 平均召回数 | {avg_recall:.1f} |")
    lines.append(f"| 平均返回数 | {avg_total:.1f} |")
    lines.append(f"| 平均精确率 | {avg_precision:.1%} |")
    lines.append(f"| 命中率 (≥min_expected) | {hit_rate:.0f}% |")
    lines.append(f"| 平均检索延迟 | {avg_latency:.2f}s |")
    lines.append(f"| 命中/总数 | {total_hit}/{total_q} |")
    lines.append("")
    lines.append("## 逐查询详情")
    lines.append("")
    lines.append("| # | 查询 | 返回 | 相关 | 精确率 | 延迟(s) | 命中 |")
    lines.append("|---|------|------|------|--------|---------|------|")

    for i, r in enumerate(results, 1):
            mark = "PASS" if r["hit"] else "FAIL"
            query_display = r["query"][:30]
            lines.append(
                f"| {i} | {query_display} | {r['total']} | {r['relevant']} "
                f"| {r['precision']:.0%} | {r['latency_s']:.2f} | {mark} |"
            )

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"*报告由 `evaluation/eval.py` 自动生成*")

    report = "\n".join(lines)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(report)


def main():
    queries_path = os.path.join(os.path.dirname(__file__), "test_queries.json")
    output_path = os.path.join(os.path.dirname(__file__), "report.md")

    queries = load_queries(queries_path)
    print(f"加载 {len(queries)} 条测试查询\n")

    retriever = ProductRetriever()

    results = []
    for i, q in enumerate(queries, 1):
        print(f"[{i}/{len(queries)}] {q['query']}")
        r = eval_query(retriever, q)
        status = "OK" if r["hit"] else "FAIL"
        print(f"  → 返回{r['total']}条, 相关{r['relevant']}条, "
              f"精确率{r['precision']:.0%}, {r['latency_s']:.2f}s {status}")
        results.append(r)

    print("\n" + "=" * 60)
    generate_report(results, output_path)
    print(f"\n报告已保存到 {output_path}")


if __name__ == "__main__":
    main()
