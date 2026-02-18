from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
import httpx
import json

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Emergent LLM Key
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

# Create the main app
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ==================== Models ====================

class User(BaseModel):
    user_id: str
    email: str
    name: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    picture: Optional[str] = None
    email_verified: bool = False
    created_at: datetime

class UserCreate(BaseModel):
    email: str
    name: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    picture: Optional[str] = None

class UserUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    picture: Optional[str] = None

class SessionDataResponse(BaseModel):
    id: str
    email: str
    name: str
    picture: Optional[str] = None
    session_token: str

class Ingredient(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    category: Optional[str] = None

class IngredientsList(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    ingredients: List[str]
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Recipe(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    difficulty: str
    cooking_time: str
    ingredients: List[str]
    matching_ingredients: List[str] = []
    missing_ingredients: List[str] = []
    instructions: List[str]
    image_url: Optional[str] = None

class SavedRecipe(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    recipe: Recipe
    saved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class GenerateRecipesRequest(BaseModel):
    ingredients: List[str]

class GenerateRecipesResponse(BaseModel):
    recipes: List[Recipe]

# ==================== Auth Helpers ====================

async def get_session_token(request: Request) -> Optional[str]:
    """Extract session token from cookie or Authorization header"""
    # Try cookie first
    session_token = request.cookies.get("session_token")
    if session_token:
        return session_token
    
    # Try Authorization header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header.split(" ")[1]
    
    return None

async def get_current_user(request: Request) -> Optional[User]:
    """Get current user from session token"""
    session_token = await get_session_token(request)
    if not session_token:
        return None
    
    session = await db.user_sessions.find_one(
        {"session_token": session_token},
        {"_id": 0}
    )
    if not session:
        return None
    
    # Check expiration with timezone awareness
    expires_at = session.get("expires_at")
    if expires_at:
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            return None
    
    user_doc = await db.users.find_one(
        {"user_id": session["user_id"]},
        {"_id": 0}
    )
    if user_doc:
        return User(**user_doc)
    return None

async def require_auth(request: Request) -> User:
    """Require authentication for endpoint"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user

# ==================== Auth Endpoints ====================

@api_router.post("/auth/google/callback")
async def google_auth_callback(request: Request, response: Response):
    """Exchange session_id for session data from Emergent Auth"""
    try:
        body = await request.json()
        session_id = body.get("session_id")
        
        if not session_id:
            raise HTTPException(status_code=400, detail="session_id required")
        
        # Exchange session_id for user data
        async with httpx.AsyncClient() as client:
            auth_response = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": session_id}
            )
            
            if auth_response.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid session_id")
            
            user_data = auth_response.json()
        
        session_data = SessionDataResponse(**user_data)
        
        # Check if user exists
        existing_user = await db.users.find_one(
            {"email": session_data.email},
            {"_id": 0}
        )
        
        if existing_user:
            user_id = existing_user["user_id"]
        else:
            # Create new user
            user_id = f"user_{uuid.uuid4().hex[:12]}"
            name_parts = session_data.name.split(" ", 1)
            first_name = name_parts[0]
            last_name = name_parts[1] if len(name_parts) > 1 else ""
            
            new_user = {
                "user_id": user_id,
                "email": session_data.email,
                "name": session_data.name,
                "first_name": first_name,
                "last_name": last_name,
                "picture": session_data.picture,
                "email_verified": True,  # Google accounts are verified
                "created_at": datetime.now(timezone.utc)
            }
            await db.users.insert_one(new_user)
        
        # Create session
        session_token = session_data.session_token
        expires_at = datetime.now(timezone.utc) + timedelta(days=7)
        
        await db.user_sessions.insert_one({
            "user_id": user_id,
            "session_token": session_token,
            "expires_at": expires_at,
            "created_at": datetime.now(timezone.utc)
        })
        
        # Set cookie
        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            secure=True,
            samesite="none",
            path="/",
            max_age=7 * 24 * 60 * 60
        )
        
        # Get user data
        user_doc = await db.users.find_one(
            {"user_id": user_id},
            {"_id": 0}
        )
        
        return {
            "user": user_doc,
            "session_token": session_token
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Auth callback error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@api_router.get("/auth/me")
async def get_me(request: Request):
    """Get current authenticated user"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user

@api_router.post("/auth/logout")
async def logout(request: Request, response: Response):
    """Logout current user"""
    session_token = await get_session_token(request)
    if session_token:
        await db.user_sessions.delete_one({"session_token": session_token})
    
    response.delete_cookie(key="session_token", path="/")
    return {"message": "Logged out successfully"}

@api_router.put("/auth/profile")
async def update_profile(request: Request, update: UserUpdate):
    """Update user profile"""
    user = await require_auth(request)
    
    update_data = {k: v for k, v in update.dict().items() if v is not None}
    if update_data:
        # Update name if first_name or last_name changed
        if "first_name" in update_data or "last_name" in update_data:
            current_user = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
            first = update_data.get("first_name", current_user.get("first_name", ""))
            last = update_data.get("last_name", current_user.get("last_name", ""))
            update_data["name"] = f"{first} {last}".strip()
        
        await db.users.update_one(
            {"user_id": user.user_id},
            {"$set": update_data}
        )
    
    updated_user = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    return User(**updated_user)

@api_router.delete("/auth/account")
async def delete_account(request: Request, response: Response):
    """Delete user account and all associated data"""
    user = await require_auth(request)
    
    # Delete user sessions
    await db.user_sessions.delete_many({"user_id": user.user_id})
    # Delete user ingredients
    await db.user_ingredients.delete_many({"user_id": user.user_id})
    # Delete saved recipes
    await db.saved_recipes.delete_many({"user_id": user.user_id})
    # Delete user
    await db.users.delete_one({"user_id": user.user_id})
    
    response.delete_cookie(key="session_token", path="/")
    return {"message": "Account deleted successfully"}

# ==================== Ingredients Endpoints ====================

@api_router.get("/ingredients")
async def get_ingredients(request: Request):
    """Get user's saved ingredients"""
    user = await require_auth(request)
    
    ingredients_doc = await db.user_ingredients.find_one(
        {"user_id": user.user_id},
        {"_id": 0}
    )
    
    if ingredients_doc:
        return {"ingredients": ingredients_doc.get("ingredients", [])}
    return {"ingredients": []}

@api_router.post("/ingredients")
async def save_ingredients(request: Request, data: dict):
    """Save user's ingredients"""
    user = await require_auth(request)
    ingredients = data.get("ingredients", [])
    
    await db.user_ingredients.update_one(
        {"user_id": user.user_id},
        {
            "$set": {
                "ingredients": ingredients,
                "updated_at": datetime.now(timezone.utc)
            },
            "$setOnInsert": {
                "user_id": user.user_id,
                "id": str(uuid.uuid4())
            }
        },
        upsert=True
    )
    
    return {"message": "Ingredients saved", "ingredients": ingredients}

# ==================== Recipe Endpoints ====================

@api_router.post("/recipes/generate")
async def generate_recipes(request: Request, data: GenerateRecipesRequest):
    """Generate recipes using AI based on ingredients"""
    user = await require_auth(request)
    
    if not data.ingredients:
        raise HTTPException(status_code=400, detail="Please provide at least one ingredient")
    
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        ingredients_list = ", ".join(data.ingredients)
        
        system_prompt = """You are a professional chef. Given the following ingredients, suggest 3-5 creative and practical recipes. 
For each recipe, provide: name, difficulty (Easy/Medium/Hard), cooking time, full ingredient list with quantities, and step-by-step instructions.
Prioritize recipes that use most of the provided ingredients.

RESPOND ONLY WITH VALID JSON in this exact format:
{
  "recipes": [
    {
      "name": "Recipe Name",
      "difficulty": "Easy",
      "cooking_time": "30 minutes",
      "ingredients": ["2 eggs", "1 cup flour", ...],
      "instructions": ["Step 1...", "Step 2...", ...]
    }
  ]
}"""
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"recipe_{user.user_id}_{uuid.uuid4().hex[:8]}",
            system_message=system_prompt
        )
        chat.with_model("openai", "gpt-4o")
        
        user_message = UserMessage(
            text=f"Available ingredients: {ingredients_list}"
        )
        
        response = await chat.send_message(user_message)
        
        # Parse the response
        response_text = response.strip()
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        recipes_data = json.loads(response_text)
        
        # Process recipes
        recipes = []
        user_ingredients_lower = [i.lower() for i in data.ingredients]
        
        for idx, recipe_data in enumerate(recipes_data.get("recipes", [])):
            # Determine matching and missing ingredients
            recipe_ingredients = recipe_data.get("ingredients", [])
            matching = []
            missing = []
            
            for ing in recipe_ingredients:
                ing_lower = ing.lower()
                found = False
                for user_ing in user_ingredients_lower:
                    if user_ing in ing_lower:
                        matching.append(ing)
                        found = True
                        break
                if not found:
                    missing.append(ing)
            
            recipe = Recipe(
                id=str(uuid.uuid4()),
                name=recipe_data.get("name", f"Recipe {idx + 1}"),
                difficulty=recipe_data.get("difficulty", "Medium"),
                cooking_time=recipe_data.get("cooking_time", "30 minutes"),
                ingredients=recipe_ingredients,
                matching_ingredients=matching,
                missing_ingredients=missing,
                instructions=recipe_data.get("instructions", []),
                image_url=None  # Placeholder
            )
            recipes.append(recipe)
        
        return GenerateRecipesResponse(recipes=recipes)
        
    except json.JSONDecodeError as e:
        logger.error(f"JSON parse error: {e}")
        raise HTTPException(status_code=500, detail="Failed to parse AI response")
    except Exception as e:
        logger.error(f"Recipe generation error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate recipes: {str(e)}")

@api_router.post("/recipes/save")
async def save_recipe(request: Request, recipe: Recipe):
    """Save a recipe to user's collection"""
    user = await require_auth(request)
    
    # Check if already saved
    existing = await db.saved_recipes.find_one(
        {"user_id": user.user_id, "recipe.name": recipe.name},
        {"_id": 0}
    )
    
    if existing:
        return {"message": "Recipe already saved", "saved_recipe": existing}
    
    saved_recipe = SavedRecipe(
        user_id=user.user_id,
        recipe=recipe
    )
    
    await db.saved_recipes.insert_one(saved_recipe.dict())
    return {"message": "Recipe saved", "saved_recipe": saved_recipe}

@api_router.get("/recipes/saved")
async def get_saved_recipes(request: Request):
    """Get user's saved recipes"""
    user = await require_auth(request)
    
    saved = await db.saved_recipes.find(
        {"user_id": user.user_id},
        {"_id": 0}
    ).to_list(100)
    
    return {"recipes": saved}

@api_router.delete("/recipes/saved/{recipe_id}")
async def delete_saved_recipe(request: Request, recipe_id: str):
    """Delete a saved recipe"""
    user = await require_auth(request)
    
    result = await db.saved_recipes.delete_one(
        {"user_id": user.user_id, "id": recipe_id}
    )
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Recipe not found")
    
    return {"message": "Recipe deleted"}

# ==================== Health Check ====================

@api_router.get("/")
async def root():
    return {"message": "What We Eat API", "status": "healthy"}

@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}

# Include the router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
