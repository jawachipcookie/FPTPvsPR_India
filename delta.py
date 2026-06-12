import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from sqlalchemy import create_engine, func
from sqlalchemy.orm import sessionmaker, Session
import os

from models import Base, State, District, Constituency, Election, Party, ElectionResult, ConstituencyMetric

# Database Configuration
# Default to local SQLite if PostgreSQL URL is not provided
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./electoral_delta.db")

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Electoral Delta Engine", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class PartyResult(BaseModel):
    party_name: str
    votes_received: int
    seats_won: int
    candidate_name: Optional[str] = None

class ElectoralDataset(BaseModel):
    constituency_name: str
    state_name: str
    election_year: int
    election_type: str
    results: List[PartyResult]

def calculate_gallagher_index(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0
    deviation = df['vote_share_pct'] - df['seat_share_pct']
    sum_squares = np.sum(deviation ** 2)
    return float(np.sqrt(sum_squares / 2.0))

def calculate_pr_allocation(df: pd.DataFrame, total_seats: int, threshold_pct: float = 1.0) -> pd.DataFrame:
    """
    Executes D'Hondt Proportional Representation allocation.
    Expects DataFrame with columns: ['party', 'votes']
    Reduced threshold to 1.0% to allow more parties in the simulation.
    """
    total_votes = df['votes'].sum()
    if total_votes == 0:
        return pd.DataFrame(columns=['party', 'votes', 'vote_share', 'allocated_seats'])
        
    df['vote_share'] = (df['votes'] / total_votes) * 100.0
    
    # Enforce statutory threshold filtering (Lowered to 1% for better simulation variety)
    pr_df = df[df['vote_share'] >= threshold_pct].copy()
    if pr_df.empty:
        # If no party meets threshold, use all parties
        pr_df = df.copy()
        
    pr_df['allocated_seats'] = 0
    
    # Iterative seat distribution
    for _ in range(total_seats):
        pr_df['quotient'] = pr_df['votes'] / (pr_df['allocated_seats'] + 1)
        winner_idx = pr_df['quotient'].idxmax()
        pr_df.loc[winner_idx, 'allocated_seats'] += 1
        
    return pr_df[['party', 'votes', 'vote_share', 'allocated_seats']]

@app.get("/api/v2/analytics/counter-factual/{year}")
async def get_counter_factual_analysis(year: int, db: Session = Depends(get_db)):
    try:
        # Get election id for the year (Prefer Parliamentary)
        election = db.query(Election).filter_by(year=year, type="Parliamentary").first()
        if not election:
            election = db.query(Election).filter_by(year=year).first()
            
        if not election:
             raise HTTPException(status_code=404, detail="No elections found for this year.")

        # Aggregate national/regional results for the election
        results = db.query(
            Party.name.label("party"),
            func.sum(ElectionResult.votes_received).label("votes"),
            func.sum(ElectionResult.seats_won).label("fptp_seats")
        ).join(ElectionResult, Party.id == ElectionResult.party_id) \
         .filter(ElectionResult.election_id == election.id) \
         .group_by(Party.name).all()

        if not results:
            raise HTTPException(status_code=404, detail="No results found for this election.")

        df = pd.DataFrame([dict(r._asdict()) for r in results])
        total_seats = int(df['fptp_seats'].sum())
        
        # Calculate PR allocation
        pr_results = calculate_pr_allocation(df.copy(), total_seats)
        
        # Merge results for comparison
        comparison = df.merge(pr_results[['party', 'allocated_seats']], on='party', how='left').fillna(0)
        comparison.rename(columns={'allocated_seats': 'pr_seats'}, inplace=True)
        
        return {
            "election_id": election.id,
            "total_seats": total_seats,
            "comparison": comparison.to_dict(orient="records")
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v2/analytics/disproportionality")
async def process_electoral_metrics(data: ElectoralDataset, db: Session = Depends(get_db)):
    try:
        # 1. Ensure Election exists
        election = db.query(Election).filter_by(year=data.election_year, type=data.election_type).first()
        if not election:
            election = Election(year=data.election_year, type=data.election_type)
            db.add(election)
            db.flush()

        # 2. Ensure State exists
        state = db.query(State).filter_by(name=data.state_name).first()
        if not state:
            # Generate a unique code
            base_code = data.state_name[:3].upper()
            code = base_code
            for i in range(1, 100):
                existing = db.query(State).filter_by(code=code).first()
                if not existing:
                    break
                code = f"{base_code[:2]}{i}"
            
            state = State(name=data.state_name, code=code)
            db.add(state)
            try:
                db.flush()
            except:
                db.rollback()
                state = db.query(State).filter_by(name=data.state_name).first()

        # 3. Ensure District exists (Placeholder or extracted from data)
        district = db.query(District).filter_by(state_id=state.id, name="Default").first()
        if not district:
            district = District(state_id=state.id, name="Default")
            db.add(district)
            db.flush()

        # 4. Ensure Constituency exists
        constituency = db.query(Constituency).filter_by(district_id=district.id, name=data.constituency_name).first()
        if not constituency:
            constituency = Constituency(district_id=district.id, name=data.constituency_name)
            db.add(constituency)
            db.flush()

        # 5. Process Results and Calculate Metrics
        records = []
        for r in data.results:
            # Ensure Party exists
            party = db.query(Party).filter_by(name=r.party_name).first()
            if not party:
                party = Party(name=r.party_name)
                db.add(party)
                db.flush()
            
            records.append({
                "party_id": party.id,
                "party": r.party_name,
                "votes": r.votes_received,
                "seats": r.seats_won,
                "candidate": r.candidate_name
            })
            
            # Save/Update Individual Result
            res_obj = db.query(ElectionResult).filter_by(
                constituency_id=constituency.id, 
                election_id=election.id, 
                party_id=party.id
            ).first()
            
            if res_obj:
                res_obj.votes_received = r.votes_received
                res_obj.seats_won = r.seats_won
                res_obj.candidate_name = r.candidate_name
            else:
                res_obj = ElectionResult(
                    constituency_id=constituency.id,
                    election_id=election.id,
                    party_id=party.id,
                    candidate_name=r.candidate_name,
                    votes_received=r.votes_received,
                    seats_won=r.seats_won
                )
                db.add(res_obj)

        df = pd.DataFrame(records)
        total_votes = df['votes'].sum()
        total_seats = df['seats'].sum()
        
        if total_votes == 0 or total_seats == 0:
            raise HTTPException(status_code=400, detail="Null denominator in share calculation.")
            
        df['vote_share_pct'] = (df['votes'] / total_votes) * 100.0
        df['seat_share_pct'] = (df['seats'] / total_seats) * 100.0
        
        winning_votes = df['votes'].max()
        wasted_votes = total_votes - winning_votes
        wasted_vote_pct = (wasted_votes / total_votes) * 100.0
        
        lsq_index = calculate_gallagher_index(df)
        
        # 6. Save Metrics
        metric_obj = db.query(ConstituencyMetric).filter_by(
            constituency_id=constituency.id, 
            election_id=election.id
        ).first()
        
        if metric_obj:
            metric_obj.gallagher_index = round(lsq_index, 2)
            metric_obj.wasted_vote_percentage = round(wasted_vote_pct, 2)
            metric_obj.total_votes_cast = int(total_votes)
        else:
            metric_obj = ConstituencyMetric(
                constituency_id=constituency.id,
                election_id=election.id,
                gallagher_index=round(lsq_index, 2),
                wasted_vote_percentage=round(wasted_vote_pct, 2),
                total_votes_cast=int(total_votes)
            )
            db.add(metric_obj)

        db.commit()

        return {
            "constituency": data.constituency_name,
            "state": data.state_name,
            "gallagher_index": round(lsq_index, 2),
            "wasted_vote_percentage": round(wasted_vote_pct, 2),
            "total_votes_cast": int(total_votes),
            "breakdown": df.drop(columns=['party_id']).to_dict(orient="records")
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

# Backward compatibility for V1 endpoint
@app.post("/api/v1/analytics/disproportionality")
async def legacy_process_electoral_metrics(data: dict, db: Session = Depends(get_db)):
    # Map V1 payload to V2 logic with defaults
    v2_data = ElectoralDataset(
        constituency_name=data.get("constituency_id", "Unknown"),
        state_name="Unknown",
        election_year=2024,
        election_type="General",
        results=data.get("results", [])
    )
    return await process_electoral_metrics(v2_data, db)

@app.get("/api/v2/analytics/map-metrics/{year}")
async def get_map_metrics(year: int, db: Session = Depends(get_db)):
    try:
        # Get election id for the year (Prefer Parliamentary)
        election = db.query(Election).filter_by(year=year, type="Parliamentary").first()
        if not election:
            election = db.query(Election).filter_by(year=year).first()
            
        if not election:
            return []

        # Join metrics with constituency
        metrics = db.query(
            Constituency.name,
            Constituency.eci_id,
            ConstituencyMetric.gallagher_index,
            ConstituencyMetric.wasted_vote_percentage
        ).join(ConstituencyMetric, Constituency.id == ConstituencyMetric.constituency_id) \
         .filter(ConstituencyMetric.election_id == election.id).all()

        return [dict(m._asdict()) for m in metrics]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v2/analytics/available-years")
async def get_available_years(db: Session = Depends(get_db)):
    years = db.query(Election.year).distinct().all()
    return [y[0] for y in years]

@app.get("/api/v2/analytics/national-summary/{year}")
async def get_national_summary(year: int, db: Session = Depends(get_db)):
    try:
        # 1. Get Election (Prefer Parliamentary for national summary)
        election = db.query(Election).filter_by(year=year, type="Parliamentary").first()
        if not election:
            election = db.query(Election).filter_by(year=year).first()
            
        if not election:
            return {"lsq_index": 0, "wasted_vote_ratio": 0, "pr_delta": 0}

        # 2. Get Aggregate Results for LSq and PR
        results = db.query(
            Party.name.label("party"),
            func.sum(ElectionResult.votes_received).label("votes"),
            func.sum(ElectionResult.seats_won).label("fptp_seats")
        ).join(ElectionResult, Party.id == ElectionResult.party_id) \
         .filter(ElectionResult.election_id == election.id) \
         .group_by(Party.name).all()

        if not results:
            return {"lsq_index": 0, "wasted_vote_ratio": 0, "pr_delta": 0}

        df = pd.DataFrame([dict(r._asdict()) for r in results])
        total_votes = df['votes'].sum()
        total_seats = int(df['fptp_seats'].sum())
        
        # Calculate PR (Use 1% threshold for national summary)
        pr_results = calculate_pr_allocation(df.copy(), total_seats, threshold_pct=1.0)
        comparison = df.merge(pr_results[['party', 'allocated_seats']], on='party', how='left').fillna(0)
        comparison.rename(columns={'allocated_seats': 'pr_seats'}, inplace=True)
        
        # LSq Index
        df['vote_share_pct'] = (df['votes'] / total_votes) * 100
        df['seat_share_pct'] = (df['fptp_seats'] / total_seats) * 100
        lsq_index = calculate_gallagher_index(df)
        
        # PR Delta
        pr_delta = int(abs(comparison['fptp_seats'] - comparison['pr_seats']).sum() / 2)
        
        # Wasted Vote Ratio (Average across constituencies)
        avg_wasted = db.query(func.avg(ConstituencyMetric.wasted_vote_percentage)) \
                       .filter(ConstituencyMetric.election_id == election.id).scalar()
        
        return {
            "lsq_index": round(lsq_index, 2),
            "wasted_vote_ratio": round(avg_wasted or 0, 2),
            "pr_delta": pr_delta
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
