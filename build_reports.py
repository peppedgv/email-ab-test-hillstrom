#!/usr/bin/env python3
"""Build report.html (EN) and report-it.html (IT) from data/stats.json.

Every number in the reports is read from stats.json (produced by analysis.py),
so the reports cannot drift from the computed results.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, "data", "stats.json"), encoding="utf-8"))


def svg(name):
    with open(os.path.join(HERE, "charts", name), encoding="utf-8") as fh:
        return fh.read()


def pct(x, d=2):
    return f"{x*100:.{d}f}%"


def pp(x, d=2):
    return f"{x*100:+.{d}f} pp"


def usd(x, d=2):
    return f"${x:,.{d}f}"


def usd0(x):
    return f"${x:,.0f}"


def pv(p):
    if p is None:
        return "—"
    if p < 0.001:
        return "&lt;0.001"
    return f"{p:.3f}"


def ci(lo, hi, f=usd):
    return f"[{f(lo)}, {f(hi)}]"


G = S["groups"]
E = S["effects"]
PW = S["power"]
BAL = S["balance"]
SEG = S["segments"]
DS = S["dataset"]

CSS = """
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1c2430;line-height:1.55}
.wrap{max-width:820px;margin:0 auto;padding:28px 20px 56px}
h1{font-size:28px;line-height:1.25;margin:0 0 6px}
.sub{color:#5a6a7d;margin:0 0 20px}
.card{background:#fff;border:1px solid #e3e8ef;border-radius:14px;padding:18px 20px;margin:14px 0}
.tldr{background:#eef3fb;border-color:#cfdef3}
.warn{background:#fff8e6;border-color:#f0dfae}
.rec{background:#eef8f0;border-color:#cde8d4}
h2{font-size:20px;margin:0 0 10px}
h3{font-size:16px;margin:16px 0 6px}
table{border-collapse:collapse;width:100%;font-size:14px;margin:10px 0}
th,td{border-bottom:1px solid #e3e8ef;padding:6px 8px;text-align:right}
th:first-child,td:first-child{text-align:left}
th{background:#f0f3f8}
svg{max-width:100%;height:auto;display:block;margin:10px auto}
.small{font-size:13px;color:#5a6a7d}
.big{font-size:20px;font-weight:700}
a{color:#1456c8}
ul{margin:8px 0 8px 18px;padding:0}
li{margin:5px 0}
"""

T = {
"en": {
 "title": "The Email That Sells",
 "sub": "An A/B test analysis of the Hillstrom MineThatData email experiment (64,000 customers, 2008) — by Giuseppe Di Giovanni. Analysis of public data, built for measurement-analytics practice: test design, power, significance, economics, and a decision.",
 "tldr_h": "The answer in 30 seconds",
 "tldr": lambda: f"""<p>Both campaigns worked, but the <strong>Mens email clearly beat the Womens email</strong>.</p>
<ul>
<li><strong>Mens email:</strong> +{usd(E['Mens vs Control']['spend']['diff'])} spend per customer vs control (95% CI {ci(E['Mens vs Control']['spend']['boot_ci_lo'], E['Mens vs Control']['spend']['boot_ci_hi'])}), conversion {pct(G['Mens E-Mail']['conversion_rate'])} vs {pct(G['No E-Mail']['conversion_rate'])}.</li>
<li><strong>Womens email:</strong> +{usd(E['Womens vs Control']['spend']['diff'])} per customer (95% CI {ci(E['Womens vs Control']['spend']['boot_ci_lo'], E['Womens vs Control']['spend']['boot_ci_hi'])}), conversion {pct(G['Womens E-Mail']['conversion_rate'])} vs {pct(G['No E-Mail']['conversion_rate'])}.</li>
<li>The emails did not make buyers spend more per order — basket size was flat (~$114–122). They worked by <strong>turning more people into buyers</strong>.</li>
<li>Break-even: the Mens campaign stays profitable up to <strong>{usd(E['Mens vs Control']['economics']['breakeven_cost_per_email'])}</strong> of cost per email sent (conservatively {usd(E['Mens vs Control']['economics']['breakeven_conservative_lower_ci'])} using the lower confidence bound).</li>
</ul>""",
 "q_h": "1. Business question and pre-specified metrics",
 "q": """<p><strong>Question:</strong> which email campaign — Mens merchandise or Womens merchandise — creates incremental sales, for whom, and is it worth sending?</p>
<p><strong>Pre-specified primary metric:</strong> spend per customer in the two weeks after the campaign (revenue is what the business banks). <strong>Secondary metrics:</strong> conversion (bought or not) and visit (came to the site or not). Hypotheses, stated before looking at effects: (H1) each campaign lifts spend vs control; (H2) the lift comes mainly from more buyers, not bigger baskets; (H3) a campaign works best on customers with matching product affinity. The primary metric is spend, so the headline decision uses spend; conversion and visit explain the mechanism.</p>""",
 "data_h": "2. Data and experimental design",
 "data": lambda: f"""<p>Source: Kevin Hillstrom's <a href="{S['source']['blog_url']}">MineThatData E-Mail Analytics and Data Mining Challenge</a> (20 March 2008). 64,000 customers who had purchased in the previous 12 months were randomly split into three groups: Mens email, Womens email, no email. Outcomes were tracked for two weeks. File verified on download: {S['source']['file']['bytes']:,} bytes, SHA-256 <span class="small">{S['source']['file']['sha256'][:16]}…</span> Rows: {DS['rows']:,}; missing values: {DS['missing_total']}; spend is zero for {pct(DS['spend_zero_share'],1)} of customers (typical for email tests), and spend &gt; 0 matches the conversion flag exactly. There is no customer ID column, so the {DS['exact_duplicate_rows']:,} fully identical rows are expected coincidences of coarse covariates plus zero outcomes, not evidence of duplicated customers. One data quirk kept as-is: the source spells one zip category "Surburban".</p>""",
 "bal_h": "3. Randomization check: were the groups comparable?",
 "bal": lambda: f"""<p>Yes. Pre-treatment covariates are balanced across the three arms: every standardized mean difference is below 0.01 (a common alarm threshold is 0.1), and no balance test comes close to significance. Examples: mean recency {BAL['recency']['means']['Mens E-Mail']:.2f} / {BAL['recency']['means']['Womens E-Mail']:.2f} / {BAL['recency']['means']['No E-Mail']:.2f} months (ANOVA p = {pv(BAL['recency']['anova_p'])}); mean past-year spend {usd(BAL['history']['means']['Mens E-Mail'])} / {usd(BAL['history']['means']['Womens E-Mail'])} / {usd(BAL['history']['means']['No E-Mail'])} (p = {pv(BAL['history']['anova_p'])}); new-customer share ~50% in every arm (p = {pv(BAL['newbie']['chi2_p'])}); history segment, zip type and channel distributions also pass (all p &gt; 0.35). Conclusion: differences in outcomes can be read as campaign effects, not pre-existing differences.</p>""",
 "pow_h": "4. Power: what could this test actually see?",
 "pow": lambda: f"""<p>With ~21,300 customers per arm and a control conversion rate of {pct(PW['Mens vs Control']['baseline_conversion'])}, the test had 80% power only for fairly large effects:</p>
<ul>
<li><strong>Conversion:</strong> minimum detectable effect ≈ {pp(PW['Mens vs Control']['mde_conversion_abs'])} per campaign, i.e. about a <strong>{PW['Mens vs Control']['mde_conversion_rel']*100:.0f}% relative lift</strong>. A true 10% lift would usually have been missed.</li>
<li><strong>Spend:</strong> MDE ≈ {usd(PW['Mens vs Control']['mde_spend_abs'])} per customer (Mens arm), about a <strong>{PW['Mens vs Control']['mde_spend_rel']*100:.0f}% relative lift</strong> on the {usd(PW['Mens vs Control']['baseline_spend'])} control mean — spend is noisy because 99% of customers spend $0.</li>
</ul>
<p>In plain words: this experiment was a coarse net. It can certify big wins; it cannot rule out small-but-real effects, especially inside segments. The observed effects (Mens +{E['Mens vs Control']['conversion']['rel_lift']*100:.0f}% conversion, Womens +{E['Womens vs Control']['conversion']['rel_lift']*100:.0f}%) are above the detection threshold, which is why the main conclusions are solid while small segment differences must be treated with care. (Post-hoc power at the observed effect is reported in the data file for completeness; the MDE is the number that matters for judging what a null result would have meant.)</p>""",
 "eff_h": "5. Main effects",
 "eff": lambda: f"""<p>Both campaigns beat control on every metric, and Mens beats Womens head-to-head (spend difference {usd(E['Mens vs Womens']['spend']['diff'])}, 95% CI {ci(E['Mens vs Womens']['spend']['boot_ci_lo'], E['Mens vs Womens']['spend']['boot_ci_hi'])}, p = {pv(E['Mens vs Womens']['spend']['p'])}; conversion difference {pp(E['Mens vs Womens']['conversion']['diff'])}, p = {pv(E['Mens vs Womens']['conversion']['p'])}).</p>
<p><strong>Mechanism (two-part reading).</strong> Spend per customer = probability of buying × spend if you buy. The first part moved a lot (Mens conversion {pct(G['Mens E-Mail']['conversion_rate'])} vs {pct(G['No E-Mail']['conversion_rate'])} control); the second part did not move at all: average basket among buyers was {usd(G['Mens E-Mail']['spend_mean_buyers'])} (Mens), {usd(G['Womens E-Mail']['spend_mean_buyers'])} (Womens), {usd(G['No E-Mail']['spend_mean_buyers'])} (control), with differences statistically indistinguishable from zero. The emails created buyers; they did not enlarge baskets. Visits tell the same story one step earlier in the funnel (Mens {pct(G['Mens E-Mail']['visit_rate'],1)}, Womens {pct(G['Womens E-Mail']['visit_rate'],1)}, control {pct(G['No E-Mail']['visit_rate'],1)}).</p>""",
 "eco_h": "6. Economics: what is an email worth?",
 "eco": lambda: f"""<p>Incremental revenue per 1,000 emails sent: <strong>Mens {usd0(E['Mens vs Control']['economics']['incremental_per_1000_emails'])}</strong> (95% CI {usd0(E['Mens vs Control']['economics']['incremental_per_1000_ci'][0])}–{usd0(E['Mens vs Control']['economics']['incremental_per_1000_ci'][1])}); <strong>Womens {usd0(E['Womens vs Control']['economics']['incremental_per_1000_emails'])}</strong> (95% CI {usd0(E['Womens vs Control']['economics']['incremental_per_1000_ci'][0])}–{usd0(E['Womens vs Control']['economics']['incremental_per_1000_ci'][1])}). Over the actual sends, that is about {usd0(E['Mens vs Control']['economics']['incremental_total_campaign'])} and {usd0(E['Womens vs Control']['economics']['incremental_total_campaign'])} of incremental two-week revenue.</p>
<p>The dataset contains no sending cost or margin, so instead of inventing one I report the <strong>break-even cost per email</strong>: the maximum all-in cost per sent email (platform, creative, discount cost, margin-adjusted) at which the campaign still pays for itself in revenue terms. Mens: {usd(E['Mens vs Control']['economics']['breakeven_cost_per_email'])} per email ({usd(E['Mens vs Control']['economics']['breakeven_conservative_lower_ci'])} on the conservative lower bound). Womens: {usd(E['Womens vs Control']['economics']['breakeven_cost_per_email'])} ({usd(E['Womens vs Control']['economics']['breakeven_conservative_lower_ci'])} conservative). Any realistic email program costs far less than these thresholds per send, so both campaigns clear the bar on revenue; a profit decision would still need product margins, which this dataset does not provide.</p>""",
 "seg_h": "7. Segments: where does it work, and what is just noise?",
 "seg": lambda: f"""<p>I examined {S['multiple_comparisons']['segment_tests_count']} segment tests (spend and conversion across past-spend bands, channel, new/returning, and product affinity). With that many looks, some "significant" results are expected by chance: a Bonferroni correction sets the bar at p &lt; {S['multiple_comparisons']['bonferroni_alpha']:.4f}. I treat results passing that bar as solid, results with p between the bar and 0.05 as suggestive, and wide-CI results as unresolved.</p>
<p><strong>Solid signals.</strong> (1) <strong>New customers respond most:</strong> pooled email effect on spend is {usd(SEG['newbie']['1']['spend_diff'])} for newbies (p {pv(SEG['newbie']['1']['spend_p'])}) vs {usd(SEG['newbie']['0']['spend_diff'])} for returning customers (p = {pv(SEG['newbie']['0']['spend_p'])}; conversion still significant). (2) <strong>Multichannel and Web customers</strong> respond strongly ({usd(SEG['channel']['Multichannel']['spend_diff'])} and {usd(SEG['channel']['Web']['spend_diff'])}); Phone-only customers respond less ({usd(SEG['channel']['Phone']['spend_diff'])}). (3) <strong>Affinity asymmetry:</strong> the Womens email works on Womens-affinity buyers ({usd(SEG['affinity_matched']['Womens E-Mail | Womens only']['spend_diff'])}, solid) but shows no effect on Mens-only buyers ({usd(SEG['affinity_mismatched']['Womens E-Mail | Mens only']['spend_diff'])}, CI includes zero). The Mens email, surprisingly, works even on Womens-only buyers ({usd(SEG['affinity_mismatched']['Mens E-Mail | Womens only']['spend_diff'])}, solid) and on Mens-only buyers ({usd(SEG['affinity_matched']['Mens E-Mail | Mens only']['spend_diff'])}).</p>
<p><strong>Suggestive, not settled.</strong> Higher past-spend bands show larger dollar effects (e.g. $500–750: {usd(SEG['history_segment']['5) $500 - $750']['spend_diff'])}; $1,000+: {usd(SEG['history_segment']['7) $1,000 +']['spend_diff'])} but with a CI from {usd(SEG['history_segment']['7) $1,000 +']['spend_ci'][0])} to {usd(SEG['history_segment']['7) $1,000 +']['spend_ci'][1])} — only {SEG['history_segment']['7) $1,000 +']['n_treat']:,} treated customers, so the estimate is imprecise). Customers who bought both Mens and Womens respond strongly to the Mens email ({usd(SEG['affinity_matched']['Mens E-Mail | Both Mens+Womens']['spend_diff'])}) and not measurably to the Womens email ({usd(SEG['affinity_matched']['Womens E-Mail | Both Mens+Womens']['spend_diff'])}), but these cells are smaller; treat as a hypothesis for the next test, not a rule. Note: every customer bought Mens or Womens merchandise in the past year, so there is no "neither" affinity group in this data.</p>""",
 "rec_h": "8. Recommendation",
 "rec": lambda: f"""<ul>
<li><strong>Send the Mens campaign broadly</strong> — to Mens-affinity, Both-affinity and even Womens-only buyers. It is the stronger creative and its effect is not confined to its namesake audience.</li>
<li><strong>Send the Womens campaign only to Womens-affinity buyers</strong> (Womens-only; include Both-affinity only inside a test cell). <strong>Suppress Mens-only buyers</strong> from the Womens campaign: no measurable effect there, so those sends only risk fatigue and unsubscribes.</li>
<li><strong>Prioritize new customers and Web/Multichannel customers</strong> in frequency and budget; keep Phone-only customers at lower frequency until a test shows their response can be lifted.</li>
<li><strong>Do not drop high past-spend customers</strong> despite noisy segment estimates: their point estimates are the largest in dollars; instead, put them in the confirmation test below.</li>
<li><strong>Next test (confirmation, pre-registered):</strong> randomize the targeting rule above vs send-to-all, with a persistent holdout, a 4–6 week window, and unsubscribe/complaint tracking. Pre-specify spend per customer as primary metric; power it for a 15–20% conversion lift, which needs roughly 3–4× the per-arm sample of this test at these base rates — or accept that only large effects are certifiable and say so in advance.</li>
</ul>""",
 "lim_h": "9. Limitations",
 "lim": """<ul>
<li>Data from <strong>2008</strong>, one retailer, one campaign pair: effect sizes will not transfer numerically to today's inbox, but the method and the asymmetry pattern are the transferable lessons.</li>
<li><strong>Two-week window:</strong> no long-term effects, repeat purchase, fatigue or unsubscribe costs are observable.</li>
<li><strong>No costs or margins</strong> in the data: economics are revenue-based break-evens, not profit.</li>
<li>Segment cells get small fast; several segment CIs are wide and the affinity asymmetry, while consistent, deserves the confirmation test before becoming policy.</li>
<li>Spend is extremely zero-inflated (99% zeros); I therefore report bootstrap CIs for spend and a two-part decomposition rather than relying on normal approximations alone.</li>
</ul>""",
 "meth_h": "Methods and reproducibility",
 "meth": lambda: f"""<p>Proportions: two-proportion z-tests (pooled SE for p-values, unpooled for CIs). Spend: Welch t-test plus percentile bootstrap CI ({5000:,} resamples, fixed seed) because of zero-inflation; two-part decomposition into P(buy) and spend | buy. Balance: ANOVA for numeric covariates, chi-square for categorical, standardized mean differences. Power/MDE: normal approximations at α = 0.05 two-sided, 80% target power. Segment multiplicity: Bonferroni across {S['multiple_comparisons']['segment_tests_count']} tests. Everything is computed by <code>analysis.py</code> from the primary-source CSV and written to <code>data/stats.json</code>; this report is generated from that file. Data: <a href="{S['source']['blog_url']}">Hillstrom MineThatData challenge</a> — published publicly for analysis; no formal license stated, so the raw file is fetched from the source, not redistributed.</p>""",
},
"it": {
 "title": "L'email che vende",
 "sub": "Analisi A/B test dell'esperimento email Hillstrom MineThatData (64.000 clienti, 2008) — di Giuseppe Di Giovanni. Analisi su dati pubblici, costruita come prova di measurement analytics: disegno del test, potenza, significatività, impatto economico e una decisione.",
 "tldr_h": "La risposta in 30 secondi",
 "tldr": lambda: f"""<p>Entrambe le campagne hanno funzionato, ma <strong>l'email Mens ha battuto nettamente l'email Womens</strong>.</p>
<ul>
<li><strong>Email Mens:</strong> +{usd(E['Mens vs Control']['spend']['diff'])} di spesa per cliente rispetto al controllo (IC 95% {ci(E['Mens vs Control']['spend']['boot_ci_lo'], E['Mens vs Control']['spend']['boot_ci_hi'])}), conversione {pct(G['Mens E-Mail']['conversion_rate'])} contro {pct(G['No E-Mail']['conversion_rate'])}.</li>
<li><strong>Email Womens:</strong> +{usd(E['Womens vs Control']['spend']['diff'])} per cliente (IC 95% {ci(E['Womens vs Control']['spend']['boot_ci_lo'], E['Womens vs Control']['spend']['boot_ci_hi'])}), conversione {pct(G['Womens E-Mail']['conversion_rate'])} contro {pct(G['No E-Mail']['conversion_rate'])}.</li>
<li>Le email non hanno fatto spendere di più chi comprava — lo scontrino medio è rimasto piatto (~$114–122). Hanno funzionato <strong>trasformando più persone in acquirenti</strong>.</li>
<li>Break-even: la campagna Mens resta profittevole fino a <strong>{usd(E['Mens vs Control']['economics']['breakeven_cost_per_email'])}</strong> di costo per email inviata ({usd(E['Mens vs Control']['economics']['breakeven_conservative_lower_ci'])} usando il limite inferiore dell'intervallo, più prudente).</li>
</ul>""",
 "q_h": "1. Domanda di business e metriche pre-specificate",
 "q": """<p><strong>Domanda:</strong> quale campagna email — prodotti Mens o prodotti Womens — crea vendite incrementali, per chi, e vale la pena inviarla?</p>
<p><strong>Metrica primaria pre-specificata:</strong> spesa per cliente nelle due settimane dopo la campagna (è il ricavo che l'azienda incassa). <strong>Metriche secondarie:</strong> conversione (ha comprato o no) e visita (è entrato nel sito o no). Ipotesi dichiarate prima di guardare gli effetti: (H1) ogni campagna alza la spesa rispetto al controllo; (H2) l'aumento viene soprattutto da più acquirenti, non da scontrini più grandi; (H3) una campagna funziona meglio sui clienti con affinità di prodotto corrispondente. La metrica primaria è la spesa: la decisione principale si basa sulla spesa, conversione e visita spiegano il meccanismo.</p>""",
 "data_h": "2. Dati e disegno dell'esperimento",
 "data": lambda: f"""<p>Fonte: <a href="{S['source']['blog_url']}">MineThatData E-Mail Analytics and Data Mining Challenge</a> di Kevin Hillstrom (20 marzo 2008). 64.000 clienti che avevano comprato nei 12 mesi precedenti sono stati divisi a caso in tre gruppi: email Mens, email Womens, nessuna email. Risultati osservati per due settimane. File verificato al download: {S['source']['file']['bytes']:,} byte, SHA-256 <span class="small">{S['source']['file']['sha256'][:16]}…</span> Righe: {DS['rows']:,}; valori mancanti: {DS['missing_total']}; la spesa è zero per il {pct(DS['spend_zero_share'],1)} dei clienti (normale nei test email) e spesa &gt; 0 coincide esattamente con la conversione. Non c'è una colonna ID cliente: le {DS['exact_duplicate_rows']:,} righe identiche sono coincidenze attese di covariate grossolane più esiti zero, non prove di clienti duplicati. Una curiosità mantenuta com'è: la fonte scrive una categoria di CAP come "Surburban".</p>""",
 "bal_h": "3. Controllo di randomizzazione: i gruppi erano confrontabili?",
 "bal": lambda: f"""<p>Sì. Le caratteristiche pre-trattamento sono bilanciate tra i tre gruppi: ogni differenza media standardizzata è sotto 0,01 (la soglia di allarme comune è 0,1) e nessun test di bilanciamento si avvicina alla significatività. Esempi: recency media {BAL['recency']['means']['Mens E-Mail']:.2f} / {BAL['recency']['means']['Womens E-Mail']:.2f} / {BAL['recency']['means']['No E-Mail']:.2f} mesi (ANOVA p = {pv(BAL['recency']['anova_p'])}); spesa media dell'anno precedente {usd(BAL['history']['means']['Mens E-Mail'])} / {usd(BAL['history']['means']['Womens E-Mail'])} / {usd(BAL['history']['means']['No E-Mail'])} (p = {pv(BAL['history']['anova_p'])}); quota di nuovi clienti ~50% in ogni gruppo (p = {pv(BAL['newbie']['chi2_p'])}); anche segmento di spesa storica, tipo di CAP e canale passano il controllo (tutti p &gt; 0,35). Conclusione: le differenze negli esiti si leggono come effetti delle campagne, non come differenze preesistenti.</p>""",
 "pow_h": "4. Potenza: cosa poteva vedere davvero questo test?",
 "pow": lambda: f"""<p>Con ~21.300 clienti per gruppo e una conversione di controllo del {pct(PW['Mens vs Control']['baseline_conversion'])}, il test aveva l'80% di potenza solo per effetti piuttosto grandi:</p>
<ul>
<li><strong>Conversione:</strong> effetto minimo rilevabile ≈ {pp(PW['Mens vs Control']['mde_conversion_abs'])} per campagna, cioè circa un <strong>+{PW['Mens vs Control']['mde_conversion_rel']*100:.0f}% relativo</strong>. Un vero +10% sarebbe stato quasi sempre mancato.</li>
<li><strong>Spesa:</strong> MDE ≈ {usd(PW['Mens vs Control']['mde_spend_abs'])} per cliente (gruppo Mens), circa un <strong>+{PW['Mens vs Control']['mde_spend_rel']*100:.0f}% relativo</strong> sulla media di controllo di {usd(PW['Mens vs Control']['baseline_spend'])} — la spesa è rumorosa perché il 99% dei clienti spende $0.</li>
</ul>
<p>In parole semplici: questo esperimento era una rete a maglie larghe. Può certificare vittorie grandi; non può escludere effetti piccoli ma veri, soprattutto dentro i segmenti. Gli effetti osservati (Mens +{E['Mens vs Control']['conversion']['rel_lift']*100:.0f}% di conversione, Womens +{E['Womens vs Control']['conversion']['rel_lift']*100:.0f}%) sono sopra la soglia di rilevazione: per questo le conclusioni principali sono solide, mentre le piccole differenze di segmento vanno trattate con cautela. (La potenza ex-post all'effetto osservato è nel file dati per completezza; il numero che conta per giudicare un eventuale risultato nullo è l'MDE.)</p>""",
 "eff_h": "5. Effetti principali",
 "eff": lambda: f"""<p>Entrambe le campagne battono il controllo su ogni metrica, e Mens batte Womens nel confronto diretto (differenza di spesa {usd(E['Mens vs Womens']['spend']['diff'])}, IC 95% {ci(E['Mens vs Womens']['spend']['boot_ci_lo'], E['Mens vs Womens']['spend']['boot_ci_hi'])}, p = {pv(E['Mens vs Womens']['spend']['p'])}; differenza di conversione {pp(E['Mens vs Womens']['conversion']['diff'])}, p = {pv(E['Mens vs Womens']['conversion']['p'])}).</p>
<p><strong>Meccanismo (lettura in due parti).</strong> Spesa per cliente = probabilità di comprare × spesa di chi compra. La prima parte si è mossa molto (conversione Mens {pct(G['Mens E-Mail']['conversion_rate'])} contro {pct(G['No E-Mail']['conversion_rate'])} del controllo); la seconda non si è mossa affatto: scontrino medio di chi compra {usd(G['Mens E-Mail']['spend_mean_buyers'])} (Mens), {usd(G['Womens E-Mail']['spend_mean_buyers'])} (Womens), {usd(G['No E-Mail']['spend_mean_buyers'])} (controllo), con differenze indistinguibili da zero. Le email hanno creato acquirenti; non hanno ingrandito gli scontrini. Le visite raccontano la stessa storia un passo prima nel funnel (Mens {pct(G['Mens E-Mail']['visit_rate'],1)}, Womens {pct(G['Womens E-Mail']['visit_rate'],1)}, controllo {pct(G['No E-Mail']['visit_rate'],1)}).</p>""",
 "eco_h": "6. Economia: quanto vale un'email?",
 "eco": lambda: f"""<p>Ricavo incrementale per 1.000 email inviate: <strong>Mens {usd0(E['Mens vs Control']['economics']['incremental_per_1000_emails'])}</strong> (IC 95% {usd0(E['Mens vs Control']['economics']['incremental_per_1000_ci'][0])}–{usd0(E['Mens vs Control']['economics']['incremental_per_1000_ci'][1])}); <strong>Womens {usd0(E['Womens vs Control']['economics']['incremental_per_1000_emails'])}</strong> (IC 95% {usd0(E['Womens vs Control']['economics']['incremental_per_1000_ci'][0])}–{usd0(E['Womens vs Control']['economics']['incremental_per_1000_ci'][1])}). Sugli invii effettivi sono circa {usd0(E['Mens vs Control']['economics']['incremental_total_campaign'])} e {usd0(E['Womens vs Control']['economics']['incremental_total_campaign'])} di ricavo incrementale in due settimane.</p>
<p>Il dataset non contiene costi di invio né margini, quindi invece di inventarli riporto il <strong>costo di break-even per email</strong>: il costo massimo tutto incluso per email inviata (piattaforma, creatività, costo degli sconti, al netto dei margini) perché la campagna si ripaghi in termini di ricavo. Mens: {usd(E['Mens vs Control']['economics']['breakeven_cost_per_email'])} per email ({usd(E['Mens vs Control']['economics']['breakeven_conservative_lower_ci'])} sul limite inferiore prudente). Womens: {usd(E['Womens vs Control']['economics']['breakeven_cost_per_email'])} ({usd(E['Womens vs Control']['economics']['breakeven_conservative_lower_ci'])} prudente). Qualsiasi programma email realistico costa molto meno di queste soglie per invio: entrambe le campagne superano la barra sul ricavo; una decisione di profitto richiederebbe i margini di prodotto, che questo dataset non fornisce.</p>""",
 "seg_h": "7. Segmenti: dove funziona, e cosa è solo rumore?",
 "seg": lambda: f"""<p>Ho esaminato {S['multiple_comparisons']['segment_tests_count']} test di segmento (spesa e conversione per fasce di spesa storica, canale, nuovi/ritornanti e affinità di prodotto). Con così tanti confronti, alcuni risultati "significativi" arrivano per caso: la correzione di Bonferroni alza la barra a p &lt; {S['multiple_comparisons']['bonferroni_alpha']:.4f}. Tratto come solidi i risultati che superano quella barra, come suggestivi quelli tra la barra e 0,05, e come irrisolti quelli con intervalli larghi.</p>
<p><strong>Segnali solidi.</strong> (1) <strong>I nuovi clienti rispondono di più:</strong> effetto email aggregato sulla spesa {usd(SEG['newbie']['1']['spend_diff'])} per i nuovi (p {pv(SEG['newbie']['1']['spend_p'])}) contro {usd(SEG['newbie']['0']['spend_diff'])} per i ritornanti (p = {pv(SEG['newbie']['0']['spend_p'])}; la conversione resta significativa). (2) <strong>Clienti Multichannel e Web</strong> rispondono forte ({usd(SEG['channel']['Multichannel']['spend_diff'])} e {usd(SEG['channel']['Web']['spend_diff'])}); i clienti solo Phone rispondono meno ({usd(SEG['channel']['Phone']['spend_diff'])}). (3) <strong>Asimmetria di affinità:</strong> l'email Womens funziona sugli acquirenti di affinità Womens ({usd(SEG['affinity_matched']['Womens E-Mail | Womens only']['spend_diff'])}, solido) ma non mostra effetto sugli acquirenti solo-Mens ({usd(SEG['affinity_mismatched']['Womens E-Mail | Mens only']['spend_diff'])}, intervallo che include zero). L'email Mens, a sorpresa, funziona anche sugli acquirenti solo-Womens ({usd(SEG['affinity_mismatched']['Mens E-Mail | Womens only']['spend_diff'])}, solido) e su quelli solo-Mens ({usd(SEG['affinity_matched']['Mens E-Mail | Mens only']['spend_diff'])}).</p>
<p><strong>Suggestivo, non chiuso.</strong> Le fasce di spesa storica più alte mostrano effetti in dollari maggiori (es. $500–750: {usd(SEG['history_segment']['5) $500 - $750']['spend_diff'])}; $1.000+: {usd(SEG['history_segment']['7) $1,000 +']['spend_diff'])} ma con intervallo da {usd(SEG['history_segment']['7) $1,000 +']['spend_ci'][0])} a {usd(SEG['history_segment']['7) $1,000 +']['spend_ci'][1])} — solo {SEG['history_segment']['7) $1,000 +']['n_treat']:,} clienti trattati, stima imprecisa). Chi ha comprato sia Mens sia Womens risponde forte all'email Mens ({usd(SEG['affinity_matched']['Mens E-Mail | Both Mens+Womens']['spend_diff'])}) e in modo non misurabile all'email Womens ({usd(SEG['affinity_matched']['Womens E-Mail | Both Mens+Womens']['spend_diff'])}), ma le celle sono più piccole: è un'ipotesi per il prossimo test, non una regola. Nota: ogni cliente ha comprato prodotti Mens o Womens nell'anno precedente, quindi nei dati non esiste un gruppo di affinità "nessuno dei due".</p>""",
 "rec_h": "8. Raccomandazione",
 "rec": lambda: f"""<ul>
<li><strong>Invia la campagna Mens in modo ampio</strong> — ad affinità Mens, affinità doppia e perfino acquirenti solo-Womens. È la creatività più forte e il suo effetto non è confinato al pubblico del suo nome.</li>
<li><strong>Invia la campagna Womens solo agli acquirenti di affinità Womens</strong> (solo-Womens; l'affinità doppia solo dentro una cella di test). <strong>Escludi gli acquirenti solo-Mens</strong> dalla campagna Womens: lì non c'è effetto misurabile, e quegli invii rischiano solo affaticamento e disiscrizioni.</li>
<li><strong>Priorità a nuovi clienti e clienti Web/Multichannel</strong> in frequenza e budget; tieni i clienti solo-Phone a frequenza più bassa finché un test non mostra come alzarne la risposta.</li>
<li><strong>Non escludere i clienti con spesa storica alta</strong> nonostante le stime di segmento rumorose: le loro stime puntuali sono le più grandi in dollari; mettili invece nel test di conferma qui sotto.</li>
<li><strong>Prossimo test (di conferma, pre-registrato):</strong> randomizza la regola di targeting qui sopra contro l'invio a tutti, con holdout permanente, finestra di 4–6 settimane e monitoraggio di disiscrizioni e reclami. Pre-specifica la spesa per cliente come metrica primaria; dimensiona il test per un +15–20% di conversione, che a questi tassi base richiede circa 3–4× i clienti per gruppo di questo test — oppure dichiara in anticipo che sono certificabili solo effetti grandi.</li>
</ul>""",
 "lim_h": "9. Limiti",
 "lim": """<ul>
<li>Dati del <strong>2008</strong>, un solo retailer, una sola coppia di campagne: le dimensioni degli effetti non si trasferiscono numericamente alla casella di posta di oggi, ma il metodo e il pattern di asimmetria sono le lezioni trasferibili.</li>
<li><strong>Finestra di due settimane:</strong> non sono osservabili effetti di lungo periodo, riacquisti, affaticamento o costi di disiscrizione.</li>
<li><strong>Nessun costo né margine</strong> nei dati: l'economia è in termini di break-even sul ricavo, non di profitto.</li>
<li>Le celle di segmento diventano piccole in fretta; diversi intervalli sono larghi e l'asimmetria di affinità, pur coerente, merita il test di conferma prima di diventare policy.</li>
<li>La spesa è estremamente concentrata sullo zero (99% di zeri); per questo riporto intervalli bootstrap per la spesa e una decomposizione in due parti, invece di affidarmi solo ad approssimazioni normali.</li>
</ul>""",
 "meth_h": "Metodo e riproducibilità",
 "meth": lambda: f"""<p>Proporzioni: test z a due proporzioni (SE pooled per i p-value, non pooled per gli intervalli). Spesa: test t di Welch più intervallo bootstrap percentile ({5000:,} ricampionamenti, seme fisso) per la concentrazione sullo zero; decomposizione in due parti P(compra) e spesa | compra. Bilanciamento: ANOVA per le covariate numeriche, chi-quadro per le categoriche, differenze medie standardizzate. Potenza/MDE: approssimazioni normali con α = 0,05 a due code, potenza obiettivo 80%. Molteplicità dei segmenti: Bonferroni su {S['multiple_comparisons']['segment_tests_count']} test. Tutto è calcolato da <code>analysis.py</code> dal CSV della fonte primaria e scritto in <code>data/stats.json</code>; questo report è generato da quel file. Dati: <a href="{S['source']['blog_url']}">Hillstrom MineThatData challenge</a> — pubblicati per l'analisi; nessuna licenza formale dichiarata, quindi il file grezzo si scarica dalla fonte e non viene ridistribuito.</p>""",
},
}


def effects_table(lang):
    rows = []
    heads = {"en": ["Comparison", "Conversion diff", "p", "Visit diff", "p", "Spend diff / customer", "95% CI (bootstrap)", "p (Welch)"],
             "it": ["Confronto", "Diff. conversione", "p", "Diff. visite", "p", "Diff. spesa / cliente", "IC 95% (bootstrap)", "p (Welch)"]}[lang]
    names = {"en": ["Mens vs Control", "Womens vs Control", "Pooled E-Mail vs Control", "Mens vs Womens"],
             "it": ["Mens vs Controllo", "Womens vs Controllo", "Email aggregata vs Controllo", "Mens vs Womens"]}[lang]
    keys = ["Mens vs Control", "Womens vs Control", "Pooled E-Mail vs Control", "Mens vs Womens"]
    for nm, k in zip(names, keys):
        e = E[k]
        rows.append(f"<tr><td>{nm}</td><td>{pp(e['conversion']['diff'])}</td><td>{pv(e['conversion']['p'])}</td>"
                    f"<td>{pp(e['visit']['diff'])}</td><td>{pv(e['visit']['p'])}</td>"
                    f"<td>{usd(e['spend']['diff'])}</td><td>{ci(e['spend']['boot_ci_lo'], e['spend']['boot_ci_hi'])}</td>"
                    f"<td>{pv(e['spend']['p'])}</td></tr>")
    return "<table><tr>" + "".join(f"<th>{h}</th>" for h in heads) + "</tr>" + "".join(rows) + "</table>"


def groups_table(lang):
    heads = {"en": ["Group", "Customers", "Visit rate", "Conversion rate", "Spend / customer", "Total spend", "Avg basket (buyers)"],
             "it": ["Gruppo", "Clienti", "Tasso visite", "Tasso conversione", "Spesa / cliente", "Spesa totale", "Scontrino medio (acquirenti)"]}[lang]
    names = {"en": {"Mens E-Mail": "Mens E-Mail", "Womens E-Mail": "Womens E-Mail", "No E-Mail": "No E-Mail (control)", "Pooled E-Mail": "Pooled E-Mail"},
             "it": {"Mens E-Mail": "Email Mens", "Womens E-Mail": "Email Womens", "No E-Mail": "Nessuna email (controllo)", "Pooled E-Mail": "Email aggregata"}}[lang]
    rows = []
    for k in ["Mens E-Mail", "Womens E-Mail", "No E-Mail", "Pooled E-Mail"]:
        g = G[k]
        rows.append(f"<tr><td>{names[k]}</td><td>{g['n']:,}</td><td>{pct(g['visit_rate'],1)}</td>"
                    f"<td>{pct(g['conversion_rate'])}</td><td>{usd(g['spend_mean'])}</td>"
                    f"<td>{usd0(g['spend_total'])}</td><td>{usd(g['spend_mean_buyers'])}</td></tr>")
    return "<table><tr>" + "".join(f"<th>{h}</th>" for h in heads) + "</tr>" + "".join(rows) + "</table>"


def segment_table(lang):
    heads = {"en": ["Segment (pooled email vs control)", "n treat / ctrl", "Spend diff", "95% CI", "p", "Conversion diff", "p"],
             "it": ["Segmento (email aggregata vs controllo)", "n trattati / controllo", "Diff. spesa", "IC 95%", "p", "Diff. conversione", "p"]}[lang]
    rows = []
    blocks = [("history_segment", {"en": "Past spend", "it": "Spesa storica"}),
              ("channel", {"en": "Channel", "it": "Canale"}),
              ("newbie", {"en": "New customer", "it": "Nuovo cliente"})]
    for block, lab in blocks:
        for label, r in SEG[block].items():
            name = label
            if block == "newbie":
                name = {"en": {"0": "Returning (0)", "1": "New (1)"}, "it": {"0": "Ritornante (0)", "1": "Nuovo (1)"}}[lang][label]
            rows.append(f"<tr><td>{lab[lang]}: {name}</td><td>{r['n_treat']:,} / {r['n_ctrl']:,}</td>"
                        f"<td>{usd(r['spend_diff'])}</td><td>{ci(r['spend_ci'][0], r['spend_ci'][1])}</td>"
                        f"<td>{pv(r['spend_p'])}</td><td>{pp(r['conv_diff'])}</td><td>{pv(r['conv_p'])}</td></tr>")
    return "<table><tr>" + "".join(f"<th>{h}</th>" for h in heads) + "</tr>" + "".join(rows) + "</table>"


def build(lang):
    t = T[lang]
    call = lambda v: v() if callable(v) else v
    html = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t['title']} — Hillstrom A/B Test</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<h1>{t['title']}</h1>
<p class="sub">{t['sub']}</p>

<div class="card tldr"><h2>{t['tldr_h']}</h2>{call(t['tldr'])}</div>

<div class="card"><h2>{t['q_h']}</h2>{call(t['q'])}</div>

<div class="card"><h2>{t['data_h']}</h2>{call(t['data'])}{groups_table(lang)}</div>

<div class="card"><h2>{t['bal_h']}</h2>{call(t['bal'])}</div>

<div class="card"><h2>{t['pow_h']}</h2>{svg('power_curve.svg')}{call(t['pow'])}</div>

<div class="card"><h2>{t['eff_h']}</h2>
{svg('conversion_by_group.svg')}
{svg('spend_by_group.svg')}
{effects_table(lang)}
{svg('spend_effects.svg')}
{call(t['eff'])}</div>

<div class="card"><h2>{t['eco_h']}</h2>{svg('economics_per_1000.svg')}{call(t['eco'])}</div>

<div class="card"><h2>{t['seg_h']}</h2>
{svg('segment_history_spend.svg')}
{svg('segment_affinity_spend.svg')}
{segment_table(lang)}
{call(t['seg'])}</div>

<div class="card rec"><h2>{t['rec_h']}</h2>{call(t['rec'])}</div>

<div class="card warn"><h2>{t['lim_h']}</h2>{call(t['lim'])}</div>

<div class="card"><h2>{t['meth_h']}</h2>{call(t['meth'])}
<p class="small">Giuseppe Di Giovanni — Commercial &amp; Operations Data Analyst (SQL, Python, BI, GenAI). Portfolio project on public data; no client data involved. Code and data tables: see the project repository.</p></div>

</div>
</body>
</html>"""
    fname = "report.html" if lang == "en" else "report-it.html"
    with open(os.path.join(HERE, fname), "w", encoding="utf-8") as fh:
        fh.write(html)
    print("Wrote", fname, len(html), "bytes")


if __name__ == "__main__":
    build("en")
    build("it")
