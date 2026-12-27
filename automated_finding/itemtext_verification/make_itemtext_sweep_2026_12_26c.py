"""Item text for the third 2026-12-26 repository sweep: Portuguese and Indonesian deposits, plus one Spanish.

Run from automated_finding/ after the data scripts, with the source files in runs/raw/<key>/.
Usage: python3 itemtext_verification/make_itemtext_sweep_2026_12_26c.py

The administered wording is read from the column headings (or variable labels) of the deposit; a section name or item code
printed in front of a statement ("[PA]", "KP1:", "KEANDALAN") is cut off. The English lines below are IRW translations, one per item
in file order. A scale point is labelled only where the source labels it.
"""
import glob
import re

import pandas as pd

OUT = "itemtext_output"
COLS = ["table", "section_id", "item", "instrument", "language", "instructions", "section_prompt", "item_text", "correct_response",
        "option_text", "resp", "instructions_translated", "section_prompt_translated", "item_text_translated", "option_text_translated"]
DONE = []


def build(table, instrument, language, stems, english, options, options_en=None, instr=None, instr_en=None):
    """stems {item: text}; english: list in the same order, or None when the text itself is the English original."""
    r = pd.read_csv(f"irw_output/{table}.csv")
    assert set(r["item"]) == set(stems) and set(r["resp"]) <= set(options), table
    options = {v: lab for v, lab in options.items() if lab or v in set(r["resp"])}  # an unlabelled point nobody chose has no row
    assert all(isinstance(t, str) and t.strip() for t in stems.values()), table
    if english is not None:
        english = [e.strip() for e in english]
        assert len(english) == len(stems) and all(english), (table, len(english), len(stems))
    en = dict(zip(stems, english)) if english is not None else {}
    rows = [dict(table=table, section_id=f"{table}_1", item=i, instrument=instrument, language=language, instructions=instr,
                 item_text=re.sub(r"\s+", " ", t.replace("\u200b", "")).strip(), option_text=lab, resp=v, instructions_translated=instr_en,
                 item_text_translated=en.get(i), option_text_translated=(options_en or {}).get(v)) for i, t in stems.items() for v, lab in options.items()]
    pd.DataFrame(rows, columns=COLS).to_csv(f"{OUT}/{table}__items.csv", index=False)
    DONE.append(table)


def heads(key, part="", sheet=0):
    f = [q for q in glob.glob(f"runs/raw/{key}/*") if part in q]
    assert len(f) == 1, f
    d = pd.read_csv(f[0], nrows=2) if f[0].endswith(".csv") else pd.read_excel(f[0], sheet_name=sheet, nrows=2)
    return [re.sub(r"\s+", " ", str(c)).strip() for c in d.columns]


def lines(s):
    return [x for x in s.strip().split("\n")]


# ---- Indonesian questionnaires: table: (source key, file, first column, item prefix, instrument)
SPECS = {
    'maryani_2024_site_design': ('14249479', 'Data_Kuisioner_Research_FARIS.xlsx', 27, 'des', 'Design quality of a culinary information website, study-specific items'),
    'maryani_2024_site_brand_relationship': ('14249479', 'Data_Kuisioner_Research_FARIS.xlsx', 34, 'rel', 'Brand trust and relationship with a culinary information website, study-specific items'),
    'maryani_2024_site_brand_experience': ('14249479', 'Data_Kuisioner_Research_FARIS.xlsx', 40, 'exp', 'Brand experience (sense, feel, think, act, relate) with a culinary information website'),
    'wudarta_2024_word_of_mouth': ('12793983', 'Data_Kuesioner_Penelitian.xlsx', 6, 'wom', 'Perceived effect of word-of-mouth marketing, study-specific items'),
    'wudarta_2024_brand_awareness': ('12793983', 'Data_Kuesioner_Penelitian.xlsx', 10, 'ba', 'Perceived effect of brand awareness, study-specific items'),
    'wudarta_2024_social_media': ('12793983', 'Data_Kuesioner_Penelitian.xlsx', 14, 'sm', 'Views on social media marketing content, study-specific items'),
    'wudarta_2024_big_data': ('12793983', 'Data_Kuesioner_Penelitian.xlsx', 19, 'bd', 'Use of big data in marketing, study-specific items'),
    'wudarta_2024_purchase': ('12793983', 'Data_Kuesioner_Penelitian.xlsx', 23, 'pd', 'Perceived drivers of customer purchase decisions, study-specific items'),
    'syamdra_2025_ai_use': ('17835431', 'Hasil_kuesioner_paper_research.xlsx', 1, 'ai', 'Perceived quality of AI features in e-commerce, study-specific items'),
    'syamdra_2025_shop_satisfaction': ('17835431', 'Hasil_kuesioner_paper_research.xlsx', 10, 'sat', 'Satisfaction with an e-commerce platform, study-specific items'),
    'syamdra_2025_chatbot': ('17835431', 'Hasil_kuesioner_paper_research.xlsx', 15, 'cb', 'Perceived quality of e-commerce chatbots, study-specific items'),
    'syamdra_2025_shop_intention': ('17835431', 'Hasil_kuesioner_paper_research.xlsx', 21, 'int', 'Intention to keep using an e-commerce platform, study-specific items'),
    'syamdra_2025_digital_marketing': ('17835431', 'Hasil_kuesioner_paper_research.xlsx', 25, 'dm', 'Perceived quality of e-commerce digital marketing, study-specific items'),
    'syamdra_2025_shop_service': ('17835431', 'Hasil_kuesioner_paper_research.xlsx', 31, 'srv', 'Perceived e-commerce service quality, study-specific items'),
    'fitzadryl_2026_saving': ('20433745', 'an_Keuangan_sebagai_Variabel_Mediasi_dan_Literasi_Keuangan_sebagai_Variabel_Moderasi_Responses_.xlsx', 6, 'sav', 'Saving behaviour, study-specific items'),
    'fitzadryl_2026_spending': ('20433745', 'an_Keuangan_sebagai_Variabel_Mediasi_dan_Literasi_Keuangan_sebagai_Variabel_Moderasi_Responses_.xlsx', 12, 'spe', 'Expenditure management, study-specific items'),
    'fitzadryl_2026_investing': ('20433745', 'an_Keuangan_sebagai_Variabel_Mediasi_dan_Literasi_Keuangan_sebagai_Variabel_Moderasi_Responses_.xlsx', 18, 'inv', 'Investment behaviour, study-specific items'),
    'fitzadryl_2026_planning': ('20433745', 'an_Keuangan_sebagai_Variabel_Mediasi_dan_Literasi_Keuangan_sebagai_Variabel_Moderasi_Responses_.xlsx', 24, 'pla', 'Financial planning, study-specific items'),
    'fitzadryl_2026_fin_literacy': ('20433745', 'an_Keuangan_sebagai_Variabel_Mediasi_dan_Literasi_Keuangan_sebagai_Variabel_Moderasi_Responses_.xlsx', 30, 'lit', 'Self-rated financial literacy, study-specific items'),
    'fitzadryl_2026_fin_readiness': ('20433745', 'an_Keuangan_sebagai_Variabel_Mediasi_dan_Literasi_Keuangan_sebagai_Variabel_Moderasi_Responses_.xlsx', 36, 'rea', 'Financial readiness, study-specific items'),
    'marcel_2026_work_environment': ('20604417', 'Kuesioner_Penelitian_Responses_.xlsx', 4, 'we', 'Perceived work environment, study-specific items'),
    'marcel_2026_engagement': ('20604417', 'Kuesioner_Penelitian_Responses_.xlsx', 10, 'ee', 'Employee engagement, study-specific items'),
    'marcel_2026_performance': ('20604417', 'Kuesioner_Penelitian_Responses_.xlsx', 16, 'ep', 'Self-rated employee performance, study-specific items'),
    'rizal_2026_pay_security': ('21055002', '_KEAMANAN_PEMBAYARAN_DIGITAL_GOPAY_DAN_PENGARUHNYA_TERHADAP_MINAT_BELI_KONSUMEN_PADA_E-COMMERCE.xlsx', 6, 'sec', 'Perceived security of the GoPay payment app, study-specific items'),
    'rizal_2026_pay_intention': ('21055002', '_KEAMANAN_PEMBAYARAN_DIGITAL_GOPAY_DAN_PENGARUHNYA_TERHADAP_MINAT_BELI_KONSUMEN_PADA_E-COMMERCE.xlsx', 13, 'int', 'Intention to buy with the GoPay payment app, study-specific items'),
    'khairan_2026_ai_personalisation': ('23451379', 'RESEARCH_METHODOLOGY_RESPONSES.xlsx', 15, 'per', 'AI personalisation on an e-commerce platform, study-specific items'),
    'khairan_2026_ai_trust': ('23451379', 'RESEARCH_METHODOLOGY_RESPONSES.xlsx', 23, 'tru', 'Trust in AI on an e-commerce platform, study-specific items'),
    'khairan_2026_ai_satisfaction': ('23451379', 'RESEARCH_METHODOLOGY_RESPONSES.xlsx', 35, 'sat', 'Satisfaction with AI services on an e-commerce platform, study-specific items'),
    'larosa_2025_stream_accessibility': ('17376354', 'RM_1.xlsx', 5, 'PA', 'Accessibility of video streaming platforms, study-specific items'),
    'larosa_2025_stream_content': ('17376354', 'RM_1.xlsx', 9, 'CV', 'Content variety of video streaming platforms, study-specific items'),
    'larosa_2025_stream_social': ('17376354', 'RM_1.xlsx', 13, 'SM', 'Social media integration of video streaming platforms, study-specific items'),
    'larosa_2025_stream_engagement': ('17376354', 'RM_1.xlsx', 17, 'CE', 'Consumer engagement with video streaming platforms, study-specific items'),
    'larosa_2025_stream_value': ('17376354', 'RM_1.xlsx', 22, 'PV', 'Perceived value of video streaming platforms, study-specific items'),
    'larosa_2025_stream_viewing': ('17376354', 'RM_1.xlsx', 26, 'VB', 'Viewing behaviour on video streaming platforms, study-specific items'),
    'zulfi_2026_ai_dependence': ('23490655', 'h_Ketergantungan_Artificial_Intelligence_terhadap_Produktivitas_Kerja_Individu_Responses_FIX-11.xlsx', 15, 'dep', 'Dependence on artificial intelligence, study-specific items'),
    'zulfi_2026_digital_adaptation': ('23490655', 'h_Ketergantungan_Artificial_Intelligence_terhadap_Produktivitas_Kerja_Individu_Responses_FIX-11.xlsx', 21, 'ada', 'Digital adaptation ability, study-specific items'),
    'zulfi_2026_ai_productivity': ('23490655', 'h_Ketergantungan_Artificial_Intelligence_terhadap_Produktivitas_Kerja_Individu_Responses_FIX-11.xlsx', 26, 'pro', 'Individual productivity with AI, study-specific items'),
    'zulfi_2026_digital_literacy': ('23490655', 'h_Ketergantungan_Artificial_Intelligence_terhadap_Produktivitas_Kerja_Individu_Responses_FIX-11.xlsx', 32, 'lit', 'Digital literacy, study-specific items'),
    'zulfi_2026_ai_trust': ('23490655', 'h_Ketergantungan_Artificial_Intelligence_terhadap_Produktivitas_Kerja_Individu_Responses_FIX-11.xlsx', 37, 'tru', 'Trust in AI, study-specific items'),
    'athazu_2026_sme_ai_use': ('23491665', 'es_Bisnis_melalui_Pengambilan_Keputusan_Manajemen_pada_UMKM_Sektor_Ekonomi_Kreatif_2_Jawaban_1_.xlsx', 9, 'use', 'Use of AI in small businesses, study-specific items'),
    'athazu_2026_sme_ai_decisions': ('23491665', 'es_Bisnis_melalui_Pengambilan_Keputusan_Manajemen_pada_UMKM_Sektor_Ekonomi_Kreatif_2_Jawaban_1_.xlsx', 19, 'dec', 'AI support for management decisions, study-specific items'),
    'athazu_2026_sme_ai_efficiency': ('23491665', 'es_Bisnis_melalui_Pengambilan_Keputusan_Manajemen_pada_UMKM_Sektor_Ekonomi_Kreatif_2_Jawaban_1_.xlsx', 29, 'eff', 'Business process efficiency from AI, study-specific items'),
    'kinasih_2025_ai_recommendations': ('17096659', 'DATA_RESPONDEN.xlsx', 6, 'rec', 'Perceived quality of AI product recommendations on Instagram, study-specific items'),
    'kinasih_2025_ai_rec_satisfaction': ('17096659', 'DATA_RESPONDEN.xlsx', 16, 'sat', 'Satisfaction with AI product recommendations on Instagram, study-specific items'),
    'kinasih_2025_ai_rec_purchase': ('17096659', 'DATA_RESPONDEN.xlsx', 20, 'pur', 'Purchase decisions after AI product recommendations on Instagram, study-specific items'),
    'hatammimi_2023_product_innovation': ('T6PFGZ', 'Olah_Data_FIX.xlsx', 0, 'IP', 'Perceived product innovation of a food brand, study-specific items'),
    'hatammimi_2023_purchase_decision': ('T6PFGZ', 'Olah_Data_FIX.xlsx', 12, 'KP', 'Purchase decision for a food brand, study-specific items'),
}
CUT = re.compile(r"^(\[[A-Z]{2}\]|(KP|IP)\d+:|([A-Z]\. )?(Ketergantungan AI|Kemampuan Adaptasi Digital|Produktivitas Kerja Individu|Literasi Digital|Kepercayaan pada AI) \([A-Z]\d?\)|"
                 r"(RELEVANSI REKOMENDASI|PENYESUAIAN KONTEN|PEMAHAMAN PREFERENSI|PENGALAMAN INTERAKSI|KETEPATAN INFORMASI|KEANDALAN|KEAMANAN|TRANSPARANSI|KOMPETENSI|PRIVASI DATA|"
                 r"KEPUASAN LAYANAN|PENGALAMAN PENGGUNA|KINERJA PLATFORM|PEMENUHAN HARAPAN|NILAI YANG DIRASAKAN)(?= ))\s*")
EN = {}
EN["maryani_2024_site_design"] = """I feel that Wakuliner.com uses suitable images
I feel that Wakuliner.com uses a clear font
I feel that Wakuliner.com uses colours that suit the character of the company
I feel that Wakuliner.com has a design that suits the website's pages
I feel that Wakuliner.com has good website functions
I feel that Wakuliner.com has a structured and consistent layout of website components"""
EN["maryani_2024_site_brand_relationship"] = """I feel trust in using the Wakuliner.com website
I feel that I can rely on the Wakuliner.com website
I feel a personal relationship in using the Wakuliner.com website
I feel that I share values with the Wakuliner.com website
I feel free to use the Wakuliner.com website as I wish
I feel that there is quality communication on the Wakuliner.com website"""
EN["maryani_2024_site_brand_experience"] = """I have a Sense Experience (involving the five senses) when using the Wakuliner.com website
I have a Feel Experience (involving feelings and emotions) when using the Wakuliner.com website
I have a Think Experience (involving thought) when using the Wakuliner.com website
I have an Act Experience (involving action and interaction) when using the Wakuliner.com website
I have a Relate Experience (involving similarity in experience) when using the Wakuliner.com website"""
EN["wudarta_2024_word_of_mouth"] = """Consumers of your product/service can be influenced by word-of-mouth marketing from their friends or family
Word of mouth is a marketing strategy with a positive effect on the brand reputation of the product/service you sell
Potential consumers trust information about your product/service given through word of mouth
Overall, the word-of-mouth marketing strategy helps increase sales of your product/service"""
EN["wudarta_2024_brand_awareness"] = """If consumers already recognise the brand or product you sell, they will be more interested in buying
The popularity among consumers of the product you sell helps increase its sales
Your customers tend to know a lot about your product brand or company
Placing advertisements helps widen awareness of your product brand"""
EN["wudarta_2024_social_media"] = """Business social media content must be entertaining to attract the attention of more consumers
Business social media admins must actively interact with comments and reviews from customers
Business social media content must follow current trends to attract the attention of more consumers
Business social media content must be attractive and pleasant to look at in order to attract the attention of more consumers
Business social media must upload content in the form of images and videos to attract the attention of more consumers"""
EN["wudarta_2024_big_data"] = """Your company analyses large amounts of data, measured in terabytes or petabytes
Your company uses several different data sources to gain market insight
Your company analyses the data you collect quickly after receiving it
The data sources you collect are verified as accurate for use in your marketing research"""
EN["wudarta_2024_purchase"] = """Your company's brand reputation is one of the factors for your customers in buying your products
Setting up a product display when marketing products in retail stores helps attract attention
As a marketer, you always know all the information about the products you sell
Your company's marketing strategy helps customers make choices in buying products
Your customers often make repeat purchases after using your product"""
EN["syamdra_2025_ai_use"] = """I quite often use e-commerce applications such as Tokopedia, Shopee and Lazada to look for products I need
AI features help me find the products I need more quickly.
AI makes my shopping process in e-commerce more efficient.
I feel that my personal data are safe when I use AI features on e-commerce platforms.
AI features give recommendations that do not endanger the security of my transactions.
AI features are always available when I need them while shopping online.
AI responds to my needs whenever I use it.
I feel happy when using AI features on e-commerce platforms.
The use of AI makes my shopping experience more enjoyable."""
EN["syamdra_2025_shop_satisfaction"] = """This e-commerce platform makes the shopping process easy.
The design and navigation of the application/website make it easy for me to find products.
I am satisfied with the security of transactions on this platform.
The product information available is complete and helps my decision making.
I am satisfied with using this e-commerce platform (Tokopedia, Shopee & Lazada)"""
EN["syamdra_2025_chatbot"] = """The e-commerce chatbot feels trustworthy when giving information.
The chatbot gives honest and straightforward answers.
The way the chatbot communicates feels sincere and not contrived.
The chatbot gives answers in a way that is polite and in line with norms.
I trust the chatbot to give solutions or help related to my shopping.
The chatbot is able to meet my needs during the interaction."""
EN["syamdra_2025_shop_intention"] = """I am willing to keep using this e-commerce platform.
I am ready to use new features and technology provided by this platform.
I plan to shop on this e-commerce platform again in the future.
I am willing to recommend this e-commerce platform to other people."""
EN["syamdra_2025_digital_marketing"] = """Marketing content from e-commerce gives clear and useful information.
I believe that the information conveyed through e-commerce digital marketing is reliable.
E-commerce promotion information is easy to find on various digital platforms.
E-commerce digital marketing content makes me want to interact further (for example click, explore, open the application).
E-commerce digital marketing content feels attractive and entertaining.
E-commerce digital marketing content is not annoying or excessive."""
EN["syamdra_2025_shop_service"] = """E-commerce provides service as promised.
Customer service responds quickly to my questions or complaints.
I feel safe when making transactions on this e-commerce platform.
Customer service pays attention to my personal needs.
The look of the e-commerce application/website is tidy, attractive and easy to use."""
EN["fitzadryl_2026_saving"] = """I regularly set money aside at the start of the month/after receiving an allowance or salary
I save consistently every month without missing one
I have a clear savings target amount to reach every month
I keep my savings account separate from the account for daily spending
I use automation features (such as auto-debit) to help me save
I am very disciplined about not taking money from savings unless it is for an urgent need"""
EN["fitzadryl_2026_spending"] = """I regularly record every expense
I always make a spending budget at the start of the month (budgeting)
I can firmly tell apart the things I really need and the things I only want
I can resist the temptation of impulse buying when I see a discount
I strictly limit or avoid using debt/paylater features for consumptive shopping
I review my spending records at the end of the month to evaluate waste"""
EN["fitzadryl_2026_investing"] = """I currently already have an investment portfolio (such as mutual funds, shares, gold, etc.)
I regularly allocate part of my funds specifically to add to my investment capital
I always analyse the risks and potential returns of a product before starting to invest
I have a clear goal when investing (for example passive income or long-term investing)
I place my money in several different investment instruments to reduce risk (diversification)
I remain committed to keep investing even when market conditions are declining"""
EN["fitzadryl_2026_planning"] = """I have set financial targets that I must reach within the next 1-3 years
I have thought about and prepared a long-term financial plan (such as a pension fund or buying a house)
I have an emergency fund that is enough to support my living costs if I suddenly lose my income
I have insurance (life/health) as protection against sudden financial risks
I regularly evaluate whether my financial plan still fits current conditions
I set up special funds outside basic needs (such as funds for holidays, a wedding or further education)"""
EN["fitzadryl_2026_fin_literacy"] = """I understand well how to manage personal money effectively
I understand the concept of the time value of money and the effect of inflation
I know various types of banking products along with their costs and benefits
I understand the relationship between high risk and high return in finance
I understand the risk that loan interest or debt instalments pose to financial condition
I understand the importance of insurance protection in keeping financial stability"""
EN["fitzadryl_2026_fin_readiness"] = """I feel very ready to face unexpected emergency expenses without having to borrow
I feel calm, safe and not stressed when thinking about my current financial condition
I feel able to be financially independent without needing to rely on financial support from family/parents
I am fully confident that I can reach financial independence in the future
I am sure that the assets I am collecting now will be enough to support my life in old age/retirement
I feel free of financial pressure because I have no burdensome debt instalments"""
EN["marcel_2026_work_environment"] = """Does the work environment where you work feel comfortable?
Do the available work facilities help you complete your work?
Do you have good working relationships with your co-workers?
Does communication between employees at the workplace go well?
Does the company support the comfort of the work environment?
Does your superior pay attention to employees' needs at work?"""
EN["marcel_2026_engagement"] = """Do you have high enthusiasm for completing your work?
Do you stay energetic when facing a lot of work?
Do you feel proud to be part of this organisation?
Are you committed to giving the best results for the company?
Are you focused when completing your work?
Are you fully involved in every task you are given?"""
EN["marcel_2026_performance"] = """Do you produce work of good quality?
Do you work carefully in completing tasks?
Are you able to complete work according to target?
Are you able to work productively every day?
Do you complete work on time?
Are you able to meet the deadlines that have been set?
Are you able to cooperate well with co-workers?
Do you help co-workers when they have difficulties?
Do you comply with the work rules in force?
Do you carry out work according to company procedures?
Do you take the initiative to look for solutions to work problems?
Do you actively give ideas or suggestions at work?
Do you try to give the best service to customers?
Do you maintain a professional attitude in serving customers?"""
EN["rizal_2026_pay_security"] = """I believe that Gopay has advanced security features (such as PIN, OTP, or fingerprint/Face ID).
I feel that Gopay's data encryption system is able to protect my personal data and transaction history from leaks.
I choose to use Gopay on e-commerce platforms because the application has a good reputation for keeping users' funds safe.
I believe that the Gopay service provider will take full responsibility if a system error or failed transaction occurs.
I am sure that Gopay will not misuse the financial data or balance that I keep in the application.
I feel safe making transactions because I am sure that Gopay always monitors and prevents suspicious activity/fraud.
I do not feel worried or anxious that my balance will mysteriously disappear when using Gopay on e-commerce platforms."""
EN["rizal_2026_pay_intention"] = """I feel calm and comfortable when making payments using Gopay on e-commerce platforms.
The security guarantee makes me intend to always use Gopay as my main payment method on e-commerce platforms.
I will recommend using Gopay to other people because its transaction process is safe and trustworthy on e-commerce platforms."""
EN["khairan_2026_ai_personalisation"] = """AI gives product recommendations that fit my needs
AI recommendations fit my preferences and interests
The content shown by AI fits my activity history
AI adjusts promotions/offers based on my behaviour
AI is able to understand my preferences well
AI gives search results that fit my needs
Interaction with AI feels personal and easy
AI gives relevant and quick responses"""
EN["khairan_2026_ai_trust"] = """The information given by AI is accurate
The information given by AI is complete and fits the context
I believe that AI gives reliable information
AI gives consistent recommendations
I feel that my personal data are safe when using AI
AI protects my transaction information
The process and reasons for AI recommendations are explained clearly
I can understand how AI makes decisions
AI gives accurate and precise recommendations
AI is able to understand my needs well
I am sure that AI does not misuse my personal data
I am comfortable giving personal data to AI"""
EN["khairan_2026_ai_satisfaction"] = """Overall, I am satisfied with the AI service
The AI service meets my expectations
The experience of using AI on this platform is pleasant
AI makes the search and purchase process easier
The AI features on this platform work well
AI lets me meet my needs effectively
The AI service is in line with my hopes
AI gives more value than other platforms
I feel that the use of AI gives real benefits
I will keep using the AI service on this platform"""
EN["larosa_2025_stream_accessibility"] = """I easily understand the interface of video streaming platforms
I rarely experience lag when using video streaming platforms
I find it easy to search for any content on video streaming platforms
Video streaming platforms provide many display controls (for example playback control, subtitles and video settings)"""
EN["larosa_2025_stream_content"] = """Video streaming platforms provide a wide choice of content
The content offered on video streaming platforms has high production quality (video visuals)
The content on video streaming platforms is relevant to audiences in Indonesia like me
Video streaming platforms regularly add new content"""
EN["larosa_2025_stream_social"] = """I find it easy to share content from video streaming platforms to social media
Video streaming platforms have interaction features (for example comments or communities)
Video streaming platforms actively share campaigns on social media
Video streaming platforms use trend-based algorithms that match my interests"""
EN["larosa_2025_stream_engagement"] = """I feel enthusiastic when watching on video streaming platforms
I like to recommend the video streaming platform I use to other people
I prefer video streaming platforms to non-streaming media
I actively follow social media accounts or communities that discuss video streaming platforms
I am willing to rewatch content on video streaming platforms"""
EN["larosa_2025_stream_value"] = """The subscription cost of video streaming platforms is worth the benefits I receive
The features provided by video streaming platforms are worth the price paid
The time I spend using streaming services feels worthwhile
I am satisfied with my overall experience when using video streaming platforms"""
EN["larosa_2025_stream_viewing"] = """I often use video streaming platforms
I watch video streaming platforms for a fairly long average duration every day
I often binge-watch (watch a whole season in one sitting)
I prefer using video streaming platforms to other media
I often give reviews (for example comments or sharing experiences) after watching on video streaming platforms"""
EN["zulfi_2026_ai_dependence"] = """I often use AI to complete daily tasks.
I prefer using AI to searching for information manually.
I rely on AI in making important decisions.
I tend to trust the results given by AI without much verification.
I find it difficult to complete work if I do not use AI.
The use of AI has become a routine part of the way I work."""
EN["zulfi_2026_digital_adaptation"] = """I can quickly learn new AI technology or applications.
I have the basic technical skills to operate various digital tools.
I am able to adjust the way I work when technology changes.
I am open to changes and developments in digital technology
I recover quickly when facing failures of new technology"""
EN["zulfi_2026_ai_productivity"] = """The use of AI helps me complete tasks faster.
The results of my work have been of better quality since I started using AI.
I am able to produce more output with the help of AI.
The use of AI helps me reach work targets better.
The decisions I make are more accurate with the help of AI.
My performance has stayed consistent since I started using AI regularly."""
EN["zulfi_2026_digital_literacy"] = """I understand how the AI technology I use works and its limits.
I am able to evaluate the truth of information given by AI.
I am aware of risks such as bias or data security in the use of AI.
I am able to use various digital platforms or tools other than AI.
I understand the ethics of using AI technology."""
EN["zulfi_2026_ai_trust"] = """I am sure that the results given by AI are quite accurate.
I am sure that the performance of the AI I use is consistent over time.
I understand the purpose behind the recommendations given by AI.
I feel comfortable depending on AI in my work.
I am willing to follow the recommendations given by AI.
I believe that AI can help reduce the risk of errors in completing my tasks or work."""
EN["athazu_2026_sme_ai_use"] = """My small business actively uses Artificial Intelligence (AI) technology to help business activities.
AI has become part of the routine business activities of my small business.
My small business uses AI to help complete work that was previously done manually.
My small business uses AI to analyse information related to business activities.
My small business uses AI to help understand customers' needs and preferences.
My small business uses AI to support marketing and promotion of products or services.
My small business uses AI to generate new ideas for developing products or services.
My small business uses AI to help create creative content, such as designs, writing, photos or videos.
My small business uses AI to help identify opportunities for business development.
The use of AI has been adjusted to the needs of my small business's activities."""
EN["athazu_2026_sme_ai_decisions"] = """AI helps me obtain information that is useful for making business decisions.
AI helps me consider several alternatives before settling on a business decision.
AI helps me make business decisions in a shorter time.
The information produced by AI helps me make business decisions more accurately.
AI helps me identify problems that need to be handled in business activities.
AI helps me estimate customers' needs based on the available information.
AI helps me analyse market trends to determine business strategy.
AI helps me set priorities for the activities that need to be done in the business.
AI helps me reduce uncertainty when facing business problems.
AI helps me evaluate information before setting management decisions."""
EN["athazu_2026_sme_ai_efficiency"] = """The use of AI helps my small business complete business work faster.
The use of AI helps reduce the time needed to complete routine tasks.
The use of AI helps increase productivity in the operations of my small business.
The use of AI helps reduce costs in carrying out business activities.
The use of AI helps reduce errors in completing business work.
The use of AI helps reduce the burden of administrative work in the business.
The use of AI helps my small business use available resources more efficiently.
The use of AI helps speed up service to customers.
The use of AI helps my small business complete more work with the available resources.
Overall, the use of AI improves the efficiency of my small business's processes."""
EN["kinasih_2025_ai_recommendations"] = """AI recommendations show products that I often search for.
The products recommended by AI are relevant to my needs.
Product recommendations from AI on Instagram are easy for me to access.
The information in the recommendations is easy to understand.
AI adjusts recommendations to my shopping history.
AI adjusts recommendations to my shopping patterns.
I can trust the information given by AI.
AI gives recommendations consistently.
I feel safe when using AI recommendations.
I am sure that AI does not misuse my personal data."""
EN["kinasih_2025_ai_rec_satisfaction"] = """AI recommendations improve the quality of my shopping experience.
AI recommendations make it easy for me to find products.
AI recommendations make my shopping experience more enjoyable.
I am satisfied with product purchases in e-commerce after seeing AI recommendations on Instagram."""
EN["kinasih_2025_ai_rec_purchase"] = """I am interested in buying products recommended by AI.
AI recommendations influence my considerations in buying products.
AI recommendations encourage me to visit e-commerce platforms.
I have bought products in e-commerce based on AI recommendations on Instagram.
AI recommendations influence my decisions when shopping in e-commerce."""
EN["hatammimi_2023_product_innovation"] = """The menu at Miemie Brownie consists of products never made by other companies
The menu at Miemie Brownie has distinctive features that differ from other companies
Miemie Brownie makes new product variants
Miemie Brownie provides a range of new product choices for consumers
Miemie Brownie adds variations to existing product lines
Miemie Brownie provides a variety of choices in every existing product line
Miemie Brownie makes existing products better
Miemie Brownie fixes the shortcomings of products that are not yet good
Miemie Brownie renames launched products to make them easier to recognise
Miemie Brownie replaces products that do not suit the target market
Miemie Brownie cuts costs in order to offer competitive prices
Miemie Brownie still provides quality products even at competitive prices"""
EN["hatammimi_2023_purchase_decision"] = """I buy Miemie Brownie products because of the variety of products offered
I buy Miemie Brownie products because of the advantages of the products
I buy Miemie Brownie products because of Miemie Brownie's brand image
I buy Miemie Brownie products because of the popularity of the Miemie Brownie brand
I buy Miemie Brownie products because the place is easy to reach
I buy Miemie Brownie products because the place is comfortable
I buy Miemie Brownie products because they can be ordered online through food delivery services
I buy Miemie Brownie products because they can be ordered online through marketplaces
I buy Miemie Brownie products because Miemie Brownie outlets have long opening hours
I buy Miemie Brownie products because they offer product packages for certain occasions
I buy Miemie Brownie products as a snack
I buy Miemie Brownie products as a souvenir gift
I buy more than one Miemie Brownie product
I buy Miemie Brownie products because they make payment methods easy
I buy Miemie Brownie products because they accept cash payment
I buy Miemie Brownie products because they accept non-cash payment"""
assert set(EN) == set(SPECS)
for t, (key, name, a, p, con) in SPECS.items():
    h = heads(key, name)
    d = pd.read_csv(f"irw_output/{t}.csv")
    items = sorted(d["item"].unique(), key=lambda s: int(re.search(r"\d+$", s)[0]))
    assert all(i.startswith(p) for i in items), t
    build(t, con, "Indonesian", {i: CUT.sub("", h[a + int(i[len(p):]) - 1]) for i in items}, lines(EN[t]), {v: None for v in range(1, 5 if t.startswith("larosa") else 6)})


# ---- Portuguese: cultural practices surveys, one stem per block and one row per item
G = {"Viajar": "Travelling", "Ficar com a família": "Being with family", "Cuidar de si mesma(o)": "Taking care of oneself", "Descansar ou não fazer nada": "Resting or doing nothing",
     "Praticar esportes ou exercícios": "Doing sports or exercise", "Atividades religiosas": "Religious activities", "Trabalhar": "Working", "Encontrar parentes ou amigos": "Meeting relatives or friends",
     "Assistir TV": "Watching TV", "Estudar ou ler": "Studying or reading", "Ficar com cônjuge ou namorada(o)": "Being with spouse, girlfriend or boyfriend", "Navegar na internet": "Browsing the internet",
     "Cuidar de dependentes": "Taking care of dependants", "Ir a eventos culturais": "Going to cultural events", "Cozinhar": "Cooking", "Cuidar de animais domésticos e plantas": "Taking care of pets and plants",
     "Ir a eventos esportivos": "Going to sports events", "Fazer serviços domésticos ou arrumar a casa": "Doing housework or tidying the house", "Produzir arte ou cultura": "Producing art or culture",
     "Jogar videogame/jogos eletrônicos": "Playing video games/electronic games", "Sugestão de amigos, parentes e colegas": "Suggestions from friends, relatives and colleagues", "Divulgação na mídia": "Media coverage",
     "Internet": "Internet", "Carros de som": "Loudspeaker cars", "Panfletos, folhetos e cartazes": "Pamphlets, leaflets and posters", "Outdoor e faixas nas ruas": "Billboards and banners in the streets",
     "Indicação de faculdade ou professor(a)": "Recommendation from the university or a teacher", "Crítica especializada": "Specialised criticism", "Romance ou ficção": "Novels or fiction",
     "Temas religiosos ou de espiritualidade": "Religious or spiritual topics", "Suspense ou mistério": "Suspense or mystery", "Literatura identitária (feminina, negra, LGBT+ etc.)": "Identity literature (women's, Black, LGBT+ etc.)",
     "Biografias": "Biographies", "Autoajuda": "Self-help", "Best Sellers": "Best sellers", "Poesia ou poemas": "Poetry or poems", "Contos, crônicas e histórias curtas": "Tales, chronicles and short stories",
     "Ficção científica": "Science fiction", "Terror": "Horror", "Clássicos da literatura": "Literary classics", "Novelas": "Soap operas", "Artes": "Arts", "Artesanato ou arte popular": "Handicraft or folk art",
     "Antiguidades": "Antiques", "Fotografia": "Photography", "Agropecuária": "Farming and livestock", "História em quadrinhos": "Comics", "Pintura": "Painting", "Livros": "Books", "Esculturas": "Sculptures", "Automotivas": "Motor vehicles",
     "Sertaneja": "Sertaneja (Brazilian country)", "MPB": "MPB (Brazilian popular music)", "Forró": "Forró", "Gospel/evangélica": "Gospel/evangelical", "Gospel/religiosa": "Gospel/religious", "Pagode": "Pagode", "Samba": "Samba",
     "Funk": "Funk (Brazilian)", "Rock": "Rock", "Clássica": "Classical", "Eletrônica": "Electronic", "Rap": "Rap", "Rap/Hip Hop": "Rap/Hip hop", "Brega": "Brega", "Reggae": "Reggae", "Romântica": "Romantic", "Jazz/Blues": "Jazz/Blues",
     "Country": "Country", "Instrumental": "Instrumental", "Ópera": "Opera", "Pop": "Pop", "Axé": "Axé", "K-pop": "K-pop", "Indie": "Indie", "Aventura ou ação": "Adventure or action", "Ação ou aventura": "Action or adventure",
     "Comédia": "Comedy", "Romance": "Romance", "Suspense": "Suspense", "SUSPense": "Suspense", "Super herói": "Superhero", "Super-herói": "Superhero", "Policial": "Police/detective", "Drama": "Drama", "Religioso": "Religious",
     "Comédia romântica": "Romantic comedy", "Animação ou desenho": "Animation or cartoon", "Guerra": "War", "Documentário": "Documentary", "Infantil": "Children's", "Infantil/desenho/animação": "Children's/cartoon/animation", "Faroeste": "Western",
     "Histórico": "Historical", "Musical": "Musical", "Temática social": "Social issues", "Horror/terror": "Horror/terror", "Filmes": "Films", "Jornais de notícias": "News programmes",
     "Programas de esportes/transmissões esportivas": "Sports programmes/broadcasts", "Programas documentais": "Documentary programmes", "Desenho animado": "Cartoons", "Programas de auditório": "Variety shows with a studio audience",
     "Programas religiosos": "Religious programmes", "Séries": "Series", "Programas humorísticos": "Comedy programmes", "Programas musicais": "Music programmes", "Programas de entrevistas": "Interview programmes",
     "Minisséries nacionais": "Brazilian miniseries", "Programas culinários": "Cooking programmes", "Programas infantis": "Children's programmes", "Reality shows": "Reality shows", "Programas sobre ciências": "Science programmes",
     "Talk shows": "Talk shows", "Adolescente": "Teen", "Crime": "Crime", "Documental": "Documentary", "Esporte": "Sport", "Épico": "Epic", "Familiar": "Family", "Fantasia": "Fantasy", "Histórica": "Historical", "Médica": "Medical",
     "Ir ao cinema": "Going to the cinema", "Ir a museus e exposições": "Going to museums and exhibitions", "Ir ao teatro": "Going to the theatre", "Ir a concertos de música clássica": "Going to classical music concerts",
     "Ir a shows de música ou apresentações musicais": "Going to music shows or performances", "Ir a espetáculo de dança": "Going to dance performances", "Ir a saraus de poesia": "Going to poetry evenings",
     "Ler livros por razões não profissionais ou de estudo": "Reading books for reasons other than work or study", "Viajar para o exterior": "Travelling abroad", "Ir a casa de amigos e/ou familiares": "Going to the home of friends and/or family",
     "Sair pra comer": "Going out to eat", "Ir a festas, baladas e/ou casas noturnas": "Going to parties, clubs and/or nightclubs", "Ir a bares": "Going to bars", "Sair para dançar e/ou cantar": "Going out to dance and/or sing",
     "Ir a shopping": "Going to a shopping centre", "Frequentar estádio de futebol": "Going to football stadiums", "Ir a parque/clube": "Going to a park/club", "Brincar com animais de estimação": "Playing with pets",
     "Fazer passeios ecológicos, como trilhas e ir a cachoeira": "Going on nature outings, such as trails and waterfalls"}
for n in ("Instagram", "Facebook", "Twitter", "Snapchat", "LinkedIn", "Reddit", "Pinterest", "Skoob", "Filmow", "Letterboxd"):
    G[n] = n
like = ({1: "menos gosto", 2: None, 3: None, 4: None, 5: "mais gosto"}, {1: "like least", 5: "like most"})


def rows(table, instrument, h, at, p, options, options_en, q_en):
    q = {x.split("[")[0].strip() for x in (h[i] for i in at)}
    assert len(q) == 1, q
    s = {f"{p}{k}": re.search(r"\[(.*)\]$", h[i])[1].strip() for k, i in enumerate(at, 1)}
    build(table, instrument, "Portuguese", s, [G[x] for x in s.values()], options, options_en, instr=q.pop(), instr_en=q_en)


h = heads("fn5xfv")
name = "Survey of cultural practices and audiovisual consumption at Unicamp"
for t, a, b, p, opt, q in [
    ("leisure_activities", 39, 58, "act", ({1: "Não faço", 2: "Faço pouco", 3: "Faço às vezes", 4: "Faço com frequência"}, {1: "I do not do it", 2: "I do it a little", 3: "I do it sometimes", 4: "I do it often"}), "What do you usually do most often in your free time?"),
    ("culture_info_sources", 69, 76, "src", ({1: "Não uso este meio para me informar", 2: "Uso pouco", 3: "Uso às vezes", 4: "Uso com frequência"}, {1: "I do not use this means to get information", 2: "I use it a little", 3: "I use it sometimes", 4: "I use it often"}),
     "How do you get information about the cultural activities you want to do?"),
    ("desired_activities", 77, 96, "des", ({1: "Não desejo realizar esta atividade", 2: "Tenho pouco interesse em realizar esta atividade", 3: "Tenho interesse em realizar esta atividade", 4: "Tenho muito interesse em realizar esta atividade"},
                                           {1: "I do not wish to do this activity", 2: "I have little interest in doing this activity", 3: "I am interested in doing this activity", 4: "I am very interested in doing this activity"}),
     "Which of the following activities would you like to do in your free time if you did not have to worry about time, money or anyone's permission?"),
    ("reading_tastes", 111, 123, "read", like, "What kinds of reading do you like most?"), ("exhibition_tastes", 124, 133, "exh", like, "What kinds of exhibition do you like to visit most?"),
    ("music_tastes", 134, 154, "mus", like, "Which music genres do you like most?"),
    ("social_media_use", 155, 164, "soc", ({1: "Não tenho/não uso", 2: "Uso pouco", 3: "Uso às vezes", 4: "Uso frequentemente"}, {1: "I do not have it/do not use it", 2: "I use it a little", 3: "I use it sometimes", 4: "I use it frequently"}), "How often do you use the following social networks"),
    ("film_tastes", 169, 187, "film", like, "Which film genres do you like most?"), ("tv_tastes", 212, 230, "tv", like, "Which television programmes do you like most?"), ("series_tastes", 235, 254, "ser", like, "Which series genres do you like most?")]:
    if t == "reading_tastes":
        G["Novelas"] = "Novellas"
    if t == "tv_tastes":
        G["Novelas"] = "Soap operas"
    rows(f"vieira_2025_{t}", name, h, list(range(a, b + 1)), p, *opt, q)

h = heads("70xuns")
name = "Survey of cultural practices of university members during the quarantine"
love = ({1: "odeio", 2: None, 3: None, 4: None, 5: "adoro"}, {1: "hate", 5: "love"})
for t, at, p, opt, q in [
    ("film_tastes", list(range(92, 110)), "film", love, 'Considering "I do not know it" and the scale from 1 to 5, where 1 is "hate" and 5 is "love", indicate your taste for the types of film below:'),
    ("music_tastes", list(range(110, 130)), "mus", love, 'Considering "I do not know it" and the scale from 1 to 5, where 1 is "hate" and 5 is "love", indicate your taste for the types of music below:'),
    ("activity_interest", list(range(131, 139)) + list(range(436, 442)) + list(range(461, 467)), "act", ({1: "nenhum interesse", 2: None, 3: None, 4: None, 5: "muito interesse"}, {1: "no interest", 5: "a lot of interest"}),
     'Considering the scale from 1 to 5, where 1 is "no interest" and 5 is "a lot of interest", indicate the degree of interest you had in the activities below before the quarantine:')]:
    rows(f"nicolaunetto_2022_{t}", name, h, at, p, *opt, q)

h = heads("ldotvu", sheet="1")
EN_SNACK = """ate fresh fruit (do not count fruit juice)
ate fruit compotes, fruit purée, fruit in syrup or candied fruit
ate dried fruit (e.g. raisins, dried apple, etc.)
ate vegetables (e.g. cucumber, carrot, broccoli, etc.)
ate cheese (e.g. minas cheese, ricotta, mozzarella, etc.)
ate preserved foods (e.g. olives, pickles, canned tuna and sardines, etc.)
ate meat products (e.g. frankfurters, nuggets, hamburgers, sausage, etc.) and cold cuts (e.g. ham, mortadella, salami, turkey breast, etc.)
ate nuts (e.g. peanuts, cashews, almonds, etc.)
ate breakfast cereals
ate fried foods (foods immersed in oil or fat, for example: pastel, coxinha, French fries, nuggets, etc.)
ate biscuits or filled cookies (count savoury and sweet)
ate packaged corn or potato snacks
ate industrially made cakes and bakery products (muffins, cookies, breads, etc.)
ate home-made cakes and bakery products (muffins, cookies, breads, etc.)
ate industrially made savoury snacks (e.g. cheese bread, filled pastries, pies, pizza, etc.)
ate home-made savoury snacks (e.g. cheese bread, filled pastries, pies, pizza, etc.)
ate sweets in general (chocolates, bonbons, ice cream, candies, lollipops, etc.)
drank soft drinks or artificial juices (powdered or in cartons)
had UHT milk drinks (chocolate milk in cartons) and industrially made yoghurts
drank natural fruit juice/pulp or coconut water"""
build("rodrigues_2026_child_snacks", "Questionnaire on children's school snacks, Campinas", "Portuguese", {f"snack{i - 16}": re.search(r"\[(.*)\]$", h[i])[1] for i in range(17, 37)}, lines(EN_SNACK),
      {v: None for v in range(6)}, instr=h[17].split("[")[0].strip(), instr_en="Considering the school snacks the child ate in the last week (5 school days), on how many days did he or she")

h = heads("wlaoe0")
TECH = ["computer or notebook with internet access", "mobile devices such as tablets and mobile phones", "projectors and interactive whiteboards", "educational support software (such as GeoGebra, PhotoMath and Khan Academy, among others)",
        "video lessons (online or recorded)", "virtual learning environment (VLE)", "social media (YouTube, Instagram, Facebook, TikTok, others)", "digital communication tools such as e-mail and WhatsApp", "cloud sharing and storage",
        "artificial intelligence (AI) resource, such as ChatGPT or other AI software", "gamification (digital technology that uses games in teaching)"]
EN_CAL = """In general, I believe that Digital Information and Communication Technologies (DICT) help me in the teaching and learning process of Calculus I at EsPCEx
I believe that I find it easy to study and learn Calculus I
I believe that I have confidence in my abilities to carry out tasks and overcome challenges in the Calculus I course
I believe that, by seeing classmates succeed, I increase my own belief that I am also capable of succeeding in the Calculus 1 course at EsPCEx
I believe that when I receive verbal or social encouragement from other people (students or teachers) I strengthen the belief in my own ability in the Calculus 1 course at EsPCEx
I believe that emotional and physical states such as stress, anxiety or fatigue can reduce my confidence, while positive emotional and physical states can increase it, in relation to learning in the Calculus 1 course at EsPCEx
I believe that I am motivated to study Calculus I at EsPCEx
I believe that Digital Information and Communication Technologies (DICT) increase my motivation to study Calculus I at EsPCEx"""
EN_TDIC = lines("""I am familiar with and know what Digital Information and Communication Technologies (DICT) are
Digital Information and Communication Technologies (DICT), in the educational context, can be understood as a set of digital tools, devices and platforms that make it easier to collect, process, share and transmit information, promoting interaction and collaboration in the teaching and learning process. They range from educational software, learning applications, tablets, computers and online platforms to the use of the internet and mobile devices. In this context: in general, I had already used DICT before entering EsPCEx
I believe that Digital Information and Communication Technologies (DICT) helped me a lot in studying beforehand and in entering EsPCEx
In general, I had easy access to Digital Information and Communication Technologies (DICT) before entering EsPCEx
In general, I found it easy to study and learn mathematics before entering EsPCEx
In general, I have guaranteed access to Digital Information and Communication Technologies (DICT) thanks to the infrastructure and support at EsPCEx (such as a library and computer laboratories, notebook loans, internet access in the school areas, among others)""")
for i in range(33):
    assert h[15 + i].startswith(("Conheço", "Sei utilizar", "Utilizo com")[i % 3])
EN_TDIC += [f'{v} the following DICT: "{t}"' for t in TECH for v in ("I am familiar with", "I know how to use", "I often use")]
agree = {1: "Discordo totalmente", 2: "Discordo", 3: "Não concordo, nem discordo", 4: "Concordo", 5: "Concordo totalmente"}
agree_en = {1: "Strongly disagree", 2: "Disagree", 3: "Neither agree nor disagree", 4: "Agree", 5: "Strongly agree"}
name = "Questionnaire on digital technologies and learning Calculus I, EsPCEx"
build("silva_2026_digital_technology", name, "Portuguese", {f"tdic{i - 8}": h[i] for i in range(9, 48)}, EN_TDIC, agree, agree_en)
build("silva_2026_calculus_efficacy", name, "Portuguese", {f"calc{i - 47}": h[i] for i in range(48, 56)}, lines(EN_CAL), agree, agree_en)

h = heads("agj2x6")
COURSE = "could be an elective course for master's/doctoral programmes at Unicamp."
GOAL = "In my view, the goals of open science at Unicamp should be/include: "
AG = {("open_science", 4, "os"): f"""In my view, it is very important to develop/improve practices related to open science at Unicamp.
In my opinion, it is important to develop an open science policy at Unicamp.
{GOAL}a) Making scientific knowledge (data and scientific publications) freely available to everyone.
b) Making the process of knowledge creation more efficient and goal-oriented.
c) Making science accessible (research process) and understandable (research result) for citizens (the general public).
d) Developing an alternative metric system for scientific impact (for example altmetrics; peer review; citation, impact factors).
e) Creating platforms, tools and services openly available to scientists (for example web pages, wikis, etc.).""",
      ("open_access", 13, "oa"): f"""I know how to make my publications Open Access.
I know how article processing charges (APC) can be covered.
I know Unicamp's open access policy.
I know the rights and licences for publishing an article or book.
I know Unicamp's institutional repository. (https://repositorio.unicamp.br)
I usually publish my articles as preprints. (A preprint is the version of your article before it is submitted to a journal for peer review)
I usually publish my articles in open access journals.
I usually make my articles and academic books/book chapters available in Unicamp's institutional repository.
I am satisfied with the university's support services for Open Access.
In my view, all scientific publications should be openly available (Open Access).
In my view, the topic and practices related to Open Access {COURSE}""",
      ("open_data", 25, "od"): f"""I know how to make my research data openly available.
I know the General Personal Data Protection Law (Law no. 13.709/2018).
I know Unicamp's Guidelines for research data management.
I know Unicamp's institutional repository for open research data.
I usually make my research data openly available.
I usually make my data available in Unicamp's institutional open research data repository.
I usually make my data available in other open research data repositories.
I am satisfied with the support services for research data management at the university.
In my opinion, all research data should be made openly available.
In my view, the topic and practices related to research data management {COURSE}""",
      ("citizen_science", 36, "cs"): f"""I know how to conduct research practices involving citizen science.
I am used to developing my research with the voluntary contribution of non-scientists.
I am satisfied with the support services for citizen science at the university.
In my opinion, citizen science is a very good way for researchers and citizens (non-scientists) to learn and produce knowledge at the same time.
In my view, the voluntary contribution of non-scientists is very important in my research area.
In my opinion, the topic and practices related to citizen science {COURSE}""",
      ("open_education", 43, "oe"): f"""I know how to make my educational resources openly available.
I usually make my educational resources openly available.
I am satisfied with the support services for open education at the university.
In my opinion, having openly available materials allows students anywhere in the world to access class materials at any time and repeatedly.
In my view, open educational practices can bring scientific knowledge closer to society.
In my opinion, the topic and practices related to open education {COURSE}""",
      ("research_metrics", 50, "rm"): f"""I know what metrics for research evaluation are.
I usually share information about my research on blogs and social media.
I am used to being evaluated by means of metrics for research evaluation.
In my view, it is important to broaden the research evaluation system by including elements of open science (open access, open data, interactions on social networks, citation in public policies, etc.)
In my opinion, the topic and practices related to the evaluation of research metrics {COURSE}""",
      ("open_science_rewards", 56, "rw"): """In my opinion, open science places additional demands on the researcher.
In my opinion, making scientific knowledge open should be seen as an integral part of academic activity.
In my opinion, the dimensions of open science should be included in the career structures of universities as an explicit element in policies for recruitment, performance evaluation and career progression.
I am satisfied with the support services for the system of recognition and rewards available at the university."""}
for (t, a, p), en in AG.items():
    s = {f"{p}{k + 1}": re.sub(r"^\d+\. ", "", h[a + k]) for k in range(len(lines(en)))}
    build(f"arruda_2025_{t}", "Questionnaire on open science at Unicamp", "Portuguese", s, lines(en), {v: None for v in range(1, 6)})

# library service: headings of the 2021 file; the other years ask for the same seven ratings
x = pd.read_excel([f for f in glob.glob("runs/raw/minho/*") if "/8110" in f][0], sheet_name="DADOS GERAIS 2021", header=None, nrows=1).iloc[0]
s = {f"q{k}": re.search(r"\[(.*)\]", str(x[3 + k]))[1] for k in range(1, 8)}
build("uminho_2013_library_service", "Library service quality questionnaire, University of Minho", "Portuguese", s,
      ["Quality of the service", "Friendliness", "Politeness", "Clarity", "Efficiency", "Speed", "Availability"], {v: None for v in range(1, 11)}, instr=str(x[5]).split("[")[0].replace("\xa0", " ").strip(),
      instr_en="Taking into account the aspects listed below, how do you rate the quality of the service you were given in the library where you were served?")

# inclusion of foreign pupils: SPSS variable and value labels
import pyreadstat  # noqa: E402
_, m = pyreadstat.read_sav("runs/raw/17701075/AquiMeEncontro_dataset.sav", metadataonly=True)
F = "foreign children and students"
EN_MOU = lines(f"""In the governing bodies of this school/school group, aspects related to the integration of {F} have been discussed frequently.
The management of this school/school group coordinates its policies for integrating {F} with other school(s)/school group(s).
The management of this school/school group coordinates its policies for integrating {F} with other organisation(s).
This school created a new structure that serves to support, monitor and facilitate the integration of {F}.
The school/school group has provided enough training (or requested it from the training centre) to better develop the processes for integrating {F}.
The integration of {F} is one of the objects of analysis that the school has been monitoring in its internal evaluation.
The student association of this school/school group is an active participant in identifying and solving problem cases related to the integration of {F}.
The governing bodies of the student association of this school/school group include foreign students.
The governing bodies of the parents' association of this school/school group include parents/guardians of {F}.
The parents' association of this school/school group is an active participant in identifying and solving problem cases related to the integration of {F}.
The parents' association of this school/school group promotes actions and activities for better integration of {F}.
Most teachers in this school/school group are aware of the issues facing {F}.
Most teachers in this school/school group are prepared to welcome and support {F}.
Most teachers differentiate their lessons to better include {F}.
Most non-teaching staff in this school/school group are aware of the integration of {F}.
Most non-teaching staff in this school/school group act in a way that includes {F}.
Most {F} in this school/school group tend to gather (at breaks and in other school spaces) according to their countries of origin.
Most {F} in this school/school group tend to speak to each other in their own languages.
The practices the school has promoted for the integration of {F} have a pedagogical and didactic character, oriented towards school success.
The practices the school has promoted for the integration of {F} have a socio-economic character.
The practices the school has promoted for the integration of {F} have a social and emotional character.
The practices the school has promoted for the integration of {F} have a sociocultural character.
Most of the practices the school/school group has promoted for the integration of {F} rely on external partnerships and support.
In this school/school group there are cases of bullying involving {F} with significant incidence.
In this school/school group there are cases of indiscipline involving {F} with significant incidence.
The school psychology and guidance services have had an increase in activity and requests as a result of the integration of {F}.
The canteen menu now often includes products and recipes typical of the countries that {F} come from.
Cultural associations, the local authority and other institutions have asked the school to collaborate in activities and events that contribute to the integration of {F} and their families.
This school/school group is open to curricular changes proposed by {F} that arise from the cultural (and religious) matters of those students (e.g. Ramadan, Chinese calendar, etc.).
In this school/school group, digital technologies are an indispensable pedagogical tool for the integration of {F}.""")
s = {f"Q10.{i}": m.column_names_to_labels[f"Q10.{i}"] for i in range(1, 31)}
assert all(t.strip().startswith(f"{k[4:]}.") for k, t in s.items())
lab = m.variable_value_labels["Q10.1"]
build("mouraz_2025_school_inclusion", "Questionnaire on the integration of foreign pupils in Portuguese schools (Aqui Me Encontro)", "Portuguese", {k: re.sub(r"^\s*\d+\.\s*", "", t) for k, t in s.items()}, EN_MOU,
      {int(v): lab[v] for v in sorted(lab)}, dict(zip(range(-2, 3), ["Strongly disagree", "Partly disagree", "Neutral", "Partly agree", "Strongly agree"])))

# ---- Spanish: thesis supervision styles (glossary sheet) and DASS-21 in the public English form
x = pd.read_excel("runs/raw/18292203/Data_EPEAT.xlsx", sheet_name="Glosario", header=None)
t = [str(v).strip() for v in x.stack() if re.match(r"\d+\. ", str(v).strip())]
assert [int(v.split(".")[0]) for v in t] == list(range(1, 17))
build("mamanibenito_2026_supervision", "Thesis supervision styles scale (EAT)", "Spanish", {f"EAT_{i}": re.sub(r"^\d+\.\s*", "", v) for i, v in enumerate(t, 1)}, lines("""If there is a problem in presenting progress, he/she is understanding
In general I feel that he/she does not care about being a thesis supervisor
His/her way of supervising creates trust and security
When asked for support or guidance he/she is indifferent
He/she is aware of all progress in the thesis work
When asked for support he/she makes you feel that he/she has no time
He/she is very rigid when evaluating the progress of the thesis
He/she is usually distant and not very communicative
He/she shows little interest in the research idea
When you make a mistake he/she usually calls attention to it drastically
He/she imposes his/her ideas and/or criteria about how the research should be done
He/she usually motivates you to continue and finish the thesis
He/she likes the thesis to be done his/her way
You can have constant communication with him/her
He/she only gives orders about how you should do the thesis
He/she does not review the progress of the thesis adequately"""), {v: None for v in range(1, 6)})
DASS = lines("""I found it hard to wind down
I was aware of dryness of my mouth
I couldn't seem to experience any positive feeling at all
I experienced breathing difficulty (e.g. excessively rapid breathing, breathlessness in the absence of physical exertion)
I found it difficult to work up the initiative to do things
I tended to over-react to situations
I experienced trembling (e.g. in the hands)
I felt that I was using a lot of nervous energy
I was worried about situations in which I might panic and make a fool of myself
I felt that I had nothing to look forward to
I found myself getting agitated
I found it difficult to relax
I felt down-hearted and blue
I was intolerant of anything that kept me from getting on with what I was doing
I felt I was close to panic
I was unable to become enthusiastic about anything
I felt I wasn't worth much as a person
I felt that I was rather touchy
I was aware of the action of my heart in the absence of physical exertion (e.g. sense of heart rate increase, heart missing a beat)
I felt scared without any good reason
I felt that life was meaningless""")
build("mamanibenito_2026_dass21", "Depression Anxiety Stress Scales (DASS-21)", "Spanish", {f"DASS_{i}": v for i, v in enumerate(DASS, 1)}, None, {v: None for v in range(1, 5)})
print(len(DONE), "tables")
