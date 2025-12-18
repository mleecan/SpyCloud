import os
from typing import Optional
from fastapi import FastAPI, Depends, Request, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_
import Levenshtein

from app.database import engine, Base, get_db
from app.models import Pokemon
from app.schemas import PaginatedResponse
from app.importer import import_pokemon_data
from app.nlp import parse_nlq

# Initialize DB Tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Pokemon API")

@app.on_event("startup")
def startup_event():
    """Load data on startup."""
    db = next(get_db())
    # Adjust path if running from different directory
    csv_path = "Data/pokemon.csv" 
    if os.path.exists(csv_path):
        import_pokemon_data(db, csv_path)

def build_query_from_params(db: Session, params: dict):
    """
    Helper to construct SQLAlchemy query from a standardized parameter dict.
    """
    query = db.query(Pokemon)

    # 1. Text Search (Exact/Contains)
    if params.get("name_search"):
        # We don't apply this filter yet if we are doing Fuzzy search later
        # But for standard search:
        query = query.filter(Pokemon.name.ilike(f"%{params['name_search']}%"))

    filters = params.get("filters", {})

    # 2. Stats (gte/lte)
    for stat in ['hp', 'attack', 'defense']:
        stat_filter = filters.get(stat)
        if stat_filter:
            if stat_filter.get('gte') is not None:
                query = query.filter(getattr(Pokemon, stat) >= stat_filter['gte'])
            if stat_filter.get('lte') is not None:
                query = query.filter(getattr(Pokemon, stat) <= stat_filter['lte'])
    
    # 3. Type Filtering
    types = filters.get("type")
    if types:
        # Check if any of the types match Type1 OR Type2
        query = query.filter(
            or_(
                Pokemon.type1.in_(types),
                Pokemon.type2.in_(types)
            )
        )
    
    return query

@app.get("/pokemon", response_model=PaginatedResponse)
def get_pokemon(
    request: Request,
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    name: Optional[str] = None,
    nlq: Optional[str] = None,
    fuzzy: bool = False
):
    """
    Search and Filter Pokemon.
    
    - Supports query params: hp[gte]=100, defense[lte]=50
    - Supports Natural Language: nlq="Fire types with strong attack"
    - Supports Fuzzy Search: fuzzy=true
    """
    
    # 1. Determine Search Parameters
    search_params = {
        "filters": {"hp": {}, "attack": {}, "defense": {}, "type": None},
        "name_search": name
    }

    if nlq:
        # AI Processing
        ai_result = parse_nlq(nlq)
        search_params = ai_result.dict()
    else:
        # Manual Query Param Parsing (e.g., hp[gte])
        for key, value in request.query_params.items():
            if "[" in key and "]" in key:
                field, op_part = key.split("[", 1)
                op = op_part.strip("]") # gte or lte
                
                if field in ["hp", "attack", "defense"] and op in ["gte", "lte"]:
                    try:
                        search_params["filters"][field][op] = int(value)
                    except ValueError:
                        continue 

    # 2. Build Base Query
    # Handle Fuzzy vs Standard Search logic
    is_fuzzy_search = fuzzy and search_params.get("name_search")
    
    if is_fuzzy_search:
        # If fuzzy, we temporarily remove the name filter from SQL
        # We fetch based on stats/type first, then sort via Python
        target_name = search_params["name_search"]
        search_params["name_search"] = None
        query = build_query_from_params(db, search_params)
        results = query.all()
        
        # Apply Levenshtein sort
        # Logic: Lower distance is better.
        results.sort(key=lambda p: Levenshtein.distance(p.name.lower(), target_name.lower()))
    else:
        query = build_query_from_params(db, search_params)
        results = None # Defer execution for SQL pagination

    # 3. Pagination
    if results is not None:
        # In-memory pagination (for fuzzy search results)
        total = len(results)
        start = (page - 1) * size
        end = start + size
        data = results[start:end]
    else:
        # SQL Pagination
        total = query.count()
        query = query.order_by(Pokemon.id)
        data = query.offset((page - 1) * size).limit(size).all()

    return {
        "total": total,
        "page": page,
        "size": size,
        "data": data
    }