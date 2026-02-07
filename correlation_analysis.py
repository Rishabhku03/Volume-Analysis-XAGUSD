
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from openbb import obb
from plotly.subplots import make_subplots

def fetch_correlation_data(start_date="2024-01-01"):
    print(f"Fetching data for Silver, Gold, DXY, and SPY from {start_date}...")
    try:
        # Silver
        silver = obb.equity.price.historical(symbol="SI=F", start_date=start_date, provider="yfinance").to_df()
        silver = silver[['close']].rename(columns={'close': 'Silver'})
        
        # Gold
        gold = obb.equity.price.historical(symbol="GC=F", start_date=start_date, provider="yfinance").to_df()
        gold = gold[['close']].rename(columns={'close': 'Gold'})
        
        # DXY (US Dollar Index) - DX-Y.NYB or DX=F
        dxy = obb.equity.price.historical(symbol="DX-Y.NYB", start_date=start_date, provider="yfinance").to_df()
        dxy = dxy[['close']].rename(columns={'close': 'DXY'})
        
        # S&P 500
        spy = obb.equity.price.historical(symbol="SPY", start_date=start_date, provider="yfinance").to_df()
        spy = spy[['close']].rename(columns={'close': 'SPY'})
        
        # Combine
        dfs = [silver, gold, dxy, spy]
        combined = pd.concat(dfs, axis=1).dropna()
        return combined
        
    except Exception as e:
        print(f"Error fetching correlation data: {e}")
        return pd.DataFrame()

def calculate_rolling_correlation(df, window=20):
    if df.empty:
        return pd.DataFrame()
    
    corr_df = pd.DataFrame(index=df.index)
    
    # Calculate rolling correlation of Silver vs others
    # We need returns for correlation, not prices, to avoid spurious correlation
    returns = df.pct_change()
    
    corr_df['Yellow_Metal_Correlation'] = returns['Silver'].rolling(window).corr(returns['Gold'])
    corr_df['Dollar_Correlation'] = returns['Silver'].rolling(window).corr(returns['DXY'])
    corr_df['Risk_Correlation'] = returns['Silver'].rolling(window).corr(returns['SPY'])
    
    return corr_df

def plot_interactive_correlation(df, corr_df):
    if df.empty or corr_df.empty:
        return None
        
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                        subplot_titles=("Silver Price", "20-Day Rolling Correlations"),
                        vertical_spacing=0.05, row_heights=[0.4, 0.6])
                        
    # 1. Silver Price
    fig.add_trace(go.Scatter(x=df.index, y=df['Silver'], name='Silver', line=dict(color='black')), row=1, col=1)
    
    # 2. Correlations
    fig.add_trace(go.Scatter(x=corr_df.index, y=corr_df['Yellow_Metal_Correlation'], name='vs Gold', line=dict(color='gold')), row=2, col=1)
    fig.add_trace(go.Scatter(x=corr_df.index, y=corr_df['Dollar_Correlation'], name='vs DXY', line=dict(color='green')), row=2, col=1)
    fig.add_trace(go.Scatter(x=corr_df.index, y=corr_df['Risk_Correlation'], name='vs SPY (Risk)', line=dict(color='blue')), row=2, col=1)
    
    # Add zero line
    fig.add_hline(y=0, line_dash="dash", line_color="gray", row=2, col=1)
    fig.add_hline(y=0.8, line_dash="dot", line_color="red", annotation_text="Strong +", row=2, col=1)
    fig.add_hline(y=-0.8, line_dash="dot", line_color="red", annotation_text="Strong -", row=2, col=1)
    
    fig.update_layout(height=700, title_text="Inter-market Correlations (Interactive)", 
                      hovermode="x unified", template="plotly_white")
                      
    return fig

if __name__ == "__main__":
    df = fetch_correlation_data()
    if not df.empty:
        corr = calculate_rolling_correlation(df)
        print(corr.tail())
        fig = plot_interactive_correlation(df, corr)
        fig.write_image("correlation_analysis.png")
        print("Chart saved to correlation_analysis.png")
