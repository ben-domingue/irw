"""openesm_ingest.COMPOSITE: the plan flag for columns described as computed
from other items. 0021_gundogdu writes 'Average score of the items ...', which
the pattern missed because of the word 'score' (#3421)."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from openesm_ingest import COMPOSITE  # noqa: E402

FLAGGED = [
    # 0021_gundogdu, openESM's description of extraversion
    "Average score of the items 'extraverted, enthusiastic' and 'reserved, "
    "quiet' (reversed) (Ten Item Personality Inventory)",
    "average of happy, content and cheerful",
    "Mean score of positive affect items",          # 0027_pavani
    "Sum score of positive affect PANAS items",     # 0041_wright
    "Total scores of the five items",
    "Mean of sad, downhearted, frustrated",         # matched before
    "product term of self and other ratings",       # matched before
]

NOT_FLAGGED = [
    "How happy do you feel right now?",
    "On average, how many hours did you sleep?",
    "Score of 1 to 7, higher is calmer",
    "Average",
    "Some of the time",
    "Rate the meaning of your day",
]


class TestComposite(unittest.TestCase):
    def test_flagged(self):
        for s in FLAGGED:
            with self.subTest(s=s):
                self.assertIsNotNone(COMPOSITE.search(s))

    def test_not_flagged(self):
        for s in NOT_FLAGGED:
            with self.subTest(s=s):
                self.assertIsNone(COMPOSITE.search(s))


if __name__ == "__main__":
    unittest.main()
