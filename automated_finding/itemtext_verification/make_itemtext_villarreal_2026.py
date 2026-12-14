#!/usr/bin/env python3
"""Item text for villarreal_2026_phq9 and villarreal_2026_gad7: the official "Spanish for Peru" forms (phqscreeners.com).

The deposit (figshare 35214541) has bare column names, PHQ9_P1..P9 and GAD7_P1..P7, and does not say which Spanish
wording was used at its two Peruvian sites. The official Peruvian version ships, with the official English in
*_translated. Code Pk = the form's printed item k (paper_order); verify_villarreal_2026.py tests that order.
Other Peruvian wordings exist: the same author's GAD-7 validation (10.1186/s40359-024-01688-8, Table 1) prints one after
Soto-Balbuena et al., with the same seven items in the same order.
Rights: register row "PHQ and GAD screener family" (ship); the footer of both forms repeats the grant in Spanish.
Every string is asserted against the text of its PDF (mutool, whitespace removed), each stem preceded by its number.
Not shipped: the "Marque su respuesta" line and the PHQ-9 difficulty question.
Usage: make_itemtext_villarreal_2026.py OUTDIR
"""
import csv
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_itemtext_phq_gad_2026_11_08 import (  # noqa: E402
    BASE, COLS, EN_OPTS, GAD7_EN, GAD7_EN_INSTR, PHQ9_EN, PHQ9_EN_INSTR, pdf_text, requests)

OPTS = ["Para nada", "Varios días", "Más de la mitad de los días", "Casi todos los días"]
PHQ9_INSTR = ("En las últimas 2 semanas, ¿con qué frecuencia ha sentido molestia por cualquiera de los siguientes "
              "problemas?")
PHQ9 = [
    "Poco interés o placer en hacer las cosas",
    "Sentirse desanimado/a, deprimido/a o sin esperanzas",
    "Problemas para dormir o mantenerse dormido/a, o dormir demasiado",
    "Sentirse cansado/a o con poca energía",
    "Poco apetito o comer en exceso",
    "Sentirse mal acerca de sí mismo/a – o sentir que es un/una fracasado/a o que se ha fallado a sí mismo/a o a su "
    "familia",
    "Dificultad para concentrarse en las cosas, tales como leer el periódico o ver televisión",
    "¿Moverse o hablar tan despacio que otras personas lo pueden haber notarlo? O lo contrario – estar tan inquieto/a o "
    "intranquilo/a que se ha estado moviendo mucho más de lo normal",  # "haber notarlo" as printed
    "Pensamientos de que sería mejor estar muerto/a o que quisiera lastimarse de alguna forma",
]
GAD7_INSTR = "Durante las últimas 2 semanas, ¿con qué frecuencia ha sentido molestias por los siguientes problemas?"
GAD7 = [
    "Sentirse nervioso/a, ansioso/a, o con los nervios de punta",
    "No poder dejar de preocuparse o no poder controlar la preocupación",
    "Preocuparse demasiado por diferentes cosas",
    "Dificultad para relajarse",
    "Estar tan inquieto/a que es difícil permanecer sentado/a tranquilamente",
    "Molestarse o ponerse irritable fácilmente",
    "Sentir miedo como si algo terrible pudiera pasar",
]
FORMS = {
    "villarreal_2026_phq9": ("PHQ9_Spanish for Peru.pdf", "PHQ-9_English.pdf", "PHQ9_P", PHQ9_INSTR, PHQ9, PHQ9_EN_INSTR,
                             PHQ9_EN, "Patient Health Questionnaire-9 (PHQ-9), official Spanish version for Peru "
                             "(phqscreeners.com)"),
    "villarreal_2026_gad7": ("GAD7_Spanish for Peru.pdf", "GAD-7_English.pdf", "GAD7_P", GAD7_INSTR, GAD7, GAD7_EN_INSTR,
                             GAD7_EN, "Generalized Anxiety Disorder-7 (GAD-7), official Spanish version for Peru "
                             "(phqscreeners.com)"),
}


def form_text(name):
    r = requests.get(BASE + name.replace(" ", "%20"), timeout=120, headers={"User-Agent": "irw-batch/1.0 (research)"})
    r.raise_for_status()
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(r.content)
        f.flush()
        return pdf_text(f.name)


def squeeze(s):
    return re.sub(r"\s+", "", s)


def main():
    for table, (es_pdf, en_pdf, code, instr, items, instr_en, items_en, inst) in FORMS.items():
        es, en = form_text(es_pdf), form_text(en_pdf)
        for s in [instr, *OPTS]:
            assert squeeze(s) in es, (table, s)
        for k, (a, b) in enumerate(zip(items, items_en, strict=True), 1):
            assert f"{k}.{squeeze(a)}" in es and f"{k}.{squeeze(b)}" in en, (table, k)
        with open(Path(sys.argv[1]) / f"{table}__items.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, COLS, restval="NA", lineterminator="\n")
            w.writeheader()
            for k, (a, b) in enumerate(zip(items, items_en), 1):
                for v in range(4):
                    w.writerow(dict(table=table, section_id=f"{table}_1", item=f"{code}{k}", instrument=inst,
                                    language="Spanish", instructions=instr, instructions_translated=instr_en, item_text=a,
                                    item_text_translated=b, option_text=OPTS[v], option_text_translated=EN_OPTS[v],
                                    resp=v))
        print(table, len(items))


if __name__ == "__main__":
    main()
