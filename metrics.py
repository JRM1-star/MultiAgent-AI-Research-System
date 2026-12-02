"""Pure helper functions for evaluating pipeline output (no network, no LLM)."""
import math
import re
from statistics import mean, median
from urllib.parse import urlsplit, urlunsplit

URL_RE = re.compile(r"https?://[^\s<>\")\]]+")
SCORE_RE = re.compile(r"Score:\s*\**\s*(\d+(?:\.\d+)?)\s*/\s*10", re.I)
TRACKING_PREFIXES = ("utm_", "fbclid", "gclid")


def normalize_url(url: str) -> str:
    """Canonical form so trivially different links compare equal."""
    url = url.strip().rstrip(".,;:!?'\"*")
    parts = urlsplit(url)
    host = parts.netloc.lower().removeprefix("www.")
    path = parts.path.rstrip("/")
    query = "&".join(p for p in parts.query.split("&") if p and not p.startswith(TRACKING_PREFIXES))
    return urlunsplit(("https", host, path, query, ""))


def extract_urls(text: str) -> list[str]:
    urls = [normalize_url(u) for u in URL_RE.findall(text or "")]
    return list(dict.fromkeys(urls))


def _content_of(message) -> str:
    if isinstance(message, tuple):  # ("user", "text")
        message = message[1]
    content = getattr(message, "content", message)
    if isinstance(content, list):
        content = " ".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)
    return str(content)


def collect_urls(messages) -> list[str]:
    """All URLs seen in an agent's message list (including raw tool outputs)."""
    urls: list[str] = []
    for m in messages:
        urls += extract_urls(_content_of(m))
    return list(dict.fromkeys(urls))


def url_grounding(report_urls, retrieved_urls):
    """Return (grounded_count, total_count, ungrounded_list)."""
    report, retrieved = list(dict.fromkeys(report_urls)), set(retrieved_urls)
    ungrounded = [u for u in report if u not in retrieved]
    return len(report) - len(ungrounded), len(report), ungrounded


def parse_score(critic_text: str):
    m = SCORE_RE.search(critic_text or "")
    return float(m.group(1)) if m else None


def percentile(values, p):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p / 100 * len(ordered)) - 1)]


def summarize(rows: list[dict]) -> dict:
    ok = [r for r in rows if r.get("ok")]
    latencies = [r["latency_s"] for r in ok]
    scores = [r["score"] for r in ok if r.get("score") is not None]
    total = sum(r["urls_total"] for r in ok)
    grounded = sum(r["urls_grounded"] for r in ok)
    with_urls = [r for r in ok if r["urls_total"] > 0]
    dist: dict[float, int] = {}
    for s in scores:
        dist[s] = dist.get(s, 0) + 1
    return {
        "runs": len(rows),
        "succeeded": len(ok),
        "failed": len(rows) - len(ok),
        "latency_avg_s": round(mean(latencies), 1) if latencies else None,
        "latency_median_s": round(median(latencies), 1) if latencies else None,
        "latency_p95_s": round(percentile(latencies, 95), 1) if latencies else None,
        "score_avg": round(mean(scores), 2) if scores else None,
        "score_distribution": dict(sorted(dist.items())),
        "urls_total": total,
        "urls_grounded": grounded,
        "url_grounding_rate": round(grounded / total, 3) if total else None,
        "reports_all_urls_grounded": (
            round(sum(r["urls_grounded"] == r["urls_total"] for r in with_urls) / len(with_urls), 3)
            if with_urls else None
        ),
        "reports_without_urls": len(ok) - len(with_urls),
    }


def to_markdown(s: dict) -> str:
    def pct(x):
        return "n/a" if x is None else f"{x * 100:.1f}%"

    dist = ", ".join(f"{k:g}: {v}" for k, v in s["score_distribution"].items()) or "n/a"
    return "\n".join([
        "## Evaluation",
        "",
        f"Run over {s['runs']} topics ({s['succeeded']} succeeded, {s['failed']} failed).",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Latency (avg / median / p95) | {s['latency_avg_s']}s / {s['latency_median_s']}s / {s['latency_p95_s']}s |",
        f"| Critic score (avg) | {s['score_avg']}/10 |",
        f"| Critic score distribution | {dist} |",
        f"| Report URLs found in retrieved sources | {s['urls_grounded']}/{s['urls_total']} ({pct(s['url_grounding_rate'])}) |",
        f"| Reports with every URL grounded | {pct(s['reports_all_urls_grounded'])} |",
        "",
        "_URL grounding checks that every link in a report appears in what the agents actually "
        "retrieved. It detects invented links; it does not prove the claims are correct. "
        "Critic scores come from an LLM judging its own pipeline's output._",
        "",
    ])