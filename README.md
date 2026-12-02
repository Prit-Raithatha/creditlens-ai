# CreditLens AI — IT Services Credit Intelligence

A Streamlit dashboard for analysing five Indian IT Services companies: TCS, Infosys, HCLTech, Wipro and Tech Mahindra.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Visit https://share.streamlit.io/ and sign in with GitHub.
2. Choose **New app**.
3. Select repository `Prit-Raithatha/creditlens-ai`, branch `main`, and main file `app.py`.
4. Click **Deploy**.

## Features
- Company snapshot and trend charts
- Peer benchmarking
- Credit and liquidity ratio framework
- Earnings-quality screening
- CSV upload and export
- Source register and methodology

## Data limitations
The included dataset is a headline-metric starter panel for FY2025–FY2026, not a complete five-year audited financial panel. Balance-sheet and cash-flow values are intentionally blank where not included. Missing values are not treated as zero. Operating-profit definitions may differ between issuers; read each source note. Verify every value against original filings before formal use. This prototype is not a credit rating or probability-of-default model.

## Upload schema
Required: `company`, `fiscal_year`, `revenue_cr`, `operating_profit_cr`, `pat_cr`.
Optional: `cfo_cr`, `capex_cr`, `current_assets_cr`, `current_liabilities_cr`, `total_debt_cr`, `total_equity_cr`, `total_assets_cr`, `interest_expense_cr`, `source_url`, `basis`.

See `data/source_register.csv` for issuer disclosure links and `DEPLOYMENT_CHECKLIST.md` for the remaining steps.
