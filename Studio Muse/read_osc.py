import pandas as pd
import sys

FILE_PATH = "../obsbot_center_osc_definition20250314.xlsx"

try:
    print(f"Stats: Reading {FILE_PATH}...")
    df = pd.read_excel(FILE_PATH)
    print("✅ File read successfully!")
    print("\nColumns found:", df.columns.tolist())
    print("\n--- First 20 Rows ---")
    print(df.head(20).to_string())
    
    # targeted search for OSC paths
    print("\n--- All OSC Addresses Found ---")
    for col in df.columns:
        for val in df[col].dropna():
            if isinstance(val, str) and val.strip().startswith("/OBSBOT"):
                print(val.strip())

except Exception as e:
    print(f"❌ Error reading Excel: {e}")
