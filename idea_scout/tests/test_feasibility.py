import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import feasibility as F


@pytest.fixture
def meta(tmp_path):
    (tmp_path / "metadata.csv").write_text(
        "table,n_categories,n_participants,n_items,responses_per_participant,mean_item_rest_r,mean_abs_item_rest_r,variables\n"
        "A_one,2,500,10,10,0.3,0.3,id| item| resp| rt\n"
        "b_two,2,1500,10,20,0.1,0.4,id| item| resp| wave| cov_gender\n"
        "c_three,5,900,20,20,NA,NA,id| item| resp| cov_rt_flag\n"
        "d_four,5,NA,20,20,0.2,0.2,id| item| resp\n")
    (tmp_path / "biblio.csv").write_text(
        "table,DOI__for_paper_,DOI__for_data_,Reference_x,URL__for_data_\n"
        "a_one,10.1/x,10.5281/zenodo.1,r1,u1\n"
        "b_two,https://doi.org/10.1000/ABC,10.5281/zenodo.9,r2,u2\n"
        "c_three,NA,10.5281/ZENODO.9,r3,u3\n"
        "d_four,NA,NA,r4,http://x\n")
    (tmp_path / "tags.csv").write_text("table,construct type\na_one,Cognitive/educational\n")
    (tmp_path / "collection_members.csv").write_text("table,collection\na_one,math\nb_two,longitudinal\n")
    return tmp_path


def names(meta, **f):
    return set(F.run({"family": "core", **f}, meta)["examples"])


def test_where_is_numeric_and_missing_is_not_a_match(meta):
    r = F.run({"family": "core", "where": ["n_participants>=900"]}, meta)
    assert set(r["examples"]) <= {"b_two", "c_three"} and r["n_tables"] == 2
    assert r["unmeasured"] == {"n_participants": 1}


def test_has_matches_whole_variable_names(meta):
    assert names(meta, has=["rt"]) == {"a_one"}          # not cov_rt_flag
    assert names(meta, has_prefix=["cov_g"]) == {"b_two"}


def test_derived_columns(meta):
    assert names(meta, where=["keying_gap>=0.1"]) == {"b_two"}
    assert names(meta, where=["rows_per_cell>=1.5"]) == {"b_two"}


def test_shared_data_doi_is_one_source_ignoring_case_and_prefix(meta):
    r = F.run({"family": "core"}, meta)
    assert (r["n_tables"], r["n_sources"], r["largest_source_tables"]) == (4, 3, 2)


def test_collection_include_exclude_and_tag(meta):
    assert names(meta, collection="math") == {"a_one"}
    assert "a_one" not in names(meta, not_collection=["math"])
    assert names(meta, tag={"construct type": "cognitive"}) == {"a_one"}


def test_unknown_requirements_fail_loudly(meta):
    for bad in ({"wher": []}, {"where": ["nope>=1"]}, {"collection": "nope"}, {"where": ["n_items ~ 3"]}):
        with pytest.raises(ValueError):
            F.run({"family": "core", **bad}, meta)


def test_needs_check_is_echoed(meta):
    assert F.run({"family": "core", "needs_check": ["four options"]}, meta)["needs_check"] == ["four options"]
