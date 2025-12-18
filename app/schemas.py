from typing import Optional, List, Any, Dict
from pydantic import BaseModel, Field

# --- API Response Models ---
class PokemonBase(BaseModel):
    name: str
    type1: str
    type2: Optional[str] = None
    hp: int
    attack: int
    defense: int
    #sp_atk: int
    sp_atk: Optional[int]  # accepts int or None
    #sp_def: int
    sp_def: Optional[int]  # accepts int or None
    #speed: int
    speed: Optional[int]   # accepts int or None
    #generation: int
    generation: Optional[int]
    legendary: bool

class PokemonResponse(PokemonBase):
    id: int
    #pokedex_id: int
    pokedex_id: Optional[int]  # accepts int or None

    class Config:
        from_attributes = True

class PaginatedResponse(BaseModel):
    total: int
    page: int
    size: int
    data: List[PokemonResponse]

# --- NLP / Filter Structure Models ---

class RangeFilter(BaseModel):
    gte: Optional[int] = None
    lte: Optional[int] = None

class FilterSchema(BaseModel):
    hp: Optional[RangeFilter] = None
    attack: Optional[RangeFilter] = None
    defense: Optional[RangeFilter] = None
    type: Optional[List[str]] = None

class NLQResponse(BaseModel):
    filters: FilterSchema
    name_search: Optional[str] = None