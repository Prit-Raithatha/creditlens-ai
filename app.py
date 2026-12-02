import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title='CreditLens AI', page_icon='📊', layout='wide')
ROOT = Path(__file__).parent
DATA_PATH = ROOT / 'data' / 'financials_fy25_fy26.csv'

st.markdown("""<style>
.block-container{padding-top:1.4rem;max-width:1500px}
.hero{padding:24px 28px;border-radius:16px;background:linear-gradient(115deg,#10243a,#174e63);color:#fff;margin-bottom:16px}
.hero h1{font-size:2.15rem;margin:0;color:#fff}.hero p{color:#dceaf0;margin:.4rem 0 0}
.note{padding:12px 14px;border-left:4px solid #d6a84b;background:#f5f2e9;border-radius:6px;color:#333}
</style>""", unsafe_allow_html=True)
st.markdown('<div class="hero"><h1>CreditLens AI</h1><p>Corporate credit intelligence · IT Services · Financial health · Earnings quality · Early warning</p></div>', unsafe_allow_html=True)
st.caption('Academic decision-support prototype. Embedded company figures are sourced from published FY2025/FY2026 disclosures; blanks mean not included in this starter dataset.')

@st.cache_data
def load_seed():
    return pd.read_csv(DATA_PATH)

seed = load_seed()
with st.sidebar:
    st.header('Analysis controls')
    companies = sorted(seed['company'].dropna().unique().tolist())
    selected = st.selectbox('Company profile', companies)
    peer_set = st.multiselect('Peer group', companies, default=companies)
    st.divider()
    st.markdown('**Data scope**\n\nFY2025–FY2026 starter dataset. Consolidated company-level headline metrics. See Sources & methodology for field definitions and source links.')
    uploaded = st.file_uploader('Upload expanded audited dataset (CSV)', type=['csv'])

if uploaded:
    df = pd.read_csv(uploaded)
    required = {'company','fiscal_year','revenue_cr','operating_profit_cr','pat_cr'}
    if not required.issubset(df.columns):
        st.error('Upload must include: ' + ', '.join(sorted(required)))
        df = seed.copy()
    else:
        for c in ['revenue_cr','operating_profit_cr','pat_cr','cfo_cr','capex_cr','current_assets_cr','current_liabilities_cr','total_debt_cr','total_equity_cr','total_assets_cr','interest_expense_cr']:
            if c not in df: df[c] = np.nan
else:
    df = seed.copy()

numeric = ['revenue_cr','operating_profit_cr','pat_cr','cfo_cr','capex_cr','current_assets_cr','current_liabilities_cr','total_debt_cr','total_equity_cr','total_assets_cr','interest_expense_cr']
for c in numeric: df[c] = pd.to_numeric(df[c], errors='coerce')
df['operating_margin_pct'] = df['operating_profit_cr'] / df['revenue_cr'] * 100
df['net_margin_pct'] = df['pat_cr'] / df['revenue_cr'] * 100
df = df.sort_values(['company','fiscal_year'])
df['revenue_growth_pct'] = df.groupby('company')['revenue_cr'].pct_change() * 100
df['pat_growth_pct'] = df.groupby('company')['pat_cr'].pct_change() * 100
df['fcf_cr'] = df['cfo_cr'] - df['capex_cr'].abs()
df['current_ratio'] = df['current_assets_cr'] / df['current_liabilities_cr']
df['debt_equity'] = df['total_debt_cr'] / df['total_equity_cr']
df['interest_cover'] = df['operating_profit_cr'] / df['interest_expense_cr'].abs()
df['cfo_pat_pct'] = df['cfo_cr'] / df['pat_cr'] * 100
df['sloan_accrual_pct'] = (df['pat_cr'] - df['cfo_cr']) / df['total_assets_cr'] * 100

current = df[df.company == selected].sort_values('fiscal_year')
latest = current.iloc[-1]
prev = current.iloc[-2] if len(current) > 1 else None

st.subheader(f'{selected} · Financial snapshot')
k = st.columns(5)
metrics = [('Revenue', latest.revenue_cr, '₹ crore'),('Operating profit',latest.operating_profit_cr,'₹ crore'),('PAT',latest.pat_cr,'₹ crore'),('Operating margin',latest.operating_margin_pct,'%'),('Net margin',latest.net_margin_pct,'%')]
for col,(label,val,unit) in zip(k,metrics):
    col.metric(label, 'N/A' if pd.isna(val) else f'{val:,.1f} {unit}')
st.caption(f"Latest included period: {latest.fiscal_year}. Source basis: {latest.get('basis','Consolidated')}; see source register for individual disclosure links.")

if prev is not None:
    a,b = st.columns(2)
    a.metric('Revenue growth', 'N/A' if pd.isna(latest.revenue_growth_pct) else f'{latest.revenue_growth_pct:.1f}%', None if pd.isna(latest.revenue_growth_pct) else f"vs {prev.fiscal_year}")
    b.metric('PAT growth', 'N/A' if pd.isna(latest.pat_growth_pct) else f'{latest.pat_growth_pct:.1f}%', None if pd.isna(latest.pat_growth_pct) else f"vs {prev.fiscal_year}")

st.markdown('<div class="note"><b>Data integrity notice:</b> This starter dataset contains reported headline figures, not a complete audited financial model. Liquidity, leverage, debt-service and forensic scores are intentionally withheld until the required consolidated balance-sheet and cash-flow inputs are loaded.</div>', unsafe_allow_html=True)

tabs = st.tabs(['Executive overview','Peer benchmarking','Credit & liquidity','Earnings quality & alerts','Data upload & export','Sources & methodology'])
with tabs[0]:
    left,right = st.columns([1.35,1])
    with left:
        chart = current.melt(id_vars='fiscal_year',value_vars=['revenue_cr','operating_profit_cr','pat_cr'],var_name='metric',value_name='₹ crore')
        st.plotly_chart(px.bar(chart,x='fiscal_year',y='₹ crore',color='metric',barmode='group',title='Reported financial performance (₹ crore)'),use_container_width=True)
    with right:
        st.plotly_chart(px.line(current,x='fiscal_year',y=['operating_margin_pct','net_margin_pct'],markers=True,title='Profitability margins (%)'),use_container_width=True)
    st.markdown('#### Automated observations')
    flags=[]
    if pd.notna(latest.operating_margin_pct) and latest.operating_margin_pct < 10: flags.append(('Review','Operating margin is below 10%; examine cost structure, segment mix and exceptional items.'))
    if pd.notna(latest.revenue_growth_pct) and latest.revenue_growth_pct < 0: flags.append(('Review','Revenue declined year-on-year; assess demand, client concentration and currency effects.'))
    if pd.notna(latest.pat_growth_pct) and latest.pat_growth_pct < 0: flags.append(('Review','PAT declined year-on-year; reconcile operating performance, tax, finance costs and exceptional items.'))
    if not flags: flags.append(('Information','No trigger was raised by the limited headline-metric rules. This does not establish absence of credit risk.'))
    for level,msg in flags:
        (st.warning if level=='Review' else st.info)(msg)
with tabs[1]:
    peers = df[df.company.isin(peer_set)].sort_values(['fiscal_year','company'])
    years = sorted(peers.fiscal_year.unique())
    year = st.selectbox('Compare fiscal year', years, index=len(years)-1)
    p = peers[peers.fiscal_year == year]
    st.dataframe(p[['company','revenue_cr','operating_profit_cr','pat_cr','operating_margin_pct','net_margin_pct']].rename(columns={'company':'Company','revenue_cr':'Revenue (₹ cr)','operating_profit_cr':'Operating profit (₹ cr)','pat_cr':'PAT (₹ cr)','operating_margin_pct':'Operating margin (%)','net_margin_pct':'Net margin (%)'}),use_container_width=True,hide_index=True)
    st.plotly_chart(px.bar(p,x='company',y='operating_margin_pct',title=f'Operating margin comparison · {year}',labels={'company':'Company','operating_margin_pct':'Operating margin (%)'}),use_container_width=True)
with tabs[2]:
    st.markdown('#### Credit metrics')
    st.info('The embedded starter dataset does not yet contain a complete set of verified balance-sheet, debt and cash-flow inputs. Upload those line items to activate these ratios. Missing inputs are never scored as zero.')
    show = ['fiscal_year','current_assets_cr','current_liabilities_cr','current_ratio','total_debt_cr','total_equity_cr','debt_equity','interest_expense_cr','interest_cover','cfo_cr','capex_cr','fcf_cr','cfo_pat_pct']
    st.dataframe(current[show],use_container_width=True,hide_index=True)
    st.markdown('**Not calculated:** DSCR and LLCR require a defined debt-service schedule and cash flow available for debt service; these are not inferred from company-wide headline accounts.')
with tabs[3]:
    st.markdown('#### Earnings quality screening')
    st.dataframe(current[['fiscal_year','pat_cr','cfo_cr','total_assets_cr','cfo_pat_pct','sloan_accrual_pct']],use_container_width=True,hide_index=True)
    st.warning('Sloan-style accrual proxy is available only when CFO and total assets are supplied. Beneish M-Score and Piotroski F-Score require additional consistently defined inputs. Benford analysis requires transaction-level amounts; aggregate annual statements are not a valid substitute.')
with tabs[4]:
    st.markdown('#### Download the current analysis dataset')
    st.download_button('Download analysed dataset (CSV)',df.to_csv(index=False).encode(),file_name='creditlens_analysed_data.csv',mime='text/csv')
    st.markdown('#### Required schema for expanded audited data')
    st.code('company,fiscal_year,revenue_cr,operating_profit_cr,pat_cr,cfo_cr,capex_cr,current_assets_cr,current_liabilities_cr,total_debt_cr,total_equity_cr,total_assets_cr,interest_expense_cr,source_url,basis',language='text')
    st.download_button('Download blank audited-data template',pd.DataFrame(columns=['company','fiscal_year']+numeric+['source_url','basis']).to_csv(index=False).encode(),file_name='creditlens_audited_data_template.csv',mime='text/csv')
with tabs[5]:
    st.markdown('#### Metric definitions')
    st.markdown('''- **Operating margin:** reported operating profit ÷ revenue × 100. Operating profit definitions can differ by issuer; consult the source note before peer interpretation.
- **Net margin:** profit after tax ÷ revenue × 100.
- **Revenue/PAT growth:** year-on-year change using the previous available fiscal-year row.
- **Current ratio:** current assets ÷ current liabilities.
- **Debt/equity:** total debt ÷ total equity.
- **Interest coverage:** operating profit ÷ absolute interest expense.
- **FCF proxy:** operating cash flow less absolute capital expenditure.
- **Sloan-style accrual proxy:** (PAT − CFO) ÷ total assets × 100.''')
    st.markdown('#### CFIS status')
    st.write('The proposed Credit & Financial Integrity Score (CFIS) is not activated in this release. A defensible score needs complete and comparable data for profitability, liquidity, debt servicing, earnings quality, forensic indicators and cash-flow sustainability. A partial score would mislead users.')
    st.markdown('#### Sources')
    src = pd.read_csv(ROOT/'data'/'source_register.csv')
    st.dataframe(src,use_container_width=True,hide_index=True)
    st.markdown('#### Important limitations')
    st.write('CreditLens AI is an academic decision-support prototype, not a credit rating, probability-of-default model, investment recommendation or substitute for audited statements, professional judgement, independent valuation or legal review.')

st.divider()
st.caption('CreditLens AI · Version 1.0 · Reported values in ₹ crore unless otherwise stated. Always verify against the cited audited consolidated statements before formal use.')
