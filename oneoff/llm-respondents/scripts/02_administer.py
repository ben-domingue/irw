"""Step 2: run the requests, as a batch (default) or directly (--direct).

    python3 scripts/02_administer.py psychotools_conspiracist --go            # submit a batch, wait, collect
    python3 scripts/02_administer.py psychotools_conspiracist                 # collect an already-submitted batch
    python3 scripts/02_administer.py psychotools_conspiracist --go --direct   # Messages API now, full price

--go is the cost gate: run 01, read the dry-run estimate, then decide. Batches
cost half but can sit queued for hours; --direct costs double, finishes in
minutes, and resumes if interrupted.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llmresp import administer, config

table = sys.argv[1]
raw = config.RAW / table
cl = administer.client()
if "--direct" in sys.argv:
    if "--go" not in sys.argv:
        raise SystemExit("Not run. Read data/<table>__dryrun.csv (direct costs 2x the batch estimate), then add --go.")
    if (raw / "batch.json").exists():
        raise SystemExit(f"{raw}/batch.json exists: this table has a batch. Collect it, or set it aside first.")
    print("done:", administer.run_direct(cl, raw))
    sys.exit(0)
if not (raw / "batch.json").exists():
    if "--go" not in sys.argv:
        raise SystemExit("Not submitted. Read data/<table>__dryrun.csv, then rerun with --go.")
    print("submitted", administer.submit(cl, raw))
print("ended:", administer.collect(cl, raw))
