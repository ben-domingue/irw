#!/usr/bin/env python3
"""Hunting trips to Ethiopia, choice experiment with trophy hunters, from
Fischer, A., Weldesemaet, Y. T., Czajkowski, M., Tadie, D., & Hanley, N. (2015). Trophy hunters' willingness to pay for wildlife conservation and
community benefits. Conservation Biology, 29(4), 1111-1121. https://doi.org/10.1111/cobi.12467
Data: Zenodo doi:10.5281/zenodo.25328040, CC BY 4.0. File read: data/data_hunt_01.csv; meanings from README.md.
Usage: python3 fischer_2015.py <dir holding data_hunt_01.csv> <output dir>      (needs pandas)

Mostly online, October 2012 - March 2013, 241 international hunters, 8 tasks x 3 hunting packages or no trip to Ethiopia, which has no levels:
trial_optout = 1, choice = 0 on every profile. Not answered (noans = 1): choice and trial_optout missing.
LEVEL TEXT: English descriptions of the deposit's README.
cov_questionnaire_version: 1-3. No other covariate is kept: the population is small and identifiable (nationality, age, hunting history are left out).
"""
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from irw_validate.conjoint import validate_conjoint_frame  # noqa: E402

x = pd.read_csv(Path(sys.argv[1]) / "data_hunt_01.csv"); g = x.groupby(["id", "chcard"])
assert x.id.nunique() == 241 and (g.size() == 4).all() and ((x.alt == 4) == (x.SQ == 1)).all() and (g.noans.nunique() == 1).all()
na = x.noans == 1; print("unanswered", na.sum() / 4); assert (g.choice.sum() == 1).eq(g.noans.first() == 0).all() or (g.choice.sum()[g.noans.first() == 0] == 1).all()
x["out"] = x.choice.where(x.alt == 4).groupby([x.id, x.chcard]).transform("max"); k = x.alt < 4
x, na = x[k], na[k]
d = pd.DataFrame({
    "id": x.id, "task": x.chcard, "profile": x.alt, "choice": x.choice.mask(na).astype("Int64"),
    "attr_bag_mix": x.bag.map({1: "mountain nyala only", 2: "mountain nyala with other highland game", 3: "mountain nyala with lowland game", 4: "Nile lechwe and white-eared kob"}),
    "attr_wildlife_and_livestock_at_site": x.expsite.map({1: "no livestock, no wildlife", 2: "some livestock, some wildlife", 3: "a lot of livestock, no wildlife", 4: "a lot of wildlife, no livestock"}),
    "attr_share_of_fees_local_communities": x.comsh.astype(str) + "%", "attr_share_of_fees_government": x.govsh.astype(str) + "%",
    "attr_trip_length": x.time.map({1: "1 week"}).fillna(x.time.astype(str) + " weeks"), "attr_cost": "US$" + (x.fee * 1000).astype(int).astype(str),
    "trial_optout": x.out.mask(na).astype("Int64"), "cov_questionnaire_version": x.quver}).sort_values(["id", "task", "profile"])
assert len(d) == 5784 and not d.filter(like="attr_").isna().any().any()
rep = validate_conjoint_frame(d, label="fischer_2015_ethiopia_hunting_trips"); assert rep.ok, rep
d.to_csv(Path(sys.argv[2]) / "fischer_2015_ethiopia_hunting_trips.csv", index=False)
