"""openesm_ingest.bibtex_to_reference: titles with doubled braces ({{An}}) must
not be dropped (#3421). The two entries are openESM's own BibTeX for
0015_flueckiger and 0051_johannes; 0017_jang's tests biblatex's extended
name format (family=Sun, given=Tai, prefix=hui)."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from openesm_ingest import bibtex_fields, bibtex_name, bibtex_to_reference  # noqa: E402

FLUECKIGER = (
    "@article{flueckiger2014,\n"
    "  title = {How health behaviors relate to academic performance via affect: "
    "{{An}} intensive longitudinal study},\n"
    "  shorttitle = {How health behaviors relate to academic performance via affect},\n"
    "  author = {Flueckiger, Lavinia and Lieb, Roselind and Meyer, Andrea H. and Mata, Jutta},\n"
    "  date = {2014-10-29},\n"
    "  journaltitle = {PLOS ONE},\n"
    "  shortjournal = {PLOS ONE},\n"
    "  volume = {9},\n"
    "  number = {10},\n"
    "  pages = {e111080},\n"
    "  publisher = {Public Library of Science},\n"
    "  doi = {10.1371/journal.pone.0111080}\n"
    "}")

JOHANNES = (
    "@article{johannes2021,\n"
    "  title = {The relationship between online vigilance and affective well-being "
    "in everyday life: {{Combining}} smartphone logging with experience sampling},\n"
    "  shorttitle = {The relationship between online vigilance and affective "
    "well-being in everyday life},\n"
    "  author = {Johannes, Niklas and Meier, Adrian and Reinecke, Leonard and "
    "Ehlert, Saara and Setiawan, Dinda Nuranissa and Walasek, Nicole and "
    "Dienlin, Tobias and Buijzen, Moniek and Veling, Harm},\n"
    "  date = {2021-09-03},\n"
    "  journaltitle = {Media Psychology},\n"
    "  volume = {24},\n"
    "  number = {5},\n"
    "  pages = {581--605},\n"
    "  publisher = {Routledge},\n"
    "  issn = {1521-3269},\n"
    "  doi = {10.1080/15213269.2020.1768122}\n"
    "}")

JANG = (
    "@article{jang2024,\n"
    "  title = {A digital phenotyping dataset for impending panic symptoms: "
    "{{A}} prospective longitudinal study},\n"
    "  shorttitle = {A digital phenotyping dataset for impending panic symptoms},\n"
    "  author = {Jang, Sooyoung and family=Sun, given=Tai, prefix=hui, "
    "useprefix=false and Shin, Seunghyun and Lee, Heon-Jeong and Shin, Yu-Bin "
    "and Yeom, Ji Won and Park, Yu Rang and Cho, Chul-Hyun},\n"
    "  date = {2024-11-21},\n"
    "  journaltitle = {Scientific Data},\n"
    "  shortjournal = {Sci Data},\n"
    "  volume = {11},\n"
    "  number = {1},\n"
    "  pages = {1264},\n"
    "  publisher = {Nature Publishing Group},\n"
    "  doi = {10.1038/s41597-024-04147-6}\n"
    "}")


class TestBibtex(unittest.TestCase):
    def test_flueckiger_title_kept(self):
        self.assertEqual(
            bibtex_to_reference(FLUECKIGER),
            "Flueckiger, L., Lieb, R., Meyer, A. H., & Mata, J. (2014). How health "
            "behaviors relate to academic performance via affect: An intensive "
            "longitudinal study. PLOS ONE, 9(10), e111080.")

    def test_johannes_title_kept(self):
        self.assertEqual(
            bibtex_to_reference(JOHANNES),
            "Johannes, N., Meier, A., Reinecke, L., Ehlert, S., Setiawan, D. N., "
            "Walasek, N., Dienlin, T., Buijzen, M., & Veling, H. (2021). The "
            "relationship between online vigilance and affective well-being in "
            "everyday life: Combining smartphone logging with experience sampling. "
            "Media Psychology, 24(5), 581-605.")

    def test_jang_extended_name(self):
        # Crossref (10.1038/s41597-024-04147-6) has Sun, Tai hui
        self.assertEqual(
            bibtex_to_reference(JANG),
            "Jang, S., Sun, T. H., Shin, S., Lee, H. J., Shin, Y. B., Yeom, J. W., "
            "Park, Y. R., & Cho, C. H. (2024). A digital phenotyping dataset for "
            "impending panic symptoms: A prospective longitudinal study. "
            "Scientific Data, 11(1), 1264.")

    def test_extended_name_forms(self):
        self.assertEqual(bibtex_name("family=Sun, given=Tai, prefix=hui, useprefix=false"),
                         ("Sun", "Tai Hui"))
        self.assertEqual(bibtex_name("family=Halem, given=Sjoerd, prefix=van, useprefix=true"),
                         ("van Halem", "Sjoerd"))
        # 0063_van_woerkom: useprefix=false on a real particle; APA keeps it
        self.assertEqual(bibtex_name("family=Woerkom, given=Marianne, prefix=van, useprefix=false"),
                         ("van Woerkom", "Marianne"))
        self.assertEqual(bibtex_name("family=Berg, given=Anna, prefix=van der"),
                         ("van der Berg", "Anna"))
        self.assertEqual(bibtex_name("family=Siepe, given=Björn S."), ("Siepe", "Björn S."))
        self.assertEqual(bibtex_name("Mata, Jutta"), ("Mata", "Jutta"))

    def test_title_is_not_shorttitle(self):
        f = bibtex_fields(FLUECKIGER)
        self.assertIn("{{An}}", f["title"])
        self.assertNotEqual(f["title"], f["shorttitle"])

    def test_single_level_braces_unchanged(self):
        f = bibtex_fields("@article{x, title = {A {B} c}, year = {2020}}")
        self.assertEqual(f, {"title": "A {B} c", "year": "2020"})

    def test_empty(self):
        self.assertEqual(bibtex_fields(None), {})
        self.assertEqual(bibtex_fields("@article{x,\n  title = {unclosed"), {})


if __name__ == "__main__":
    unittest.main()
