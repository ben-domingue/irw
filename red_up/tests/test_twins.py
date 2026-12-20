"""Offline tests for red_up's non-blocking summary-fingerprint check (#3834).

Run with the rest of red_up's suite:
    python3 -m unittest discover -s red_up/tests -t . -v
"""

from __future__ import annotations

import builtins
import contextlib
import csv
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from red_up import checks, cli, twins
from red_up.push import UploadResult
from red_up.targets import Target

# Hand-verified fixture: 7 participants (id 6 has NULL resp; id 7 has one answer),
# 3 items, 16 non-null responses.
ROWS = [
    (1, "a", 1), (1, "b", 2), (1, "c", 3),
    (2, "a", 2), (2, "b", 2), (2, "c", 4),
    (3, "a", 3), (3, "b", 4), (3, "c", 5),
    (4, "a", 1), (4, "b", 1), (4, "c", 2),
    (5, "a", 4), (5, "b", 3), (5, "c", 5),
    (6, "a", None),
    (7, "a", 2),
]
FP = {
    "n_responses": 16,
    "n_participants": 7,
    "n_items": 3,
    "mean_item_rest_r": 0.8978,
    "mean_abs_item_rest_r": 0.8978,
    "difficulty_spread": 0.4083,
}


def make_frame(rows=ROWS) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["id", "item", "resp"])


def make_valid_core_frame() -> pd.DataFrame:
    """A clean 40-person x 4-item core table that passes irw_validate with no errors."""
    rows = [
        (i, f"q{j}", (i + j) % 5 + 1)
        for i in range(1, 41)
        for j in range(1, 5)
    ]
    return pd.DataFrame(rows, columns=["id", "item", "resp"])


def write_meta(path: Path, rows: list[dict], bom: bool = False,
               fieldnames: list[str] | None = None) -> None:
    fields = fieldnames or ["table", *twins.SUMMARY_COLUMNS]
    with open(path, "w", newline="", encoding="utf-8-sig" if bom else "utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


class TestFingerprint(unittest.TestCase):
    def test_fixture_matches_hand_reference(self):
        self.assertEqual(twins.fingerprint(make_frame()), FP)

    def test_reverse_keyed_item_keeps_sign_in_signed_column_only(self):
        rows = [(i, t, (6 - r if t == "c" and r is not None else r)) for i, t, r in ROWS]
        fp = twins.fingerprint(make_frame(rows))
        self.assertEqual(
            (fp["mean_item_rest_r"], fp["mean_abs_item_rest_r"], fp["difficulty_spread"]),
            (-0.6155, 0.6155, 0.0778),
        )

    def test_null_resp_row_counts_participant_but_not_response(self):
        fp = twins.fingerprint(make_frame([r for r in ROWS if r[0] != 6]))
        self.assertEqual((fp["n_participants"], fp["n_responses"]), (6, 16))

    def test_persons_with_one_answer_have_no_rest_score(self):
        fp = twins.fingerprint(make_frame([(1, "a", 1), (2, "b", 2), (3, "c", 3)]))
        self.assertEqual((fp["n_responses"], fp["n_participants"], fp["n_items"]), (3, 3, 3))
        self.assertIsNone(fp["mean_item_rest_r"])
        self.assertIsNone(fp["mean_abs_item_rest_r"])

    def test_constant_responses_leave_spread_and_r_blank(self):
        fp = twins.fingerprint(make_frame([(i, t, 1) for i in (1, 2, 3) for t in "ab"]))
        self.assertIsNone(fp["difficulty_spread"])
        self.assertIsNone(fp["mean_item_rest_r"])

    def test_text_responses_count_as_responses_with_blank_classical_columns(self):
        fp = twins.fingerprint(make_frame([(1, "a", "x"), (2, "a", "y"), (3, "b", "z")]))
        self.assertEqual(fp["n_responses"], 3)
        self.assertIsNone(fp["difficulty_spread"])
        self.assertIsNone(fp["mean_item_rest_r"])

    def test_covariance_exactly_zero_item_is_skipped(self):
        rows = [
            (1, "a", 1), (1, "b", 1),
            (2, "a", 2), (2, "b", 1),
            (3, "a", 1), (3, "b", 2),
            (4, "a", 2), (4, "b", 2),
        ]
        fp = twins.fingerprint(make_frame(rows))
        self.assertEqual((fp["n_responses"], fp["n_participants"], fp["n_items"]), (8, 4, 2))
        self.assertIsNone(fp["mean_item_rest_r"])
        self.assertIsNone(fp["mean_abs_item_rest_r"])
        self.assertEqual(fp["difficulty_spread"], 0.0)

    def test_non_finite_resp_values_are_ignored_in_classical_stats(self):
        rows = list(ROWS) + [(8, "a", float("inf")), (8, "b", float("-inf"))]
        fp = twins.fingerprint(make_frame(rows))
        self.assertEqual(fp["n_responses"], 18)
        self.assertEqual(fp["mean_item_rest_r"], FP["mean_item_rest_r"])
        self.assertEqual(fp["difficulty_spread"], FP["difficulty_spread"])

    def test_literal_na_token_counts_unless_excluded(self):
        df = make_frame([(1, "a", "1"), (2, "a", "NA"), (3, "a", "2")])
        self.assertEqual(twins.fingerprint(df)["n_responses"], 3)
        self.assertEqual(twins.fingerprint(df, count_na_token=False)["n_responses"], 2)
        self.assertEqual(twins.fingerprint(df)["n_participants"], 3)

    def test_id_dtype_does_not_change_fingerprint(self):
        as_float, as_text = make_frame(), make_frame()
        as_float["id"] = as_float["id"].astype(float)
        as_text["id"] = as_text["id"].astype(str)
        self.assertEqual(twins.fingerprint(as_float), FP)
        self.assertEqual(twins.fingerprint(as_text), FP)

    def test_read_candidate_keeps_literal_na_and_handles_bom(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "t.csv"
            path.write_text("id,item,resp\n1,a,NA\n2,a,1\n3,a,\n", encoding="utf-8-sig")
            df = twins.read_candidate(path)
            self.assertEqual(list(df.columns), ["id", "item", "resp"])
            self.assertEqual(list(df["resp"].dropna()), ["NA", "1"])
            self.assertEqual(twins.fingerprint(df)["n_responses"], 2)
            self.assertEqual(twins.fingerprint(df, count_na_token=False)["n_responses"], 1)

            clean = Path(d) / "c.csv"
            clean.write_text("id,item,resp\n1,a,1\n2,a,0\n", encoding="utf-8")
            self.assertTrue(pd.api.types.is_numeric_dtype(twins.read_candidate(clean)["resp"]))

    def test_read_candidate_rejects_unsupported_suffix(self):
        with self.assertRaises(ValueError):
            twins.read_candidate(Path("x.parquet"))


class TestCorpusIndex(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.meta = self.dir / "metadata.csv"
        write_meta(
            self.meta,
            [
                {"table": "alpha_2022", **FP},
                {"table": "beta_2022", **FP},
                {"table": "beta_2022", **FP},  # duplicate row is deduplicated
                {"table": "gamma_2022", **{**FP, "n_items": 4}},
                {"table": "delta_na", **{**FP, "mean_item_rest_r": "NA"}},
                {"table": "eps_blank", **{**FP, "mean_item_rest_r": ""}},
                {"table": "zeta_inf", **{**FP, "difficulty_spread": "Inf"}},
                {"table": "eta_bad", **{**FP, "difficulty_spread": "not_a_num"}},
            ],
            bom=True,
        )

    def test_bom_invalid_cells_and_duplicates_handled_cleanly(self):
        index = twins.read_corpus_index(self.meta)
        self.assertEqual(twins.groups(index), [["alpha_2022", "beta_2022"]])

    def test_key_rounding_and_negative_zero(self):
        write_meta(self.meta, [{"table": "a", **{**FP, "mean_item_rest_r": "0.89780"}}])
        self.assertEqual(twins.find_twins(FP, twins.read_corpus_index(self.meta)), ["a"])
        # Unrounded float in fp matches 4-decimal metadata row.
        self.assertEqual(
            twins.find_twins({**FP, "mean_item_rest_r": 0.89784}, twins.read_corpus_index(self.meta)),
            ["a"],
        )
        write_meta(self.meta, [{"table": "a", **{**FP, "mean_item_rest_r": "0.8979"}}])
        self.assertEqual(twins.find_twins(FP, twins.read_corpus_index(self.meta)), [])

        # -0.0 and 0.0 normalize identically.
        zero_fp = {**FP, "mean_item_rest_r": -0.00001}
        write_meta(self.meta, [{"table": "z", **{**FP, "mean_item_rest_r": "0.0"}}])
        self.assertEqual(twins.find_twins(zero_fp, twins.read_corpus_index(self.meta)), ["z"])

    def test_self_exclusion_and_multiple_matches(self):
        write_meta(
            self.meta,
            [
                {"table": "tbl_c", **FP},
                {"table": "tbl_a", **FP},
                {"table": "tbl_b", **FP},
            ],
        )
        index = twins.read_corpus_index(self.meta)
        self.assertEqual(twins.find_twins(FP, index), ["tbl_a", "tbl_b", "tbl_c"])
        self.assertEqual(twins.find_twins(FP, index, exclude=["tbl_b"]), ["tbl_a", "tbl_c"])

        write_meta(self.meta, [{"table": "only_me", **FP}])
        self.assertEqual(twins.find_twins(FP, twins.read_corpus_index(self.meta), exclude=["only_me"]), [])

    def test_incomplete_fingerprint_never_matches(self):
        index = twins.read_corpus_index(self.meta)
        self.assertEqual(twins.find_twins({**FP, "mean_item_rest_r": None}, index), [])
        self.assertEqual(twins.find_twins({**FP, "difficulty_spread": float("nan")}, index), [])

    def test_na_token_table_matches_on_either_count(self):
        df = make_frame()
        df["resp"] = df["resp"].map(lambda v: None if pd.isna(v) else str(int(v)))
        df = pd.concat([df, pd.DataFrame([(7, "a", "NA")], columns=["id", "item", "resp"])])
        write_meta(
            self.meta,
            [
                {"table": "without_na", **FP},
                {"table": "with_na", **{**FP, "n_responses": 17}},
                {"table": "unrelated", **{**FP, "n_responses": 18}},
            ],
        )
        self.assertEqual(
            twins.find_candidate_twins(df, twins.read_corpus_index(self.meta)),
            ["with_na", "without_na"],
        )

    def test_missing_or_malformed_metadata_returns_error_reason(self):
        idx, err = twins.load_corpus_index(self.dir / "does_not_exist.csv")
        self.assertIsNone(idx)
        self.assertIn("not found", err)

        bad = self.dir / "bad_meta.csv"
        bad.write_text("table,n_responses\nfoo,10\n", encoding="utf-8")
        idx, err = twins.load_corpus_index(bad)
        self.assertIsNone(idx)
        self.assertIn("missing required column", err)


class TestRedUpIntegration(unittest.TestCase):
    CORE = Target(name="item_response_warehouse_12", label="response data", kind="core")
    META = Target(name="irw_meta", label="metadata tables", kind="aux", source="meta")
    TEXT = Target(name="irw_text_4", label="item text", kind="aux", source="text")
    NOM = Target(name="irw_nominal", label="nominal", kind="aux", source="nom")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.valid_df = make_valid_core_frame()
        self.valid_fp = twins.fingerprint(self.valid_df)

    def _write_csv(self, name: str, df: pd.DataFrame) -> Path:
        path = self.dir / name
        df.to_csv(path, index=False)
        return path

    def _set_meta(self, rows: list[dict]) -> Path:
        meta = self.dir / "metadata.csv"
        write_meta(meta, rows)
        patcher = mock.patch.dict(os.environ, {"IRW_METADATA_CSV": str(meta)})
        patcher.start()
        self.addCleanup(patcher.stop)
        return meta

    def test_matching_table_emits_warning_only_and_stays_ok(self):
        self._set_meta([{"table": "smith_2025_scale_a", **self.valid_fp}])
        path = self._write_csv("smith_2025_scale_b.csv", self.valid_df)
        report, = checks.check_all([(path, "smith_2025_scale_b")])
        checks.validate_for_target(report, self.CORE)

        self.assertTrue(report.ok, report.errors)
        self.assertEqual(report.errors, [])
        twin_warns = [w for w in report.warnings if w.startswith("twin_candidate:")]
        self.assertEqual(len(twin_warns), 1, report.warnings)
        self.assertIn("smith_2025_scale_a", twin_warns[0])
        self.assertIn("exact duplicates or two versions of one dataset", twin_warns[0])

    def test_self_update_does_not_warn_against_itself(self):
        self._set_meta([{"table": "dussel_2022_hads", **self.valid_fp}])
        path = self._write_csv("dussel_2022_hads.csv", self.valid_df)
        report, = checks.check_all([(path, "dussel_2022_hads")])
        checks.validate_for_target(report, self.CORE)

        self.assertTrue(report.ok, report.errors)
        self.assertFalse(any("twin_" in w for w in report.warnings), report.warnings)

    def test_multiple_matches_are_all_named_excluding_self(self):
        self._set_meta([
            {"table": "tbl_c", **self.valid_fp},
            {"table": "tbl_a", **self.valid_fp},
            {"table": "my_table", **self.valid_fp},
            {"table": "tbl_b", **self.valid_fp},
        ])
        path = self._write_csv("my_table.csv", self.valid_df)
        report, = checks.check_all([(path, "my_table")])
        checks.validate_for_target(report, self.CORE)

        self.assertTrue(report.ok, report.errors)
        twin_warns = [w for w in report.warnings if w.startswith("twin_candidate:")]
        self.assertEqual(len(twin_warns), 1)
        self.assertIn("tbl_a, tbl_b, tbl_c", twin_warns[0])
        self.assertNotIn("my_table", twin_warns[0])

    def test_missing_metadata_warns_gracefully_and_never_blocks(self):
        patcher = mock.patch.dict(os.environ, {"IRW_METADATA_CSV": str(self.dir / "missing.csv")})
        patcher.start()
        self.addCleanup(patcher.stop)

        path = self._write_csv("new_2026_scale.csv", self.valid_df)
        report, = checks.check_all([(path, "new_2026_scale")])
        checks.validate_for_target(report, self.CORE)

        self.assertTrue(report.ok, report.errors)
        self.assertEqual(report.errors, [])
        self.assertTrue(any(w.startswith("twin_check: skipped") for w in report.warnings), report.warnings)

    def test_unreadable_metadata_warns_gracefully_and_never_blocks(self):
        # A directory path triggers an OSError when opened as a CSV file.
        bad_dir = self.dir / "not_a_file"
        bad_dir.mkdir()
        malformed = self.dir / "malformed.csv"
        malformed.write_text("wrong,header\n1,2\n", encoding="utf-8")

        path = self._write_csv("new_2026_scale.csv", self.valid_df)
        for bad_path in (bad_dir, malformed):
            with mock.patch.dict(os.environ, {"IRW_METADATA_CSV": str(bad_path)}):
                report, = checks.check_all([(path, "new_2026_scale")])
                checks.validate_for_target(report, self.CORE)
            self.assertTrue(report.ok, report.errors)
            self.assertTrue(any("twin_check: skipped" in w for w in report.warnings), report.warnings)

    def test_check_file_handles_oversized_unreadable_missing_cols_and_no_pandas(self):
        meta = self._set_meta([{"table": "existing", **self.valid_fp}])
        index = twins.read_corpus_index(meta)
        path = self._write_csv("new_2026_scale.csv", self.valid_df)

        # Oversized file skips cleanly.
        warns = twins.check_file(path, "new_2026_scale", index=index, max_bytes=10)
        self.assertEqual(len(warns), 1)
        self.assertIn("exceeds", warns[0])

        # Missing candidate file skips cleanly.
        warns = twins.check_file(self.dir / "gone.csv", "gone", index=index)
        self.assertEqual(len(warns), 1)
        self.assertIn("twin_check: skipped", warns[0])

        # Missing required columns skips cleanly.
        no_resp = self.dir / "no_resp.csv"
        no_resp.write_text("id,item\n1,q1\n2,q2\n", encoding="utf-8")
        warns = twins.check_file(no_resp, "no_resp", index=index)
        self.assertEqual(len(warns), 1)
        self.assertIn("missing required column", warns[0])

        # Missing pandas skips cleanly (never raises, never errors).
        real_import = builtins.__import__

        def no_pandas(name, *a, **kw):
            if name == "pandas" or name.startswith("pandas."):
                raise ImportError("no pandas")
            return real_import(name, *a, **kw)

        with mock.patch.object(builtins, "__import__", no_pandas):
            warns = twins.check_file(path, "new_2026_scale", index=index)
        self.assertEqual(len(warns), 1)
        self.assertIn("pandas unavailable", warns[0])

    def test_incomplete_fingerprint_is_quiet_in_red_up(self):
        self._set_meta([{"table": "existing", **self.valid_fp}])
        # One answer per person -> mean_item_rest_r is None (incomplete fingerprint).
        one_each = pd.DataFrame([(i, f"q{i % 3}", i % 4 + 1) for i in range(1, 15)],
                                columns=["id", "item", "resp"])
        path = self._write_csv("sparse_2026_scale.csv", one_each)
        report, = checks.check_all([(path, "sparse_2026_scale")])
        checks.validate_for_target(report, self.CORE)

        self.assertTrue(report.ok, report.errors)
        self.assertFalse(any("twin_" in w for w in report.warnings), report.warnings)

    def test_non_core_targets_and_items_files_do_not_run_core_twin_check(self):
        # Missing metadata would emit a skip warning if the check ran.
        patcher = mock.patch.dict(os.environ, {"IRW_METADATA_CSV": str(self.dir / "missing.csv")})
        patcher.start()
        self.addCleanup(patcher.stop)

        path = self._write_csv("nom_2026_scale.csv", self.valid_df)
        for target in (self.META, self.NOM):
            report, = checks.check_all([(path, "nom_2026_scale")])
            checks.validate_for_target(report, target)
            self.assertFalse(any("twin_" in w for w in report.warnings), (target, report.warnings))

        items_path = self.dir / "foo_2026__items.csv"
        items_path.write_text("table,item,item_text\nfoo_2026,q1,Hello\n", encoding="utf-8")
        report, = checks.check_all([(items_path, "foo_2026__items")])
        checks.validate_for_target(report, self.CORE)
        self.assertFalse(any("twin_" in w for w in report.warnings), report.warnings)

    def test_no_validate_skips_twin_check(self):
        self._set_meta([{"table": "existing", **self.valid_fp}])
        path = self._write_csv("dup_2026_scale.csv", self.valid_df)
        report, = checks.check_all([(path, "dup_2026_scale")])
        checks.validate_for_target(report, self.CORE, enabled=False)
        self.assertFalse(any("twin_" in w for w in report.warnings), report.warnings)

    def test_broken_table_skips_twin_check(self):
        patcher = mock.patch.dict(os.environ, {"IRW_METADATA_CSV": str(self.dir / "missing.csv")})
        patcher.start()
        self.addCleanup(patcher.stop)

        broken = self.dir / "broken_2026_scale.csv"
        broken.write_text("id,item,resp\n1,a,x\n2,b,y\n3,c,z\n", encoding="utf-8")
        report, = checks.check_all([(broken, "broken_2026_scale")])
        checks.validate_for_target(report, self.CORE)
        self.assertFalse(report.ok)
        self.assertFalse(any("twin_" in w for w in report.warnings), report.warnings)

    def test_default_metadata_csv_finds_repo_metadata(self):
        env = {k: v for k, v in os.environ.items() if k != "IRW_METADATA_CSV"}
        with mock.patch.dict(os.environ, env, clear=True):
            path = twins.default_metadata_csv()
        self.assertTrue(path.is_file(), f"expected repo metadata.csv at {path}")
        self.assertEqual(path.name, "metadata.csv")

    def test_known_version_pairs_suppressed_but_third_table_warns(self):
        meta = self._set_meta([
            {"table": "dussel_2022_hads14", **self.valid_fp},
            {"table": "dussel_2022_pcl17", **self.valid_fp},
        ])
        hads = self._write_csv("dussel_2022_hads.csv", self.valid_df)
        pcl = self._write_csv("dussel_2022_pcl.csv", self.valid_df)
        third = self._write_csv("other_2026_scale.csv", self.valid_df)

        # Known partner is excluded, while an unrelated table with the same
        # fingerprint still flags both live tables.
        self.assertEqual(
            twins.check_file(hads, "dussel_2022_hads", metadata_csv=meta),
            [twins.format_twin_warning(["dussel_2022_pcl17"])],
        )
        self.assertEqual(
            twins.check_file(pcl, "dussel_2022_pcl", metadata_csv=meta),
            [twins.format_twin_warning(["dussel_2022_hads14"])],
        )
        # With only its own known partner in metadata.csv, no warning fires.
        meta_single = self._set_meta([{"table": "dussel_2022_hads14", **self.valid_fp}])
        self.assertEqual(
            twins.check_file(hads, "dussel_2022_hads", metadata_csv=meta_single),
            [],
        )
        third_warnings = twins.check_file(third, "other_2026_scale", metadata_csv=meta_single)
        self.assertEqual(len(third_warnings), 1)
        self.assertIn("dussel_2022_hads14", third_warnings[0])

    def test_cli_end_to_end_warns_and_exits_zero_without_blocking(self):
        self._set_meta([{"table": "dussel_2022_hads14", **self.valid_fp}])
        batch = self.dir / "batch"
        batch.mkdir()
        self._write_csv("batch/dussel_2022_hads.csv", self.valid_df)
        self._write_csv("batch/other_2026_scale.csv", self.valid_df)

        targets = [self.CORE, self.TEXT]
        pushed = []

        def fake_push_all(live, drafts, jobs):
            pushed.extend(i.table for i in live)
            return [
                UploadResult(table=i.table, dataset=i.dataset,
                             expected=i.report.rows, actual=i.report.rows)
                for i in live
            ]

        load_spy = mock.MagicMock(wraps=twins.load_corpus_index)
        out = io.StringIO()
        with mock.patch.object(cli, "load_registry", return_value=("datapages", targets)), \
                mock.patch.object(cli, "authenticate"), \
                mock.patch.object(cli.planning, "index_tables", return_value={}), \
                mock.patch.object(cli.planning, "table_counts", return_value={self.CORE.name: 10}), \
                mock.patch.object(cli, "open_draft", return_value=object()), \
                mock.patch.object(cli, "push_all", side_effect=fake_push_all), \
                mock.patch.object(twins, "load_corpus_index", load_spy), \
                contextlib.redirect_stdout(out):
            dry_code = cli.main([str(batch), "--dataset", self.CORE.name, "--dry-run", "--yes"])
            push_code = cli.main([str(batch), "--dataset", self.CORE.name, "--yes"])

        self.assertEqual(dry_code, 0)
        self.assertEqual(push_code, 0)
        self.assertEqual(sorted(pushed), ["dussel_2022_hads", "other_2026_scale"])
        # metadata.csv was loaded once per cli.main run (2 runs total), not once per file (4).
        self.assertEqual(load_spy.call_count, 2)
        printed = out.getvalue()
        # dussel_2022_hads is a known version pair with dussel_2022_hads14 so it
        # does not warn, while other_2026_scale still triggers twin_candidate.
        self.assertIn("twin_candidate:", printed)
        self.assertIn("dussel_2022_hads14", printed)

    def test_cli_end_to_end_missing_metadata_still_exits_zero(self):
        patcher = mock.patch.dict(os.environ, {"IRW_METADATA_CSV": str(self.dir / "absent.csv")})
        patcher.start()
        self.addCleanup(patcher.stop)

        batch = self.dir / "batch"
        batch.mkdir()
        path = self._write_csv("batch/fresh_2026_scale.csv", self.valid_df)
        out = io.StringIO()
        with mock.patch.object(cli, "load_registry", return_value=("datapages", [self.CORE])), \
                mock.patch.object(cli, "authenticate"), \
                mock.patch.object(cli.planning, "index_tables", return_value={}), \
                mock.patch.object(cli.planning, "table_counts", return_value={self.CORE.name: 10}), \
                contextlib.redirect_stdout(out):
            code = cli.main([str(path), "--dataset", self.CORE.name, "--dry-run", "--yes"])

        self.assertEqual(code, 0)
        self.assertIn("twin_check: skipped", out.getvalue())

    def test_standalone_cli_non_blocking_exit_codes(self):
        meta = self._set_meta([
            {"table": "alpha_2022", **FP},
            {"table": "beta_2022", **FP},
        ])
        cand = self._write_csv("new_table.csv", make_frame())
        same = self._write_csv("alpha_2022.csv", make_frame())
        incomplete = self.dir / "one_each.csv"
        incomplete.write_text("id,item,resp\n1,a,1\n2,b,2\n3,c,3\n", encoding="utf-8")

        # Matching candidate warns and exits 0 (non-blocking).
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = twins.main([str(cand), "--metadata", str(meta)])
        self.assertEqual(code, 0)
        self.assertIn("WARN", out.getvalue())
        self.assertIn("alpha_2022, beta_2022", out.getvalue())

        # Re-upload excludes own name, warns only on partner.
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = twins.main([str(same), "--metadata", str(meta)])
        self.assertEqual(code, 0)
        self.assertIn("beta_2022", out.getvalue())
        self.assertNotIn("alpha_2022,", out.getvalue())

        # Incomplete fingerprint prints note and exits 0.
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = twins.main([str(incomplete), "--metadata", str(meta)])
        self.assertEqual(code, 0)
        self.assertIn("fingerprint incomplete", out.getvalue())

        # --groups prints corpus groups and exits 0.
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = twins.main(["--groups", "--metadata", str(meta)])
        self.assertEqual(code, 0)
        self.assertEqual(out.getvalue().strip(), "alpha_2022 beta_2022")

        # Missing metadata or missing file exits 2.
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(twins.main([str(cand), "--metadata", str(self.dir / "nope.csv")]), 2)
            self.assertEqual(twins.main([str(self.dir / "nope.csv"), "--metadata", str(meta)]), 2)


if __name__ == "__main__":
    unittest.main()
