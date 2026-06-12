from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Index
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func

Base = declarative_base()

class State(Base):
    __tablename__ = 'states'
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    code = Column(String, unique=True, nullable=False) # e.g., 'S07' for Haryana
    
    districts = relationship("District", back_populates="state")

class District(Base):
    __tablename__ = 'districts'
    id = Column(Integer, primary_key=True)
    state_id = Column(Integer, ForeignKey('states.id'), nullable=False)
    name = Column(String, nullable=False)
    
    state = relationship("State", back_populates="districts")
    constituencies = relationship("Constituency", back_populates="district")
    
    __table_args__ = (Index('idx_district_state', 'state_id'),)

class Constituency(Base):
    __tablename__ = 'constituencies'
    id = Column(Integer, primary_key=True)
    district_id = Column(Integer, ForeignKey('districts.id'), nullable=False)
    name = Column(String, nullable=False)
    eci_id = Column(String, nullable=True) # Official ECI ID
    
    district = relationship("District", back_populates="constituencies")
    election_results = relationship("ElectionResult", back_populates="constituency")
    metrics = relationship("ConstituencyMetric", back_populates="constituency")

class Election(Base):
    __tablename__ = 'elections'
    id = Column(Integer, primary_key=True)
    year = Column(Integer, nullable=False)
    type = Column(String, nullable=False) # 'Assembly' or 'Parliamentary'
    
    results = relationship("ElectionResult", back_populates="election")

class Party(Base):
    __tablename__ = 'parties'
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    abbreviation = Column(String, nullable=True)

class ElectionResult(Base):
    __tablename__ = 'election_results'
    id = Column(Integer, primary_key=True)
    constituency_id = Column(Integer, ForeignKey('constituencies.id'), nullable=False)
    election_id = Column(Integer, ForeignKey('elections.id'), nullable=False)
    party_id = Column(Integer, ForeignKey('parties.id'), nullable=False)
    candidate_name = Column(String, nullable=True)
    votes_received = Column(Integer, default=0)
    seats_won = Column(Integer, default=0) # 1 for winner, 0 otherwise in FPTP
    
    constituency = relationship("Constituency", back_populates="election_results")
    election = relationship("Election", back_populates="results")
    party = relationship("Party")

class ConstituencyMetric(Base):
    __tablename__ = 'constituency_metrics'
    id = Column(Integer, primary_key=True)
    constituency_id = Column(Integer, ForeignKey('constituencies.id'), nullable=False)
    election_id = Column(Integer, ForeignKey('elections.id'), nullable=False)
    gallagher_index = Column(Float)
    wasted_vote_percentage = Column(Float)
    total_votes_cast = Column(Integer)
    created_at = Column(DateTime, server_default=func.now())
    
    constituency = relationship("Constituency", back_populates="metrics")
    election = relationship("Election")

    __table_args__ = (Index('idx_metrics_lookup', 'constituency_id', 'election_id'),)
