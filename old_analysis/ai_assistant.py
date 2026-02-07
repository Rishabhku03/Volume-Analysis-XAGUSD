
import google.generativeai as genai
import streamlit as st
import os

def configure_genai():
    """Configures the Gemini API using Streamlit secrets."""
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
        genai.configure(api_key=api_key)
        return True
    except Exception as e:
        st.error(f"Error configuring Gemini API: {e}. Check .streamlit/secrets.toml")
        return False

def generate_market_report(context_dict):
    """
    Generates a professional market report based on the provided data context.
    """
    if not configure_genai():
        return "AI Configuration Failed."

    model = genai.GenerativeModel('gemini-2.0-flash', generation_config={"response_mime_type": "application/json"})

    prompt = f"""
    You are a Senior Commodities Strategist. Analyze the Silver (XAG/USD) data and return a JSON object with the following keys:
    
    1. "volume_insight": Specific analysis of Volume/Flow (VR, CMF). (2-3 sentences)
    2. "structure_insight": Analysis of Market Balance/COT/Commercials. (2-3 sentences)
    3. "positioning_insight": Analysis of Institutional vs Retail sentiment. (2-3 sentences)
    4. "profile_insight": Analysis of Volume Profile (POC/VWAP). (2-3 sentences)
    5. "macro_insight": Analysis of Seasonality, Correlations, and OI. (2-3 sentences)
    6. "projection_insight": Comments on the Volatility/ATR targets. (2-3 sentences)
    7. "executive_summary": A simplified HTML/Markdown formatted Strategic Report (Title, Verdict, Key Drivers, Trade Plan). This should be detailed and concluding.

    **DATA CONTEXT:**
    {context_dict}
    
    Return ONLY raw JSON.
    """

    try:
        with st.spinner("AI Strategist is analyzing all modules..."):
            response = model.generate_content(prompt)
            import json
            return json.loads(response.text)
    except Exception as e:
        st.error(f"AI Error: {e}")
        return {
            "volume_insight": "AI unavailable.",
            "structure_insight": "AI unavailable.",
            "positioning_insight": "AI unavailable.",
            "profile_insight": "AI unavailable.",
            "macro_insight": "AI unavailable.",
            "projection_insight": "AI unavailable.",
            "executive_summary": f"Error: {e}"
        }
