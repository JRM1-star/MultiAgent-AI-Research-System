"""Run the pipeline over a topic list; report latency, URL grounding and critic scores.

Usage:  python evaluate.py --topics topics.txt [--limit 20] [--sleep 3]
Needs real GROQ_API_KEY / TAVILY_API_KEY. Writes eval_results.csv, eval_results.json, EVAL.md.
"""
import argparse
import csv
import json
import time
from pathlib import Path

from metrics import extract_urls, parse_score, summarize, to_markdown, url_grounding


def evaluate_topic(topic: str, runner) -> dict:
    start = time.perf_counter()
    try:
        state = runner(topic)
    except Exception as e:  # keep going; failures are part of the result
        return {"topic": topic, "ok": False, "latency_s": round(time.perf_counter() - start, 2),
                "error": f"{type(e).__name__}: {e}"}
    latency = round(time.perf_counter() - start, 2)
    grounded, total, ungrounded = url_grounding(
        extract_urls(state.get("report", "")), state.get("retrieved_urls", []))
    return {"topic": topic, "ok": True, "latency_s": latency,
            "score": parse_score(state.get("critic_result", "")),
            "urls_total": total, "urls_grounded": grounded, "ungrounded": ungrounded}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topics", default="topics.txt")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--sleep", type=float, default=3.0, help="seconds between runs (rate limits)")
    ap.add_argument("--out", default="eval_results")
    args = ap.parse_args()

    from pipeline import run_research_pipeline  # lazy: needs API keys

    topics = [t.strip() for t in Path(args.topics).read_text(encoding="utf-8").splitlines() if t.strip()]
    topics = topics[: args.limit] if args.limit else topics

    def runner(t):
        return run_research_pipeline(t, progress=lambda *_: None, use_cache=False)

    rows = []
    for i, topic in enumerate(topics, 1):
        row = evaluate_topic(topic, runner)
        rows.append(row)
        status = f"score={row.get('score')} urls={row.get('urls_grounded')}/{row.get('urls_total')}" if row["ok"] else row["error"]
        print(f"[{i}/{len(topics)}] {row['latency_s']}s  {topic[:50]}  {status}", flush=True)
        time.sleep(args.sleep)

    summary = summarize(rows)
    out = Path(args.out)
    out.with_suffix(".json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=2), encoding="utf-8")
    with out.with_suffix(".csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["topic", "ok", "latency_s", "score", "urls_total", "urls_grounded", "error"],
                           extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    Path("EVAL.md").write_text(to_markdown(summary), encoding="utf-8")
    print("\n" + to_markdown(summary))


if __name__ == "__main__":
    main()