# Incidents

One entry for each problem that stopped an edition or reached a reader, newest first. Each says what to
check first next time and which check or test now guards against it. Add an entry whenever a new kind of
problem appears, using the template at the end.

## 2026-12-17 edition: fromDate held an AI classifier result

- **Seen:** 18 Dec 2026, at the 05:15 and 07:15 UK runs of the Cowork daily load. It refused
  `data/feed/parliament-2026-12-17.json` because `fromDate` was
  `{"topic": "Digital skills and education technology", "reason": "..."}` instead of a date, so no briefing
  was ready for the 06:00 email.
- **Cause:** `build_feed()` in `pipeline/feed.py` kept the review window's start date in `f`, then reused `f`
  as the AI classifier (layer 4) loop variable. `fromDate` became whatever the last pass of that loop left:
  `null` on most days (the load accepts null, so nobody noticed), the right date only when no questions were
  scanned, and the classifier's topic and reason when the AI flagged the last question the rules missed.
  That first happened on 17 Dec (HL6758). Across the files from 22 Nov to 17 Dec the chance was about 4% on
  each day with questions.
- **Fix:** loop variable renamed (commit 8246a76); the 17 Dec file corrected by hand (commit 0e3e9ae).
- **Guards added:** `pipeline/contract.py` checks every feed before it is saved and sets `fromDate` and
  `toDate` from the review window when they are wrong, recording each repair in
  `data/status/<date>.json` as `feedRepairs`. `tests/test_feed_contract.py` replays the 17 Dec case, and
  the whole test suite now runs on GitHub whenever the pipeline code or tests change
  (`.github/workflows/tests.yml`); a failure on main opens a "Tests failing on main" issue.
- **Check first next time:** `feedRepairs` in the edition's status file, then the feed's `warnings`.

## Template

- **Seen:** when, where, and what the load or the reader saw.
- **Cause:** the root cause, naming the file and function.
- **Fix:** what changed, with commits.
- **Guards added:** the check or test that now catches it.
- **Check first next time:** where to look.
