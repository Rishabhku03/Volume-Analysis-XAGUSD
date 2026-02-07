
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from openbb import obb
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def fetch_data(symbol="SI=F", start_date="2025-01-01"):
    print(f"Fetching data for {symbol} from {start_date}...")
    try:
        # We need data with volume available
        df = obb.equity.price.historical(symbol=symbol, start_date=start_date, provider="yfinance").to_df()
        df.index = pd.to_datetime(df.index)
        return df
    except Exception as e:
        print(f"Error fetching data: {e}")
        return pd.DataFrame()

def calculate_vwap(df):
    """Calculates Volume Weighted Average Price."""
    # Typical Price
    df['tp'] = (df['high'] + df['low'] + df['close']) / 3
    df['tp_vol'] = df['tp'] * df['volume']
    
    # Cumulative VWAP (Anchored from start of data)
    df['cumulative_tp_vol'] = df['tp_vol'].cumsum()
    df['cumulative_vol'] = df['volume'].cumsum()
    df['VWAP'] = df['cumulative_tp_vol'] / df['cumulative_vol']
    return df

def calculate_volume_profile(df, bins=50):
    """Calculates Volume Profile Histogram."""
    # Define price bins
    price_min = df['low'].min()
    price_max = df['high'].max()
    price_range = np.linspace(price_min, price_max, bins)
    
    # Create histogram
    # We attribute volume to the 'close' price bin for simplicity, 
    # though valid ticks would be better (not available here).
    # A better approximation is distributing volume across the High-Low range, 
    # but for daily bars, using Close or Typical Price is a standard approximation.
    
    profile = pd.DataFrame(index=price_range[:-1], columns=['volume'])
    profile['volume'] = 0.0
    
    # Simple Binning by Close Price
    # (Fast method)
    for i in range(len(price_range)-1):
        # Find closes within this bin
        lower = price_range[i]
        upper = price_range[i+1]
        mask = (df['close'] >= lower) & (df['close'] < upper)
        vol_sum = df.loc[mask, 'volume'].sum()
        profile.iloc[i] = vol_sum
        
    return profile

def analyze_profile(df, profile):
    latest = df.iloc[-1]
    curr_price = latest['close']
    vwap = latest['VWAP']
    
    # Point of Control (POC) - Price level with Max Volume
    poc_idx = profile['volume'].idxmax()
    poc_vol = profile['volume'].max()
    
    # Determine Value Area (70% of volume around POC) is complex to implement perfectly 
    # without tick data, so we focus on POC.
    
    print("\n" + "="*50)
    date_str = latest.name.strftime('%Y-%m-%d')
    print(f"VOLUME PROFILE ANALYSIS (Auction Market Theory) - {date_str}")
    print("="*50)
    print(f"Current Price: {curr_price:.2f}")
    print(f"VWAP (Anchored): {vwap:.2f}")
    print(f"Point of Control (POC): {poc_idx:.2f}")
    
    status = "NEUTRAL"
    bias = "Fair Value"
    
    if curr_price > vwap:
        status = "BULLISH"
        bias = "Buyers in Control (Above Value)"
    elif curr_price < vwap:
        status = "BEARISH"
        bias = "Sellers in Control (Below Value)"
        
    print(f"Trend Status: {status} ({bias})")
    
    # Reversion check
    dist_to_poc = (curr_price - poc_idx) / poc_idx * 100
    print(f"Distance to POC: {dist_to_poc:.1f}%")
    
    if abs(dist_to_poc) > 10:
        print("Note: Price is far from POC. Watch for reversion to mean.")
    
    print("="*50 + "\n")

    return {
        "price": curr_price,
        "vwap": vwap,
        "poc": poc_idx,
        "status": status,
        "bias": bias
    }

def plot_profile(df, profile, filename=None):
    if df.empty or profile.empty:
        return

    fig = plt.figure(figsize=(14, 8))
    # Add GridSpec for Ratio (Main Chart : Profile)
    gs = fig.add_gridspec(1, 2,  width_ratios=[3, 1], wspace=0.05)
    
    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1], sharey=ax1) # Share Y axis (Price)

    # --- Chart 1: Price & VWAP ---
    ax1.plot(df.index, df['close'], label='Close Price', color='black')
    ax1.plot(df.index, df['VWAP'], label='VWAP (Anchored)', color='orange', linewidth=2)
    
    ax1.set_title("Silver (SI=F) Price vs VWAP")
    ax1.set_ylabel("Price")
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)
    
    # --- Chart 2: Volume Profile Histogram ---
    # Horizontal Bar chart: Y=Price Bins, X=Volume
    ax2.barh(profile.index, profile['volume'], height=(profile.index[1]-profile.index[0]), 
             align='edge', color='cornflowerblue', alpha=0.6, edgecolor='gray')
    
    # Highlight POC
    poc_price = profile['volume'].idxmax()
    ax2.axhline(poc_price, color='red', linestyle='-', linewidth=2, label=f'POC ({poc_price:.2f})')
    
    # Highlight Current Price line across both
    current_price = df['close'].iloc[-1]
    ax1.axhline(current_price, color='green', linestyle='--', alpha=0.5)
    ax2.axhline(current_price, color='green', linestyle='--', alpha=0.5, label=f'Price ({current_price:.2f})')

    ax2.set_title("Volume Profile")
    ax2.set_xlabel("Volume Traded")
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    # Hide Y labels for profile (since shared)
    plt.setp(ax2.get_yticklabels(), visible=False)
    
    if filename:
        plt.savefig(filename)
        print(f"Chart saved to {filename}")
        
    return fig

def plot_interactive_profile(df, profile):
    if df.empty or profile.empty:
        return None

    # Create figure with 2 subplots like matplotlib (Side by Side)
    # Row 1, Col 1: Price
    # Row 1, Col 2: Profile (Histogram)
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, 
                        column_widths=[0.75, 0.25], horizontal_spacing=0.02,
                        subplot_titles=("Price & VWAP", "Volume Profile"))
                        
    # 1. Price Chart
    fig.add_trace(go.Scatter(x=df.index, y=df['close'], name='Close Price', line=dict(color='black')), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df['VWAP'], name='VWAP (Anchored)', line=dict(color='orange', width=2)), row=1, col=1)
    
    # 2. Volume Profile (Horizontal Bar)
    # We use Bar with orientation 'h'
    # x = volume, y = price bins
    fig.add_trace(go.Bar(x=profile['volume'], y=profile.index, orientation='h', 
                         marker_color='cornflowerblue', opacity=0.6, name='Volume Profile'), row=1, col=2)
                         
    # POC Line on Chart 2
    poc_price = profile['volume'].idxmax()
    fig.add_hline(y=poc_price, line_color="red", line_width=2, annotation_text="POC", row=1, col=2)
    
    # Current Price Line across both
    curr = df['close'].iloc[-1]
    fig.add_hline(y=curr, line_dash="dash", line_color="green", annotation_text="Price")
    
    fig.update_layout(height=600, title_text="Volume Profile Analysis (Interactive)", template="plotly_white")
    fig.update_xaxes(title_text="Date", row=1, col=1)
    fig.update_xaxes(title_text="Volume", row=1, col=2)
    
    return fig

if __name__ == "__main__":
    # Fetch 1 Year of data to build a valid profile
    data = fetch_data(start_date="2025-01-01")
    if not data.empty:
        data = calculate_vwap(data)
        profile = calculate_volume_profile(data, bins=100) # 100 bins for resolution
        analyze_profile(data, profile)
        plot_profile(data, profile)
