# The Email That Sells — A/B Test Analysis (Hillstrom Dataset)

**Which email campaign creates incremental sales — and for whom?**
A measurement-grade analysis of Kevin Hillstrom's public MineThatData email experiment: 64,000 customers randomly split into Mens email, Womens email, and no-email control, with two-week outcomes.

## The answer in 90 seconds

- **Both campaigns worked. The Mens email clearly won.** Incremental spend per customer vs control: **Mens +$0.77** (95% CI $0.50–$1.05), **Womens +$0.42** (95% CI $0.16–$0.68). Conversion: Mens 1.25% vs 0.57% control (+119% relative); Womens 0.88% (+54%).
- **The emails created buyers, not bigger baskets.** Average basket among buyers was flat ($114 Mens / $122 Womens / $114 control). The whole effect is in the probability of buying — a two-part decomposition makes this explicit.
- **Money:** incremental revenue per 1,000 emails sent is **$770 for Mens** (CI $495–$1,054) and **$424 for Womens** (CI $165–$679). Break-even cost per email: $0.77 (Mens) and $0.42 (Womens) — far above realistic sending costs, so both campaigns pay on revenue; profit would need margins the dataset doesn't contain.
- **Recommendation:** send the Mens campaign broadly (it works even on Womens-affinity buyers); send the Womens campaign only to Womens-affinity buyers and suppress Mens-only buyers (no measurable effect there). Prioritize new customers (+$0.85/customer) over returning ones (+$0.35). Confirm the targeting rule with a pre-registered holdout test before making it policy.

## Why this analysis is careful

- **Pre-specified primary metric** (spend per customer), with conversion and visit as mechanism metrics — declared before results.
- **Randomization verified:** all pre-treatment standardized mean differences < 0.01; no balance test near significance.
- **Power stated honestly:** with ~21,300 customers per arm, the 80%-power minimum detectable effect is ~+39% relative on conversion and ~+56–62% on spend. This test certifies big wins; it cannot rule out small effects — segment nulls are read accordingly.
- **Spend handled correctly:** 99% of customers spend $0, so spend effects use bootstrap CIs (5,000 resamples, fixed seed) plus a two-part decomposition (P(buy) × spend | buy), not just a t-test on a skewed mean.
- **Multiple comparisons controlled:** 42 segment tests, Bonferroni bar p < 0.0012; solid signals are separated from suggestive ones.

## Data

- Source: Kevin Hillstrom, *The MineThatData E-Mail Analytics And Data Mining Challenge* (2008) — https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html
- The dataset was published publicly for analysis; the challenge post encourages participants to write papers and share findings. No formal license is stated, so **the raw file is not redistributed here**: `analysis.py` downloads it from the primary source (3,964,977 bytes; SHA-256 recorded in `data/stats.json`). A 200-row sample is included for inspection.
- Verified on load: 64,000 rows, 12 columns, 0 missing values; spend > 0 matches conversion exactly.

## Reproduce

```bash
pip install pandas numpy scipy
python3 analysis.py        # downloads data, writes data/stats.json + charts/*.svg
python3 build_reports.py   # writes report.html (EN) and report-it.html (IT)
```

Every number in the reports is generated from `data/stats.json`. A clean-room rerun (fresh folder, fresh download) reproduces `stats.json` and both reports byte-for-byte.

## Limitations

2008 data from a single retailer and one campaign pair; two-week window (no long-term, fatigue, or unsubscribe effects); no costs or margins (economics are revenue break-evens, not profit); segment cells get small, so several segment estimates are imprecise and flagged as such.

## About

Portfolio project by **Giuseppe Di Giovanni** — Commercial & Operations Data Analyst (SQL, Python, BI, GenAI), 8+ years in pharmaceutical e-commerce operations. Public data only; no client data involved. Companion projects: [ecommerce-bi-dashboard](https://github.com/peppedgv/ecommerce-bi-dashboard), [spotify-musical-portrait](https://github.com/peppedgv/spotify-musical-portrait).
