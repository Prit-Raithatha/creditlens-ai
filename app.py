import os, math
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from indianapi_connector import COMPANIES, fetch_company_financials

st.set_page_config(page_title="CreditLens AI | Corporate Credit",page_icon="◈",layout="wide",initial_sidebar_state="expanded")
ROOT=Path(__file__).parent
DATA=ROOT/"data"
SEED=DATA/"financials_fy25_fy26.csv"
SOURCE=DATA/"source_register.csv"
FIELDS=["income_before_extraordinary_cr","total_depreciation_amortisation_cr","notes_payable_cr","current_portion_long_term_debt_cr","book_common_equity_cr","total_capital_cr","cash_short_term_investments_cr","operating_assets_cr","operating_liabilities_cr","prior_operating_assets_cr","prior_operating_liabilities_cr","prior_cash_cr","prior_marketable_securities_cr","prior_inventory_cr","prior_securities_cr","prior_total_equity_cr","revenue_cr","operating_profit_cr","ebitda_cr","pat_cr","pbt_cr","cfo_cr","cfi_cr","capex_cr","cash_cr","marketable_securities_cr","receivables_cr","inventory_cr","current_assets_cr","current_liabilities_cr","total_assets_cr","prior_total_assets_cr","total_liabilities_cr","total_debt_cr","long_term_debt_cr","total_equity_cr","retained_earnings_cr","interest_expense_cr","principal_repayment_cr","cfads_cr","projected_cfads_npv_cr","outstanding_debt_cr","cash_operating_expenses_cr","monthly_cash_inflow_cr","monthly_cash_outflow_cr","gross_profit_cr","cogs_cr","sga_cr","depreciation_cr","ppe_net_cr","securities_cr","prior_revenue_cr","prior_receivables_cr","prior_gross_profit_cr","prior_current_assets_cr","prior_ppe_net_cr","prior_depreciation_cr","prior_sga_cr","prior_current_liabilities_cr","prior_long_term_debt_cr","prior_pat_cr","prior_cfo_cr","prior_asset_turnover","shares_issued_flag","market_cap_cr","gnp_price_index","ffo_cr","dividends_cr","ppe_prior_cr","deferred_tax_assets_cr","tangible_assets_cr","average_retained_earnings_cr","average_total_assets_cr","average_total_debt_cr","average_working_capital_cr","average_tangible_assets_cr","roic_pct","incremental_invested_capital_cr","incremental_nopat_cr","retention_ratio_pct","dividend_payout_pct","dso_days","dio_days","dpo_days","cash_30d_inflows_cr","cash_30d_outflows_cr","cash_90d_inflows_cr","cash_90d_outflows_cr","cash_180d_inflows_cr","cash_180d_outflows_cr","audit_opinion_code","related_party_advances_cr","annual_cash_expenses_cr","asset_growth_pct","abnormal_cfo","abnormal_production_cost","abnormal_discretionary_expenses","prior_current_ratio"]
def n(r,k):
    try:
        x=float(r.get(k,np.nan));return x if np.isfinite(x) else np.nan
    except:return np.nan
def f(x,u="",d=2):return "—" if pd.isna(x) else f"{x:,.{d}f}{u}"
def prep(df):
    z=df.copy()
    for k in FIELDS:
        if k not in z:z[k]=np.nan
        z[k]=pd.to_numeric(z[k],errors="coerce")
    for k in ["company","fiscal_year","basis","source_url","source_note"]:
        if k not in z:z[k]=""
    z=z.sort_values(["company","fiscal_year"]).copy()
    z["operating_margin_pct"]=100*z.operating_profit_cr/z.revenue_cr
    z["ebitda_margin_pct"]=100*z.ebitda_cr/z.revenue_cr
    z["net_margin_pct"]=100*z.pat_cr/z.revenue_cr
    z["revenue_growth_pct"]=z.groupby("company").revenue_cr.pct_change()*100
    z["pat_growth_pct"]=z.groupby("company").pat_cr.pct_change()*100
    z["current_ratio"]=z.current_assets_cr/z.current_liabilities_cr
    z["quick_ratio"]=(z.current_assets_cr-z.inventory_cr)/z.current_liabilities_cr
    z["cash_ratio"]=(z.cash_cr+z.marketable_securities_cr)/z.current_liabilities_cr
    z["nwc_cr"]=z.current_assets_cr-z.current_liabilities_cr
    z["wc_days"]=z.nwc_cr/z.revenue_cr*365
    z["ocf_ratio"]=z.cfo_cr/z.current_liabilities_cr
    z["cce_pct"]=100*z.cfo_cr/z.ebitda_cr
    z["fcf_cr"]=z.cfo_cr-z.capex_cr.abs()
    avg_assets=(z.total_assets_cr+z.prior_total_assets_cr)/2
    z["sloan_pct"]=100*(z.pat_cr-z.cfo_cr)/avg_assets
    noa=z.operating_assets_cr-z.operating_liabilities_cr
    prior_noa=z.prior_operating_assets_cr-z.prior_operating_liabilities_cr
    avg_noa=(noa+prior_noa)/2
    z["bs_accrual_pct"]=100*(noa-prior_noa)/avg_noa
    z["cf_accrual_pct"]=100*(z.pat_cr-(z.cfo_cr+z.cfi_cr.abs()))/avg_noa
    z["tacr_maturity"]=(z.cash_30d_inflows_cr+z.cash_90d_inflows_cr+z.cash_180d_inflows_cr)/(z.cash_30d_outflows_cr+z.cash_90d_outflows_cr+z.cash_180d_outflows_cr)
    z["debt_equity"]=z.total_debt_cr/z.total_equity_cr
    z["debt_assets"]=z.total_debt_cr/z.total_assets_cr
    z["interest_cover"]=z.operating_profit_cr/z.interest_expense_cr.abs()
    z["roa_pct"]=100*z.pat_cr/z.total_assets_cr
    z["roe_pct"]=100*z.pat_cr/z.total_equity_cr
    z["asset_turnover"]=z.revenue_cr/z.total_assets_cr
    z["asset_growth_pct"]=100*(z.total_assets_cr/z.prior_total_assets_cr-1)
    z["prior_current_ratio"]=z.prior_current_ratio.where(z.prior_current_ratio.notna(),z.prior_current_assets_cr/z.prior_current_liabilities_cr)
    z["prior_asset_turnover"]=z.prior_asset_turnover.where(z.prior_asset_turnover.notna(),z.prior_revenue_cr/z.prior_total_assets_cr)
    z["working_capital_cr"]=z.nwc_cr
    z["cash_burn_monthly"]=z.monthly_cash_outflow_cr-z.monthly_cash_inflow_cr
    z["cash_runway_months"]=(z.cash_cr+z.marketable_securities_cr)/z.cash_burn_monthly.where(z.cash_burn_monthly>0)
    z["tacr"]=(z.cash_cr+z.marketable_securities_cr+.8*z.receivables_cr+.4*z.inventory_cr)/z.current_liabilities_cr
    z["weighted_current_ratio"]=z.tacr
    z["defensive_interval_days"]=(z.cash_cr+z.marketable_securities_cr+z.receivables_cr)/(z.cash_operating_expenses_cr/365)
    z["dscr"]=z.cfads_cr/(z.interest_expense_cr.abs()+z.principal_repayment_cr)
    z["llcr"]=z.projected_cfads_npv_cr/z.outstanding_debt_cr
    z["roic_calc_pct"]=100*z.operating_profit_cr*.75/(z.total_debt_cr+z.total_equity_cr-z.cash_cr)
    z["roiic_pct"]=100*z.incremental_nopat_cr/z.incremental_invested_capital_cr
    z["ccc_days"]=z.dso_days+z.dio_days-z.dpo_days
    return z
def beneish(r):
    req=["receivables_cr","revenue_cr","prior_receivables_cr","prior_revenue_cr","gross_profit_cr","prior_gross_profit_cr","current_assets_cr","ppe_net_cr","securities_cr","total_assets_cr","prior_current_assets_cr","prior_ppe_net_cr","prior_total_assets_cr","depreciation_cr","prior_depreciation_cr","sga_cr","prior_sga_cr","current_liabilities_cr","long_term_debt_cr","prior_current_liabilities_cr","prior_long_term_debt_cr","pat_cr","cfo_cr"]
    if any(pd.isna(n(r,k)) for k in req):return np.nan,{}
    try:
        dsri=(r.receivables_cr/r.revenue_cr)/(r.prior_receivables_cr/r.prior_revenue_cr)
        gmi=(r.prior_gross_profit_cr/r.prior_revenue_cr)/(r.gross_profit_cr/r.revenue_cr)
        aqi=(1-(r.current_assets_cr+r.ppe_net_cr+r.securities_cr)/r.total_assets_cr)/(1-(r.prior_current_assets_cr+r.prior_ppe_net_cr+r.prior_securities_cr)/r.prior_total_assets_cr)
        sgi=r.revenue_cr/r.prior_revenue_cr
        depi=(r.prior_depreciation_cr/(r.prior_ppe_net_cr+r.prior_depreciation_cr))/(r.depreciation_cr/(r.ppe_net_cr+r.depreciation_cr))
        sgai=(r.sga_cr/r.revenue_cr)/(r.prior_sga_cr/r.prior_revenue_cr)
        lvgi=((r.current_liabilities_cr+r.long_term_debt_cr)/r.total_assets_cr)/((r.prior_current_liabilities_cr+r.prior_long_term_debt_cr)/r.prior_total_assets_cr)
        tata=(r.pat_cr-r.cfo_cr)/r.total_assets_cr
        ix={"DSRI":dsri,"GMI":gmi,"AQI":aqi,"SGI":sgi,"DEPI":depi,"SGAI":sgai,"LVGI":lvgi,"TATA":tata}
        m=-4.84+.92*dsri+.528*gmi+.404*aqi+.892*sgi+.115*depi-.172*sgai+4.679*tata-.327*lvgi
        return m,ix
    except:return np.nan,{}
def montier(r):
    t={}
    t["Net income exceeds CFO"]=int(r.pat_cr>r.cfo_cr) if pd.notna(r.pat_cr) and pd.notna(r.cfo_cr) else np.nan
    cd=n(r.receivables_cr)*365/n(r.revenue_cr) if pd.notna(n(r.receivables_cr)) and n(r.revenue_cr)>0 else np.nan
    pdays=n(r.prior_receivables_cr)*365/n(r.prior_revenue_cr) if pd.notna(n(r.prior_receivables_cr)) and n(r.prior_revenue_cr)>0 else np.nan
    t["Receivable days rising"]=int(cd>pdays) if pd.notna(cd) and pd.notna(pdays) else np.nan
    invd=n(r.inventory_cr)*365/n(r.cogs_cr) if pd.notna(n(r.inventory_cr)) and n(r.cogs_cr)>0 else np.nan
    prevcogs=n(r.prior_revenue_cr)-n(r.prior_gross_profit_cr) if pd.notna(n(r.prior_revenue_cr)) and pd.notna(n(r.prior_gross_profit_cr)) else np.nan
    previnv=n(r.prior_inventory_cr) if "prior_inventory_cr" in r.index else np.nan
    previnvd=previnv*365/prevcogs if pd.notna(previnv) and pd.notna(prevcogs) and prevcogs>0 else np.nan
    t["Inventory days rising"]=int(invd>previnvd) if pd.notna(invd) and pd.notna(previnvd) else np.nan
    other=n(r.current_assets_cr)-n(r.cash_cr)-n(r.marketable_securities_cr)-n(r.receivables_cr)-n(r.inventory_cr)
    pother=n(r.prior_current_assets_cr)-n(r.prior_cash_cr)-n(r.prior_marketable_securities_cr)-n(r.prior_receivables_cr)-n(r.prior_inventory_cr) if all(pd.notna(n(r,k)) for k in ["prior_cash_cr","prior_marketable_securities_cr","prior_receivables_cr","prior_inventory_cr"]) else np.nan
    t["Other current assets rising"]=int(other>pother) if pd.notna(other) and pd.notna(pother) else np.nan
    depr=n(r.depreciation_cr)/(n(r.ppe_net_cr)+n(r.depreciation_cr)) if pd.notna(n(r.depreciation_cr)) and pd.notna(n(r.ppe_net_cr)) and (n(r.ppe_net_cr)+n(r.depreciation_cr)) else np.nan
    pdepr=n(r.prior_depreciation_cr)/(n(r.prior_ppe_net_cr)+n(r.prior_depreciation_cr)) if pd.notna(n(r.prior_depreciation_cr)) and pd.notna(n(r.prior_ppe_net_cr)) and (n(r.prior_ppe_net_cr)+n(r.prior_depreciation_cr)) else np.nan
    t["Depreciation rate falling"]=int(depr<pdepr) if pd.notna(depr) and pd.notna(pdepr) else np.nan
    t["Total asset growth >10%"]=int(r.asset_growth_pct>10) if pd.notna(r.asset_growth_pct) else np.nan
    return (sum(t.values()) if all(pd.notna(v) for v in t.values()) else np.nan),t
def piotroski(r):
    req=["pat_cr","prior_pat_cr","cfo_cr","prior_cfo_cr","total_assets_cr","prior_total_assets_cr","long_term_debt_cr","prior_long_term_debt_cr","current_ratio","prior_current_ratio","shares_issued_flag","gross_profit_cr","prior_gross_profit_cr","revenue_cr","prior_revenue_cr","asset_turnover","prior_asset_turnover"]
    if any(pd.isna(n(r,k)) for k in req):return np.nan,{}
    checks={"Positive net income":int(r.pat_cr>0),"Positive ROA":int(r.pat_cr/r.total_assets_cr>0),"Positive CFO":int(r.cfo_cr>0),"CFO exceeds PAT":int(r.cfo_cr>r.pat_cr),"Long-term debt ratio declining":int(r.long_term_debt_cr/r.total_assets_cr<r.prior_long_term_debt_cr/r.prior_total_assets_cr),"Current ratio improving":int(r.current_ratio>r.prior_current_ratio),"No new shares issued":int(r.shares_issued_flag==0),"Gross margin improving":int(r.gross_profit_cr/r.revenue_cr>r.prior_gross_profit_cr/r.prior_revenue_cr),"Asset turnover improving":int(r.asset_turnover>r.prior_asset_turnover)}
    return sum(checks.values()),checks
def distress(r):
    out={}
    wc=n(r.current_assets_cr)-n(r.current_liabilities_cr) if pd.notna(n(r.current_assets_cr)) and pd.notna(n(r.current_liabilities_cr)) else np.nan
    xs=[wc/n(r.total_assets_cr) if pd.notna(wc) and n(r.total_assets_cr) else np.nan,n(r.retained_earnings_cr)/n(r.total_assets_cr) if pd.notna(n(r.retained_earnings_cr)) and n(r.total_assets_cr) else np.nan,n(r.operating_profit_cr)/n(r.total_assets_cr) if pd.notna(n(r.operating_profit_cr)) and n(r.total_assets_cr) else np.nan,n(r.total_equity_cr)/n(r.total_liabilities_cr) if pd.notna(n(r.total_equity_cr)) and n(r.total_liabilities_cr) else np.nan]
    out["Altman Z″ service/emerging market"]=6.56*xs[0]+3.26*xs[1]+6.72*xs[2]+1.05*xs[3] if all(pd.notna(x) for x in xs) else np.nan
    if all(pd.notna(n(r,k)) for k in ["total_assets_cr","gnp_price_index","total_liabilities_cr","current_assets_cr","current_liabilities_cr","pat_cr","prior_pat_cr","ffo_cr"]) and n(r.total_assets_cr)>0 and n(r.gnp_price_index)>0 and n(r.total_liabilities_cr)>0 and n(r.current_assets_cr)>0:
        X=int(r.total_liabilities_cr>r.total_assets_cr);Y=int(r.pat_cr<0 and r.prior_pat_cr<0)
        ch=(r.pat_cr-r.prior_pat_cr)/(abs(r.pat_cr)+abs(r.prior_pat_cr)) if abs(r.pat_cr)+abs(r.prior_pat_cr)>0 else 0
        T=-1.32-.407*math.log(r.total_assets_cr/r.gnp_price_index)+6.03*r.total_liabilities_cr/r.total_assets_cr-1.43*wc/r.total_assets_cr+.0757*r.current_liabilities_cr/r.current_assets_cr-1.72*X-2.37*r.pat_cr/r.total_assets_cr-1.83*r.ffo_cr/r.total_liabilities_cr+.285*Y-.521*ch
        out["Ohlson O"]=T;out["Ohlson logistic probability %"]=100/(1+math.exp(-max(min(T,50),-50)))
    else:out["Ohlson O"]=np.nan;out["Ohlson logistic probability %"]=np.nan
    if all(pd.notna(n(r,k)) for k in ["pbt_cr","operating_profit_cr","revenue_cr","total_assets_cr","current_liabilities_cr"]) and n(r.total_assets_cr)>0 and n(r.current_liabilities_cr)>0:
        out["Springate S"]=1.03*wc/r.total_assets_cr+3.07*r.operating_profit_cr/r.total_assets_cr+.66*r.pbt_cr/r.current_liabilities_cr+.4*r.revenue_cr/r.total_assets_cr
    else:out["Springate S"]=np.nan
    if all(pd.notna(n(r,k)) for k in ["pat_cr","total_assets_cr","total_liabilities_cr","current_assets_cr","current_liabilities_cr"]) and n(r.total_assets_cr)>0 and n(r.current_liabilities_cr)>0:
        out["Zmijewski X"]=-4.336-4.513*r.pat_cr/r.total_assets_cr+5.679*r.total_liabilities_cr/r.total_assets_cr+.004*r.current_assets_cr/r.current_liabilities_cr
    else:out["Zmijewski X"]=np.nan
    fk=["average_retained_earnings_cr","average_total_assets_cr","revenue_cr","operating_profit_cr","total_equity_cr","cfo_cr","average_total_debt_cr","current_liabilities_cr","average_tangible_assets_cr","average_working_capital_cr","interest_expense_cr"]
    if all(pd.notna(n(r,k)) for k in fk) and min(r.average_total_assets_cr,r.total_equity_cr,r.average_total_debt_cr,r.average_tangible_assets_cr,r.interest_expense_cr)>0 and r.operating_profit_cr>0:
        x1=r.average_retained_earnings_cr/r.average_total_assets_cr;x2=r.revenue_cr/r.average_total_assets_cr;x3=r.operating_profit_cr/r.total_equity_cr;x4=r.cfo_cr/r.average_total_debt_cr;x5=r.average_total_debt_cr/r.total_equity_cr;x6=r.current_liabilities_cr/r.average_total_assets_cr;x7=math.log(r.average_tangible_assets_cr);x8=r.average_working_capital_cr/r.average_total_debt_cr;x9=math.log(r.operating_profit_cr)/r.interest_expense_cr
        out["Fulmer H"]=5.528*x1+.212*x2+.73*x3+1.27*x4-.12*x5+2.335*x6+.575*x7+1.083*x8+.894*x9-6.075
    else:out["Fulmer H"]=np.nan
    kzkeys=["income_before_extraordinary_cr","total_depreciation_amortisation_cr","ppe_prior_cr","market_cap_cr","total_equity_cr","book_common_equity_cr","deferred_tax_assets_cr","long_term_debt_cr","notes_payable_cr","current_portion_long_term_debt_cr","total_capital_cr","dividends_cr","cash_short_term_investments_cr"]
    if all(pd.notna(n(r,k)) for k in kzkeys) and r.ppe_prior_cr>0 and r.total_equity_cr>0 and r.total_capital_cr>0:
        cf=r.income_before_extraordinary_cr+r.total_depreciation_amortisation_cr
        q=(r.market_cap_cr+r.total_equity_cr-r.book_common_equity_cr-r.deferred_tax_assets_cr)/r.total_equity_cr
        debt=r.long_term_debt_cr+r.notes_payable_cr+r.current_portion_long_term_debt_cr
        out["Kaplan-Zingales KZ"]=-1.001909*cf/r.ppe_prior_cr+.2826389*q+3.139193*debt/r.total_capital_cr-39.3678*r.dividends_cr/r.ppe_prior_cr-1.314759*r.cash_short_term_investments_cr/r.ppe_prior_cr
    else:out["Kaplan-Zingales KZ"]=np.nan
    return out
def alerts(r):
    out=[]
    for cond,title,desc in [
    (pd.notna(r.revenue_growth_pct) and r.revenue_growth_pct<0,"Revenue decline","Revenue contracted; review customer demand, renewals and concentration."),
    (pd.notna(r.pat_growth_pct) and r.pat_growth_pct<0,"PAT decline","Reconcile operating performance, tax, finance cost and exceptional items."),
    (pd.notna(r.pat_cr) and pd.notna(r.cfo_cr) and r.pat_cr>r.cfo_cr,"Profit not converting to CFO","Investigate receivable ageing, contract assets, unbilled revenue and working capital."),
    (pd.notna(r.cce_pct) and r.cce_pct<40,"Low cash conversion efficiency","Class notes classify CCE below 40% as a major concern."),
    (pd.notna(r.current_ratio) and r.current_ratio<1,"Current ratio below 1","Current liabilities exceed current assets."),
    (pd.notna(r.interest_cover) and r.interest_cover<2,"Weak interest cover","Thin operating profit buffer over interest."),
    (pd.notna(r.sloan_pct) and r.sloan_pct>10,"High accrual intensity","Review cash earnings quality and working-capital movements."),
    (pd.notna(r.asset_growth_pct) and r.asset_growth_pct>10,"Rapid asset growth","Reconcile asset growth to sales, capex and acquisitions.")]:
        if cond:out.append((title,desc))
    return out

st.markdown("""<style>
.block-container{padding-top:1.2rem;max-width:1580px}
[data-testid="stSidebar"]{background:#12243a}[data-testid="stSidebar"] *{color:#e8eff6}
.brand{font-size:22px;font-weight:800;color:white;margin-bottom:3px}.brand small{display:block;font-size:10px;letter-spacing:2px;color:#9ab7c8}
.hero{background:linear-gradient(115deg,#12243a,#1d5065);padding:24px 28px;border-radius:16px;color:white;margin:5px 0 16px}
.hero h1{color:white;font-size:29px;margin:4px 0}.hero p{color:#d5e4ed;margin:0}
div[data-testid="stMetric"]{border:1px solid #e5eaf0;border-radius:12px;padding:13px 15px;background:white}
.stTabs [data-baseweb="tab-list"]{gap:8px}
</style>""",unsafe_allow_html=True)
with st.sidebar:
    st.markdown('<div class="brand">◈ CREDITLENS AI<small>CORPORATE CREDIT INTELLIGENCE</small></div>',unsafe_allow_html=True)
    page=st.radio("WORKSPACE",["Executive cockpit","Liquidity & working capital","Cash flow & earnings quality","Solvency & debt structuring","Forensic scorecard","Distress models","AI analyst","Data & audit trail","IndianAPI API integration"])
    st.divider()
    upload=st.file_uploader("Upload audited financial panel",type=["csv"])
    st.caption("Consolidated annual data · ₹ crore · no imputation")
    st.markdown("---")
    st.caption("IndianAPI financial data connector")
    try:
        indianapi_key = st.secrets.get("INDIANAPI_KEY", "")
    except Exception:
        indianapi_key = os.getenv("INDIANAPI_KEY", "")
    if st.button("Fetch five companies from IndianAPI", disabled=not bool(indianapi_key), use_container_width=True):
        imported, audit_rows, remaining = [], [], "Not supplied"
        progress = st.progress(0)
        for idx, company_name in enumerate(COMPANIES):
            try:
                rows, audits, remaining = fetch_company_financials(company_name, indianapi_key)
                imported.extend(rows)
                audit_rows.extend(audits)
            except Exception as exc:
                audit_rows.append({"company": company_name, "status": f"API request failed: {type(exc).__name__}: {str(exc)[:220]}"})
            progress.progress((idx + 1) / len(COMPANIES))
        st.session_state["indianapi_rows"] = imported
        st.session_state["indianapi_audit"] = audit_rows
        st.session_state["indianapi_remaining"] = remaining
        st.session_state["indianapi_last_fetch_utc"] = pd.Timestamp.utcnow().isoformat()
        st.rerun()
    if not indianapi_key:
        st.caption("Add INDIANAPI_KEY in Streamlit Cloud → App settings → Secrets.")

try:raw=pd.read_csv(upload) if upload else pd.read_csv(SEED)
except Exception as e:st.error(f"Could not load data: {e}");st.stop()
if st.session_state.get("indianapi_rows"):
    api_panel = pd.DataFrame(st.session_state["indianapi_rows"])
    raw = pd.concat([raw, api_panel], ignore_index=True, sort=False)
    raw = raw.drop_duplicates(subset=["company", "fiscal_year"], keep="last")
d=prep(raw)
if not {"company","fiscal_year","revenue_cr"}.issubset(d.columns):st.error("Required fields: company, fiscal_year, revenue_cr");st.stop()
co=sorted(d.company.dropna().unique())
with st.sidebar:
    company=st.selectbox("Borrower",co)
    years=sorted(d[d.company==company].fiscal_year.astype(str).unique(),reverse=True)
    year=st.selectbox("Financial year",years)
    peerlist=st.multiselect("Peer universe",co,default=co)
r=d[(d.company==company)&(d.fiscal_year.astype(str)==str(year))].iloc[-1]
hist=d[d.company==company].sort_values("fiscal_year")
fl=alerts(r)
st.markdown('<div class="hero"><div style="font-size:11px;letter-spacing:2px;color:#a9d9df;font-weight:700">BANK CREDIT ANALYST WORKSPACE</div><h1>Borrower risk & financial integrity</h1><p>Five-company Indian IT Services coverage · Evidence-led assessment · FY reporting</p></div>',unsafe_allow_html=True)
st.caption(f"Borrower: {company} | Period: {year} | Basis: {r.basis or 'Not specified'} | ₹ crore unless noted")
if page=="Executive cockpit":
    a,b,c,e=st.columns(4);a.metric("Revenue",f(r.revenue_cr," cr",0));b.metric("Revenue growth",f(r.revenue_growth_pct,"%"));c.metric("Operating margin",f(r.operating_margin_pct,"%"));e.metric("PAT",f(r.pat_cr," cr",0))
    l,rr=st.columns([1.4,1])
    with l:
        x=hist.melt(id_vars="fiscal_year",value_vars=["revenue_cr","operating_profit_cr","pat_cr"],var_name="Metric",value_name="₹ crore")
        fig=px.line(x,x="fiscal_year",y="₹ crore",color="Metric",markers=True);fig.update_layout(template="plotly_white",height=330);st.plotly_chart(fig,use_container_width=True)
    with rr:
        st.markdown("#### Credit analyst alerts")
        if fl:
            for t,dsc in fl:st.warning(f"**{t}** — {dsc}")
        else:st.info("No triggered rule from available data. Missing inputs may conceal risks.")
        cov=100*d[d.company==company][FIELDS].notna().mean().mean();st.progress(int(cov),text=f"{cov:.1f}% optional-field completeness")
    p=d[(d.company.isin(peerlist))&(d.fiscal_year.astype(str)==str(year))]
    if not p.empty:
        fig=px.bar(p,x="company",y="revenue_cr",color="company",text_auto=".3s");fig.update_layout(template="plotly_white",showlegend=False,height=280);st.plotly_chart(fig,use_container_width=True)
elif page=="Liquidity & working capital":
    st.markdown("### Liquidity dashboard")
    for labels,keys in [(["Current ratio","Quick ratio","Cash ratio","Operating cash flow ratio"],["current_ratio","quick_ratio","cash_ratio","ocf_ratio"]),(["Working capital days","Weighted current ratio","Time-adjusted current ratio","Defensive interval days"],["wc_days","weighted_current_ratio","tacr","defensive_interval_days"])]:
        cols=st.columns(4)
        for col,label,key in zip(cols,labels,keys):col.metric(label,f(r.get(key,np.nan)," days" if "days" in key else "x"))
    if pd.notna(r.current_ratio) and pd.notna(r.ocf_ratio) and r.current_ratio>=1 and r.ocf_ratio<.2:st.error("Liquidity divergence: balance-sheet current ratio appears adequate, but operating cash flow coverage is weak. Do not rely on current ratio alone.")
    st.markdown("#### Weighted / time-adjusted liquidity scenario")
    st.caption("Class example realisation weights: cash 100%, receivables 80%, inventory 40%. These are adjustable assumptions, not observed recovery rates.")
    cw=st.slider("Cash realisation weight (%)",0,100,100);rw=st.slider("Receivables realisation weight (%)",0,100,80);iw=st.slider("Inventory realisation weight (%)",0,100,40)
    w=(n(r,"cash_cr")*cw/100+n(r,"marketable_securities_cr")*cw/100+n(r,"receivables_cr")*rw/100+n(r,"inventory_cr")*iw/100)/n(r,"current_liabilities_cr") if pd.notna(n(r,"current_liabilities_cr")) and n(r,"current_liabilities_cr") else np.nan
    st.metric("Scenario-weighted liquidity coverage",f(w,"x"))
    st.metric("Time-adjusted maturity coverage",f(r.tacr_maturity,"x"))
    st.markdown("#### Working capital & cash cycle")
    st.dataframe(pd.DataFrame({"Metric":["DSO","DIO","DPO","CCC = DIO + DSO − DPO","NWC / Sales × 365"],"Value":[r.dso_days,r.dio_days,r.dpo_days,r.ccc_days,r.wc_days],"Unit":["days"]*5}),use_container_width=True,hide_index=True)
    st.dataframe(pd.DataFrame({"Metric":["Monthly cash burn","Cash runway"],"Value":[r.cash_burn_monthly,r.cash_runway_months],"Unit":["₹ cr/month","months"]}),use_container_width=True,hide_index=True)
    st.dataframe(pd.DataFrame({"Horizon":["0–30 days","31–90 days","91–180 days"],"Inflows":[r.cash_30d_inflows_cr,r.cash_90d_inflows_cr,r.cash_180d_inflows_cr],"Outflows":[r.cash_30d_outflows_cr,r.cash_90d_outflows_cr,r.cash_180d_outflows_cr]}),use_container_width=True,hide_index=True)
    st.caption("Weighted current ratio uses illustrative realisation weights. Time-adjusted maturity coverage compares expected inflows and outflows in the selected 180-day buckets; it is a product implementation of the session concept, not a quoted statutory formula.")
elif page=="Cash flow & earnings quality":
    cols=st.columns(4)
    for col,label,key,unit in zip(cols,["CCE (CFO/EBITDA)","Sloan / TATA accrual","Balance-sheet accrual","Cash-flow accrual"],["cce_pct","sloan_pct","bs_accrual_pct","cf_accrual_pct"],["%","%","%","%"]):col.metric(label,f(r.get(key,np.nan),unit))
    st.markdown("#### Accrual quality matrix")
    bs,cf=r.bs_accrual_pct,r.cf_accrual_pct
    if pd.notna(bs) and pd.notna(cf):
        if bs<10 and cf<10:st.success("Low BS + low CF accrual: stronger earnings-quality signal.")
        elif bs>=10 and cf>=10:st.error("High BS + high CF accrual: serious earnings-quality concern; investigate earnings and asset build-up.")
        elif bs<10 and cf>=10:st.warning("Low BS + high CF accrual: investigate cash-flow timing and working-capital movements.")
        else:st.warning("High BS + low CF accrual: investigate operating asset changes and investment cycle.")
    else:st.info("Requires current/prior operating assets, PAT, CFO and CFI. Missing inputs are not scored.")
    st.markdown("#### Earnings management pathways")
    st.dataframe(pd.DataFrame([["Accrual-based","Estimates/provisions such as doubtful debts and depreciation","Receivable ageing, provisions, depreciation policy"],["Real earnings management","Discounting, production and discretionary spend decisions","Abnormal CFO, production costs and discretionary expenses"],["Classification shifting","Move items between operating and non-operating categories","Reconcile core operating earnings to reported P&L"]],columns=["Type","Mechanism","Credit analyst test"]),use_container_width=True,hide_index=True)
    if all(pd.notna(n(r,k)) for k in ["abnormal_cfo","abnormal_production_cost","abnormal_discretionary_expenses"]):
        st.metric("Aggregate REM signal (class direction)",f(-r.abnormal_cfo+r.abnormal_production_cost-r.abnormal_discretionary_expenses))
    else:st.info("REM residuals require suitable industry-year regressions; upload independently estimated abnormal CFO, production-cost and discretionary-expense residuals.")
    st.metric("ROIC",f(r.roic_pct,"%"));st.metric("ROIIC",f(r.roiic_pct,"%"));st.metric("Retention ratio",f(r.retention_ratio_pct,"%"));st.metric("Dividend payout",f(r.dividend_payout_pct,"%"))
elif page=="Solvency & debt structuring":
    cols=st.columns(4)
    for col,label,key in zip(cols,["Debt/equity","Debt/assets","Interest cover","DSCR"],["debt_equity","debt_assets","interest_cover","dscr"]):col.metric(label,f(r.get(key,np.nan),"x"))
    st.metric("LLCR",f(r.llcr,"x"))
    st.caption("DSCR = CFADS / (interest + principal). LLCR = NPV of projected CFADS / outstanding debt. Do not substitute EBITDA or historical CFO.")
    cashrich=pd.notna(r.cfo_cr) and r.cfo_cr>0 and pd.notna(r.cash_cr) and r.cash_cr>0
    assetrich=pd.notna(r.total_assets_cr) and pd.notna(r.total_liabilities_cr) and r.total_assets_cr>r.total_liabilities_cr
    approach=("Cash Rich + Asset Rich","Debt sculpting","Match repayments to cash flow pattern") if cashrich and assetrich else ("Cash Rich + Asset Poor","Debt avalanche","Prioritise expensive debt") if cashrich else ("Cash Poor + Asset Rich","Debt sizing","Conservative debt sizing with coverage buffer") if assetrich else ("Cash Poor + Asset Poor","Debt snowball","Gradual exposure reduction")
    st.markdown("#### Debt structuring matrix")
    st.dataframe(pd.DataFrame([{"Cash": "Rich" if cashrich else "Poor","Assets":"Rich" if assetrich else "Poor","Quadrant":approach[0],"Class approach":approach[1],"Rationale":approach[2]}]),use_container_width=True,hide_index=True)
    st.dataframe(pd.DataFrame([["Cash Rich","Asset Rich","Debt sculpting","Align principal repayment with cash flow pattern"],["Cash Rich","Asset Poor","Debt avalanche","Use cash strength to reduce costly debt"],["Cash Poor","Asset Rich","Debt sizing","Preserve debt-service buffer"],["Cash Poor","Asset Poor","Debt snowball","Gradual reduction and close monitoring"]],columns=["Cash","Asset","Approach","Rationale"]),use_container_width=True,hide_index=True)
    st.write("Review debt maturity, covenant headroom, guarantees, contingent liabilities, security cover, refinancing concentration and downside CFADS before facility approval.")
elif page=="Forensic scorecard":
    m,mi=beneish(r);c,ci=montier(r);fs,fi=piotroski(r)
    cols=st.columns(3);cols[0].metric("Beneish M-Score",f(m));cols[1].metric("Montier C-Score",f(c," / 6",0));cols[2].metric("Piotroski F-Score",f(fs," / 9",0))
    st.markdown("#### Beneish M-Score (eight indices)")
    st.dataframe(pd.DataFrame({"Index":list(mi.keys()),"Value":list(mi.values())}),use_container_width=True,hide_index=True)
    if pd.notna(m):st.warning("Above −2.22: manipulation-risk flag under the class threshold; not proof of manipulation." if m> -2.22 else "Below −2.22: lower manipulation signal under the class threshold; not proof of clean accounts.")
    else:st.info("Requires complete current and prior-year statement inputs for all eight indices.")
    st.markdown("#### Montier C-Score (six class red flags)")
    st.dataframe(pd.DataFrame({"Test":list(ci.keys()),"Flag":list(ci.values())}),use_container_width=True,hide_index=True)
    st.caption("Six indicators: net income/CFO divergence; rising receivable days; rising inventory days; rising other current assets; falling depreciation relative to gross fixed assets; total asset growth above 10%. C-Score is a count, not proof of fraud.")
    st.markdown("#### Piotroski F-Score (nine tests)")
    st.dataframe(pd.DataFrame({"Criterion":list(fi.keys()),"Point":list(fi.values())}),use_container_width=True,hide_index=True)
    st.caption("Profitability (4), leverage/liquidity/funding (3), operating efficiency (2). Higher scores indicate stronger fundamentals.")
    st.markdown("#### Audit opinion & governance")
    st.write("Audit opinion: 1 Unqualified, 2 Qualified, 3 Adverse, 4 Disclaimer. Review RPTs, related-party advances, circular fund flows, shell entities, bank trail, GST/customer verification, consolidation and arm’s-length pricing.")
    st.metric("Audit opinion code",f(r.audit_opinion_code,"",0))
    st.metric("Related-party advances / revenue",f(100*r.related_party_advances_cr/r.revenue_cr if pd.notna(r.related_party_advances_cr) and pd.notna(r.revenue_cr) and r.revenue_cr else np.nan,"%"))
    st.markdown("#### Benford’s Law")
    tx=st.file_uploader("Separate transaction-level CSV for Benford test",type=["csv"],key="benford")
    if tx:
        t=pd.read_csv(tx);cols=t.select_dtypes(include="number").columns
        if len(cols):
            csel=st.selectbox("Amount column",cols);v=t[csel].dropna().abs();v=v[v>0];dig=v.astype(str).str.replace(".","",regex=False).str.lstrip("0").str[0];dig=dig[dig.isin(list("123456789"))]
            if len(dig)>=100:
                obs=dig.value_counts(normalize=True).reindex(list("123456789"),fill_value=0).values;exp=np.array([math.log10(1+1/i) for i in range(1,10)]);ks=max(abs(np.cumsum(obs)-np.cumsum(exp)));cut=1.36/math.sqrt(len(dig))
                st.metric("KS statistic",f"{ks:.4f}");st.metric("Cut-off 1.36/√n",f"{cut:.4f}");st.bar_chart(pd.DataFrame({"Observed":obs,"Expected":exp},index=list("123456789")))
                st.warning("KS exceeds cutoff: investigate population and transactions; anomaly flag only." if ks>cut else "KS is within cutoff; this does not prove the data is clean.")
            else:st.info("At least 100 valid non-zero amounts required for this screen.")
        else:st.error("Upload a numeric transaction amount column.")
elif page=="Distress models":
    models=distress(r);st.markdown("### Financial distress model suite")
    st.dataframe(pd.DataFrame({"Model":list(models.keys()),"Output":list(models.values())}),use_container_width=True,hide_index=True)
    z=models.get("Altman Z″ service/emerging market",np.nan)
    if pd.notna(z):st.info("Altman Z″ class zones: Safe >2.60; Grey 1.10–2.60; Distress <1.10. Result: "+("Safe" if z>2.6 else "Grey" if z>=1.1 else "Distress"))
    if pd.notna(models.get("Ohlson logistic probability %",np.nan)):st.caption(f"Ohlson logistic transformation: {models['Ohlson logistic probability %']:.1f}%. Not a calibrated Indian IT-services probability of default.")
    st.warning("Altman Z″ selected for service/non-manufacturing coverage. Springate, Zmijewski, Fulmer H and Ohlson O are shown only when required inputs exist. Do not average models without validation.")
elif page=="AI analyst":
    evidence={k:(None if pd.isna(r.get(k,np.nan)) else float(r.get(k))) for k in ["revenue_cr","revenue_growth_pct","operating_margin_pct","pat_cr","pat_growth_pct","current_ratio","quick_ratio","ocf_ratio","cce_pct","sloan_pct","debt_equity","interest_cover","dscr","llcr"]}
    prompt = (
        "Act as a cautious bank credit analyst. Use only supplied evidence. Do not invent data or causes. "
        "Separate facts from hypotheses. Provide credit view, strengths, watchpoints, missing documents and recommended next action.\\n"
        + str(evidence) + "\\nAlerts: " + str(fl)
    )
    key=None
    try:key=st.secrets.get("OPENAI_API_KEY")
    except Exception:key=os.getenv("OPENAI_API_KEY")
    if key:
        try:
            from openai import OpenAI
            out=OpenAI(api_key=key).responses.create(model="gpt-4.1-mini",input=prompt)
            st.markdown(out.output_text);st.caption("AI narrative grounded in the selected financial row and alert engine.")
        except Exception as e:st.error(f"AI request failed: {e}")
    else:
        st.info("To enable generative commentary, add OPENAI_API_KEY under Streamlit Cloud → App settings → Secrets. All rule-based ratios and forensic models work without an API key.")
        for title,desc in fl:st.warning(f"**{title}** — {desc}")
        if not fl:st.write("No rule trigger from available inputs. This is not a clean bill of health.")
    with st.expander("Evidence passed to AI"):st.json(evidence)
elif page=="IndianAPI API integration":
    st.markdown("### IndianAPI · live financial data connector")
    st.caption("Fetch annual financial statements for TCS, Infosys, HCLTech, Wipro and Tech Mahindra.")
    st.info("First add your IndianAPI key under Streamlit Cloud → Manage app → Settings → Secrets. Use the exact key name shown below.")
    st.code('INDIANAPI_KEY = "your_actual_api_key"', language="toml")
    try:
        indianapi_key = st.secrets.get("INDIANAPI_KEY", "")
    except Exception:
        indianapi_key = os.getenv("INDIANAPI_KEY", "")
    if indianapi_key:
        st.success("IndianAPI API key detected.")
    else:
        st.warning("No IndianAPI API key detected. Add it to App settings → Secrets, save, and reboot.")
    if st.button("Fetch financial data for all five companies", type="primary", disabled=not bool(indianapi_key), use_container_width=True):
        imported, audit_rows, remaining = [], [], "Not supplied"
        progress = st.progress(0)
        status = st.empty()
        for idx, company_name in enumerate(COMPANIES):
            status.write(f"Requesting {company_name}…")
            try:
                rows, audits, remaining = fetch_company_financials(company_name, indianapi_key)
                imported.extend(rows)
                audit_rows.extend(audits)
            except Exception as exc:
                audit_rows.append({"company": company_name, "status": f"API request failed: {type(exc).__name__}: {str(exc)[:220]}"})
            progress.progress((idx + 1) / len(COMPANIES))
        st.session_state["indianapi_rows"] = imported
        st.session_state["indianapi_audit"] = audit_rows
        st.session_state["indianapi_remaining"] = remaining
        st.session_state["indianapi_last_fetch_utc"] = pd.Timestamp.utcnow().isoformat()
        status.write("Fetch completed. Review the validation audit below.")
        st.rerun()
    st.markdown("#### Supported companies and identifiers")
    st.dataframe(pd.DataFrame([{"Company": k, "ISIN": v[1]} for k, v in COMPANIES.items()]), use_container_width=True, hide_index=True)
    if st.session_state.get("indianapi_rows"):
        api_panel = pd.DataFrame(st.session_state["indianapi_rows"])
        st.success(f"Imported {len(api_panel)} consolidated annual company-period rows into this session.")
        st.caption("Last fetch (UTC): " + str(st.session_state.get("indianapi_last_fetch_utc", "Not recorded")))
        display_cols = [c for c in ["company", "fiscal_year", "basis", "source_url", "source_note"] + FIELDS if c in api_panel.columns]
        st.dataframe(api_panel[display_cols], use_container_width=True, hide_index=True)
        st.download_button("Download mapped CreditLens panel", api_panel.to_csv(index=False).encode("utf-8"), "creditlens_indianapi_mapped.csv", "text/csv")
    else:
        st.info("No live financial records have been fetched in this session yet.")
    if st.session_state.get("indianapi_audit"):
        st.markdown("#### API source and validation audit")
        st.dataframe(pd.DataFrame(st.session_state["indianapi_audit"]), use_container_width=True, hide_index=True)
        st.caption("Remaining requests reported by IndianAPI: " + str(st.session_state.get("indianapi_remaining", "Not supplied")))
    st.warning("The free plan is advertised as 500 requests/day and three years of financial history. Actual company coverage and field availability must be confirmed by a live response. Missing fields remain blank; verify returned values against audited exchange filings.")
elif page=="Data & audit trail":
    st.metric("Company-year observations",len(d))
    comp=pd.DataFrame({"Field":FIELDS,"Populated rows":[int(d[k].notna().sum()) for k in FIELDS],"Coverage %":[round(d[k].notna().mean()*100,1) for k in FIELDS]})
    st.dataframe(comp,use_container_width=True,hide_index=True)
    if SOURCE.exists():st.markdown("#### Source register");st.dataframe(pd.read_csv(SOURCE),use_container_width=True,hide_index=True)
    template=pd.DataFrame(columns=["company","fiscal_year","basis","source_url"]+FIELDS)
    st.download_button("Download complete audited-data template",template.to_csv(index=False).encode(),file_name="creditlens_full_data_template.csv",mime="text/csv")
    st.download_button("Download calculated panel",d.to_csv(index=False).encode(),file_name="creditlens_calculated_panel.csv",mime="text/csv")
    st.markdown("#### Required evidence")
    st.write("Annual reports and audited consolidated statements; notes on receivables, contract assets, provisions, related parties, contingent liabilities, debt maturity, auditor qualifications and cash flow. Benford requires transaction-level data. DSCR/LLCR require forward CFADS and debt service. REM residuals require industry-year regressions.")
st.divider();st.caption("CreditLens AI v2.1 | IndianAPI connector update | Academic decision-support prototype | Not a credit rating, calibrated PD or automated lending approval.")
