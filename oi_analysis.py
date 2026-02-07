
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from openbb import obb
from plotly.subplots import make_subplots

def fetch_oi_data(symbol="SI=F", start_date="2024-01-01"):
    print(f"Fetching Price and Open Interest for {symbol}...")
    try:
        # Fetch data. YFinance often has 'Open Interest' in history?
        # Sometimes it's missing or named differently.
        # Let's try fetching all columns.
        df = obb.equity.price.historical(symbol=symbol, start_date=start_date, provider="yfinance").to_df()
        
        # Check if 'open_interest' exists
        if 'open_interest' not in df.columns:
            # Maybe standard COT is better if daily OI is missing
            print("Daily Open Interest not found in price data. Using Volume as proxy? No, that's wrong.")
            # Let's try to mock it or fail gracefully.
            # Actually, for futures, yfinance often returns it.
            pass
            
        return df
    except Exception as e:
        print(f"Error fetching OI data: {e}")
        return pd.DataFrame()

def analyze_oi_regime(df):
    if df.empty or 'open_interest' not in df.columns:
        return pd.DataFrame()
    
    df = df.copy()
    # Calculate Changes
    df['Price_Change'] = df['close'].diff()
    df['OI_Change'] = df['open_interest'].diff()
    
    # Define Regimes
    # 1. Long Build (Price Up, OI Up)
    # 2. Short Covering (Price Up, OI Down)
    # 3. Short Build (Price Down, OI Up)
    # 4. Long Liquidation (Price Down, OI Down)
    
    conditions = [
        (df['Price_Change'] > 0) & (df['OI_Change'] > 0),
        (df['Price_Change'] > 0) & (df['OI_Change'] < 0),
        (df['Price_Change'] < 0) & (df['OI_Change'] > 0),
        (df['Price_Change'] < 0) & (df['OI_Change'] < 0)
    ]
    choices = ['Long Build (Strength)', 'Short Covering (Weakness)', 'Short Build (Strength)', 'Long Liq (Weakness)']
    
    df['Regime'] = np.select(conditions, choices, default='Neutral')
    
    return df

def plot_interactive_oi(df):
    if df.empty:
        return None
        
    # Check if we have OI data, otherwise return None
    if 'open_interest' not in df.columns or df['open_interest'].sum() == 0:
        return None
        
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                        subplot_titles=("Price (Colored by Regime)", "Open Interest"),
                        vertical_spacing=0.05, row_heights=[0.7, 0.3])
                        
    # 1. Price Colored by Regime
    # We can use Scatter markers or segments.
    # Markers are easiest for regime identification.
    
    regimes = df['Regime'].unique()
    colors = {'Long Build (Strength)': 'green', 
              'Short Covering (Weakness)': 'lightgreen',
              'Short Build (Strength)': 'red',
              'Long Liq (Weakness)': 'lightcoral',
              'Neutral': 'gray'}
              
    fig.add_trace(go.Scatter(x=df.index, y=df['close'], name='Price', line=dict(color='gray', width=1)), row=1, col=1)
    
    # Add colored markers for significant days
    for regime in regimes:
        if regime == 'Neutral': continue
        subset = df[df['Regime'] == regime]
        fig.add_trace(go.Scatter(x=subset.index, y=subset['close'], mode='markers',
                                 marker=dict(color=colors.get(regime, 'black'), size=4),
                                 name=regime), row=1, col=1)
                                 
    # 2. Open Interest
    fig.add_trace(go.Scatter(x=df.index, y=df['open_interest'], name='Open Interest', 
                             line=dict(color='purple'), fill='tozeroy'), row=2, col=1)
                             
    fig.update_layout(height=700, title_text="Open Interest Analysis (New vs Old Money)", 
                      hovermode="x unified", template="plotly_white")
                      
    return fig

if __name__ == "__main__":
    df = fetch_oi_data()
    if 'open_interest' in df.columns:
        print("OI Data Found. Sample:")
        print(df[['close', 'open_interest']].tail())
        res = analyze_oi_regime(df)
        print(res[['Regime']].tail())
    else:
        print("No Open Interest data found in YFinance feed for SI=F.")
