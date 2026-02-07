
print("Checking OpenBB for COT data...")
try:
    from openbb import obb
    print("OpenBB imported.")
    
    # Attempt to find COT functions in likely namespaces
    print("\nSearching directories for 'cot'...")
    try:
        # Check regulators (common in V4)
        if hasattr(obb, 'regulators'):
            print("obb.regulators found. Attributes:")
            print(dir(obb.regulators))
            if hasattr(obb.regulators, 'cftc'):
                print("obb.regulators.cftc found. Attributes:")
                print(dir(obb.regulators.cftc))
    except Exception as e:
        print(f"Error checking regulators: {e}")

    try:
        # Check derivatives
        if hasattr(obb, 'derivatives'):
            print("obb.derivatives found. Attributes:")
            print(dir(obb.derivatives))
            if hasattr(obb.derivatives, 'futures'):
                 print("obb.derivatives.futures found. Attributes:")
                 print(dir(obb.derivatives.futures))
    except Exception as e:
         print(f"Error checking derivatives: {e}")

except Exception as e:
    print(f"Import failed: {e}")
