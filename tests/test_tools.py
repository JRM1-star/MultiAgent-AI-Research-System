from types import SimpleNamespace

import tools


def test_web_search_formats_results(monkeypatch):
    fake = {"results": [{"title": "T1", "url": "https://a.com", "content": "x" * 500}]}
    monkeypatch.setattr(tools.tavily, "search", lambda **kw: fake)
    out = tools.web_search.invoke({"query": "q"})
    assert "Title:T1" in out and "URL:https://a.com" in out
    assert "x" * 301 not in out  # snippet capped at 300 chars


def test_scrape_url_strips_noise_and_truncates(monkeypatch):
    html = "<nav>menu</nav><script>bad()</script><p>" + "word " * 2000 + "</p>"
    monkeypatch.setattr(tools.requests, "get", lambda *a, **k: SimpleNamespace(text=html))
    out = tools.scrape_url.invoke({"url": "https://a.com"})
    assert "menu" not in out and "bad()" not in out and len(out) <= 3000


def test_scrape_url_returns_error_string_on_failure(monkeypatch):
    def boom(*a, **k):
        raise TimeoutError("slow")
    monkeypatch.setattr(tools.requests, "get", boom)
    assert "Could not scrape" in tools.scrape_url.invoke({"url": "https://a.com"})