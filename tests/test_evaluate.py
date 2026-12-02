from evaluate import evaluate_topic


def test_evaluate_topic_scores_a_good_run():
    state = {"report": "See https://a.com/1 and https://fake.com/x", "retrieved_urls": ["https://a.com/1"],
             "critic_result": "Score: 7/10"}
    row = evaluate_topic("t", lambda _: state)
    assert row["ok"] and row["score"] == 7.0
    assert (row["urls_grounded"], row["urls_total"]) == (1, 2)
    assert row["ungrounded"] == ["https://fake.com/x"]


def test_evaluate_topic_records_failures():
    def boom(_):
        raise RuntimeError("rate limited")
    row = evaluate_topic("t", boom)
    assert not row["ok"] and "rate limited" in row["error"]