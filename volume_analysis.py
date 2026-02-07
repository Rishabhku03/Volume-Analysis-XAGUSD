import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from openbb import obb
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def fetch_silver_data(symbol="SI=F", start_date="2024-01-01"):
    print(f"Fetching data for {symbol} starting from {start_date}...")
    try:
        # Fetching daily data suitable for volume analysis
        df = obb.equity.price.historical(symbol=symbol, 
                                        start_date=start_date, 
                                        provider="yfinance").to_df()
        return df
    except Exception as e:
        print(f"Error fetching data: {e}")
        return pd.DataFrame()

def apply_leibovit_vr(df):
    """
    Applies simplified Leibovit Volume Reversal (VR) logic.
    VR+ (Buy): Increased Volume AND Price Up (Close > Open).
               Often ideally following a downtrend, but strictly: Vol > PrevVol AND Close > Open.
    VR- (Sell): Increased Volume AND Price Down (Close < Open).
               Vol > PrevVol AND Close < Open.
    """
    if df.empty:
        return df

    # Calculate Previous Volume
    df['prev_volume'] = df['volume'].shift(1)
    
    # -----------------------------------------------------
    # 1. Standard Trend Filters
    # -----------------------------------------------------
    df['SMA_50'] = df['close'].rolling(window=50).mean()
    df['Vol_SMA_50'] = df['volume'].rolling(window=50).mean()
    
    # -----------------------------------------------------
    # 2. Leibovit Volume Reversal (VR)
    # -----------------------------------------------------
    # Strong Signal Condition: Volume > 1.25x 50-day Avg AND Higher than previous day
    is_strong_volume = (df['volume'] > df['prev_volume']) & (df['volume'] > df['Vol_SMA_50'] * 1.25)
    
    df['VR_Plus'] = is_strong_volume & (df['close'] > df['open'])
    df['VR_Minus'] = is_strong_volume & (df['close'] < df['open'])

    # -----------------------------------------------------
    # 3. Advanced Volume Flow Indicators
    # -----------------------------------------------------
    
    # A. On-Balance Volume (OBV)
    # If Close > Prev Close, Vol is +ve. If Close < Prev Close, Vol is -ve.
    df['obv_change'] = 0
    df.loc[df['close'] > df['close'].shift(1), 'obv_change'] = df['volume']
    df.loc[df['close'] < df['close'].shift(1), 'obv_change'] = -df['volume']
    df['OBV'] = df['obv_change'].cumsum()
    
    # B. Accumulation/Distribution Line (ADL)
    # MFM = ((Close - Low) - (High - Close)) / (High - Low)
    # MFV = MFM * Volume
    # ADL = Cumulative MFV
    # Handle division by zero (High == Low)
    high_low_range = df['high'] - df['low']
    mfm = ((df['close'] - df['low']) - (df['high'] - df['close'])) / high_low_range
    mfm = mfm.fillna(0) # If High=Low, MFM is 0
    mfv = mfm * df['volume']
    df['ADL'] = mfv.cumsum()
    
    # C. Chaikin Money Flow (CMF)
    # Sum of MFV for n periods / Sum of Volume for n periods
    # Standard: 20 or 21 days
    n_cmf = 20
    df['CMF'] = df['volume'].rolling(window=n_cmf).apply(lambda x: (mfm[x.index] * x).sum(), raw=False) / df['volume'].rolling(window=n_cmf).sum()

    return df

def list_signals(df):
    """Prints all generated signals with their dates."""
    if df.empty:
        return

    print("\n" + "="*60)
    print("GENERATED STRONG SIGNALS (Last 1 Year)")
    print("="*60)
    
    # Filter for rows with signals
    signals = df[df['VR_Plus'] | df['VR_Minus']].copy()
    
    if signals.empty:
        print("No strong signals found in the analyzed period.")
        return

    print(f"{'Date':<12} {'Signal':<10} {'Price':<8} {'Vol vs Avg':<12} {'CMF (Flow)':<10}")
    print("-" * 60)
    
    for date, row in signals.iterrows():
        sig_type = "B (VR+)" if row['VR_Plus'] else "S (VR-)"
        date_str = date.strftime('%Y-%m-%d') if hasattr(date, 'strftime') else str(date).split()[0]
        vol_pct = (row['volume'] / row['Vol_SMA_50'] - 1) * 100
        cmf_val = row['CMF']
        
        # Check convergence
        # If VR+ (Buy) and CMF > 0 (Inflow) -> Convergent
        # If VR+ (Buy) and CMF < 0 (Outflow) -> Divergent (Weak)
        flow_status = "Good"
        if (row['VR_Plus'] and cmf_val < 0) or (row['VR_Minus'] and cmf_val > 0):
             flow_status = "Div!"
        
        print(f"{date_str:<12} {sig_type:<10} {row['close']:<8.2f} +{vol_pct:.0f}%      {cmf_val:>6.2f} {flow_status}")
    print("="*60 + "\n")

def generate_recommendation(df):
    if df.empty:
        print("No data to analyze.")
        return

    latest = df.iloc[-1]
    list_signals(df.tail(252)) # List signals for the last trading year

    # Check for signals in the last 5 days
    recent_period = df.tail(5)
    has_recent_vr_plus = recent_period['VR_Plus'].any()
    has_recent_vr_minus = recent_period['VR_Minus'].any()
    
    price_vs_sma = "ABOVE" if latest['close'] > latest['SMA_50'] else "BELOW"
    cmf_status = "INFLOW (Bullish)" if latest['CMF'] > 0 else "OUTFLOW (Bearish)"
    
    print("\n" + "="*50)
    date_str = latest.name.strftime('%Y-%m-%d') if hasattr(latest.name, 'strftime') else str(latest.name)
    print(f"ADVANCED ANALYSIS RESULT FOR {date_str}")
    print("="*50)
    print(f"Current Price: {latest['close']:.2f}")
    print(f"Trend (SMA 50): {price_vs_sma}")
    print(f"Money Flow (CMF): {latest['CMF']:.2f} -> {cmf_status}")
    
    recommendation = "NEUTRAL / HOLD"
    reason = "No strong immediate triggers."
    
    # Logic with Confirmation
    if has_recent_vr_plus:
        if latest['CMF'] > 0.05:
            recommendation = "BUY (STRONG)"
            reason = "VR+ with Strong Money Inflow (Price & Volume Agree)."
        elif latest['CMF'] < 0:
             recommendation = "BUY (WEAK/CAUTION)"
             reason = "VR+ but Money Flow is Negative (Divergence)."
        else:
            recommendation = "BUY"
            reason = "VR+ Signal."
            
    elif has_recent_vr_minus:
        if latest['CMF'] < -0.05:
            recommendation = "SELL (STRONG)"
            reason = "VR- with Strong Money Outflow."
        elif latest['CMF'] > 0:
            recommendation = "SELL (WEAK/CAUTION)"
            reason = "VR- but Money Flow is Positive (Divergence)."
        else:
            recommendation = "SELL"
            reason = "VR- Signal."

    print(f"FINAL RECOMMENDATION: {recommendation}")
    print(f"Reason: {reason}")
    print("="*50 + "\n")

    return {
        "recommendation": recommendation,
        "reason": reason,
        "price": latest['close'],
        "trend": price_vs_sma,
        "cmf": latest['CMF'],
        "cmf_status": cmf_status
    }

def plot_analysis(df, filename=None):
    if df.empty:
        return None

    plot_df = df.tail(150)
    
    # Create 3 subplots: Price, OBV, CMF
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(14, 14), sharex=True, gridspec_kw={'height_ratios': [3, 1.5, 1.5]})
    
    # Panel 1: Price, SMA, VR Signals
    ax1.plot(plot_df.index, plot_df['close'], label='Close Price', color='black', linewidth=1.5)
    ax1.plot(plot_df.index, plot_df['SMA_50'], label='50 SMA', color='royalblue', linestyle='--')
    
    vr_plus = plot_df[plot_df['VR_Plus']]
    ax1.scatter(vr_plus.index, vr_plus['low'] * 0.98, marker='^', color='green', label='VR+', s=120, zorder=5)
    
    vr_minus = plot_df[plot_df['VR_Minus']]
    ax1.scatter(vr_minus.index, vr_minus['high'] * 1.02, marker='v', color='red', label='VR-', s=120, zorder=5)
    
    ax1.set_title(f"Silver (SI=F) - Advanced Volume Analysis")
    ax1.set_ylabel("Price")
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)

    # Panel 2: On-Balance Volume (OBV)
    ax2.plot(plot_df.index, plot_df['OBV'], color='purple', label='On-Balance Volume (OBV)', linewidth=1.5)
    ax2.set_ylabel("Accumulation\n(OBV)")
    ax2.legend(loc='upper left')
    ax2.grid(True, alpha=0.3)
    
    # Panel 3: Chaikin Money Flow (CMF)
    # Green bars for +ve, Red for -ve
    colors_cmf = ['green' if x >= 0 else 'red' for x in plot_df['CMF']]
    ax3.bar(plot_df.index, plot_df['CMF'], color=colors_cmf, alpha=0.7, label='Chaikin Money Flow (20)')
    ax3.axhline(0, color='black', linestyle='-', linewidth=0.5)
    ax3.axhline(0.1, color='green', linestyle='--', linewidth=0.5, alpha=0.5)
    ax3.axhline(-0.1, color='red', linestyle='--', linewidth=0.5, alpha=0.5)
    
    ax3.set_ylabel("Money Flow\n(CMF)")
    ax3.legend(loc='upper left')
    ax3.grid(True, alpha=0.3)
    
    plt.tight_layout()
    
    if filename:
        plt.savefig(filename)
        print(f"Analysis chart saved to {filename}")
        
    return fig

def plot_interactive_analysis(df):
    if df.empty:
        return None

    plot_df = df.tail(150)
    
    # Create subplots with shared x-axis
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, 
                        vertical_spacing=0.05, 
                        row_heights=[0.5, 0.25, 0.25],
                        subplot_titles=("Silver Price & Volume Reversals", "On-Balance Volume (OBV)", "Chaikin Money Flow (CMF)"))
                        
    # 1. Price CandleStick
    fig.add_trace(go.Candlestick(x=plot_df.index,
                                 open=plot_df['open'], high=plot_df['high'],
                                 low=plot_df['low'], close=plot_df['close'],
                                 name='Price'), row=1, col=1)
                                 
    # SMA 50
    fig.add_trace(go.Scatter(x=plot_df.index, y=plot_df['SMA_50'], line=dict(color='blue', width=1), name='50 SMA'), row=1, col=1)
    
    # VR+ Signals (Markers)
    vr_plus = plot_df[plot_df['VR_Plus']]
    fig.add_trace(go.Scatter(x=vr_plus.index, y=vr_plus['low']*0.99, mode='markers', 
                             marker=dict(symbol='triangle-up', size=10, color='green'),
                             name='VR+ (Buy)'), row=1, col=1)

    # VR- Signals
    vr_minus = plot_df[plot_df['VR_Minus']]
    fig.add_trace(go.Scatter(x=vr_minus.index, y=vr_minus['high']*1.01, mode='markers', 
                             marker=dict(symbol='triangle-down', size=10, color='red'),
                             name='VR- (Sell)'), row=1, col=1)

    # 2. OBV
    fig.add_trace(go.Scatter(x=plot_df.index, y=plot_df['OBV'], line=dict(color='purple'), name='OBV'), row=2, col=1)
    
    # 3. CMF (Bar)
    colors = ['green' if x >= 0 else 'red' for x in plot_df['CMF']]
    fig.add_trace(go.Bar(x=plot_df.index, y=plot_df['CMF'], marker_color=colors, name='CMF'), row=3, col=1)
    
    # Layout updates
    fig.update_layout(height=800, xaxis_rangeslider_visible=False, title_text="Advanced Volume Analysis (Interactive)", template="plotly_white")
    fig.update_xaxes(showgrid=True, gridwidth=1, gridcolor='LightGray')
    fig.update_yaxes(showgrid=True, gridwidth=1, gridcolor='LightGray')
    
    return fig

if __name__ == "__main__":
    df = fetch_silver_data()
    if not df.empty:
        df = apply_leibovit_vr(df)
        generate_recommendation(df)
        plot_analysis(df)
