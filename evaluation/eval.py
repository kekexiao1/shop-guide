"""ShopGuide-RAG 评估脚本
用法:
  python evaluation/eval.py              # 检索评估（快速，15条）
  python evaluation/eval.py --full       # 全链路评估（含 LLM 生成质量，5条）
"""

import json, time, sys, os, argparse
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.core.retriever import ProductRetriever
from backend.core.generator import AnswerGenerator
from backend.utils.intent import INTENT_RECOMMEND, INTENT_COMPARE, INTENT_ATTRIBUTE, INTENT_REVIEW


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


INTENT_LABELS = {
    INTENT_RECOMMEND: "推荐",
    INTENT_COMPARE: "对比",
    INTENT_ATTRIBUTE: "属性",
    INTENT_REVIEW: "口碑",
}

INTENT_STRUCTURE_CHECKS = {
    INTENT_RECOMMEND: ["精选", "首推", "决策建议"],
    INTENT_COMPARE: ["对比", "核心差异", "建议"],
    INTENT_ATTRIBUTE: ["参数", "解读", "小结"],
    INTENT_REVIEW: ["口碑", "优点", "总结"],
}


def eval_full_query(generator, query, products, history, expected_keywords, intent):
    t0 = time.time()
    result = generator.generate(query, products, history, intent=intent)
    elapsed = time.time() - t0
    answer = result.get("answer", "")
    actual_intent = result.get("intent", "")

    # Keyword check
    kw_hits = sum(1 for kw in expected_keywords if kw.lower() in answer.lower())
    kw_rate = kw_hits / len(expected_keywords) if expected_keywords else 0.0

    # Structure check
    structure_checks = INTENT_STRUCTURE_CHECKS.get(actual_intent, [])
    structure_hits = sum(1 for s in structure_checks if s in answer)
    structure_rate = structure_hits / len(structure_checks) if structure_checks else 0.0

    # Completeness
    answer_len = len(answer)
    is_complete = answer_len > 150

    return {
        "query": query,
        "intent": actual_intent,
        "intent_label": INTENT_LABELS.get(actual_intent, ""),
        "answer_len": answer_len,
        "kw_hits": kw_hits,
        "kw_total": len(expected_keywords),
        "kw_rate": round(kw_rate, 3),
        "structure_hits": structure_hits,
        "structure_total": len(structure_checks),
        "structure_rate": round(structure_rate, 3),
        "is_complete": is_complete,
        "latency_s": round(elapsed, 3),
        "answer_preview": answer[:200],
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


def generate_full_report(retrieval_results, gen_results, output_path):
    lines = []
    lines.append("# ShopGuide-RAG 全链路评估报告（检索 + 生成）")
    lines.append("")
    lines.append(f"**评估时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("")

    lines.append("## 检索指标")
    total_q = len(retrieval_results)
    total_hit = sum(1 for r in retrieval_results if r["hit"])
    avg_precision = sum(r["precision"] for r in retrieval_results) / total_q
    avg_latency = sum(r["latency_s"] for r in retrieval_results) / total_q
    lines.append(f"| 指标 | 数值 |")
    lines.append(f"|------|------|")
    lines.append(f"| 平均精确率 | {avg_precision:.1%} |")
    lines.append(f"| 命中率 | {total_hit}/{total_q} ({total_hit/total_q*100:.0f}%) |")
    lines.append(f"| 平均检索延迟 | {avg_latency:.2f}s |")
    lines.append("")

    lines.append("## 生成质量指标")
    tq = len(gen_results)
    avg_kw = sum(r["kw_rate"] for r in gen_results) / tq
    avg_structure = sum(r["structure_rate"] for r in gen_results) / tq
    avg_latency_gen = sum(r["latency_s"] for r in gen_results) / tq
    complete_count = sum(1 for r in gen_results if r["is_complete"])
    lines.append(f"| 指标 | 数值 |")
    lines.append(f"|------|------|")
    lines.append(f"| 关键词命中率 | {avg_kw:.1%} |")
    lines.append(f"| 结构完整率 | {avg_structure:.1%} |")
    lines.append(f"| 回答完整率 | {complete_count}/{tq} |")
    lines.append(f"| 平均生成延迟 | {avg_latency_gen:.2f}s |")
    lines.append("")

    lines.append("## 逐查询详情")
    lines.append("| # | 查询 | 意图 | 长度 | 关键词 | 结构 | 延迟(s) | 状态 |")
    lines.append("|---|------|------|------|--------|------|---------|------|")
    for i, r in enumerate(gen_results, 1):
        status = "PASS" if r["is_complete"] and r["kw_rate"] >= 0.3 else "WARN"
        lines.append(
            f"| {i} | {r['query'][:25]} | {r['intent_label']} | {r['answer_len']} | "
            f"{r['kw_hits']}/{r['kw_total']} | {r['structure_hits']}/{r['structure_total']} | "
            f"{r['latency_s']:.1f} | {status} |"
        )

    lines.append("")
    lines.append("---")
    lines.append("*报告由 `evaluation/eval.py --full` 自动生成*")

    report = "\n".join(lines)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(report)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true", help="全链路评估（含 LLM 生成质量）")
    args = parser.parse_args()

    dir_path = os.path.dirname(__file__)

    if args.full:
        queries_path = os.path.join(dir_path, "test_queries_full.json")
        output_path = os.path.join(dir_path, "report_full.md")
        queries = load_queries(queries_path)
        print(f"全链路评估: {len(queries)} 条查询\n")

        retriever = ProductRetriever()
        generator = AnswerGenerator()

        retrieval_results = []
        gen_results = []
        for i, q in enumerate(queries, 1):
            print(f"[{i}/{len(queries)}] {q['query']}")
            r = eval_query(retriever, {"query": q["query"], "expected": q["expected_keywords"], "min_expected": 1})
            status = "OK" if r["hit"] else "FAIL"
            print(f"  [检索] 精确率{r['precision']:.0%} {status} | [生成] ", end="", flush=True)
            gr = eval_full_query(
                generator, q["query"], retriever.retrieve(q["query"], top_k=10),
                "", q["expected_keywords"], q.get("intent", INTENT_RECOMMEND)
            )
            print(f"len={gr['answer_len']} kw={gr['kw_hits']}/{gr['kw_total']} struct={gr['structure_hits']}/{gr['structure_total']}")
            retrieval_results.append(r)
            gen_results.append(gr)

        print("\n" + "=" * 60)
        generate_full_report(retrieval_results, gen_results, output_path)
        print(f"\n报告已保存到 {output_path}")

    else:
        queries_path = os.path.join(dir_path, "test_queries.json")
        output_path = os.path.join(dir_path, "report.md")
        queries = load_queries(queries_path)
        print(f"检索评估: {len(queries)} 条测试查询\n")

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
