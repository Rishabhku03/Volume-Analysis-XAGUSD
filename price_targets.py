
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from openbb import obb
import volume_profile as vp # Reuse logic
from sklearn.linear_model import LinearRegression

def fetch_data(symbol="SI=F"):
    # Reuse volume profile fetch for consistency
    return vp.fetch_data(symbol=symbol, start_date="2024-01-01")

def calculate_targets(df):
    if df.empty:
        return {}
    
    df = df.copy()
    current_price = df['close'].iloc[-1]
    
    # 1. Volatility (ATR)
    # 14-day ATR
    df['TR'] = np.maximum(
        df['high'] - df['low'],
        np.maximum(abs(df['high'] - df['close'].shift(1)), abs(df['low'] - df['close'].shift(1)))
    )
    atr_14 = df['TR'].rolling(14).mean().iloc[-1]
    
    # Projected Range (30 days out)
    # Expected Move ~ Price +/- (ATR * sqrt(Time))
    days_out = 30
    vol_move = atr_14 * np.sqrt(days_out)
    
    atr_upper = current_price + vol_move
    atr_lower = current_price - vol_move
    
    # 2. Structural Targets (Volume Profile)
    # We look for HVNs (High Volume Nodes) in the last year
    profile = vp.calculate_volume_profile(df, bins=100)
    
    # Simple peak finding: find bins with volume > 90th percentile
    # Or just use the largest peaks above/below current price
    
    # Filter for nodes with significant volume
    significant_vol = profile['volume'].mean() + profile['volume'].std()
    nodes = profile[profile['volume'] > significant_vol]
    
    # Find nearest HVN above
    resistance_nodes = nodes[nodes.index > current_price * 1.01] # 1% buffer
    next_resistance = resistance_nodes.index.min() if not resistance_nodes.empty else atr_upper
    
    # Find nearest HVN below
    support_nodes = nodes[nodes.index < current_price * 0.99]
    next_support = support_nodes.index.max() if not support_nodes.empty else atr_lower
    
    # 3. Trend Projection (Linear Regression)
    # Last 50 days
    lookback = 50
    reg_df = df.tail(lookback).reset_index(drop=True)
    X = reg_df.index.values.reshape(-1, 1)
    y = reg_df['close'].values
    
    model = LinearRegression()
    model.fit(X, y)
    
    # Project 30 days
    X_new = np.arange(lookback, lookback + days_out).reshape(-1, 1)
    trend_proj = model.predict(X_new)[-1]
    
    return {
        'current_price': current_price,
        'atr_upper': atr_upper,
        'atr_lower': atr_lower,
        'next_resistance': next_resistance,
        'next_support': next_support,
        'trend_target': trend_proj,
        'atr_val': atr_14
    }

def plot_projection_fan(df, targets):
    if df.empty or not targets:
        return None
        
    last_date = df.index[-1]
    future_dates = pd.date_range(start=last_date, periods=31, freq='B')[1:] # 30 business days
    
    fig = go.Figure()
    
    # 1. Historical Price
    plot_df = df.tail(100)
    fig.add_trace(go.Scatter(x=plot_df.index, y=plot_df['close'], name='History', line=dict(color='black')))
    
    # 2. Cones (Fan)
    # Create triangle vertices: (last_date, price) -> (future_date, upper/lower)
    
    # ATR Cone (Volatility)
    fig.add_trace(go.Scatter(
        x=[last_date, future_dates[-1], future_dates[-1], last_date],
        y=[targets['current_price'], targets['atr_upper'], targets['atr_lower'], targets['current_price']],
        fill='toself', fillcolor='rgba(128,128,128,0.2)',
        line=dict(color='rgba(255,255,255,0)'),
        name='Expected Volatility', showlegend=True
    ))
    
    # 3. Targets (Lines)
    # Resistance
    fig.add_hline(y=targets['next_resistance'], line_dash="dash", line_color="green", 
                  annotation_text=f"Structure Res: {targets['next_resistance']:.2f}", annotation_position="top right")
                  
    # Support
    fig.add_hline(y=targets['next_support'], line_dash="dash", line_color="red", 
                  annotation_text=f"Structure Sup: {targets['next_support']:.2f}", annotation_position="bottom right")
    
    # Trend Line
    fig.add_trace(go.Scatter(
        x=[last_date, future_dates[-1]],
        y=[targets['current_price'], targets['trend_target']],
        line=dict(color='blue', dash='dot'),
        name='Trend Projection'
    ))

    fig.update_layout(title_text="Price Projections (30-Day Outlook)", 
                      template="plotly_white", height=600)
                      
    return fig

if __name__ == "__main__":
    df = fetch_data()
    if not df.empty:
        tgts = calculate_targets(df)
        print("Targets:", tgts)
        fig = plot_projection_fan(df, tgts)
        fig.write_image("price_projection.png")
        print("Chart saved.")
