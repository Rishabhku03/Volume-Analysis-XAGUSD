
import pandas as pd
import matplotlib.pyplot as plt
from openbb import obb
import plotly.graph_objects as go
from plotly.subplots import make_subplots

def fetch_cot_data(start_date="2024-01-01"):
    print(f"Fetching COT data for Market Balance (005406) from {start_date}...")
    try:
        cot = obb.regulators.cftc.cot(series_id="005406", start_date=start_date).to_df()
        cot.index = pd.to_datetime(cot.index)
        
        # 1. Institutions (Non-Commercial)
        cot['Inst_Net'] = cot['noncomm_positions_long_all'] - cot['noncomm_positions_short_all']
        
        # 2. Retail (Non-Reportable)
        cot['Retail_Net'] = cot['nonrept_positions_long_all'] - cot['nonrept_positions_short_all']
        
        # 3. Commercials (Hedgers)
        # Note: 'comm_positions_long_all' usually exists in legacy
        if 'comm_positions_long_all' in cot.columns:
            cot['Comm_Net'] = cot['comm_positions_long_all'] - cot['comm_positions_short_all']
        else:
            print("Commercial columns not found. Checking alternatives...")
            # Fallback logic if needed, but typically checked in previous steps
            return pd.DataFrame()
            
        return cot

    except Exception as e:
        print(f"Error fetching data: {e}")
        return pd.DataFrame()

def fetch_price(start_date="2024-01-01"):
    try:
        df = obb.equity.price.historical(symbol="SI=F", start_date=start_date, provider="yfinance").to_df()
        df.index = pd.to_datetime(df.index)
        return df
    except:
        return pd.DataFrame()

def analyze_balance(cot_df):
    if cot_df.empty:
        return

    latest = cot_df.iloc[-1]
    
    inst_net = latest['Inst_Net']
    retail_net = latest['Retail_Net']
    comm_net = latest['Comm_Net']
    
    total_balance = inst_net + retail_net + comm_net
    
    print("\n" + "="*60)
    print(f"MARKET BALANCE ANALYSIS (As of {latest.name.strftime('%Y-%m-%d')})")
    print("="*60)
    print(f"{'Group':<20} {'Net Position':<15} {'Action'}")
    print("-" * 60)
    
    # Determine Status
    def get_status(val): return "LONG" if val > 0 else "SHORT"
    
    print(f"{'Institutions':<20} {inst_net:,.0f} ({get_status(inst_net)})")
    print(f"{'Retail':<20} {retail_net:,.0f} ({get_status(retail_net)})")
    print(f"{'Commercials':<20} {comm_net:,.0f} ({get_status(comm_net)})")
    
    print("-" * 60)
    print(f"Total Reported Net: {total_balance:,.0f} (Should be near 0)")
    
    print("\nCONCLUSION:")
    if comm_net > 0 and inst_net < 0:
        print(">> COMMERCIALS are the BUYERS absorbing Institutional Selling.")
        print("   (Hedgers typically buy when prices fall or to lock in supply)")
    elif comm_net < 0 and inst_net > 0:
        print(">> COMMERCIALS are SELLING to Institutions.")
    
    print("="*60 + "\n")
    
    return {
        "inst_net": inst_net,
        "inst_status": get_status(inst_net),
        "retail_net": retail_net,
        "retail_status": get_status(retail_net),
        "comm_net": comm_net,
        "comm_status": get_status(comm_net),
        "total_bal": total_balance
    }

def plot_balance(cot_df, price_df, filename=None):
    if cot_df.empty or price_df.empty:
        return None

    # Forward fill COT to daily
    aligned_cot = cot_df.reindex(price_df.index, method='ffill')
    
    start_date = max(cot_df.index.min(), price_df.index.min())
    plot_cot = aligned_cot[aligned_cot.index >= start_date]
    plot_price = price_df[price_df.index >= start_date]
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 12), sharex=True, gridspec_kw={'height_ratios': [1, 1]})
    
    # Chart 1: Price
    ax1.plot(plot_price.index, plot_price['close'], color='black', label='Silver Price')
    ax1.set_title("Silver Price")
    ax1.grid(True, alpha=0.3)
    ax1.legend()
    
    # Chart 2: Net Positions
    ax2.plot(plot_cot.index, plot_cot['Inst_Net'], color='red', label='Institutions (Net)', linewidth=2)
    ax2.plot(plot_cot.index, plot_cot['Retail_Net'], color='blue', label='Retail (Net)', linewidth=2)
    ax2.plot(plot_cot.index, plot_cot['Comm_Net'], color='green', label='Commercials (Net)', linewidth=2)
    
    # Zero Line
    ax2.axhline(0, color='black', linestyle='--', alpha=0.5)
    
    ax2.set_title("Net Dealer Positioning (Who is holding the bag?)")
    ax2.set_ylabel("Net Contracts")
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    if filename:
        plt.savefig(filename)
        print(f"Chart saved to {filename}")
        
    return fig

def plot_commercial_overlay(cot_df, price_df, filename=None):
    if cot_df.empty or price_df.empty:
        return None

    # Forward fill COT
    aligned_cot = cot_df.reindex(price_df.index, method='ffill')
    
    start_date = max(cot_df.index.min(), price_df.index.min())
    plot_cot = aligned_cot[aligned_cot.index >= start_date]
    plot_price = price_df[price_df.index >= start_date]
    
    fig, ax1 = plt.subplots(figsize=(14, 8))
    
    # Plot Price
    ax1.plot(plot_price.index, plot_price['close'], color='black', label='Silver Price', linewidth=1.5)
    ax1.set_ylabel('Price', color='black')
    ax1.set_title('Commercials (Hedgers) Net Positioning vs Silver Price')
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc='upper left')

    # Create twin axis for COT
    ax2 = ax1.twinx()
    
    # Fill area for Commercial Net (Green if Long, Red if Short - though usually short which is bullish for them if less short? 
    # Actually commercials are hedges. Net Long = Bullish (rare for silver/gold usually they are short).
    # Let's keep green/red logic.
    
    if 'Comm_Net' in plot_cot.columns:
        series = plot_cot['Comm_Net']
    elif 'comm_net' in plot_cot.columns:
        series = plot_cot['comm_net']
    else:
        return None
        
    ax2.fill_between(plot_cot.index, series, 0, where=(series >= 0), color='green', alpha=0.3, label='Net Long (Comm)')
    ax2.fill_between(plot_cot.index, series, 0, where=(series < 0), color='red', alpha=0.3, label='Net Short (Comm)')
    
    ax2.plot(plot_cot.index, series, color='darkgreen', alpha=0.6, linewidth=1)
    
    ax2.set_ylabel('Commercial Net Positions', color='darkgreen')
    ax2.legend(loc='upper right')
    ax2.axhline(0, color='gray', linestyle='--', alpha=0.5)

    plt.tight_layout()
    if filename:
        plt.savefig(filename)
    
    return fig

def plot_interactive_balance(cot_df, price_df):
    if cot_df.empty or price_df.empty:
        return None

    # Forward fill COT to daily
    aligned_cot = cot_df.reindex(price_df.index, method='ffill')
    start_date = max(cot_df.index.min(), price_df.index.min())
    plot_cot = aligned_cot[aligned_cot.index >= start_date]
    plot_price = price_df[price_df.index >= start_date]
    
    # Subplots
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.05,
                        subplot_titles=("Silver Price", "Net Dealer Positioning"),
                        row_heights=[0.4, 0.6])
    
    # 1. Price
    fig.add_trace(go.Scatter(x=plot_price.index, y=plot_price['close'], name='Silver Price', line=dict(color='black')), row=1, col=1)
    
    # 2. Net Positions
    fig.add_trace(go.Scatter(x=plot_cot.index, y=plot_cot['Inst_Net'], name='Institutions', line=dict(color='red', width=2)), row=2, col=1)
    fig.add_trace(go.Scatter(x=plot_cot.index, y=plot_cot['Retail_Net'], name='Retail', line=dict(color='blue', width=2)), row=2, col=1)
    fig.add_trace(go.Scatter(x=plot_cot.index, y=plot_cot['Comm_Net'], name='Commercials', line=dict(color='green', width=2)), row=2, col=1)
    
    # Zero line
    fig.add_hline(y=0, line_dash="dash", line_color="gray", row=2, col=1)
    
    fig.update_layout(height=800, title_text="Market Structure Balance (Interactive)", hovermode="x unified", template="plotly_white")
    
    return fig

def plot_interactive_commercial_overlay(cot_df, price_df):
    if cot_df.empty or price_df.empty:
        return None

    # Forward fill COT
    aligned_cot = cot_df.reindex(price_df.index, method='ffill')
    start_date = max(cot_df.index.min(), price_df.index.min())
    plot_cot = aligned_cot[aligned_cot.index >= start_date]
    plot_price = price_df[price_df.index >= start_date]
    
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    
    # Price
    fig.add_trace(go.Scatter(x=plot_price.index, y=plot_price['close'], name='Silver Price', line=dict(color='black')), secondary_y=False)
    
    # Commercial Net
    series = plot_cot['Comm_Net'] if 'Comm_Net' in plot_cot.columns else plot_cot['comm_net']
    
    fig.add_trace(go.Scatter(x=plot_cot.index, y=series, name='Comm Net', line=dict(color='darkgreen')), secondary_y=True)
    fig.add_trace(go.Scatter(x=plot_cot.index, y=series, showlegend=False, 
                             line=dict(width=0), fill='tozeroy', 
                             fillcolor='rgba(0,100,0,0.2)'), secondary_y=True)
                             
    fig.update_layout(title_text="Commercials (Hedgers) vs Price", hovermode="x unified", template="plotly_white")
    fig.update_yaxes(title_text="Price", secondary_y=False)
    fig.update_yaxes(title_text="Net Contracts", secondary_y=True)
    
    return fig

if __name__ == "__main__":
    cot = fetch_cot_data()
    price = fetch_price()
    
    if not cot.empty:
        analyze_balance(cot)
        plot_balance(cot, price)
