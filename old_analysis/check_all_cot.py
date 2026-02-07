
import pandas as pd
from openbb import obb

print("Fetching COT data to identify ALL participant categories...")
try:
    cot = obb.regulators.cftc.cot(series_id="005406", start_date="2024-01-01").to_df()
    
    print("\nListing all columns in batches:")
    cols = cot.columns.tolist()
    for i in range(0, len(cols), 10):
        print(cols[i:i+10])
            
    print("\nLooking for specific categories:")
    categories = ['comm', 'swap', 'prod', 'money', 'other']
    for cat in categories:
        print(f"\n--- {cat.upper()} ---")
        found = [c for c in cols if cat in c.lower()]
        print(found[:5]) # Print first 5 matches

except Exception as e:
    print(f"Error: {e}")
