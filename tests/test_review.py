"""The review loop finds human-likeness and flow gaps and tracks them across reviews."""

import json
from datetime import date

from outreach import review


def convo(cid, turns, outcome="meeting_booked", failed=None):
    """Synthetic ElevenLabs conversation payload; no real call data lives in the repo."""
    return {
        "conversation_id": cid,
        "metadata": {"call_duration_secs": 60},
        "transcript": [
            {"role": r, "message": m, "time_in_call_secs": t, "interrupted": i}
            for r, m, t, i in turns
        ],
        "analysis": {
            "data_collection_results": {"outcome": {"value": outcome}},
            "evaluation_criteria_results": {
                k: {"result": "failure", "rationale": v} for k, v in (failed or {}).items()
            },
        },
    }


GOOD = [
    ("agent", "Hi Priya! This is Zeel's AI twin calling, is now okay?", 0, False),
    ("user", "Sure, go ahead.", 3, False),
    ("agent", "I build voice agents. Are you hiring for that?", 5, False),
    ("user", "Yes we are hiring for applied ML.", 9, False),
    ("agent", "Could we set up a quick fifteen-minute call?", 11, False),
    ("user", "Monday morning works.", 14, False),
    ("agent", "Great. The agenda is my work and your needs. Which email should I use?", 16, False),
    ("user", "priya at acme dot com", 20, False),
]


def test_clean_call_has_no_gaps():
    calls = [review.signals(convo("c1", GOOD))]
    assert review.find_gaps(calls) == []


def test_rules_catch_unhuman_turns_with_evidence():
    long = "I " + "really " * 40 + "want to tell you everything about my work."
    bad = [
        ("agent", "Hi! This is Zeel's AI twin.", 0, False),
        ("user", "Hello?", 2, False),
        ("agent", long, 9, True),
        ("user", "Okay, we're hiring.", 12, False),
        ("agent", "Is it remote? What is the budget?", 13, True),
        ("user", "Remote.", 15, False),
        ("agent", "Let me book time with the real me.", 16, False),
    ]
    gaps = {g.id: g for g in review.find_gaps([review.signals(convo("c2", bad))])}
    for gid in (
        "long-turns",
        "slow-replies",
        "stacked-questions",
        "banned-phrase",
        "talked-over",
        "no-agenda",
        "no-email",
        "monologue",
    ):
        assert gid in gaps, gid
    assert gaps["banned-phrase"].evidence[0].startswith("c2: ")
    missed = review.find_gaps([review.signals(convo("c5", bad, outcome="callback"))])
    assert "missed-ask" in {g.id for g in missed}


def test_real_call_shapes_are_caught():
    opening = "Hi! " + "word " * 60 + "Are you hiring?"
    turns = [
        ("agent", opening, 0, False),
        ("user", "Yes.", 23, False),
        ("agent", "Awesome! Which day suits you?", 24, False),
        ("user", "Tuesday.", 26, False),
        ("agent", "Perfect. Morning or afternoon?", 27, False),
        ("user", "Afternoon.", 29, False),
        ("agent", "Perfect. The agenda is my work. Use info at acme dot com?", 30, False),
        ("user", "Yes.", 32, False),
    ]
    payload = convo("c6", turns)
    payload["analysis"]["data_collection_results"]["contact_email"] = {"value": "info@acme.com"}
    ids = {g.id for g in review.find_gaps([review.signals(payload)])}
    assert {"long-opening", "stock-phrases", "generic-inbox"} <= ids


def test_failed_evaluations_become_gaps_and_rank_by_spread():
    calls = [
        review.signals(convo(f"c{i}", GOOD, failed={"concise": "Rambled in turn 3"}))
        for i in range(3)
    ]
    gaps = review.find_gaps(calls)
    assert gaps[0].id == "eval-concise" and len(gaps[0].evidence) == 3


def test_unanswered_calls_are_skipped():
    calls = [review.signals(convo("c3", [], outcome="no_answer"))]
    assert review.find_gaps(calls) == []
    assert "No conversations" in review.render(calls, [], {}, date(2026, 11, 30))


def test_ledger_marks_regression_after_a_fix(tmp_path):
    path = tmp_path / "ledger.json"
    gap = review.Gap("long-turns", "conversation", "p", "f", 2, ["c1: x"])
    review.update_ledger(path, [gap], date(2026, 11, 30))
    review.mark_fixed(path, "long-turns")
    ledger = review.update_ledger(path, [gap], date(2026, 12, 1))
    assert ledger["long-turns"]["status"] == "regressed"


def test_ledger_clears_gaps_that_stop_appearing(tmp_path):
    path = tmp_path / "ledger.json"
    gap = review.Gap("repetition", "conversation", "p", "f", 2, ["c1: x"])
    review.update_ledger(path, [gap], date(2026, 11, 30))
    ledger = review.update_ledger(path, [], date(2026, 12, 1))
    assert ledger["repetition"]["status"] == "cleared"
    assert json.loads(path.read_text())["repetition"]["hits"] == 1


def test_report_lists_fix_and_evidence():
    calls = [review.signals(convo("c4", GOOD, failed={"agenda_set": "No agenda"}))]
    gaps = review.find_gaps(calls)
    text = review.render(calls, gaps, {}, date(2026, 11, 30))
    assert "Fix:" in text and "Evidence: c4: No agenda" in text
