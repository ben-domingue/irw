"""Conjoint-table checks (irw_validate.conjoint, the draft standard's J1-J9)."""
import unittest

import pandas as pd

from irw_validate.conjoint import validate_conjoint_frame


def table(**over):
    """Two respondents x 2 tasks x 2 profiles, valid: forced choice + rating."""
    rows = []
    for i in (1, 2):
        for t in (1, 2):
            for p in (1, 2):
                rows.append({"id": i, "task": t, "profile": p, "choice": int(p == 1), "rating": 3 + p,
                             "attr_party": ["Democrat", "Republican"][p - 1],
                             "attr_age": ["45", "60"][(p + t) % 2], "cov_age": 30 + i})
    df = pd.DataFrame(rows)
    for k, v in over.items():
        df[k] = v
    return df


def checks(df, severity):
    r = validate_conjoint_frame(df, label="smith_2024_candidates.csv")
    return {f.check for f in r.findings if f.severity == severity}


class ConjointTest(unittest.TestCase):
    def test_valid_table_has_no_errors(self):
        self.assertEqual(checks(table(), "error"), set())

    def test_numeric_codes_warn_unless_suffixed_code(self):
        """#3474: codes with no source for the text live in attr_<name>_code, unwarned."""
        codes = [1, 2, 3, 1, 2, 3, 1, 2]
        self.assertIn("conj_attributes", checks(table(attr_price=codes), "warn"))
        df = table(attr_price_code=codes)
        self.assertNotIn("conj_attributes", checks(df, "warn"))
        self.assertEqual(checks(df, "error"), set())

    def test_missing_profile_is_an_error(self):
        self.assertIn("conj_required_columns", checks(table().drop(columns="profile"), "error"))

    def test_profile_counted_from_zero_is_an_error(self):
        df = table(); df["profile"] = df["profile"] - 1
        self.assertIn("conj_duplicates", checks(df, "error"))

    def test_duplicate_rows_are_an_error(self):
        df = table()
        self.assertIn("conj_duplicates", checks(pd.concat([df, df.head(1)]), "error"))

    def test_two_chosen_profiles_in_a_task_is_an_error(self):
        self.assertIn("conj_choice", checks(table(choice=1), "error"))

    def test_an_opt_out_task_is_a_warning(self):
        df = table()
        df.loc[(df.id == 1) & (df.task == 1), "choice"] = 0
        self.assertIn("conj_choice", checks(df, "warn"))
        self.assertNotIn("conj_choice", checks(df, "error"))

    def test_a_choice_missing_on_one_profile_is_an_error_not_an_opt_out(self):
        df = table()
        df.loc[(df.id == 1) & (df.task == 1) & (df.profile == 1), "choice"] = None
        r = validate_conjoint_frame(df, label="smith_2024_candidates.csv")
        msgs = [f.message for f in r.findings if f.check == "conj_choice"]
        self.assertTrue(any("some profiles but not others" in m for m in msgs), msgs)
        self.assertFalse(any("no chosen profile" in m for m in msgs), msgs)

    def test_a_choice_missing_on_every_profile_of_a_task_is_fine(self):
        df = table()
        df.loc[(df.id == 1) & (df.task == 1), "choice"] = None
        self.assertEqual(checks(df, "error"), set())
        self.assertNotIn("conj_choice", checks(df, "warn"))

    def test_a_rating_missing_on_one_profile_is_allowed(self):
        df = table()
        df.loc[(df.id == 1) & (df.task == 1) & (df.profile == 1), "rating"] = None
        self.assertEqual(checks(df, "error"), set())

    def test_a_shown_profile_with_no_answer_in_an_answered_task_is_fine(self):
        # #3536: the unanswered profile keeps its row, all outcomes NA.
        df = table(choice=None)
        df.loc[(df.id == 1) & (df.task == 1) & (df.profile == 2), "rating"] = None
        self.assertEqual(checks(df, "error"), set())
        self.assertNotIn("conj_outcomes", checks(df, "warn"))

    def test_a_task_with_no_answer_at_all_is_kept_and_counted(self):
        # #3681: break-off and non-response are stored, so no finding.
        df = table()
        df.loc[(df.id == 1) & (df.task == 1), ["choice", "rating"]] = None
        r = validate_conjoint_frame(df, label="smith_2024_candidates.csv")
        self.assertFalse([f for f in r.findings if f.check in ("conj_outcomes", "conj_choice")])
        self.assertEqual(r.stats["n_unanswered_tasks"], 1)

    def test_no_chosen_profile_is_an_error_when_the_design_had_no_opt_out(self):
        df = table()
        df.loc[(df.id == 1) & (df.task == 1), "choice"] = 0
        r = validate_conjoint_frame(df, label="smith_2024_candidates.csv", opt_out={"choice": "no"})
        self.assertIn("conj_choice", {f.check for f in r.errors})

    def test_no_chosen_profile_is_silent_when_the_design_had_an_opt_out(self):
        df = table()
        df.loc[(df.id == 1) & (df.task == 1), "choice"] = 0
        r = validate_conjoint_frame(df, label="smith_2024_candidates.csv", opt_out={"choice": "yes"})
        self.assertFalse([f for f in r.findings if f.check == "conj_choice"])
        r = validate_conjoint_frame(df, label="smith_2024_candidates.csv", opt_out={"choice": "unknown"})
        self.assertIn("conj_choice", {f.check for f in r.warnings})

    def test_bare_rt_date_wave_treat_are_undefined(self):
        for col in ("rt", "date", "wave", "treat"):
            self.assertIn("conj_columns", checks(table(**{col: 1}), "error"), col)

    def test_prefixed_trial_columns_are_allowed(self):
        df = table(trial_rt_sec=1.5, trial_date="2020-01-01", trial_wave=1, cov_wave=1, trial_treat="a")
        self.assertEqual(checks(df, "error"), set())

    def test_named_extra_outcomes_are_allowed(self):
        df = table()
        df["choice_effective"] = df["choice"]
        df["rating_trust"] = df["rating"]
        self.assertEqual(checks(df, "error"), set())

    def test_no_outcome_is_an_error(self):
        self.assertIn("conj_outcomes", checks(table().drop(columns=["choice", "rating"]), "error"))

    def test_an_undefined_column_is_an_error(self):
        self.assertIn("conj_columns", checks(table(age=40), "error"))

    def test_numeric_attribute_codes_warn(self):
        df = table()
        df["attr_party"] = [1, 2] * (len(df) // 2)
        self.assertIn("conj_attributes", checks(df, "warn"))

    def test_not_shown_text_is_valid(self):
        df = table()
        df.loc[df.profile == 2, "attr_age"] = "(not shown)"
        self.assertEqual(checks(df, "error"), set())
        self.assertNotIn("conj_attributes", checks(df, "warn"))

    def test_a_blank_attribute_cell_is_an_error(self):
        df = table()
        df.loc[0, "attr_age"] = None
        self.assertIn("conj_attributes", checks(df, "error"))

    def test_a_displayed_none_level_is_not_blank(self):
        import tempfile, os
        from irw_validate.conjoint import validate_conjoint_file
        df = table()
        df["attr_age"] = ["None", "45"] * (len(df) // 2)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "smith_2024_candidates.csv")
            df.to_csv(p, index=False)
            r = validate_conjoint_file(p)
        self.assertEqual({f.check for f in r.findings if f.severity == "error"}, set())

    def test_a_not_shown_variant_warns(self):
        df = table()
        df.loc[df.profile == 2, "attr_age"] = "Not shown"
        self.assertIn("conj_attributes", checks(df, "warn"))

    def test_identifier_column_names_warn(self):
        self.assertIn("conj_pii_hint", checks(table(cov_ip_address="1.2.3.4"), "warn"))

    def test_small_sample_warns(self):
        self.assertIn("sample_floor", checks(table(), "warn"))


class ReservedCovariateTest(unittest.TestCase):
    """J8: reserved covariate names hold their fixed codings (data/conjoint/README.md)."""

    def test_gender_text_passes(self):
        self.assertNotIn("conj_reserved_cov", checks(table(cov_gender="female"), "error"))

    def test_gender_codes_are_an_error(self):
        self.assertIn("conj_reserved_cov", checks(table(cov_gender=2), "error"))

    def test_attention_must_be_0_1(self):
        self.assertIn("conj_reserved_cov", checks(table(cov_attention_pass=2), "error"))
        self.assertNotIn("conj_reserved_cov", checks(table(cov_attention_pass_1=1), "error"))

    def test_education_codes_are_an_error(self):
        self.assertIn("conj_reserved_cov", checks(table(cov_education=3), "error"))
        self.assertNotIn("conj_reserved_cov", checks(table(cov_education_code=3), "error"))

    def test_age_out_of_range_is_an_error(self):
        self.assertIn("conj_reserved_cov", checks(table(cov_age=1990), "error"))

    def test_old_name_warns(self):
        self.assertIn("conj_reserved_cov", checks(table(cov_female=1), "warn"))

    def test_repeat_of_must_be_a_task_number(self):
        self.assertIn("conj_columns", checks(table(trial_repeat_of="first"), "error"))


class LevelTest(unittest.TestCase):
    """J9: respondent and task facts agree on every row that repeats them (#3681)."""

    def found(self, df, opt_out=None):
        r = validate_conjoint_frame(df, label="smith_2024_candidates.csv", opt_out=opt_out)
        return {(f.check, f.severity) for f in r.findings if f.check in ("conj_levels", "conj_optout")}

    def opted_out(self, **over):
        """Respondent 1 opts out of task 1 and does not answer task 2."""
        df = table()
        df["trial_optout"] = 0.0
        t1, t2 = (df.id == 1) & (df.task == 1), (df.id == 1) & (df.task == 2)
        df["choice"] = df["choice"].astype(float)
        df.loc[t1, ["choice", "trial_optout"]] = [0, 1]
        df.loc[t2, ["choice", "rating", "trial_optout"]] = None
        for k, v in over.items():
            df[k] = v
        return df

    def test_a_consistent_table_has_no_finding(self):
        self.assertEqual(self.found(table(trial_arm="a")), set())

    def test_trial_varying_within_a_task_is_an_error(self):
        self.assertEqual(self.found(table(trial_arm=["a", "b"] * 4)), {("conj_levels", "error")})

    def test_trial_varying_between_tasks_is_fine(self):
        self.assertEqual(self.found(table(trial_arm=["a", "a", "b", "b"] * 2)), set())

    def test_cov_varying_within_a_respondent_is_an_error(self):
        self.assertEqual(self.found(table(cov_x=[1, 1, 1, 2, 5, 5, 5, 5])), {("conj_levels", "error")})

    def test_a_partly_missing_cov_is_an_error(self):
        self.assertEqual(self.found(table(cov_x=[1, 1, 1, None, 5, 5, 5, 5])), {("conj_levels", "error")})

    def test_uneven_profiles_per_task_warn(self):
        self.assertEqual(self.found(table().iloc[:-1]), {("conj_levels", "warn")})

    def test_optout_flag_consistent_with_choice_passes(self):
        self.assertEqual(self.found(self.opted_out(), {"choice": "yes"}), set())
        self.assertEqual(checks(self.opted_out(), "error"), set())
        self.assertNotIn("conj_choice", checks(self.opted_out(), "warn"))

    def test_optout_flag_that_disagrees_with_choice_is_an_error(self):
        for v in (0, 1, None):
            self.assertIn(("conj_optout", "error"), self.found(self.opted_out(trial_optout=v)), v)

    def test_optout_design_without_the_flag_warns(self):
        self.assertEqual(self.found(table(), {"choice": "yes"}), {("conj_optout", "warn")})
        self.assertEqual(self.found(table(), {"choice": "no"}), set())

    def test_single_profile_accept_reject_needs_no_flag(self):
        df = table()
        self.assertEqual(self.found(df[df.profile == 1], {"choice": "yes"}), set())

    def test_each_choice_column_has_its_own_flag(self):
        df = self.opted_out().rename(columns={"choice": "choice_vote", "trial_optout": "trial_optout_vote"})
        self.assertEqual(self.found(df, {"choice_vote": "yes"}), set())
        df = df.rename(columns={"trial_optout_vote": "trial_optout"})
        self.assertIn(("conj_optout", "error"), self.found(df))

    def test_other_trial_optout_names_are_not_flags(self):
        self.assertEqual(self.found(table(trial_optout_code="3")), set())

    def test_trial_answered(self):
        df = self.opted_out()
        df["trial_answered"] = (~((df.id == 1) & (df.task == 2))).astype(int)
        self.assertEqual(self.found(df), set())
        self.assertIn(("conj_optout", "error"), self.found(self.opted_out(trial_answered=1)))

    def test_respondents_with_no_answer_do_not_count_towards_the_floor(self):
        df = pd.concat([table().assign(id=lambda d, k=k: d.id + 2 * k) for k in range(50)])
        self.assertNotIn("sample_floor", checks(df, "warn"))
        df.loc[df.id == 1, ["choice", "rating"]] = None
        self.assertIn("sample_floor", checks(df, "warn"))


if __name__ == "__main__":
    unittest.main()
