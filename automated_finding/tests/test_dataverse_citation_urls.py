"""DataCite rows from non-Harvard Dataverse installations reach the resolver."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import irw_batch_updated as B  # noqa: E402


class R:
    headers = {}

    def __init__(self, code, files=()):
        self.status_code = code
        self._f = [{"dataFile": {"id": i, "filename": n, "filesize": 9}} for i, n in enumerate(files, 1)]

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)

    def json(self):
        return {"data": {"latestVersion": {"license": {"name": "CC0 1.0"}, "files": self._f}}}


class TestCitationUrls(unittest.TestCase):
    def go(self, path, doi, answers):
        calls = []

        def get(url, params=None, **k):
            calls.append((url, params["persistentId"]))
            return answers[params["persistentId"]]
        row = {"source": "datacite", "doi": doi, "url": f"https://redu.unicamp.br/{path}?persistentId=doi:{doi}"}
        with mock.patch.object(B.requests, "get", get), mock.patch.object(B, "_resolve_to_landing", lambda u, d: u):
            return B.resolve_data_files(row), calls

    def test_citation_page(self):
        (files, lic, _), calls = self.go("citation", "10.25824/redu/x", {"doi:10.25824/redu/x": R(200, ["d.tab"])})
        self.assertEqual([f[1] for f in files], ["d.tab"])
        self.assertEqual(lic, "CC0 1.0")
        self.assertTrue(calls[0][0].startswith("https://redu.unicamp.br/"))

    def test_file_level_doi_falls_back_to_dataset(self):
        (files, _, _), _ = self.go("file.xhtml", "10.35078/ds/file",
                                   {"doi:10.35078/ds/file": R(404), "doi:10.35078/ds": R(200, ["d.csv"])})
        self.assertEqual([f[1] for f in files], ["d.csv"])

    def test_dataset_404_is_not_no_usable_file(self):
        with self.assertRaises(B.FileListUnreachable):
            self.go("citation", "10.1/a/b", {"doi:10.1/a/b": R(404)})

    def test_case_of_the_url_identifier_is_kept(self):
        url = "https://dataverse.telkomuniversity.ac.id/dataset.xhtml?persistentId=doi:10.34820/FK2/KP9NGG"
        seen = []
        with mock.patch.object(B.requests, "get", lambda u, params=None, **k: seen.append(params["persistentId"]) or R(200, ["a.csv"])), \
                mock.patch.object(B, "_resolve_to_landing", lambda u, d: u):
            B.resolve_data_files({"source": "dataverse", "doi": "10.34820/fk2/kp9ngg", "url": url})
        self.assertEqual(seen, ["doi:10.34820/FK2/KP9NGG"])

    def test_handle_identifier(self):
        url = "https://data.brin.go.id/dataset.xhtml?persistentId=hdl:20.500.12690/RIN/ABC"
        with mock.patch.object(B.requests, "get", lambda u, params=None, **k: R(200, [params["persistentId"][-3:] + ".csv"])), \
                mock.patch.object(B, "_resolve_to_landing", lambda u, d: u):
            files, _, _ = B.resolve_data_files({"source": "dataverse", "doi": "", "url": url})
        self.assertEqual([f[1] for f in files], ["ABC.csv"])


if __name__ == "__main__":
    unittest.main()
