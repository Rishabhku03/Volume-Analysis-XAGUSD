
print("Verifying COT function...")
try:
    from openbb import obb
    print("OpenBB imported.")
    
    if hasattr(obb, 'regulators'):
        print("obb.regulators exists.")
        if hasattr(obb.regulators, 'cftc'):
             print("obb.regulators.cftc exists.")
             if hasattr(obb.regulators.cftc, 'cot'):
                 print("obb.regulators.cftc.cot exists!")
                 # Try to fetch generic list or help?
                 # Or just try to fetch for Silver
                 try:
                     print("Attempting to fetch COT for Silver...")
                     # Common providers for COT: cftc, government_us? 
                     # OpenBB might default providers.
                     # "Silver" might need to be "SILVER" or "005406" (legacy CFTC code)
                     # But obb usually handles strings.
                     df = obb.regulators.cftc.cot(series_id="005406").to_df() # 005406 is CME Silver
                     print("Fetched using ID 005406!")
                     print(df.tail())
                 except Exception as e:
                     print(f"Failed numeric ID fetch: {e}")
                     try:
                        # Try searching or using symbol
                        # Note: In V4 cot search might be a different function like cot_search
                        print("Trying to fetch using symbol 'SILVER'...")
                        df = obb.regulators.cftc.cot(id="SILVER").to_df()
                        print("Fetched using 'SILVER'!")
                        print(df.head())
                     except Exception as e2:
                        print(f"Failed string ID fetch: {e2}")

    else:
        print("obb.regulators NOT found.")
        # Fallback check
        print(f"obb dir: {dir(obb)}")

except Exception as e:
    print(f"Global error: {e}")
