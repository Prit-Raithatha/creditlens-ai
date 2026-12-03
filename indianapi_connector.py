"""IndianAPI Free-plan connector. Imports only explicitly consolidated INR annual records."""
import re
from datetime import datetime, timezone
import requests

BASE_URL = "https://stock.indianapi.in"
COMPANIES = {
    "TCS": ("Tata Consultancy Services", "TCS"),
    "Infosys": ("Infosys", "INFY"),
    "HCLTech": ("HCL Technologies", "HCLTECH"),
    "Wipro": ("Wipro", "WIPRO"),
    "Tech Mahindra": ("Tech Mahindra", "TECHM"),
}
ALIASES = {
    "revenue_cr": ["revenue", "revenue_from_operations", "total_revenue", "sales"],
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

def norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s).lower())

def walk(node, path=(), inherited_basis=""):
    if isinstance(node, dict):
        basis = inherited_basis
        for k, v in node.items():
            if norm(k) in {"basis", "reportingbasis", "statementtype", "financialstatementtype", "consolidation"} and v not in (None, ""):
                basis = str(v)
        yield node, path, basis
        for k, v in node.items():
            if isinstance(v, (dict, list)):
                yield from walk(v, path + (str(k),), basis)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, path + (str(i),), inherited_basis)

def period_of(row):
    for k, v in row.items():
        if norm(k) in {"period", "fiscalyear", "financialyear", "year", "periodend", "periodenddate", "enddate", "date"} and v:
            return str(v)
    return ""

def fiscal_year(label):
    """Normalise annual labels without mistaking ISO dates for FY ranges."""
    value = str(label).strip()
    date_match = re.search(r"^(20\\d{2})[-/](\\d{1,2})[-/](\\d{1,2})$", value)
    if date_match:
        year, month, _day = map(int, date_match.groups())
        return "FY" + str(year + 1 if month >= 4 else year)
    range_match = re.search(r"(?:FY\\s*)?(20\\d{2})\\s*[-/]\\s*(?:FY\\s*)?(\\d{2}|20\\d{2})", value, re.I)
    if range_match:
        _start, end = range_match.groups()
        return "FY" + (end if len(end) == 4 else str(2000 + int(end)))
    year_match = re.search(r"(?:FY\\s*)?(20\\d{2})", value, re.I)
    return "FY" + year_match.group(1) if year_match else ""

def find_value(row, aliases):
    if not isinstance(row, dict):
        return None
    values = {norm(k): v for k, v in row.items()}
    for alias in aliases:
        value = values.get(norm(alias))
        if isinstance(value, dict):
            value = value.get("value", value.get("amount"))
        try:
            if value not in (None, ""):
                return float(str(value).replace(",", ""))
        except (TypeError, ValueError):
            pass
    return None

def metadata(root, row, keys):
    for obj in (row, root):
        if isinstance(obj, dict):
            for k, v in obj.items():
                if norm(k) in keys and v not in (None, ""):
                    return str(v)
    return ""

def crore(value, unit):
    """Convert only explicitly recognised INR reporting units to ₹ crore."""
    u = norm(unit)
    if u in {"crore", "crores", "cr", "inrcrore", "inrcrores", "rupeecrore"}:
        return value
    if u in {"lakh", "lakhs", "inrlakh", "inrlakhs"}:
        return value / 100
    if u in {"million", "mn", "inrmillion", "inrmn"}:
        return value / 10
    if u in {"billion", "bn", "inrbillion", "inrbn"}:
        return value * 100
    if u in {"rupees", "inr", "absolute", "ones", "rs", "inrrupees"}:
        return value / 10_000_000
    return None


def fetch_company_financials(company_key, api_key, timeout=30):
    if company_key not in COMPANIES:
        raise ValueError("Unsupported company selection.")
    name, symbol = COMPANIES[company_key]
    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError("IndianAPI key is missing. Add INDIANAPI_KEY in Streamlit secrets.")
    response = requests.get(
        BASE_URL + "/stock",
        params={"name": name},
        headers={"X-Api-Key": api_key.strip(), "Accept": "application/json"},
        timeout=timeout,
    )
    if response.status_code >= 400:
        raise RuntimeError(f"IndianAPI HTTP {response.status_code}: {response.text[:250]}")
    payload = response.json()
    if isinstance(payload, dict) and payload.get("error"):
        raise RuntimeError("IndianAPI: " + str(payload["error"]))
    company_returned = str(payload.get("companyName", "")) if isinstance(payload, dict) else ""
    if not company_returned:
        raise RuntimeError("Response did not include companyName; no data imported.")
    expected = {"TCS": "tata consultancy", "Infosys": "infosys", "HCLTech": "hcl", "Wipro": "wipro", "Tech Mahindra": "tech mahindra"}[company_key]
    if expected not in company_returned.lower():
        raise RuntimeError(f"Company identity mismatch: expected {name}, received {company_returned}.")
    retrieved = datetime.now(timezone.utc).isoformat()
    rows, audit, seen = [], [], set()
    for item, path, basis in walk(payload):
        period = period_of(item)
        fy = fiscal_year(period)
        if not fy:
            continue
        pathstr = " ".join(path).lower()
        if any(x in pathstr for x in ("quarter", "quarterly", "q1", "q2", "q3", "q4", "ttm")):
            continue
        if "consolidat" not in basis.lower():
            audit.append({"company": company_key, "period": period, "status": "Excluded — consolidated basis not explicit", "basis_returned": basis or "Not stated", "path": ".".join(path)})
            continue
        currency = metadata(payload, item, {"currency", "reportingcurrency"})
        unit = metadata(payload, item, {"unit", "units", "scale", "magnitude"})
        if currency.upper() not in {"INR", "₹", "RS", "RUPEE", "RUPEES"}:
            audit.append({"company": company_key, "period": period, "status": "Excluded — INR currency not explicit", "currency": currency or "Not stated"})
            continue
        if not unit:
            audit.append({"company": company_key, "period": period, "status": "Excluded — reporting unit not explicit"})
            continue
        row = {}
        unsupported_unit_fields = []
        for field, aliases in ALIASES.items():
            raw_value = find_value(item, aliases)
            converted = crore(raw_value, unit) if raw_value is not None else None
            row[field] = converted
            if raw_value is not None and converted is None:
                unsupported_unit_fields.append(field)
        if not any(v is not None for v in row.values()):
            audit.append({"company": company_key, "period": period, "status": "Excluded — no supported financial fields or reporting unit", "unit": unit, "path": ".".join(path)})
            continue
        if fy in seen:
            audit.append({"company": company_key, "period": period, "status": "Excluded — duplicate fiscal year"})
            continue
        seen.add(fy)
        source = f"{BASE_URL}/stock?name={symbol}"
        row.update({"company": company_key, "fiscal_year": fy, "basis": "Consolidated", "source_url": source,
                    "source_note": f"IndianAPI /stock; {company_returned}; {period}; retrieved {retrieved}; {currency}; {unit}"})
        rows.append(row)
        audit.append({"company": company_key, "period": period, "status": "Imported" if not unsupported_unit_fields else "Imported with unsupported fields left blank",
                      "basis_returned": basis, "currency": currency, "unit": unit,
                      "mapped_fields": sum(v is not None for v in row.values()),
                      "unsupported_unit_fields": ", ".join(unsupported_unit_fields),
                      "retrieved_utc": retrieved, "source_url": source})
    if not audit:
        audit.append({"company": company_key, "status": "No recognisable annual statement rows found; no data imported."})
    return rows, audit, response.headers.get("X-RateLimit-Remaining", "Not supplied")
