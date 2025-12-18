from sqlalchemy import Column, Integer, String, Boolean
from app.database import Base

class Pokemon(Base):
    __tablename__ = "pokemon"

    id = Column(Integer, primary_key=True, index=True)
    pokedex_id = Column(Integer)  # The '#' column from CSV
    name = Column(String, index=True)
    type1 = Column(String, index=True)
    type2 = Column(String, nullable=True, index=True)
    
    # Stats
    hp = Column(Integer, index=True)
    attack = Column(Integer, index=True)
    defense = Column(Integer, index=True)
    sp_atk = Column(Integer)
    sp_def = Column(Integer)
    speed = Column(Integer)
    
    generation = Column(Integer)
    legendary = Column(Boolean)