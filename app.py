import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="CreditLens AI | Phase 1", page_icon="🛡️", layout="wide")
st.markdown("""
<style>
.main {background:#f5f7fb}
.block-container {padding-top:1.4rem}
.hero {background:linear-gradient(110deg,#10243a,#1d4565);padding:24px 28px;border-radius:18px;color:white}
.hero h1 {color:white;margin:0}
.hero p {color:#d8e5ef;margin:6px 0 0}
.kpi {background:white;padding:16px;border-radius:14px;border:1px solid #e7ebf0}
.small {color:#667085;font-size:12px}
</style>
""", unsafe_allow_html=True)

DATA = Path(__file__).parent / "tata_steel_consolidated_fy22_fy26.csv"
df = pd.read_csv(DATA)
latest = df.iloc[-1]
prev = df.iloc[-2]

st.markdown('<div class="hero"><h1>🛡️ CreditLens AI</h1><p>Corporate Credit Intelligence • Financial Analysis • Forensic Readiness</p><p><b>Demonstration borrower:</b> Tata Steel Limited (Consolidated) | FY2022–FY2026 | ₹ crore unless stated</p></div>', unsafe_allow_html=True)
st.caption("Phase 1 prototype • Publicly sourced historical financial data • Not a credit rating or lending decision")

with st.sidebar:
    st.header("Borrower workspace")
    st.selectbox("Demonstration company", ["Tata Steel Limited (Consolidated)"], index=0)
    year = st.selectbox("Analysis year", df["financial_year"].tolist(), index=len(df)-1)
    selected = df[df.financial_year == year].iloc[0]
    st.divider()
    st.markdown("**Data coverage**")
    st.success("5 financial years loaded")
    st.warning("Forensic score inputs are incomplete; unsupported scores are withheld.")
    st.markdown("[Screener source](https://www.screener.in/company/TATASTEEL/consolidated/)")
    st.markdown("[Tata Steel FY26 financial highlights](https://www.tatasteel.com/investors/integrated-report-2025-26/pdf/Financial%20Highlights.pdf)")

st.subheader("Executive credit snapshot")
k1,k2,k3,k4,k5 = st.columns(5)
k1.metric("Revenue", f"₹{selected.revenue_from_operations_cr:,.0f} Cr", f"{(selected.revenue_from_operations_cr/prev.revenue_from_operations_cr-1)*100:+.1f}% YoY" if year!="FY2022" else None)
k2.metric("Operating profit*", f"₹{selected.operating_profit_ebitda_proxy_cr:,.0f} Cr")
k3.metric("CFO", f"₹{selected.cash_from_operations_cr:,.0f} Cr")
k4.metric("Borrowings", f"₹{selected.total_borrowings_cr:,.0f} Cr")
k5.metric("FCF", f"₹{selected.free_cash_flow_cr:,.0f} Cr")
st.caption("*Screener operating-profit line used as EBITDA proxy for this prototype; reconcile to annual-report EBITDA definitions before formal appraisal.")

# Deterministic observations, not AI-generated claims
st.subheader("Initial analyst observations")
obs = []
if selected.cash_from_operations_cr < selected.operating_profit_ebitda_proxy_cr:
    obs.append(("Cash conversion", "CFO is below the operating-profit/EBITDA proxy. Review working-capital movements, tax and interest treatment.", "warning"))
else:
    obs.append(("Cash conversion", "CFO exceeds the operating-profit/EBITDA proxy in this period.", "success"))
if selected.cash_conversion_cycle_days > prev.cash_conversion_cycle_days:
    obs.append(("Working capital", "Cash conversion cycle has lengthened versus the prior year.", "warning"))
else:
    obs.append(("Working capital", "Cash conversion cycle has shortened versus the prior year.", "success"))
if selected.free_cash_flow_cr < 0:
    obs.append(("Free cash flow", "Negative free cash flow; assess capex commitments and financing dependence.", "warning"))
else:
    obs.append(("Free cash flow", "Positive free cash flow in the selected year; examine whether it is recurring.", "success"))
for title, body, typ in obs:
    (st.warning if typ=="warning" else st.success)(f"**{title}:** {body}")

st.divider()
tab1,tab2,tab3,tab4,tab5 = st.tabs(["Financial trends","Cash & working capital","Credit metrics","Debt sizing sandbox","Forensic & data readiness"])

with tab1:
    st.subheader("Five-year financial performance")
    metrics = st.multiselect("Select measures (₹ crore)", ["Revenue","Operating profit / EBITDA proxy","Net profit","CFO","FCF","Borrowings"], default=["Revenue","Operating profit / EBITDA proxy","CFO"])
    cols = {"Revenue":"revenue_from_operations_cr","Operating profit / EBITDA proxy":"operating_profit_ebitda_proxy_cr","Net profit":"net_profit_cr","CFO":"cash_from_operations_cr","FCF":"free_cash_flow_cr","Borrowings":"total_borrowings_cr"}
    plot = df[["financial_year"]+[cols[m] for m in metrics]].rename(columns={v:k for k,v in cols.items() if k in [cols[m] for m in metrics]})
    st.plotly_chart(px.line(plot, x="financial_year", y=metrics, markers=True, title="Reported and proxy financial series"), use_container_width=True)
    st.dataframe(df[["financial_year","revenue_from_operations_cr","operating_profit_ebitda_proxy_cr","net_profit_cr","cash_from_operations_cr","free_cash_flow_cr","total_borrowings_cr"]].rename(columns={"financial_year":"Year"}), use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Cash generation and working-capital cycle")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("CFO / operating profit proxy", f"{selected.cfo_to_ebitda_percent:.1f}%")
    c2.metric("Cash conversion cycle", f"{selected.cash_conversion_cycle_days:.0f} days")
    c3.metric("Debtor days", f"{selected.debtor_days:.0f} days")
    c4.metric("Inventory days", f"{selected.inventory_days:.0f} days")
    st.plotly_chart(px.line(df, x="financial_year", y=["debtor_days","inventory_days","payable_days","cash_conversion_cycle_days"], markers=True, title="Working-capital days"), use_container_width=True)
    st.plotly_chart(px.bar(df, x="financial_year", y=["cash_from_operations_cr","cash_from_investing_cr","cash_from_financing_cr"], barmode="group", title="Cash-flow components"), use_container_width=True)
    st.info("TACR, defensive interval, cash runway and weighted current ratio require granular current-asset/current-liability components and/or cash expense data. They are not imputed in this Phase 1 dataset.")

with tab3:
    st.subheader("Credit indicators")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Interest coverage proxy", f"{selected.interest_coverage_proxy:.2f}x")
    if pd.notna(selected.reported_interest_service_coverage_ratio):
        st.caption(f"Company-reported interest service coverage ratio: {selected.reported_interest_service_coverage_ratio:.2f}x")
    c2.metric("Borrowings / assets", f"{selected.borrowings_to_assets_percent:.1f}%")
    c3.metric("Net profit margin", f"{selected.net_profit_margin_percent:.2f}%")
    c4.metric("ROCE (reported)", f"{selected.roce_percent:.1f}%")
    if pd.notna(selected.reported_current_ratio):
        st.caption(f"Company-reported current ratio: {selected.reported_current_ratio:.2f}x | Net debt/equity: {selected.reported_net_debt_to_equity:.2f}x")
    st.caption("Interest coverage proxy = Screener operating-profit line ÷ interest. It is not substituted for the company's reported interest-service coverage ratio.")
    st.plotly_chart(px.line(df, x="financial_year", y=["interest_coverage_proxy","borrowings_to_assets_percent"], markers=True, title="Coverage and borrowing intensity"), use_container_width=True)
    st.warning("DSCR cannot be responsibly calculated from annual CFO alone. Use the debt-sizing sandbox with explicit CFADS and proposed debt-service assumptions.")

with tab4:
    st.subheader("Debt sizing and sculpting sandbox")
    st.write("Enter forecast CFADS and lender assumptions. This is a user-input scenario, not a company-reported debt capacity.")
    a,b,c = st.columns(3)
    cfads = a.number_input("Annual CFADS (₹ Cr)", min_value=0.0, value=float(max(selected.free_cash_flow_cr,0)), step=100.0)
    min_dscr = b.number_input("Minimum DSCR (x)", min_value=1.0, max_value=3.0, value=1.30, step=0.05)
    rate = c.number_input("Interest rate (%)", min_value=0.0, max_value=30.0, value=9.0, step=0.25)/100
    d,e = st.columns(2)
    tenor = d.number_input("Tenor (years)", min_value=1, max_value=20, value=5)
    repayment = e.selectbox("Repayment profile", ["Equal total debt service (annuity)","Equal principal"])
    max_service = cfads/min_dscr if min_dscr else 0
    if rate > 0:
        max_debt = max_service*(1-(1+rate)**(-tenor))/rate if repayment.startswith("Equal total") else max_service*tenor/(1+rate*(tenor+1)/2)
    else:
        max_debt = max_service*tenor
    st.metric("Indicative debt capacity", f"₹{max_debt:,.1f} Cr")
    st.metric("Maximum annual debt service", f"₹{max_service:,.1f} Cr")
    rows=[]
    opening=max_debt
    for yr in range(1,int(tenor)+1):
        interest=opening*rate
        if repayment.startswith("Equal total"):
            service=max_service
            principal=max(service-interest,0)
        else:
            principal=max_debt/tenor
            service=principal+interest
        closing=max(opening-principal,0)
        rows.append({"Year":yr,"Opening debt":opening,"Interest":interest,"Principal":principal,"Debt service":service,"CFADS":cfads,"DSCR":cfads/service if service else np.nan,"Closing debt":closing})
        opening=closing
    st.dataframe(pd.DataFrame(rows).round(2), use_container_width=True, hide_index=True)
    st.caption("The debt sizing formula is an indicative annuity/equal-principal approximation. Final sizing requires lender-specific CFADS, fees, sculpting, reserve accounts, covenants, balloon payments and tax assumptions.")

with tab5:
    st.subheader("Forensic analytics and data readiness")
    ready = pd.DataFrame([
        ["Beneish M-Score","Not calculated","Requires receivables, gross margin, asset quality, depreciation, SG&A and other detailed inputs"],
        ["Piotroski F-Score","Not calculated","Requires detailed current assets/liabilities, gross margin, asset turnover and leverage changes"],
        ["Altman Z-Score","Not calculated","Requires working capital, retained earnings, EBIT, market equity and liabilities with model-appropriate inputs"],
        ["Ohlson O-Score","Not calculated","Requires full model inputs including working capital, current liabilities, funds from operations and GNP index"],
        ["C-Score","Not calculated","Need verified input definition and detailed accounting indicators from the relevant lecture formula"],
        ["Sloan / TATA accrual ratio","Partial","PAT and CFO available; average total assets available; accrual proxy can be derived, but accounting scope must be reconciled"],
        ["Benford analysis","Not available","Requires transaction-level numerical population; aggregate annual statements are insufficient"],
        ["Related-party / audit opinion","Not yet loaded","Requires annual-report notes and auditor report extraction"],
        ["DiD / Triple-DiD / RDD / panel models","Not in single-borrower Phase 1","Requires a multi-company, multi-period panel and a defined treatment/event design"],
    ], columns=["Model / test","Status","Data requirement / limitation"])
    st.dataframe(ready, use_container_width=True, hide_index=True)
    st.info("CreditLens follows a no-fabrication rule: unavailable inputs remain unavailable. A missing score is not interpreted as zero risk.")
    st.subheader("Download underlying data")
    st.download_button("Download five-year CSV", df.to_csv(index=False).encode("utf-8"), "tata_steel_consolidated_fy22_fy26.csv", "text/csv")
    st.markdown("**Source register**")
    st.markdown("- [Screener – Tata Steel consolidated financials](https://www.screener.in/company/TATASTEEL/consolidated/)")
    st.markdown("- [Tata Steel FY2025–26 Financial Highlights](https://www.tatasteel.com/investors/integrated-report-2025-26/pdf/Financial%20Highlights.pdf)")
    st.markdown("- [Tata Steel FY2025–26 annual report highlights](https://www.tatasteel.com/investors/integrated-report-2025-26/highlight-of-the-year.html)")

st.divider()
st.caption("CreditLens AI • Phase 1 data foundation & demonstrator • For academic use only. This prototype is not investment advice, a credit rating, or a substitute for independent appraisal.")
