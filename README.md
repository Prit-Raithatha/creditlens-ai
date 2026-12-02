# CreditLens AI v2.0 — Corporate Credit Intelligence

A Streamlit decision-support application designed for a bank credit analyst assessing Indian IT Services borrowers:
TCS, Infosys, HCLTech, Wipro and Tech Mahindra.

## What is included
- Executive borrower cockpit and peer benchmarking
- Liquidity: current, quick and cash ratios; operating cash-flow ratio; working-capital days; CCC; weighted realisation scenario; maturity ladder; defensive interval; cash burn and runway
- Cash flow and earnings quality: cash conversion efficiency, Sloan/TATA, balance-sheet and cash-flow accrual matrix, FCF, ROIC/ROIIC and payout/retention
- Solvency: debt/equity, debt/assets, interest coverage, DSCR, LLCR and the class debt-structuring matrix
- Forensic scorecard: Beneish M-Score, Montier C-Score, Piotroski F-Score, audit opinion, related-party red flags and optional Benford KS test on transaction-level data
- Distress suite: Altman Z'' for non-manufacturing/emerging-market firms, Ohlson O, Fulmer H, Springate, Zmijewski and Kaplan-Zingales where inputs are complete
- Optional OpenAI-generated analyst memo grounded in displayed data
- Stoxim API connector for annual financials, consolidated-only filtering, field mapping, currency/unit validation and retrieval audit trail
- Data completeness, source register, upload template and export

## Deploy / update on Streamlit Community Cloud
The app is already connected to this repository. Streamlit Community Cloud should automatically rebuild after commits. If it does not, open App settings and click Reboot.
- Repository: `Prit-Raithatha/creditlens-ai`
- Branch: `main`
- Main file: `app.py`

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Data requirements
The embedded CSV is still a FY2025–FY2026 headline starter panel, not a complete audited FY2021–FY2026 panel. Do not interpret blank metrics as zero. To activate the full model set, populate `data/creditlens_full_data_template.csv` from audited consolidated annual reports and source each row with a URL, reporting basis and source note. Use ₹ crore consistently. For prior-year model indices, include both current and prior-year columns.

Some models require specific extra inputs:
- **DSCR / LLCR:** forecast CFADS, interest, principal repayment, NPV of forecast CFADS and outstanding debt.
- **Benford:** a separate transaction-level amount population; annual financial statement aggregates are not suitable.
- **Beneish / Montier / Piotroski:** two consecutive years of consistent statement inputs.
- **Ohlson O:** GNP price index, FFO and current/prior PAT.
- **Fulmer / KZ:** model-specific historical, market and balance-sheet variables.
- **Real earnings management:** abnormal CFO, production cost and discretionary expense residuals from suitable industry-year regressions.

## Methodology cautions
- Altman Z'' is used for the IT Services / non-manufacturing universe, not the manufacturing version.
- The weighted current-ratio scenario uses illustrative realisation weights (cash 100%, receivables 80%, inventory 40%) and lets the analyst change them. These are assumptions, not verified recovery rates.
- The maturity coverage indicator compares uploaded expected inflows/outflows in 30/90/180-day buckets; it is a practical implementation of time matching, not a quoted standard formula.
- Montier C-Score is a six-flag count based on the session slide.
- Model cutoffs are reproduced from the course material. They are screening indicators, not validated Indian IT Services default probabilities.
- Missing inputs suppress a score; no synthetic values are inserted.
- AI text is optional and must be checked against original statements and model outputs.

## Stoxim financial data API

The app includes an optional Stoxim connector. Add this to Streamlit Community Cloud → App settings → Secrets (never commit the key):
```toml
STOXIM_API_KEY = "your-stoxim-api-key"
```
The free plan is advertised by Stoxim as 500 requests/day and all seven modules, while the public site advertises three years of financial history. The connector requests annual financials for the five fixed ISINs and imports only records explicitly marked consolidated, with INR currency and a recognised unit. Unspecified basis, currency, or unknown units are excluded. Missing fields remain blank. API data is held in the app session and is not committed to the repository. Check Stoxim's terms before enabling public access: its terms restrict public disclosure of raw API data and use of its data for AI/ML training, fine-tuning, evaluation or validation without written permission. Verify figures against the original exchange filing.

## AI configuration
To enable generative commentary, add this to Streamlit Community Cloud → App settings → Secrets:
```toml
OPENAI_API_KEY = "your-api-key"
```
Do not commit API keys to GitHub.

## Disclaimer
CreditLens AI is an academic prototype. It is not a credit rating, calibrated probability-of-default model, legal opinion or automated lending decision. A credit analyst must verify source statements, accounting definitions, model applicability and borrower-specific evidence.
