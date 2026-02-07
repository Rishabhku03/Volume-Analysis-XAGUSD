
import pandas as pd
from openbb import obb

print("Fetching COT data to identify Retail/Non-Reportable columns...")
try:
    cot = obb.regulators.cftc.cot(series_id="005406", start_date="2024-01-01").to_df()
    
    print("\nSearching for 'nonrept' or 'non-reportable' columns:")
    for col in cot.columns:
        if "nonrept" in col.lower() or "nonreportable" in col.lower():
            print(col)
            
    print("\nSample Data (First 2 rows of found columns):")
    target_cols = [c for c in cot.columns if "nonrept" in c.lower()]
    if target_cols:
        print(cot[target_cols].head(2))

except Exception as e:
    print(f"Error: {e}")
