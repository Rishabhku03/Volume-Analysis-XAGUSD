
import pandas as pd
import matplotlib.pyplot as plt
from openbb import obb
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def fetch_cot_data(start_date="2024-01-01"):
    print(f"Fetching COT data for Silver (005406) starting from {start_date}...")
    try:
        # Silver Series ID: 005406
        # Using standard legacy report which splits into Non-Commercial (Large Spec) and Commercial (Hedgers)
        cot = obb.regulators.cftc.cot(series_id="005406", start_date=start_date).to_df()
        
        # Ensure index is datetime
        cot.index = pd.to_datetime(cot.index)
        
        # Helper to find columns loosely if exact names change
        def get_col(candidates):
            for c in candidates:
                for col in cot.columns:
                    if c.lower() in col.lower():
                        return col
            return None

        # Identify columns for Non-Commercial (Large Specs)
        # Usually "Noncommercial Long", "Noncommercial Short"
        # Or "Money Manager Long" for Disaggregated
        
        # Try finding Non-Commercial first (Legacy)
        nc_long = get_col(['noncomm_positions_long_all', 'noncommercial long', 'non-commercial long'])
        nc_short = get_col(['noncomm_positions_short_all', 'noncommercial short', 'non-commercial short'])
        
        if not nc_long or not nc_short:
             print("Could not find standard Non-Commercial columns. trying Managed Money...")
             nc_long = get_col(['managed money long', 'money manager long'])
             nc_short = get_col(['managed money short', 'money manager short'])
        
        if nc_long and nc_short:
            print(f"Using columns: Long='{nc_long}', Short='{nc_short}'")
            cot['clean_long'] = cot[nc_long]
            cot['clean_short'] = cot[nc_short]
            cot['Net_Position'] = cot['clean_long'] - cot['clean_short']
            return cot
        else:
            print("Failed to identify Long/Short columns. Available columns:")
            print(cot.columns.tolist()[:20]) # Print first 20 lines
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

def analyze_institutional_activity(cot_df):
    if cot_df.empty:
        return

    latest = cot_df.iloc[-1]
    prev = cot_df.iloc[-2]
    
    net_pos = latest['Net_Position']
    prev_net_pos = prev['Net_Position']
    change = net_pos - prev_net_pos
    
    # Calculate 1-year extremes
    one_year = cot_df.tail(52)
    min_pos = one_year['Net_Position'].min()
    max_pos = one_year['Net_Position'].max()
    
    # Normalize current position (0% = Min, 100% = Max)
    sentiment_score = (net_pos - min_pos) / (max_pos - min_pos) * 100
    
    print("\n" + "="*50)
    print(f"INSTITUTIONAL POSITIONING ANALYSIS (As of {latest.name.strftime('%Y-%m-%d')})")
    print("="*50)
    print(f"Net Position (Longs - Shorts): {net_pos:,.0f} contracts")
    print(f"Weekly Change: {change:+,.0f} contracts")
    
    status = "NEUTRAL"
    action = "HOLDING"
    
    if change > 0:
        action = "ACCUMULATING (Buying)"
    elif change < 0:
        action = "DISTRIBUTING (Selling)"
        
    if net_pos > 0:
        status_dir = "NET LONG"
    else:
        status_dir = "NET SHORT"
        
    print(f"Status: Institutions are {status_dir} and {action}.")
    
    print(f"Sentiment Score (1yr): {sentiment_score:.1f}% (0=Bearish Extreme, 100=Bullish Extreme)")
    
    if sentiment_score > 80:
        print("WARNING: Institutional positioning is very crowded (Potential Top).")
    elif sentiment_score < 20:
        print("WARNING: Institutional positioning is very washed out (Potential Bottom).")
    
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
    # COT is released weekly (Tuesday data released Friday). We forward fill to show the 'prevailing' sentiment.
    aligned_cot = cot_df.reindex(price_df.index, method='ffill')
    
    # Slice to same timeframe
    common_start = max(cot_df.index.min(), price_df.index.min())
    plot_cot = aligned_cot[aligned_cot.index >= common_start]
    plot_price = price_df[price_df.index >= common_start]
    
    fig, ax1 = plt.subplots(figsize=(14, 8))
    
    # Plot Price
    ax1.plot(plot_price.index, plot_price['close'], color='black', label='Silver Price (SI=F)', linewidth=1.5)
    ax1.set_ylabel('Price', color='black')
    ax1.set_title('Institutional Net Positioning vs Silver Price')
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc='upper left')

    # Create twin axis for COT
    ax2 = ax1.twinx()
    
    # Fill area for Net Position
    ax2.fill_between(plot_cot.index, plot_cot['Net_Position'], 0, 
                     where=(plot_cot['Net_Position'] >= 0), color='green', alpha=0.3, label='Net Long (Inst)')
    ax2.fill_between(plot_cot.index, plot_cot['Net_Position'], 0, 
                     where=(plot_cot['Net_Position'] < 0), color='red', alpha=0.3, label='Net Short (Inst)')
    
    ax2.plot(plot_cot.index, plot_cot['Net_Position'], color='green', alpha=0.6, linewidth=1)
    
    ax2.set_ylabel('Net Positions (Contracts)', color='green')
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
    
    # Add Price (Line)
    fig.add_trace(go.Scatter(x=plot_price.index, y=plot_price['close'], name='Silver Price', line=dict(color='black')), secondary_y=False)
    
    # Add Net Position (Area)
    # Plotly doesn't have simple fill_between for pos/neg, so we add two traces
    
    # Trace 1: The actual line
    fig.add_trace(go.Scatter(x=plot_cot.index, y=plot_cot['Net_Position'], name='Net Position', line=dict(color='green')), secondary_y=True)
    
    # Optional: Fills can be complex in plotly for pos/neg split. 
    # For simplicity, we just use a filled area to zero or bar chart.
    # Let's use Bar for net position as it's cleaner interactively or stick to line.
    # Line with fill='tozeroy' works but doesn't change color easily. 
    # We will use simple line + filled area to zero with semi-transparent green.
    
    fig.add_trace(go.Scatter(x=plot_cot.index, y=plot_cot['Net_Position'], showlegend=False, 
                             line=dict(width=0), fill='tozeroy', 
                             fillcolor='rgba(0,128,0,0.2)'), secondary_y=True)

    # Layout
    fig.update_layout(title_text="Institutional Net Positioning vs Price", hovermode="x unified", template="plotly_white")
    fig.update_yaxes(title_text="Price", secondary_y=False)
    fig.update_yaxes(title_text="Net Contracts", secondary_y=True)
    
    return fig

if __name__ == "__main__":
    cot = fetch_cot_data()
    price = fetch_price_data()
    
    if not cot.empty:
        analyze_institutional_activity(cot)
        if not price.empty:
            plot_overlay(cot, price)
