"""Item text for 12 tables of the leads pass 2026-12-27.

Run from automated_finding/ after the data/ scripts: python3 -I itemtext_verification/make_itemtext_leads_2026_12_27.py
Wording read from the raw files in runs/raw_cache where they hold it; the rest is typed from the source named at each block.
"""
import site
import sys

sys.path.append(site.getusersitepackages())
import pandas as pd  # noqa: E402

COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "instructions_translated", "section_prompt", "section_prompt_translated", "item_text", "item_text_translated", "correct_response", "option_text", "option_text_translated", "resp"]


def build(table, instrument, stems, options, language, instructions=None, english=None, options_en=None, instructions_en=None, prompt=None, prompt_en=None):
    """stems {item: wording}; options {resp: label} or a function of the item; english/options_en go to the _translated columns."""
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(stems), (table, set(r["item"]) ^ set(stems))
    rows = []
    for i, text in stems.items():
        opt = options(i) if callable(options) else options
        seen = set(r.loc[r["item"] == i, "resp"])
        opt = opt or {v: None for v in seen}
        assert seen <= set(opt), (table, i, seen - set(opt))
        for v in sorted(opt):
            rows.append({"table": table, "section_id": f"{table}_1", "item": i, "instrument": instrument, "language": language, "instructions": instructions,
                         "instructions_translated": instructions_en, "section_prompt": prompt, "section_prompt_translated": prompt_en, "item_text": text, "item_text_translated": (english or {}).get(i), "option_text": opt[v], "option_text_translated": (options_en(i) if callable(options_en) else options_en or {}).get(v), "resp": v})
    out = pd.DataFrame(rows, columns=COLS)
    drop = [c for c in COLS if c.endswith("_translated") and out[c].isna().all()] + ([] if language else ["language"])
    out.drop(columns=drop).to_csv(f"itemtext_output/{table}__items.csv", index=False)
    print(table, len(stems), "items")


def ends(lo, hi, a, b):
    return {v: a if v == lo else b if v == hi else None for v in range(lo, hi + 1)}


# Charzyńska et al. (2025): Codebook.csv of the deposit gives wording and answers for each column name; English only, given in many languages
cb = pd.read_csv("runs/raw_cache/charzynska_2025_pcwas/Codebook.csv", sep=";", encoding="utf-8-sig").set_index("Variable")
lab = {c: " ".join(cb.loc[c, "Label"].split(". ", 1)[1].split()) for c in cb.index if c.startswith("PWA")}
PC = "Perceived Coworkers' Work Addiction Scale (Charzyńska et al. 2025), "
build("charzynska_2025_pcwas_supervisor", PC + "direct supervisor", {c: v for c, v in lab.items() if c.startswith("PWAS")}, ends(1, 7, "Strongly disagree", "Strongly agree"), None)
people = {1: "Nobody", 2: "Hardly anybody", 3: "Several people", 4: "About half the people", 5: "Many people", 6: "Almost all the people", 7: "All the people"}
assert all(f"{k} = {v}" in cb.loc["PWAC1", "Values (response categories)"] for k, v in people.items())
build("charzynska_2025_pcwas_colleagues", PC + "colleagues", {c: v for c, v in lab.items() if c.startswith("PWAC")}, people, None)

# Ferrin et al. (2025), GENPOL: codebook workbook (10.5281/zenodo.16754573), item wording before the underscore and question after it; English by IRW
# the answers of F4, F5, F7 and G5 are the value labels of the data file
V = pd.read_excel("runs/raw_cache/ferrin_codebook/codebook.xlsx", sheet_name="Vars", header=None).set_index(0)[1]
G = "GENPOL survey (Ferrin et al. 2025), "
YN, YNE = {0: "No", 1: "Sí"}, {0: "No", 1: "Yes"}


def genpol(name, title, english, question_en, options, options_en):
    """english {item: translation, or None for a proper name}"""
    parts = {c: [" ".join(p.split()) for p in V[c].split("_", 1)] for c in english}
    prompts = {p[1] for p in parts.values()}
    longest = max(prompts, key=len)  # the codebook cuts the last letters of the question for a few parties
    assert all(longest.startswith(p) for p in prompts), prompts
    build("ferrin_2025_genpol_" + name, G + title, {c: p[0] for c, p in parts.items()}, options, "Spanish", english=english, options_en=options_en, prompt=longest, prompt_en=question_en)


genpol("local_participation", "participation in the municipality", {
    "A6_2A": "Have you attended a meeting of the full municipal council?", "A6_2B": "Have you contacted a politician in your municipality?",
    "A6_2C": "Have you taken part in any activity or initiative organised by your municipality (for example, handing out food, collecting litter, cleaning parks, etc.)?",
    "A6_2D": "Have you gone to your municipality to make a suggestion or complaint because a service was working badly?", "A6_2E": "Have you taken part in a public consultation organised by your municipality?",
    "A6_2G": "Have you posted or shared anything about politics in your municipality on the internet, for example on blogs, by e-mail or on social networks such as Facebook, Twitter, Instagram, Tik Tok…?"},
    "Now with regard to your municipality, in the last 12 months…", YN, YNE)
genpol("membership", "membership of associations", dict(zip([f"A6_3_1{x}" for x in "ABCDEFGHIJKLMNOP"], [
    "Neighbourhood", "Youth", "Political", "Trade union", "Religious", "Business", "Professional body", "Cultural or artistic", "Environmental", "Sports", "Parents' association of a school (AMPA)", "Consumers", "NGO", "Feminist", "Welfare (food banks, charity,…)", "Other"])),
    "Are you a member of and/or do you collaborate with any of the following associations or groups?", {0: "No soy miembro", 1: "Soy miembro"}, {0: "I am not a member", 1: "I am a member"})
HW = ["Doing the laundry", "Planning meals and shopping", "Doing the shopping", "Cleaning", "Preparing meals", "Managing contracts and utilities (for example, telephone, internet, repairs…)"]
CO = {1: "Siempre yo", 2: "Habitualmente yo", 3: "Mi pareja y yo por igual", 4: "Habitualmente mi pareja", 5: "Siempre mi pareja"}
COE = {1: "Always me", 2: "Usually me", 3: "My partner and I equally", 4: "Usually my partner", 5: "Always my partner"}
HH = {1: "Siempre yo", 2: "Habitualmente yo", 3: "Todos los miembros del hogar por igual", 4: "Habitualmente otra persona del hogar", 5: "Siempre otra persona del hogar"}
HHE = {1: "Always me", 2: "Usually me", 3: "All members of the household equally", 4: "Usually another person in the household", 5: "Always another person in the household"}
genpol("housework_couple", "housework, people living with a partner", dict(zip([f"F4{x}" for x in "ABCDEF"], HW)), "And regardless of whether you have outside help, in your home, who spends more time on the following tasks, you or your partner?", CO, COE)
genpol("housework_household", "housework, people living with others", dict(zip([f"F5{x}" for x in "ABCDEF"], HW)), "And regardless of whether you have outside help, in your home, who spends more time on the following tasks, you or other members of the household?", HH, HHE)
genpol("childcare", "care of children", {"F7A": "Giving them a shower", "F7B": "Feeding them", "F7C": "Playing", "F7D": "Doing an activity (homework, painting, etc.)", "F7E": "Going out for a walk"},
       "And regardless of whether you have outside help, in your home, who spends more time on the following tasks, you or other members of the household?", CO, COE)
genpol("covid_change", "changes since the COVID-19 crisis", {"G5A": "I am more stressed now than before the COVID-19 crisis", "G5B": "I am more tired now than before the COVID-19 crisis", "G5C": "I am in lower spirits now than before the COVID-19 crisis"},
       "To what extent do you agree with the following statements?", ends(1, 5, "Totalmente en desacuerdo", "Totalmente de acuerdo"), ends(1, 5, "Totally disagree", "Totally agree"))
genpol("service_use", "use of public services", dict(zip([f"F12_{i}" for i in range(1, 10)], [
    "A public primary or secondary school", "An outpatient clinic or health centre", "The emergency services (fire brigade, ambulance, etc.)", "Nursery school services", "Home care services", "Municipal police services", "The city bus", "Public parks, playgrounds or outdoor exercise areas", "Day centre for older or dependent people"])),
    "In the last twelve months, have you or anyone in your home had direct experience of the following services?", YN, YNE)
genpol("campaign_media", "following the 2023 local election campaign", {"A13_1": "Newspapers", "A13_2": "Television", "A13_3": "Radio", "A13_4": "Social networks"},
       "How often did you follow political and election news during the campaign for the local elections through general newspapers? And through television? And radio? And social networks?",
       {1: "Todos o casi todos los días", 2: "Cuatro o cinco días por semana", 3: "Dos o tres días por semana", 4: "Sólo los fines de semana", 5: "De vez en cuando", 6: "Nunca o casi nunca"},
       {1: "Every day or almost every day", 2: "Four or five days a week", 3: "Two or three days a week", 4: "Only at weekends", 5: "From time to time", 6: "Never or almost never"})
genpol("campaign_activities", "activities in the 2023 local election campaign", dict(zip([f"A14_{i}" for i in range(1, 10)], [
    "You saw, on television or online, any election broadcast by a party or coalition", "You read or glanced at letters, leaflets or programmes of a party or coalition", "You contributed money to a party or candidate", "You worked as a volunteer in the campaign of a party or candidate",
    "You attended a rally or meeting of a party", "You watched, in whole or in part, a debate between the candidates or a rally", "You sent a mobile message, SMS, e-mail, post, tweet, etc. about the elections",
    "You received a mobile message, SMS, WhatsApp, e-mail, post, tweet, etc. about a party", "You tried to convince someone that they should vote for a certain party"])),
    "And could you tell me whether during the election campaign…?", YN, YNE)
genpol("party_vote_propensity", "probability of voting for each party", {f"B6_{i}": None for i in range(1, 37)},
       "As you know, in Spain there are different political parties or coalitions you can vote for in an election. How likely is it that you would vote for each of the following parties?",
       ends(0, 10, "Con toda seguridad, no lo votaría nunca", "Con toda seguridad, lo votaría siempre"), ends(0, 10, "Certainly would never vote for it", "Certainly would always vote for it"))
