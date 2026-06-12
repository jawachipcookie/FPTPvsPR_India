import pandas as pd
import os

# Load historical data
src_path = "india-votes-data/archive/2024 Parliamentary Elections India.csv"
if not os.path.exists(src_path):
    print(f"Source file not found: {src_path}")
    exit(1)

# Read with semicolon separator
df = pd.read_csv(src_path, sep=';', quoting=1) # quoting=1 means all fields are quoted

# Select and rename columns
# The header was: "State";"Constituency";"Party";"Candidate";"Votes";"State ID";"Constituency ID"
df_target = df[['Constituency', 'Party', 'Votes']].copy()
df_target.columns = ['constituency', 'party', 'evm_votes']

# Filter for a specific state if needed, but here we just take some samples
# Let's take Haryana (State ID S07) if it exists, or just the first 1000 rows
# Looking at the header, State is the first column.
haryana_df = df[df['State'] == 'Haryana']
if not haryana_df.empty:
    df_sample = haryana_df[['Constituency', 'Party', 'Votes']].copy()
    df_sample.columns = ['constituency', 'party', 'evm_votes']
else:
    df_sample = df_target.head(1000)

# Save to the target file
os.makedirs("india-votes-data/data", exist_ok=True)
df_sample.to_csv("india-votes-data/data/2024Assembly-HR.csv", index=False)
print(f"Created india-votes-data/data/2024Assembly-HR.csv with {len(df_sample)} rows.")
