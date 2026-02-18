#!/usr/bin/env python3
"""
Backend API Testing for What We Eat App
Tests all backend endpoints according to test_result.md requirements
"""

import requests
import json
import time
from datetime import datetime
import sys

# Get backend URL from frontend .env
BACKEND_URL = "https://whats-in-fridge-2.preview.emergentagent.com/api"

class BackendTester:
    def __init__(self):
        self.session_token = None
        self.test_results = {}
        
    def log_result(self, test_name, success, message, details=None):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {message}")
        if details:
            print(f"   Details: {details}")
        
        self.test_results[test_name] = {
            "success": success,
            "message": message,
            "details": details,
            "timestamp": datetime.now().isoformat()
        }
    
    def test_health_endpoints(self):
        """Test health check endpoints"""
        print("\n=== Testing Health Check Endpoints ===")
        
        # Test GET /api/
        try:
            response = requests.get(f"{BACKEND_URL}/", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "status" in data:
                    self.log_result("Health Root Endpoint", True, "Root endpoint working correctly", data)
                else:
                    self.log_result("Health Root Endpoint", False, "Invalid response format", data)
            else:
                self.log_result("Health Root Endpoint", False, f"HTTP {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Health Root Endpoint", False, "Connection failed", str(e))
        
        # Test GET /api/health
        try:
            response = requests.get(f"{BACKEND_URL}/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if "status" in data and "timestamp" in data:
                    self.log_result("Health Check Endpoint", True, "Health endpoint working correctly", data)
                else:
                    self.log_result("Health Check Endpoint", False, "Invalid response format", data)
            else:
                self.log_result("Health Check Endpoint", False, f"HTTP {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Health Check Endpoint", False, "Connection failed", str(e))
    
    def create_test_user_session(self):
        """Create test user and session in MongoDB for auth testing"""
        print("\n=== Creating Test User Session ===")
        
        try:
            import subprocess
            
            # Generate unique IDs
            timestamp = int(time.time())
            user_id = f"test_user_{timestamp}"
            session_token = f"test_session_{timestamp}"
            
            # MongoDB command to create test user and session
            mongo_command = f"""
            use('whatweeat');
            var userId = '{user_id}';
            var sessionToken = '{session_token}';
            
            db.users.insertOne({{
                user_id: userId,
                email: 'testuser@example.com',
                name: 'Test User',
                first_name: 'Test',
                last_name: 'User',
                email_verified: true,
                created_at: new Date()
            }});
            
            db.user_sessions.insertOne({{
                user_id: userId,
                session_token: sessionToken,
                expires_at: new Date(Date.now() + 7*24*60*60*1000),
                created_at: new Date()
            }});
            
            print('SESSION_TOKEN=' + sessionToken);
            """
            
            result = subprocess.run(
                ["mongosh", "--eval", mongo_command],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                # Extract session token from output
                for line in result.stdout.split('\n'):
                    if line.startswith('SESSION_TOKEN='):
                        self.session_token = line.split('=')[1].strip()
                        break
                
                if self.session_token:
                    self.log_result("Create Test User Session", True, f"Test user and session created", 
                                  f"User ID: {user_id}, Session Token: {self.session_token}")
                else:
                    self.log_result("Create Test User Session", False, "Session token not found in output", result.stdout)
            else:
                self.log_result("Create Test User Session", False, "MongoDB command failed", result.stderr)
                
        except Exception as e:
            self.log_result("Create Test User Session", False, "Failed to create test session", str(e))
    
    def test_auth_endpoints(self):
        """Test authentication endpoints"""
        print("\n=== Testing Auth Endpoints ===")
        
        if not self.session_token:
            self.log_result("Auth Me Endpoint", False, "No session token available", "Cannot test without valid session")
            return
        
        # Test GET /api/auth/me
        try:
            headers = {"Authorization": f"Bearer {self.session_token}"}
            response = requests.get(f"{BACKEND_URL}/auth/me", headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "user_id" in data and "email" in data:
                    self.log_result("Auth Me Endpoint", True, "Authentication working correctly", data)
                else:
                    self.log_result("Auth Me Endpoint", False, "Invalid user data format", data)
            elif response.status_code == 401:
                self.log_result("Auth Me Endpoint", False, "Authentication failed", response.text)
            else:
                self.log_result("Auth Me Endpoint", False, f"HTTP {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Auth Me Endpoint", False, "Request failed", str(e))
    
    def test_ingredients_endpoints(self):
        """Test ingredients CRUD endpoints"""
        print("\n=== Testing Ingredients Endpoints ===")
        
        if not self.session_token:
            self.log_result("Ingredients Endpoints", False, "No session token available", "Cannot test without authentication")
            return
        
        headers = {"Authorization": f"Bearer {self.session_token}", "Content-Type": "application/json"}
        
        # Test POST /api/ingredients
        test_ingredients = ["eggs", "milk", "butter", "flour"]
        try:
            payload = {"ingredients": test_ingredients}
            response = requests.post(f"{BACKEND_URL}/ingredients", 
                                   headers=headers, 
                                   json=payload, 
                                   timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "ingredients" in data:
                    self.log_result("Save Ingredients", True, "Ingredients saved successfully", data)
                else:
                    self.log_result("Save Ingredients", False, "Invalid response format", data)
            else:
                self.log_result("Save Ingredients", False, f"HTTP {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Save Ingredients", False, "Request failed", str(e))
        
        # Test GET /api/ingredients
        try:
            response = requests.get(f"{BACKEND_URL}/ingredients", headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "ingredients" in data:
                    retrieved_ingredients = data["ingredients"]
                    if set(retrieved_ingredients) == set(test_ingredients):
                        self.log_result("Get Ingredients", True, "Ingredients retrieved correctly", data)
                    else:
                        self.log_result("Get Ingredients", False, "Retrieved ingredients don't match saved ones", 
                                      f"Expected: {test_ingredients}, Got: {retrieved_ingredients}")
                else:
                    self.log_result("Get Ingredients", False, "Invalid response format", data)
            else:
                self.log_result("Get Ingredients", False, f"HTTP {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Get Ingredients", False, "Request failed", str(e))
    
    def test_recipe_generation(self):
        """Test AI recipe generation endpoint (CRITICAL)"""
        print("\n=== Testing AI Recipe Generation (CRITICAL) ===")
        
        if not self.session_token:
            self.log_result("AI Recipe Generation", False, "No session token available", "Cannot test without authentication")
            return
        
        headers = {"Authorization": f"Bearer {self.session_token}", "Content-Type": "application/json"}
        
        # Test POST /api/recipes/generate
        test_ingredients = ["eggs", "milk", "butter", "flour"]
        try:
            payload = {"ingredients": test_ingredients}
            print(f"   Sending request to generate recipes with ingredients: {test_ingredients}")
            
            response = requests.post(f"{BACKEND_URL}/recipes/generate", 
                                   headers=headers, 
                                   json=payload, 
                                   timeout=60)  # Longer timeout for AI generation
            
            if response.status_code == 200:
                data = response.json()
                if "recipes" in data and isinstance(data["recipes"], list):
                    recipes = data["recipes"]
                    if len(recipes) > 0:
                        # Validate recipe structure
                        first_recipe = recipes[0]
                        required_fields = ["name", "difficulty", "cooking_time", "ingredients", "instructions"]
                        missing_fields = [field for field in required_fields if field not in first_recipe]
                        
                        if not missing_fields:
                            self.log_result("AI Recipe Generation", True, 
                                          f"Generated {len(recipes)} recipes successfully", 
                                          f"First recipe: {first_recipe['name']}")
                        else:
                            self.log_result("AI Recipe Generation", False, 
                                          f"Recipe missing required fields: {missing_fields}", 
                                          first_recipe)
                    else:
                        self.log_result("AI Recipe Generation", False, "No recipes generated", data)
                else:
                    self.log_result("AI Recipe Generation", False, "Invalid response format", data)
            elif response.status_code == 500:
                self.log_result("AI Recipe Generation", False, "Server error - likely AI integration issue", response.text)
            else:
                self.log_result("AI Recipe Generation", False, f"HTTP {response.status_code}", response.text)
        except Exception as e:
            self.log_result("AI Recipe Generation", False, "Request failed", str(e))
    
    def test_recipe_save_and_get(self):
        """Test recipe saving and retrieval endpoints"""
        print("\n=== Testing Recipe Save and Get Endpoints ===")
        
        if not self.session_token:
            self.log_result("Recipe Save/Get", False, "No session token available", "Cannot test without authentication")
            return
        
        headers = {"Authorization": f"Bearer {self.session_token}", "Content-Type": "application/json"}
        
        # Create a test recipe
        test_recipe = {
            "name": "Test Scrambled Eggs",
            "difficulty": "Easy",
            "cooking_time": "10 minutes",
            "ingredients": ["2 eggs", "1 tbsp butter", "salt", "pepper"],
            "instructions": [
                "Crack eggs into a bowl",
                "Add salt and pepper",
                "Heat butter in pan",
                "Pour eggs and scramble"
            ]
        }
        
        # Test POST /api/recipes/save
        try:
            response = requests.post(f"{BACKEND_URL}/recipes/save", 
                                   headers=headers, 
                                   json=test_recipe, 
                                   timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "saved_recipe" in data:
                    self.log_result("Save Recipe", True, "Recipe saved successfully", data["message"])
                else:
                    self.log_result("Save Recipe", False, "Invalid response format", data)
            else:
                self.log_result("Save Recipe", False, f"HTTP {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Save Recipe", False, "Request failed", str(e))
        
        # Test GET /api/recipes/saved
        try:
            response = requests.get(f"{BACKEND_URL}/recipes/saved", headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "recipes" in data and isinstance(data["recipes"], list):
                    saved_recipes = data["recipes"]
                    # Check if our test recipe is in the saved recipes
                    found_test_recipe = any(
                        recipe.get("recipe", {}).get("name") == test_recipe["name"] 
                        for recipe in saved_recipes
                    )
                    
                    if found_test_recipe:
                        self.log_result("Get Saved Recipes", True, 
                                      f"Retrieved {len(saved_recipes)} saved recipes including test recipe", 
                                      f"Total recipes: {len(saved_recipes)}")
                    else:
                        self.log_result("Get Saved Recipes", False, 
                                      "Test recipe not found in saved recipes", 
                                      f"Found {len(saved_recipes)} recipes")
                else:
                    self.log_result("Get Saved Recipes", False, "Invalid response format", data)
            else:
                self.log_result("Get Saved Recipes", False, f"HTTP {response.status_code}", response.text)
        except Exception as e:
            self.log_result("Get Saved Recipes", False, "Request failed", str(e))
    
    def run_all_tests(self):
        """Run all backend tests in order"""
        print(f"Starting Backend API Tests for What We Eat")
        print(f"Backend URL: {BACKEND_URL}")
        print(f"Test started at: {datetime.now().isoformat()}")
        
        # Run tests in order
        self.test_health_endpoints()
        self.create_test_user_session()
        self.test_auth_endpoints()
        self.test_ingredients_endpoints()
        self.test_recipe_generation()
        self.test_recipe_save_and_get()
        
        # Summary
        print("\n" + "="*60)
        print("BACKEND TEST SUMMARY")
        print("="*60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results.values() if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"Passed: {passed_tests}")
        print(f"Failed: {failed_tests}")
        
        if failed_tests > 0:
            print("\nFAILED TESTS:")
            for test_name, result in self.test_results.items():
                if not result["success"]:
                    print(f"  ❌ {test_name}: {result['message']}")
                    if result["details"]:
                        print(f"     Details: {result['details']}")
        
        print(f"\nTest completed at: {datetime.now().isoformat()}")
        return failed_tests == 0

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)