
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

# Import Analysis Modules
try:
    import volume_analysis as va
    import institutional_analysis as ia
    import retail_analysis as ra
    import market_balance as mb
    import volume_profile as vp
    import correlation_analysis as ca
    import seasonality as sea
    import oi_analysis as oi
    import price_targets as pt
    import static_analyst as analyst
    # import ai_assistant as ai # Deprecated
except ImportError as e:
    st.error(f"Error importing modules: {e}")
    st.stop()

# Page Config
st.set_page_config(
    page_title="Silver (XAG/USD) Advanced Analysis",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Title
st.title("Silver (XAG/USD) Analysis Command Center")
st.markdown("Running comprehensive Technical, Fundamental, and Structural analysis.")

# Shared Data Fetching (Cached)
@st.cache_data
def load_data():
    with st.spinner("Fetching latest market data..."):
        # Fetch data for all modules
        # Price Data
        price_df = mb.fetch_price(start_date="2024-01-01")
        # COT Data
        cot_df = mb.fetch_cot_data(start_date="2024-01-01")
    
    if not cot_df.empty:
        # Standardize columns for shared use across modules
        # IA expects 'Net_Position'
        if 'Inst_Net' in cot_df.columns:
            cot_df['Net_Position'] = cot_df['Inst_Net']
        
        # RA expects 'Retail_Net_Position'
        if 'Retail_Net' in cot_df.columns:
            cot_df['Retail_Net_Position'] = cot_df['Retail_Net']
            
    return price_df, cot_df

price_df, cot_df = load_data()

if price_df.empty or cot_df.empty:
    st.error("Failed to load data. Please check connection.")
    st.stop()

# --------------------------------------------------------------------------
# PRE-CALCULATIONS (Build Context for AI)
# --------------------------------------------------------------------------

# Volume
va_df = va.apply_leibovit_vr(price_df.copy())
va_res = va.generate_recommendation(va_df)
# Institutional
inst_res = ia.analyze_institutional_activity(cot_df.copy())
# Retail
ret_res = ra.analyze_retail_activity(cot_df.copy())
# Balance
mb_res = mb.analyze_balance(cot_df.copy())
# Profile
profile_start = pd.to_datetime("2024-01-01") # Default for AI context
data_vp = price_df[price_df.index >= profile_start].copy()
vp_res = {}
profile = None # Init
if not data_vp.empty:
    data_vp = vp.calculate_vwap(data_vp)
    profile = vp.calculate_volume_profile(data_vp)
    vp_res = vp.analyze_profile(data_vp, profile)
# Projections
target_data = pt.fetch_data()
targets = {}
if not target_data.empty:
    targets = pt.calculate_targets(target_data)

# Build Context
context = {
    "current_price": price_df['close'].iloc[-1],
    "volume_analysis": va_res,
    "institutional_positioning": inst_res,
    "retail_positioning": ret_res,
    "market_balance": mb_res,
    "volume_profile": vp_res,
    "price_targets": targets
}

@st.cache_data(ttl=3600)
def get_ai_report(ctx):
    # return ai.generate_market_report(ctx)
    return analyst.generate_comprehensive_report(ctx)

# Get AI Insights
report = get_ai_report(context)

st.markdown("---")

# --------------------------------------------------------------------------
# 1. EXECUTIVE OVERVIEW (Metrics)
# --------------------------------------------------------------------------
st.header("1. Dashboard Overview")
col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("Technical")
    st.metric("Signal", va_res['recommendation'])
    st.write(f"**Flow (CMF):** {va_res['cmf']:.2f}")

with col2:
    st.subheader("Smart Money")
    st.metric("Institutions", inst_res['action'])
    st.write(f"**Net Position:** {inst_res['net_pos']:,.0f}")

with col3:
    st.subheader("Retail")
    st.metric("Retail", ret_res['action'])
    st.write(f"**Net Position:** {ret_res['net_pos']:,.0f}")

st.info(f"**Market Balance Verdict:** Commercials are **{mb_res['comm_status']}** ({mb_res['comm_net']:,.0f}) absorbing the liquidity.")

st.markdown("---")

# --------------------------------------------------------------------------
# 2. VOLUME ANALYSIS
# --------------------------------------------------------------------------
st.header("2. Volume Analysis (Technical)")
# AI Insight
with st.expander("🤖 Algorithmic Analyst Insight (Volume)", expanded=False):
    st.info(report.get('volume_insight', 'Analysis pending...'))

col_v1, col_v2 = st.columns([1, 3])
with col_v1:
    st.markdown("### Signal Details")
    st.write(f"**Recommendation:** {va_res['recommendation']}")
    st.write(f"**Reason:** {va_res['reason']}")
    st.write("**Indicators:** VR, OBV, CMF")
with col_v2:
    fig_v = va.plot_interactive_analysis(va_df)
    st.plotly_chart(fig_v, use_container_width=True, theme=None)

st.markdown("---")

# --------------------------------------------------------------------------
# 3. MARKET STRUCTURE
# --------------------------------------------------------------------------
st.header("3. Market Structure Analysis")
# AI Insight
with st.expander("🤖 Algorithmic Analyst Insight (Structure)", expanded=False):
    st.info(report.get('structure_insight', 'Analysis pending...'))

st.markdown("**Who is holding the bag?**")
fig_mb = mb.plot_interactive_balance(cot_df.copy(), price_df.copy())
st.plotly_chart(fig_mb, use_container_width=True, theme=None)

st.markdown("---")

# --------------------------------------------------------------------------
# 4. POSITIONING
# --------------------------------------------------------------------------
st.header("4. Participant Positioning")
# AI Insight
with st.expander("🤖 Algorithmic Analyst Insight (Positioning)", expanded=False):
    st.info(report.get('positioning_insight', 'Analysis pending...'))

col_p1, col_p2, col_p3 = st.columns(3)
with col_p1:
    st.subheader("Institutions")
    st.markdown("*(Managed Money)*")
    st.write(f"**Status:** {inst_res['status']}")
    fig_inst = ia.plot_interactive_overlay(cot_df.copy(), price_df.copy())
    st.plotly_chart(fig_inst, use_container_width=True, theme=None)

with col_p2:
    st.subheader("Commercials")
    st.markdown("*(Hedgers/Producers)*")
    st.write(f"**Status:** {mb_res['comm_status']}")
    fig_comm = mb.plot_interactive_commercial_overlay(cot_df.copy(), price_df.copy())
    st.plotly_chart(fig_comm, use_container_width=True, theme=None)

with col_p3:
    st.subheader("Retail")
    st.markdown("*(Small Specs)*")
    st.write(f"**Status:** {ret_res['status']}")
    fig_ret = ra.plot_interactive_overlay(cot_df.copy(), price_df.copy())
    st.plotly_chart(fig_ret, use_container_width=True, theme=None)

st.markdown("---")

# --------------------------------------------------------------------------
# 5. VOLUME PROFILE
# --------------------------------------------------------------------------
st.header("5. Volume Profile (Auction Theory)")
# AI Insight
with st.expander("🤖 Algorithmic Analyst Insight (Profile)", expanded=False):
    st.info(report.get('profile_insight', 'Analysis pending...'))

# Profile Calculations (Calculated above for context, reusing vars)
if not data_vp.empty and profile is not None:
    col_vp1, col_vp2 = st.columns([1, 3])
    with col_vp1:
        st.metric("Point of Control", f"{vp_res.get('poc', 0):.2f}")
        st.metric("VWAP (Anchored)", f"{vp_res.get('vwap', 0):.2f}")
        st.write(f"**Bias:** {vp_res.get('bias', 'N/A')}")
    
    with col_vp2:
        fig_vp = vp.plot_interactive_profile(data_vp, profile)
        st.plotly_chart(fig_vp, use_container_width=True, theme=None)

st.markdown("---")

# --------------------------------------------------------------------------
# 6. MACRO CONTEXT
# --------------------------------------------------------------------------
st.header("6. Macro Context & Strategy")
# AI Insight
with st.expander("🤖 Algorithmic Analyst Insight (Macro)", expanded=False):
    st.info(report.get('macro_insight', 'Analysis pending...'))

tab1, tab2, tab3 = st.tabs(["Inter-market Correlation", "Seasonality & Trends", "Open Interest Analysis"])

with tab1:
    st.subheader("What is driving Silver?")
    st.markdown("Correlations with Gold (Sympathy), DXY (Inverse), and SPY (Risk).")
    
    # Fetch and Plot
    corr_data = ca.fetch_correlation_data()
    if not corr_data.empty:
        corr_calc = ca.calculate_rolling_correlation(corr_data)
        fig_corr = ca.plot_interactive_correlation(corr_data, corr_calc)
        st.plotly_chart(fig_corr, use_container_width=True, theme=None)
    else:
        st.warning("Could not fetch correlation data.")

with tab2:
    st.subheader("Historical Seasonality (20 Years)")
    st.markdown("Is this a good month to buy?")
    
    # Fetch and Plot
    hist_data = sea.fetch_history()
    if not hist_data.empty:
        monthly_stats, _ = sea.calculate_seasonality(hist_data)
        fig_sea = sea.plot_interactive_seasonality(monthly_stats)
        st.plotly_chart(fig_sea, use_container_width=True, theme=None)
    else:
        st.warning("Could not fetch historical data.")

with tab3:
    st.subheader("Open Interest Regimes")
    st.markdown("New Money (Strength) vs Short Covering (Weakness)")
    
    oi_data = oi.fetch_oi_data()
    if not oi_data.empty and 'open_interest' in oi_data.columns and oi_data['open_interest'].sum() > 0:
        oi_res = oi.analyze_oi_regime(oi_data)
        fig_oi = oi.plot_interactive_oi(oi_res)
        if fig_oi:
            st.plotly_chart(fig_oi, use_container_width=True, theme=None)
        else:
            st.info("No Open Interest data available for interactive chart.")
    else:
        st.info("Open Interest data not available from this feed for Silver Futures (common with free data).")

st.markdown("---")

# --------------------------------------------------------------------------
# 7. PRICE PROJECTIONS
# --------------------------------------------------------------------------
st.header("7. Projections & Targets (Next 30 Days)")
# AI Insight
with st.expander("🤖 Algorithmic Analyst Insight (Targets)", expanded=False):
    st.info(report.get('projection_insight', 'Analysis pending...'))

st.markdown("**Where can price go?** Based on Volatility (ATR), Structure (Volume Profile), and Trend (Regression).")

# targets calc done above
if targets:
    col_t1, col_t2 = st.columns([1, 3])
    with col_t1:
        st.subheader("Key Levels")
        st.metric("Upside Target (Vol)", f"{targets.get('atr_upper', 0):.2f}")
        st.metric("Downside Target (Vol)", f"{targets.get('atr_lower', 0):.2f}")
        st.write(f"**Structural Resistance:** {targets.get('next_resistance', 0):.2f}")
        st.write(f"**Structural Support:** {targets.get('next_support', 0):.2f}")
        st.write(f"**Trend Projection:** {targets.get('trend_target', 0):.2f}")
        
    with col_t2:
        fig_proj = pt.plot_projection_fan(target_data, targets)
        st.plotly_chart(fig_proj, use_container_width=True, theme=None)

st.markdown("---")

# --------------------------------------------------------------------------
# 8. FINAL STRATEGIC VERDICT
# --------------------------------------------------------------------------
st.header("8. Senior Strategist Verdict (Algorithmic)")
st.markdown(report.get('executive_summary', 'Pending...'))
