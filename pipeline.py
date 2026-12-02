import time

import cache
from agents import build_reader_agent, build_search_agent, critic_chain, writer_chain
from metrics import collect_urls, parse_score


class RateLimitError(RuntimeError):
    """Raised when the daily uncached-run limit is reached."""


def _print_progress(step: int, message: str) -> None:
    print(f"[{step}/4] {message}")


def _run(topic: str, progress) -> dict:
    state: dict = {"timings": {}}
    start = time.perf_counter()

    def timed(name, fn):
        t = time.perf_counter()
        out = fn()
        state["timings"][name] = round(time.perf_counter() - t, 2)
        return out

    # step 1 - search
    progress(1, "Search agent is working...")
    search_agent = build_search_agent()
    search_result = timed("search", lambda: search_agent.invoke({
        "messages": [("user", f"find recent,reliable and detailed information about:{topic}")]
    }))
    state["search_results"] = search_result["messages"][-1].content

    # step 2 - reader
    progress(2, "Reader agent is scraping the website...")
    reader_agent = build_reader_agent()
    search_preview = state["search_results"][:800]
    reader_result = timed("reader", lambda: reader_agent.invoke({
        "messages": [("user",
                      f"Based on the following search results about{topic},"
                      f"pick the most relevant URL and scrape it for deeper content.\n\n"
                      f"Search Results:\n{search_preview}")]
    }))
    state["reader_results"] = reader_result["messages"][-1].content
    # every URL the agents actually saw (raw tool outputs included), used for grounding checks
    state["retrieved_urls"] = list(dict.fromkeys(
        collect_urls(search_result["messages"]) + collect_urls(reader_result["messages"])
    ))

    # step 3 - writer
    progress(3, "Writer is drafting the report...")
    research_combined = (
        f"SEARCH RESULTS:\n {state['search_results']} \n\n"
        f"DETAILED SCRAPPED CONTENT:\n {state['reader_results']}"
    )
    state["report"] = timed("writer", lambda: writer_chain.invoke({
        "topic": topic, "research": research_combined
    }))

    # step 4 - critic
    progress(4, "Critic is reviewing the report...")
    state["critic_result"] = timed("critic", lambda: critic_chain.invoke({"report": state["report"]}))
    state["score"] = parse_score(state["critic_result"])
    state["total_seconds"] = round(time.perf_counter() - start, 2)
    return state


def run_research_pipeline(topic: str, progress=None, use_cache: bool = True) -> dict:
    topic = (topic or "").strip()
    if not topic:
        raise ValueError("topic is empty")
    progress = progress or _print_progress

    if use_cache:
        hit = cache.get(topic)
        if hit:
            hit["cached"] = True
            return hit
        if not cache.within_limit():
            raise RateLimitError("Daily run limit reached. Try a previously searched topic or come back tomorrow.")

    state = _run(topic, progress)
    if use_cache:
        cache.record_run()
        cache.put(topic, state)
    state["cached"] = False
    return state


if __name__ == "__main__":
    result = run_research_pipeline(input("Enter a research topic:"))
    print("\n Final Report \n", result["report"])
    print("\n Critic Report \n", result["critic_result"])