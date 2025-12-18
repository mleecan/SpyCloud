import os
import json
from openai import OpenAI
from app.schemas import NLQResponse

# Initialize OpenAI client
# In production, ensure OPENAI_API_KEY is set in environment variables
# For OPEN_API_KEY 
from dotenv import load_dotenv
load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM_PROMPT = """
You are a Pokemon API query parser. Convert natural language into a JSON structure for database filtering.

Output JSON Schema:
{
  "filters": {
    "hp": {"gte": int|null, "lte": int|null},
    "attack": {"gte": int|null, "lte": int|null},
    "defense": {"gte": int|null, "lte": int|null},
    "type": ["String"]|null
  },
  "name_search": "String"|null
}

Rules:
1. Return ONLY raw JSON. No markdown formatting.
2. If the user asks for "strong", assume Attack >= 100.
3. If the user asks for "tanky" or "tough", assume Defense >= 100 and HP >= 100.
4. "Fast" means Speed is high, but we can't filter speed in this schema, so ignore it unless asking for Type.
5. If the user specifies types (e.g. "Fire types"), add to the "type" list.
"""

def parse_nlq(query: str) -> NLQResponse:
    """
    Sends the user query to an LLM and parses the JSON response.
    """
    if not os.getenv("OPENAI_API_KEY"):
        print("Warning: No OpenAI API Key found. Returning empty filter.")
        # Fallback for running without API key
        return NLQResponse(
            filters={"hp": None, "attack": None, "defense": None, "type": None}, 
            name_search=None
        )

    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": query}
            ],
            temperature=0, # Deterministic output
        )
        
        content = response.choices[0].message.content.strip()
        
        # Sanitize common LLM markdown additions
        if content.startswith("```"):
            content = content.replace("```json", "").replace("```", "")
        
        data = json.loads(content)
        # Validate using Pydantic
        return NLQResponse(**data)
        
    except Exception as e:
        print(f"Error parsing NLP: {e}")
        # Fail safe
        return NLQResponse(
            filters={"hp": None, "attack": None, "defense": None, "type": None}, 
            name_search=None
        )