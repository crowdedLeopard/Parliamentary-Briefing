"""Feed checks: the 17 Dec 2026 fromDate incident (docs/incidents.md) and pipeline/contract.py. No network."""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "pipeline"))

import feed as feed_mod  # noqa: E402
from contract import check_feed  # noqa: E402
from feed import build_feed  # noqa: E402


class FakeApi:
    """Answers build_feed's list requests from canned Lords questions. Texts are short, so no detail fetches."""
    calls = 0

    def __init__(self, tabled_lords):
        self.tabled_lords = tabled_lords
        self.failures = []

    def get_all(self, path, params):
        if path.startswith("writtenquestions") and params.get("house") == "Lords" and "tabledWhenFrom" in params:
            return list(self.tabled_lords), True
        return [], True

    def get(self, *args, **kwargs):
        return None


def test_fromdate_survives_ai_flag_on_last_question(monkeypatch):
    # The rules miss every question and the AI flags only the last one. Before the fix its topic and reason
    # became fromDate, and the daily load refused the file.
    questions = [{"id": i, "uin": f"HL{6750 + i}", "house": "Lords", "questionText": "Short question"}
                 for i in range(1, 4)]
    monkeypatch.setattr(feed_mod, "screen_question", lambda q: ({}, []))
    monkeypatch.setattr(feed_mod, "classify", lambda items: (
        {items[-1]["id"]: {"topic": "Digital skills and education technology", "reason": "flagged last"}}, None))
    out = build_feed(FakeApi(questions), date(2026, 12, 18))
    assert out["fromDate"] == "2026-12-17" and out["toDate"] == "2026-12-17"
    assert out["layers"]["semantic"] == 1
    [hit] = [q for q in out["writtenQuestions"] if q["matchedBy"] == ["semantic"]]
    assert hit["id"] == 3 and hit["topics"] == {"Digital skills and education technology": ["flagged last"]}
    assert check_feed(out, "2026-12-17", "2026-12-17")[1] == []


def test_check_feed_repairs_what_it_can_work_out():
    bad = {"fromDate": {"topic": "x", "reason": "y"}, "toDate": None,
           "writtenQuestions": [{"id": 1}, {"uin": "no id"}, "junk"], "writtenStatements": {"id": 2},
           "warnings": []}
    out, repairs = check_feed(bad, "2026-12-11", "2026-12-13")
    assert out["fromDate"] == "2026-12-11" and out["toDate"] == "2026-12-13"
    assert out["writtenQuestions"] == [{"id": 1}] and out["writtenStatements"] == []
    assert len(repairs) == 4
    assert any("left out 2 record(s)" in w for w in out["warnings"])
    assert any(w.startswith("Feed check: writtenStatements") for w in out["warnings"])


def test_check_feed_leaves_a_good_feed_alone():
    good = {"fromDate": "2026-12-17", "toDate": "2026-12-17", "writtenQuestions": [{"id": 1}],
            "writtenStatements": [], "warnings": []}
    before = {k: (list(v) if isinstance(v, list) else v) for k, v in good.items()}
    out, repairs = check_feed(good, "2026-12-17", "2026-12-17")
    assert repairs == [] and out == before


def test_check_feed_never_raises():
    out, repairs = check_feed(None, "2026-12-17", "2026-12-17")
    assert out is None and repairs[0].startswith("feed check could not run")
