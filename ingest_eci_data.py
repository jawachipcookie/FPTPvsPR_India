import pandas as pd
import requests
import json
import sys
import re

def process_eci_data(csv_filepath: str, api_endpoint: str):
    """
    Ingests raw ECI CSVs, calculates seat allocation, and transmits to the analytics engine.
    Expected CSV columns: constituency, party, evm_votes, state
    """
    try:
        df = pd.read_csv(csv_filepath)
        
        # Extract year from filename (e.g. 2024General.csv -> 2024)
        filename = os.path.basename(csv_filepath)
        match = re.search(r'(\d{4})', filename)
        year = int(match.group(1)) if match else 2024
        print(f"Detected Year: {year}")
        
    except Exception as e:
        print(f"Error reading dataset: {e}")
        sys.exit(1)
    
    # Coerce votes to numeric, dropping NaNs
    df['evm_votes'] = pd.to_numeric(df['evm_votes'], errors='coerce').fillna(0)
    
    # Group by state and constituency to handle different states
    constituencies = df.groupby(['state', 'constituency'])
    success_count = 0
    total_constituencies = len(constituencies)
    
    print(f"Processing {total_constituencies} constituencies...")

    for (state_name, const_name), const_df in constituencies:
        # Aggregate total votes per party in the specific constituency
        party_votes = const_df.groupby('party')['evm_votes'].sum().reset_index()
        
        # Determine FPTP Seat Winner
        winner_idx = party_votes['evm_votes'].idxmax()
        party_votes['seats_won'] = 0
        party_votes.loc[winner_idx, 'seats_won'] = 1
        
        # Construct API Payload (V2)
        results = [
            {
                "party_name": row['party'],
                "votes_received": int(row['evm_votes']),
                "seats_won": int(row['seats_won']),
                "candidate_name": "Unknown" # Placeholder
            }
            for _, row in party_votes.iterrows()
        ]
            
        payload = {
            "constituency_name": str(const_name),
            "state_name": str(state_name),
            "election_year": year,
            "election_type": "Parliamentary",
            "results": results
        }
        
        # Transmit to Electoral Delta Engine (V2 Endpoint)
        try:
            response = requests.post(api_endpoint, json=payload)
            if response.status_code == 200:
                success_count += 1
                if success_count % 50 == 0:
                    print(f"Processed {success_count}/{total_constituencies} constituencies...")
            else:
                print(f"[FAILED] {const_name} | API Error: {response.text}")
        except requests.exceptions.ConnectionError:
            print("Connection refused. Ensure delta.py FastAPI server is running on port 8000.")
            sys.exit(1)
            
    print(f"\nIngestion Complete. Successfully processed {success_count} constituencies.")

if __name__ == "__main__":
    import os
    # Execute script against the target CSV datasets
    DATA_DIR = "india-votes-data/data"
    LOCAL_API = "http://localhost:8000/api/v2/analytics/disproportionality"
    
    datasets = ["2014General.csv", "2019General.csv", "2024General.csv"]
    
    for ds in datasets:
        target_csv = os.path.join(DATA_DIR, ds)
        if os.path.exists(target_csv):
            print(f"Initializing pipeline for dataset: {target_csv}")
            process_eci_data(target_csv, LOCAL_API)
        else:
            print(f"Skipping missing dataset: {target_csv}")
