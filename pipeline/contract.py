"""Check the day's feed file before it is saved, repair what can be worked out, and say what was done.

The Cowork daily load reads this file unattended, so one malformed field stops that morning's briefing.
On 18 Dec 2026 the 17 Dec file's fromDate held an AI classifier result instead of a date and the load
refused it (docs/incidents.md). run.py calls check_feed on every full build, and it never stops one:

  fromDate, toDate     must be the review window, which the pipeline works out itself (sitting.window),
                       so a wrong value is replaced, never guessed.
  writtenQuestions,    must be lists of records that each have an id. Something that is not a list becomes
  writtenStatements    an empty list, and a record with no id is left out; both are added to the feed's
                       warnings, so the coverage note says so.
  warnings             must be a list.

run.py records every repair in data/status/<date>.json as feedRepairs. If the check itself fails, the
feed is saved unchanged and that is recorded instead.
"""

from __future__ import annotations

import logging

log = logging.getLogger("contract")


def _show(value) -> str:
    text = repr(value)
    return text if len(text) <= 80 else text[:77] + "..."


def check_feed(feed: dict, from_date: str, to_date: str) -> tuple[dict, list[str]]:
    """Return (feed, repairs). The feed is repaired in place; repairs is empty when it was already right."""
    repairs: list[str] = []
    try:
        for key, want in (("fromDate", from_date), ("toDate", to_date)):
            if feed.get(key) != want:
                repairs.append(f"{key} was {_show(feed.get(key))}; set to {want}, the review window")
                feed[key] = want
        warnings = feed.get("warnings")
        if not isinstance(warnings, list):
            repairs.append(f"warnings was {type(warnings).__name__}, not a list; replaced with an empty list")
            warnings = feed["warnings"] = []
        for key in ("writtenQuestions", "writtenStatements"):
            items = feed.get(key)
            if not isinstance(items, list):
                note = f"{key} was {type(items).__name__}, not a list; replaced with an empty list"
                feed[key] = []
            else:
                kept = [x for x in items if isinstance(x, dict) and x.get("id") is not None]
                if len(kept) == len(items):
                    continue
                note = f"{key}: left out {len(items) - len(kept)} record(s) that could not be read (no id)"
                feed[key] = kept
            repairs.append(note)
            warnings.append(f"Feed check: {note}.")
    except Exception as e:  # the check must never stop a build
        log.warning("feed check could not run: %s", e)
        return feed, [f"feed check could not run: {type(e).__name__}: {e}"]
    for r in repairs:
        log.warning("feed check repaired: %s", r)
    return feed, repairs
