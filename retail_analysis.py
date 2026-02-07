
import pandas as pd
import matplotlib.pyplot as plt
from openbb import obb
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def fetch_cot_data(start_date="2024-01-01"):
    print(f"Fetching COT data for Silver (005406) starting from {start_date}...")
    try:
        # Silver Series ID: 005406
        cot = obb.regulators.cftc.cot(series_id="005406", start_date=start_date).to_df()
        
        # Ensure index is datetime
        cot.index = pd.to_datetime(cot.index)
        
        # Identify Retail / Non-Reportable columns
        # Based on check_retail_cols.py: 'nonrept_positions_long_all', 'nonrept_positions_short_all'
        
        rtl_long_col = 'nonrept_positions_long_all'
        rtl_short_col = 'nonrept_positions_short_all'
        
        if rtl_long_col in cot.columns:
            print(f"Using Retail columns: '{rtl_long_col}' & '{rtl_short_col}'")
            cot['retail_long'] = cot[rtl_long_col]
            cot['retail_short'] = cot[rtl_short_col]
            cot['Retail_Net_Position'] = cot['retail_long'] - cot['retail_short']
            return cot
        else:
            print("Failed to identify Retail columns. Available columns:")
            print(cot.columns.tolist()[:20])
            return pd.DataFrame()

    except Exception as e:
        print(f"Error fetching COT data: {e}")
        return pd.DataFrame()

def fetch_price_data(start_date="2024-01-01"):
    print(f"Fetching Price data for SI=F from {start_date}...")
    try:
        df = obb.equity.price.historical(symbol="SI=F", start_date=start_date, provider="yfinance").to_df()
        df.index = pd.to_datetime(df.index)
        return df
    except Exception as e:
        print(f"Error fetching price data: {e}")
        return pd.DataFrame()

def analyze_retail_activity(cot_df):
    if cot_df.empty:
        return

    latest = cot_df.iloc[-1]
    prev = cot_df.iloc[-2]
    
    net_pos = latest['Retail_Net_Position']
    prev_net_pos = prev['Retail_Net_Position']
    change = net_pos - prev_net_pos
    
    # Calculate 1-year extremes
    one_year = cot_df.tail(52)
    min_pos = one_year['Retail_Net_Position'].min()
    max_pos = one_year['Retail_Net_Position'].max()
    
    # Normalize current position (0% = Min, 100% = Max)
    sentiment_score = (net_pos - min_pos) / (max_pos - min_pos) * 100
    
    print("\n" + "="*50)
    print(f"RETAIL POSITIONING ANALYSIS (As of {latest.name.strftime('%Y-%m-%d')})")
    print("="*50)
    print(f"Retail Net Position: {net_pos:,.0f} contracts")
    print(f"Weekly Change: {change:+,.0f} contracts")
    
    status_dir = "NET LONG" if net_pos > 0 else "NET SHORT"
    
    action = "HOLDING"
    if change > 0:
        action = "ACCUMULATING (Buying)"
    elif change < 0:
        action = "DISTRIBUTING (Selling)"
        
    print(f"Status: Retail Traders are {status_dir} and {action}.")
    
    print(f"Retail Sentiment Score (1yr): {sentiment_score:.1f}% (0=Bearish Extreme, 100=Bullish Extreme)")
    
    if sentiment_score > 80:
        print("Insight: Retail is Extremely Bullish.")
    elif sentiment_score < 20:
        print("Insight: Retail is Extremely Bearish.")
    
    print("="*50 + "\n")

    return {
        "net_pos": net_pos,
        "change": change,
        "sentiment": sentiment_score,
        "status": status_dir,
        "action": action
    }

def plot_overlay(cot_df, price_df, filename=None):
    if cot_df.empty or price_df.empty:
        return None

    # Align dates: Reindex COT to daily to match price (Forward Fill)
    aligned_cot = cot_df.reindex(price_df.index, method='ffill')
    
    # Slice to same timeframe
    common_start = max(cot_df.index.min(), price_df.index.min())
    plot_cot = aligned_cot[aligned_cot.index >= common_start]
    plot_price = price_df[price_df.index >= common_start]
    
    fig, ax1 = plt.subplots(figsize=(14, 8))
    
    # Plot Price
    ax1.plot(plot_price.index, plot_price['close'], color='black', label='Silver Price (SI=F)', linewidth=1.5)
    ax1.set_ylabel('Price', color='black')
    ax1.set_title('Retail (Small Spec) Net Positioning vs Silver Price')
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc='upper left')

    # Create twin axis for COT
    ax2 = ax1.twinx()
    
    # Fill area for Retail Net Position
    # Using Blue for Retail to distinguish from Institutional Green/Red
    ax2.fill_between(plot_cot.index, plot_cot['Retail_Net_Position'], 0, 
                     color='dodgerblue', alpha=0.4, label='Retail Net Position')
    
    ax2.plot(plot_cot.index, plot_cot['Retail_Net_Position'], color='blue', alpha=0.6, linewidth=1)
    
    ax2.set_ylabel('Retail Net Positions (Contracts)', color='blue')
    ax2.legend(loc='upper right')
    
    # Add zero line for COT
    ax2.axhline(0, color='gray', linestyle='--', alpha=0.5)

    plt.tight_layout()
    plt.tight_layout()
    
    if filename:
        plt.savefig(filename)
        print(f"Chart saved to {filename}")
        
    return fig

def plot_interactive_overlay(cot_df, price_df):
    if cot_df.empty or price_df.empty:
        return None

    # Align dates
    aligned_cot = cot_df.reindex(price_df.index, method='ffill')
    start_date = max(cot_df.index.min(), price_df.index.min())
    plot_cot = aligned_cot[aligned_cot.index >= start_date]
    plot_price = price_df[price_df.index >= start_date]
    
    # Create figure with secondary y-axis
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # Price
    fig.add_trace(go.Scatter(x=plot_price.index, y=plot_price['close'], name='Silver Price', line=dict(color='black')), secondary_y=False)
    
    # Retail Position (Blue)
    fig.add_trace(go.Scatter(x=plot_cot.index, y=plot_cot['Retail_Net_Position'], name='Retail Net', line=dict(color='blue')), secondary_y=True)
    fig.add_trace(go.Scatter(x=plot_cot.index, y=plot_cot['Retail_Net_Position'], showlegend=False, 
                             line=dict(width=0), fill='tozeroy', 
                             fillcolor='rgba(0,0,255,0.2)'), secondary_y=True)

    # Layout
    fig.update_layout(title_text="Retail Net Positioning vs Price", hovermode="x unified", template="plotly_white")
    fig.update_yaxes(title_text="Price", secondary_y=False)
    fig.update_yaxes(title_text="Net Contracts", secondary_y=True)
    
    return fig

if __name__ == "__main__":
    cot = fetch_cot_data()
    price = fetch_price_data()
    
    if not cot.empty:
        analyze_retail_activity(cot)
        if not price.empty:
            plot_overlay(cot, price)
