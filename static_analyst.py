
import pandas as pd
import numpy as np

def interpret_volume(va_res):
    """Generates insights based on Volume Analysis results."""
    insight = []
    
    # Recommendation Logic
    if va_res['recommendation'] == "BUY":
        insight.append("Technical volume indicators are flashing a **BULLISH** signal.")
    elif va_res['recommendation'] == "SELL":
        insight.append("Technical volume indicators are flashing a **BEARISH** signal.")
    else:
        insight.append("Volume indicators are currently **NEUTRAL**, suggesting consolidation.")
        
    # CMF Logic
    cmf = va_res.get('cmf', 0)
    if cmf > 0.1:
        insight.append(f"Money Flow (CMF: {cmf:.2f}) indicates strong institutional accumulation.")
    elif cmf < -0.1:
        insight.append(f"Money Flow (CMF: {cmf:.2f}) indicates strong distribution/selling pressure.")
    
    return " ".join(insight)

def interpret_structure(mb_res):
    """Generates insights based on Market Balance (COT)."""
    insight = []
    comm_status = mb_res.get('comm_status', 'Neutral')
    comm_net = mb_res.get('comm_net', 0)
    
    if "Bullish" in comm_status:
        insight.append(f"Commercials (the 'Smart Money') are heavily **NET LONG** ({comm_net:,.0f} contracts). This often precedes major bottoms as producers hedge against rising prices.")
    elif "Bearish" in comm_status:
        insight.append(f"Commercials are heavily **NET SHORT** ({comm_net:,.0f} contracts). While normal for producers, extreme readings can cap upside momentum.")
    else:
        insight.append("Commercial positioning is within normal ranges, providing no strong directional bias.")
        
    return " ".join(insight)

def interpret_positioning(inst_res, ret_res):
    """Generates insights based on Institutional vs Retail splits."""
    insight = []
    
    # Institutional
    inst_action = inst_res.get('action', 'Neutral')
    if inst_action == "Buying":
        insight.append("Managed Money (Funds) are actively **BUYING**, adding fuel to the trend.")
    elif inst_action == "Selling":
        insight.append("Managed Money (Funds) are **SELLING**, creating headwinds for price.")
        
    # Retail
    ret_action = ret_res.get('action', 'Neutral')
    if ret_action == "Long heavy":
        insight.append("Retail traders are crowded **LONG**. This manages contrarian risk (potential Long Squeeze).")
    elif ret_action == "Short heavy":
        insight.append("Retail traders are crowded **SHORT**. In a bull market, this acts as 'rocket fuel' (Short Squeeze potential).")
        
    return " ".join(insight)

def interpret_profile(vp_res, current_price):
    """Analyses Volume Profile structure."""
    insight = []
    poc = vp_res.get('poc', 0)
    vwap = vp_res.get('vwap', 0)
    bias = vp_res.get('bias', 'Neutral')
    
    if current_price > poc:
        insight.append(f"Price is trading **ABOVE value** (POC: {poc:.2f}). Buyers are in control of the auction.")
    else:
        insight.append(f"Price is trading **BELOW value** (POC: {poc:.2f}). Sellers are defending lower prices.")
        
    if "Bullish" in bias:
        insight.append(f"Trading above the Anchored VWAP ({vwap:.2f}) confirms the uptrend.")
    elif "Bearish" in bias:
        insight.append(f"Trading below the Anchored VWAP ({vwap:.2f}) indicates weakness.")
        
    return " ".join(insight)

def interpret_projections(targets, current_price):
    """Comments on price targets and volatility."""
    insight = []
    atr_up = targets.get('atr_upper', 0)
    atr_down = targets.get('atr_lower', 0)
    trend = targets.get('trend_target', 0)
    
    vol_range = (atr_up - atr_down)
    insight.append(f"Volatility implies a potential move of ~${vol_range/2:.2f} over the next month.")
    
    if trend > current_price:
        insight.append(f"Statistical trend projection points to **HIGHER** prices (~{trend:.2f}).")
    else:
        insight.append(f"Statistical trend projection points to **LOWER** prices (~{trend:.2f}).")
        
    return " ".join(insight)

def generate_comprehensive_report(context):
    """
    Main entry point. Receives context dict (same as AI module)
    and returns a structured dict of strings.
    """
    
    # Extract Data
    current_price = context.get('current_price', 0)
    va_res = context.get('volume_analysis', {})
    mb_res = context.get('market_balance', {})
    inst_res = context.get('institutional_positioning', {})
    ret_res = context.get('retail_positioning', {})
    vp_res = context.get('volume_profile', {})
    targets = context.get('price_targets', {})
    
    # Generate Section Insights
    vol_txt = interpret_volume(va_res)
    struct_txt = interpret_structure(mb_res)
    pos_txt = interpret_positioning(inst_res, ret_res)
    prof_txt = interpret_profile(vp_res, current_price)
    proj_txt = interpret_projections(targets, current_price)
    macro_txt = "Inter-market correlations and seasonality are providing broad context. Check the tabs for specific drivers." # Generic for now as explicit data might be thin
    
    # Calculate Verdict Score
    score = 0
    if "BUY" in va_res.get('recommendation', ''): score += 1
    if "SELL" in va_res.get('recommendation', ''): score -= 1
    if "Bullish" in mb_res.get('comm_status', ''): score += 1
    if "Buying" in inst_res.get('action', ''): score += 1
    if "Selling" in inst_res.get('action', ''): score -= 1
    if current_price > vp_res.get('poc', current_price): score += 0.5
    
    if score >= 2:
        verdict = "BULLISH"
        color = "green"
    elif score <= -2:
        verdict = "BEARISH"
        color = "red"
    else:
        verdict = "NEUTRAL / MIXED"
        color = "orange"
        
    # Final Executive Summary (Markdown)
    summary = f"""
    ### **Strategic Verdict: <span style='color:{color}'>{verdict}</span>**
    
    **The "Senior Strategist" Take:**
    
    1.  **Technical Stance**: {vol_txt}
    2.  **Structural Integrity**: {struct_txt} {pos_txt}
    3.  **Auction State**: {prof_txt}
    
    **Actionable Plan:**
    *   **Upside Focus**: Monitor reaction at **${targets.get('next_resistance', 0):.2f}**.
    *   **Downside Risk**: Support structure lies at **${targets.get('next_support', 0):.2f}**.
    *   **Projection**: {proj_txt}
    """
    
    return {
        "volume_insight": vol_txt,
        "structure_insight": struct_txt,
        "positioning_insight": pos_txt,
        "profile_insight": prof_txt,
        "macro_insight": macro_txt,
        "projection_insight": proj_txt,
        "executive_summary": summary
    }
