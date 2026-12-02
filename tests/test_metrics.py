from types import SimpleNamespace

from metrics import (collect_urls, extract_urls, normalize_url, parse_score, percentile,
                     summarize, to_markdown, url_grounding)


def test_normalize_url_ignores_noise():
    a = normalize_url("http://www.Example.com/path/?utm_source=x&id=1#frag")
    b = normalize_url("https://example.com/path?id=1.")
    assert a == b == "https://example.com/path?id=1"


def test_extract_urls_from_markdown_and_dedupes():
    text = "See [A](https://a.com/x) and https://a.com/x/ plus (https://b.org/y)."
    assert extract_urls(text) == ["https://a.com/x", "https://b.org/y"]


def test_collect_urls_handles_messages_tuples_and_lists():
    msgs = [SimpleNamespace(content="URL: https://a.com/1"), ("user", "https://b.com/2"),
            SimpleNamespace(content=[{"type": "text", "text": "https://c.com/3"}])]
    assert collect_urls(msgs) == ["https://a.com/1", "https://b.com/2", "https://c.com/3"]


def test_url_grounding_flags_invented_links():
    grounded, total, bad = url_grounding(["https://a.com", "https://fake.com"], ["https://a.com"])
    assert (grounded, total, bad) == (1, 2, ["https://fake.com"])
    assert url_grounding([], ["https://a.com"]) == (0, 0, [])


def test_parse_score():
    assert parse_score("Score: 8/10\nStrengths:") == 8.0
    assert parse_score("**Score:** 7.5 / 10") == 7.5
    assert parse_score("no score here") is None


def test_percentile_nearest_rank():
    assert percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) == 10
    assert percentile([5], 95) == 5
    assert percentile([], 95) is None


def test_summarize_and_markdown():
    rows = [
        {"ok": True, "latency_s": 10, "score": 8, "urls_total": 4, "urls_grounded": 4},
        {"ok": True, "latency_s": 20, "score": 6, "urls_total": 2, "urls_grounded": 1},
        {"ok": True, "latency_s": 30, "score": None, "urls_total": 0, "urls_grounded": 0},
        {"ok": False, "latency_s": 1, "error": "boom"},
    ]
    s = summarize(rows)
    assert (s["runs"], s["succeeded"], s["failed"]) == (4, 3, 1)
    assert s["latency_avg_s"] == 20.0 and s["score_avg"] == 7.0
    assert s["url_grounding_rate"] == round(5 / 6, 3)
    assert s["reports_all_urls_grounded"] == 0.5 and s["reports_without_urls"] == 1
    assert "| Metric | Value |" in to_markdown(s)


def test_summarize_with_no_successes():
    s = summarize([{"ok": False, "latency_s": 1, "error": "x"}])
    assert s["latency_avg_s"] is None and s["url_grounding_rate"] is None
    to_markdown(s)  # must not raise