"""Stoxim REST connector for CreditLens AI.

Only annual, explicitly consolidated records are admitted to the credit panel.
Unknown fields and missing values remain blank; raw API payloads are not exported.
"""
import os
import re
from datetime import datetime, timezone
from urllib.parse import quote

import requests

BASE_URL = "https://api.stoxim.in/v1"
COMPANIES = {
    "TCS": ("Tata Consultancy Services", "INE467B01029"),
    "Infosys": ("Infosys Limited", "INE009A01021"),
    "HCLTech": ("HCL Technologies", "INE860A01027"),
    "Wipro": ("Wipro Limited", "INE075A01022"),
    "Tech Mahindra": ("Tech Mahindra Limited", "INE669C01036"),
}

# Explicit aliases only. No inferred/fabricated line items.
ALIASES = {
    "revenue_cr": ["revenue", "revenue_from_operations", "total_revenue", "revenue_from_operations_including_other_income"],
    "operating_profit_cr": ["operating_profit", "ebit", "profit_from_operations"],
    "ebitda_cr": ["ebitda"],
    "pat_cr": ["pat", "net_income", "profit_after_tax", "profit_for_the_period", "net_profit"],
    "pbt_cr": ["pbt", "profit_before_tax"],
    "cfo_cr": ["cash_from_operating_activities", "cash_flow_from_operating_activities", "operating_cash_flow", "cfo"],
    "cfi_cr": ["cash_from_investing_activities", "cash_flow_from_investing_activities", "investing_cash_flow", "cfi"],
    "capex_cr": ["capital_expenditure", "capex", "purchase_of_property_plant_equipment"],
    "cash_cr": ["cash_and_cash_equivalents", "cash_and_bank_balances", "cash"],
    "marketable_securities_cr": ["current_investments", "short_term_investments", "marketable_securities"],
    "receivables_cr": ["trade_receivables", "trade_and_other_receivables", "accounts_receivable"],
    "inventory_cr": ["inventories", "inventory"],
    "current_assets_cr": ["total_current_assets", "current_assets"],
    "current_liabilities_cr": ["total_current_liabilities", "current_liabilities"],
    "total_assets_cr": ["total_assets"],
    "total_liabilities_cr": ["total_liabilities"],
    "total_debt_cr": ["total_debt", "borrowings", "total_borrowings"],
    "long_term_debt_cr": ["long_term_borrowings", "non_current_borrowings", "long_term_debt"],
    "total_equity_cr": ["total_equity", "total_equity_attributable_to_owners", "shareholders_equity"],
    "retained_earnings_cr": ["retained_earnings", "other_equity"],
    "interest_expense_cr": ["finance_costs", "finance_cost", "interest_expense"],
    "gross_profit_cr": ["gross_profit"],
    "cogs_cr": ["cost_of_goods_sold", "cost_of_revenue", "cost_of_materials_consumed"],
    "sga_cr": ["selling_general_administrative", "selling_distribution_and_administrative_expenses", "other_expenses"],
    "depreciation_cr": ["depreciation_and_amortisation", "depreciation_amortization", "depreciation"],
    "ppe_net_cr": ["property_plant_equipment_net", "property_plant_and_equipment", "net_ppe"],
}

def _norm_key(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())

def _find_value(obj, aliases):
    if not isinstance(obj, dict):
        return None
    lookup = {_norm_key(k): v for k, v in obj.items()}
    for alias in aliases:
        value = lookup.get(_norm_key(alias))
        if value is not None and value != "":
            try:
                return float(str(value).replace(",", ""))
            except (TypeError, ValueError):
                continue
    return None

def _flatten_payload(payload):
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if not isinstance(payload, dict):
        return []
    # Common envelope / pagination shapes.
    for key in ("items", "results", "financials", "periods", "records"):
        value = payload.get(key)
        if isinstance(value, list):
            return [x for x in value if isinstance(x, dict)]
    data = payload.get("data")
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        for key in ("items", "results", "financials", "periods", "records"):
            value = data.get(key)
            if isinstance(value, list):
                return [x for x in value if isinstance(x, dict)]
        return [data]
    return [payload]

def _period_label(record):
    for key in ("period_label", "period", "fiscal_year", "financial_year", "year", "period_end", "period_end_date", "end_date"):
        value = record.get(key)
        if value:
            return str(value)
    return ""

def _fiscal_year(label):
    match = re.search(r"(?:FY\s*)?(20\d{2})\s*(?:[-/]\s*(?:FY\s*)?(\d{2,4}))?", label, re.I)
    if match:
        first, second = match.groups()
        if second:
            end = int(second) if len(second) == 4 else 2000 + int(second)
            return f"FY{end}"
        return f"FY{int(first)}"
    match = re.search(r"(20\d{2})[-/](\d{2})[-/](\d{2})", label)
    if match:
        y, m, _ = map(int, match.groups())
        return f"FY{y + 1 if m >= 4 else y}"
    return ""

def fetch_company_financials(company_key, api_key, timeout=30):
    if company_key not in COMPANIES:
        raise ValueError("Unsupported company selection.")
    _, isin = COMPANIES[company_key]
    url = f"{BASE_URL}/financials/{quote(isin)}"
    response = requests.get(
        url,
        headers={"X-API-Key": api_key, "Accept": "application/json"},
        params={"period_type": "annual", "limit": 5},
        timeout=timeout,
    )
    if response.status_code == 401:
        raise RuntimeError("Stoxim rejected the API key (HTTP 401). Check the secret.")
    if response.status_code == 403:
        raise RuntimeError("Stoxim denied this endpoint for the current plan (HTTP 403).")
    if response.status_code == 404:
        raise RuntimeError(f"No Stoxim financials endpoint record found for {company_key} ({isin}).")
    if response.status_code == 429:
        raise RuntimeError("Stoxim daily request limit reached (HTTP 429). Try again after the reset.")
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, dict) and payload.get("status") not in (None, "success", "ok"):
        raise RuntimeError(f"Stoxim API returned status: {payload.get('status')}")
    records = _flatten_payload(payload)
    output, audit = [], []
    retrieved = datetime.now(timezone.utc).isoformat()
    for item in records:
        period = _period_label(item)
        fiscal_year = _fiscal_year(period)
        period_type = str(item.get("period_type", item.get("frequency", "annual"))).lower()
        if not fiscal_year or ("quarter" in period_type) or ("q1" in period.lower() or "q2" in period.lower() or "q3" in period.lower() or "q4" in period.lower()):
            continue
        basis = str(item.get("basis", item.get("report_type", item.get("financial_statement_type", "")))).strip()
        basis_norm = basis.lower()
        # Consolidated only: don't silently substitute standalone or unknown basis.
        if "consolidat" not in basis_norm:
            audit.append({"company": company_key, "period": period, "status": "Excluded — consolidated basis not explicitly identified", "basis_returned": basis or "Not stated"})
            continue
        row = {key: _find_value(item, aliases) for key, aliases in ALIASES.items()}
        # Currency/unit must be explicit before converting to ₹ crore.
        currency = str(item.get("currency", item.get("reporting_currency", ""))).upper()
        unit = str(item.get("unit", item.get("units", item.get("scale", "")))).lower()
        if currency not in ("INR", "₹", "RS", "RUPEE", "RUPEES"):
            audit.append({"company": company_key, "period": period, "status": "Excluded — reporting currency not confirmed as INR", "basis_returned": basis, "currency_returned": currency or "Not stated"})
            continue
        if "crore" in unit or "cr" == unit:
            factor = 1.0
        elif "lakh" in unit:
            factor = 0.01
        elif "million" in unit or unit == "mn":
            factor = 0.1
        elif "billion" in unit or unit == "bn":
            factor = 100.0
        elif unit in ("", "rupees", "inr", "absolute", "ones"):
            # API examples return absolute INR; treat absent unit as absolute only
            # when the provider metadata explicitly says INR.
            factor = 1e-7
        else:
            audit.append({"company": company_key, "period": period, "status": "Excluded — unknown unit", "unit_returned": unit})
            continue
        row = {k: (v * factor if v is not None else None) for k, v in row.items()}
        row.update({
            "company": company_key, "fiscal_year": fiscal_year, "basis": "Consolidated",
            "source_url": url, "source_note": f"Stoxim API; ISIN {isin}; period {period}; retrieved {retrieved}; currency INR; unit {unit or 'assumed absolute INR from INR metadata'}",
        })
        populated = sum(v is not None for v in row.values() if isinstance(v, (int, float)))
        if populated == 0:
            audit.append({"company": company_key, "period": period, "status": "Excluded — no recognised financial fields"})
            continue
        output.append(row)
        audit.append({"company": company_key, "period": period, "status": "Imported", "basis_returned": basis, "currency": currency, "unit": unit or "absolute INR", "mapped_fields": populated, "retrieved_utc": retrieved, "source_url": url})
    return output, audit, response.headers.get("X-RateLimit-Remaining", "Not supplied")
