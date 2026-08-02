# XAG/USD Quantitative Market Analysis

A modular research dashboard for analyzing silver (XAG/USD) through technical, positioning, market-structure, and macro signals.

The project turns several independent market-analysis modules into a single Streamlit command center. It is designed to make a research process reproducible and to separate data collection, signal generation, visualization, and final synthesis.

## What the Dashboard Covers

- **Volume signals:** Volume Ratio, OBV, Chaikin Money Flow, and directional recommendations
- **Positioning:** institutional, commercial, and retail exposure using COT-style data
- **Market structure:** participant balance, anchored VWAP, volume profile, and point of control
- **Macro context:** rolling relationships with gold, DXY, and broader risk assets
- **Regime analysis:** seasonality, open-interest behavior, and volatility conditions
- **Price scenarios:** ATR-based ranges, structural support/resistance, and trend projections
- **Research summary:** an algorithmic report that consolidates module outputs into an executive view

## Project Structure

- `dashboard.py` — Streamlit application and shared research context
- `volume_analysis.py` — volume indicators and signal generation
- `institutional_analysis.py` / `retail_analysis.py` — participant positioning
- `market_balance.py` — commercial positioning and market balance
- `volume_profile.py` — VWAP and auction-market analysis
- `correlation_analysis.py` — cross-asset relationships
- `seasonality.py` / `oi_analysis.py` — temporal and open-interest regimes
- `price_targets.py` — projection and target calculations

## Run Locally

```bash
git clone https://github.com/Rishabhku03/Volume-Analysis-XAGUSD.git
cd Volume-Analysis-XAGUSD
# Install the Python packages imported by the analysis modules
streamlit run dashboard.py
```

## Research Workflow

1. Fetch and standardize price and positioning data.
2. Calculate module-level signals and market regimes.
3. Build an auditable shared context from the calculated outputs.
4. Render interactive Plotly/Streamlit views.
5. Produce an integrated research summary and scenario ranges.

## Notes

- This repository is a research and portfolio project, not investment advice.
- Data availability varies across feeds, especially for open interest and positioning.
- The dashboard exposes intermediate indicators so conclusions can be inspected rather than treated as a black box.

## Tech Stack

Python · Pandas · Streamlit · Plotly · Matplotlib · quantitative analysis · market data
