print("Starting symbol check...")
from openbb import obb
import pandas as pd

try:
    # Try different potential symbols for Silver
    symbols = ["XAGUSD", "SI=F", "GC=F", "SIL"]
    for sym in symbols:
        print(f"Testing {sym}...")
        try:
           # Note: OpenBB V4 might use different paths for commodities/crypto/forex
           # Trying equity first as it's most generic in yfinance
           df = obb.equity.price.historical(symbol=sym, provider="yfinance").to_df()
           if not df.empty:
               print(f"Success for {sym}: {len(df)} rows")
               print(df.tail(2))
               print(df.columns)
        except Exception as e:
            print(f"Failed {sym}: {e}")

except Exception as e:
    print(f"Global error: {e}")

print("Done.")