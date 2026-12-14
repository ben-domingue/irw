"""figshare's API returned a null licence for user deposits (seen 2026-12-14); DataCite still has it."""
import sys
from pathlib import Path
from unittest import mock

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import irw_batch_updated as b  # noqa: E402

URL = "https://figshare.com/articles/dataset/AI_and_personality/35143861"
DOI = "10.6084/m9.figshare.35143861.v1"
FILES = [{"name": "a.xlsx", "size": 10, "download_url": "https://x/a"}]


def _run(licence, datacite):
    calls = []

    def get(url, **kw):
        calls.append(url)
        r = mock.Mock()
        if "datacite" in url:
            if datacite is None:
                raise requests.ConnectionError("down")
            r.json.return_value = {"data": {"attributes": {"rightsList": datacite}}}
        else:
            r.json.return_value = {"license": licence, "doi": DOI, "files": FILES}
        return r

    with mock.patch.object(b.requests, "get", get):
        return b._figshare_files(URL), calls


NULL = {"value": None, "name": None, "url": None}


def test_null_licence_falls_back_to_datacite():
    (files, lic, _), calls = _run(NULL, [{"rightsIdentifier": "cc-by-4.0"}])
    assert b.check_license(lic) == ("cc-by", False, False)
    assert len(files) == 1 and calls[-1].endswith(DOI)


def test_blocked_licence_is_still_blocked():
    (_, lic, _), _c = _run(NULL, [{"rightsIdentifier": "cc-by-nd-4.0"}])
    assert b.check_license(lic)[1]


def test_figshare_licence_wins_without_a_second_call():
    (_, lic, _), calls = _run({"name": "CC0"}, [])
    assert lic == "CC0" and len(calls) == 1


def test_no_licence_anywhere_stays_unknown():
    for dc in ([], None):
        (files, lic, _), _c = _run(NULL, dc)
        assert lic == "" and len(files) == 1
