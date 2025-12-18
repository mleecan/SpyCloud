import pandas as pd
from sqlalchemy.orm import Session
from app.models import Pokemon

def import_pokemon_data(db: Session, csv_path: str):
    """
    Parses CSV and applies specific business logic transformations.
    """
    # Check if DB is already populated to avoid duplicates on restart
    if db.query(Pokemon).first():
        return

    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        print(f"File not found at {csv_path}. Skipping import.")
        return

    pokemon_objects = []

    for _, row in df.iterrows():
        # Clean basic data
        name = str(row.get('Name', '')).strip()
        type1 = str(row.get('Type 1', '')).strip()
        type2 = str(row.get('Type 2')) if pd.notna(row.get('Type 2')) else None
        legendary = bool(row.get('Legendary', False))
        
        # --- Condition 1: Exclude Legendary ---
        if legendary:
            continue
            
        # --- Condition 2: Exclude Type Ghost (Check both slots) ---
        if type1 == 'Ghost' or type2 == 'Ghost':
            continue

        # Extract Stats
        hp = int(row.get('HP', 0))
        attack = int(row.get('Attack', 0))
        defense = int(row.get('Defense', 0))
        speed = int(row.get('Speed', 0))
        sp_atk = int(row.get('Sp. Atk', 0))
        sp_def = int(row.get('Sp. Def', 0))

        # --- Condition 3: Type Steel -> Double HP ---
        if type1 == 'Steel' or type2 == 'Steel':
            hp *= 2
        
        # --- Condition 4: Type Fire -> Lower Attack by 10% ---
        if type1 == 'Fire' or type2 == 'Fire':
            attack = int(attack * 0.9)
        
        # --- Condition 5: Type Bug AND Flying -> Increase Attack Speed by 10% ---
        # Note: "Attack Speed" likely refers to the "Speed" stat in Pokemon context
        types = {type1, type2}
        if 'Bug' in types and 'Flying' in types:
            speed = int(speed * 1.1)
        
        # --- Condition 6: Start with G -> +5 Def for every letter (excluding G) ---
        if name.startswith('G'):
            # Length of name minus 1 (for the 'G') * 5
            bonus = (len(name) - 1) * 5
            # Safety check to ensure we don't reduce defense if name is just "G"
            if bonus > 0:
                defense += bonus

        p = Pokemon(
            pokedex_id=int(row.get('#', 0)),
            name=name,
            type1=type1,
            type2=type2,
            hp=hp,
            attack=attack,
            defense=defense,
            sp_atk=sp_atk,
            sp_def=sp_def,
            speed=speed,
            generation=int(row.get('Generation', 1)),
            legendary=legendary
        )
        pokemon_objects.append(p)

    if pokemon_objects:
        db.add_all(pokemon_objects)
        db.commit()
        print(f"Imported {len(pokemon_objects)} Pokemon successfully.")