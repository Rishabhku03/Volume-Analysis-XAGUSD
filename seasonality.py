
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from openbb import obb

def fetch_history(symbol="SI=F"):
    print(f"Fetching 20 years of history for {symbol}...")
    try:
        # Fetch long term history
        df = obb.equity.price.historical(symbol=symbol, start_date="2004-01-01", provider="yfinance").to_df()
        return df[['close']]
    except Exception as e:
        print(f"Error fetching history: {e}")
        return pd.DataFrame()

def calculate_seasonality(df):
    if df.empty:
        return pd.DataFrame(), pd.DataFrame()
        
    df = df.copy()
    df.index = pd.to_datetime(df.index)
    df['Returns'] = df['close'].pct_change()
    df['Month'] = df.index.month_name()
    df['Month_Num'] = df.index.month
    
    # 1. Average Monthly Returns
    monthly_stats = df.groupby('Month_Num')['Returns'].agg(['mean', 'median', 'std', lambda x: (x > 0).mean()]).rename(columns={'<lambda_0>': 'Win_Rate'})
    
    # Map back to names
    month_names = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'May', 6: 'Jun', 
                   7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dec'}
    monthly_stats.index = monthly_stats.index.map(month_names)
    
    # 2. Cumulative Seasonality (Hypothetical Year)
    # Start at 100, apply average returns
    seasonal_path = (1 + monthly_stats['mean']).cumprod() * 100
    seasonal_path = seasonal_path / seasonal_path.iloc[0] * 100 # Normalize start
    
    return monthly_stats, seasonal_path

def plot_interactive_seasonality(monthly_stats):
    if monthly_stats.empty:
        return None
        
    fig = go.Figure()
    
    # Bar Chart of Average Returns
    colors = ['green' if x >= 0 else 'red' for x in monthly_stats['mean']]
    
    fig.add_trace(go.Bar(x=monthly_stats.index, y=monthly_stats['mean']*100,
                         marker_color=colors,
                         text=(monthly_stats['mean']*100).round(1).astype(str) + '%',
                         textposition='auto',
                         name='Avg Return'))
                         
    # Overlay Win Rate as Line? Or just hover.
    # Let's add Win Rate as a line on secondary axis for context
    # Actually, simplistic is better. Hover shows win rate.
    
    fig.update_traces(hovertemplate='<b>%{x}</b><br>Avg Return: %{y:.2f}%<br>Win Rate: %{customdata:.0%}',
                      customdata=monthly_stats['Win_Rate'])
    
    fig.update_layout(title_text="Silver Seasonality (20-Year Average)", 
                      yaxis_title="Average Monthly Return (%)",
                      template="plotly_white",
                      height=500)
                      
    return fig

if __name__ == "__main__":
    df = fetch_history()
    if not df.empty:
        stats, path = calculate_seasonality(df)
        print("Monthly Stats:")
        print(stats)
        fig = plot_interactive_seasonality(stats)
        fig.write_image("seasonality.png")
        print("Chart saved.")
