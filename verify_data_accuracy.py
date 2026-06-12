import sqlite3
import pandas as pd

def check_accuracy(db_path='electoral_delta.db'):
    conn = sqlite3.connect(db_path)
    
    print("--- Data Accuracy Check ---")
    
    # 1. Check if total_votes_cast matches sum of party votes
    query_votes = """
    SELECT m.constituency_id, m.total_votes_cast, SUM(r.votes_received) as sum_party_votes
    FROM constituency_metrics m
    JOIN election_results r ON m.constituency_id = r.constituency_id AND m.election_id = r.election_id
    GROUP BY m.constituency_id, m.election_id
    """
    df_votes = pd.read_sql_query(query_votes, conn)
    mismatches = df_votes[df_votes['total_votes_cast'] != df_votes['sum_party_votes']]
    
    if mismatches.empty:
        print("[OK] Total votes cast match sum of party votes for all constituencies.")
    else:
        print(f"[FAIL] Found {len(mismatches)} constituencies where total votes don't match sum of party votes.")
        print(mismatches.head())

    # 2. Check if there is exactly one winner (seats_won=1) per constituency
    query_winners = """
    SELECT constituency_id, election_id, SUM(seats_won) as total_winners
    FROM election_results
    GROUP BY constituency_id, election_id
    """
    df_winners = pd.read_sql_query(query_winners, conn)
    bad_winners = df_winners[df_winners['total_winners'] != 1]
    
    if bad_winners.empty:
        print("[OK] Exactly one winner per constituency per election.")
    else:
        print(f"[FAIL] Found {len(bad_winners)} cases where there isn't exactly one winner.")
        print(bad_winners.head())

    # 3. Check if the winner actually has the most votes
    query_top_votes = """
    SELECT r.constituency_id, r.election_id, r.party_id, r.votes_received, r.seats_won,
           MAX(r.votes_received) OVER(PARTITION BY r.constituency_id, r.election_id) as max_votes
    FROM election_results r
    """
    df_top = pd.read_sql_query(query_top_votes, conn)
    winner_not_top = df_top[(df_top['seats_won'] == 1) & (df_top['votes_received'] < df_top['max_votes'])]
    
    if winner_not_top.empty:
        print("[OK] All winners have the highest votes in their constituencies.")
    else:
        print(f"[FAIL] Found {len(winner_not_top)} cases where winner doesn't have max votes.")
        print(winner_not_top.head())

    conn.close()

if __name__ == "__main__":
    check_accuracy()
