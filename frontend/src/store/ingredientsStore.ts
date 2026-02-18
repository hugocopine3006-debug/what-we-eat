import { create } from 'zustand';
import axios from 'axios';
import Constants from 'expo-constants';
import AsyncStorage from '@react-native-async-storage/async-storage';

const API_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL || '';

export interface Recipe {
  id: string;
  name: string;
  difficulty: string;
  cooking_time: string;
  ingredients: string[];
  matching_ingredients: string[];
  missing_ingredients: string[];
  instructions: string[];
  image_url?: string;
}

interface IngredientsState {
  ingredients: string[];
  recipes: Recipe[];
  savedRecipes: any[];
  isLoading: boolean;
  error: string | null;
  setIngredients: (ingredients: string[]) => void;
  addIngredient: (ingredient: string) => void;
  removeIngredient: (ingredient: string) => void;
  clearIngredients: () => void;
  fetchIngredients: () => Promise<void>;
  saveIngredients: () => Promise<void>;
  generateRecipes: () => Promise<void>;
  saveRecipe: (recipe: Recipe) => Promise<void>;
  fetchSavedRecipes: () => Promise<void>;
  deleteSavedRecipe: (recipeId: string) => Promise<void>;
}

const getAuthHeader = async () => {
  const token = await AsyncStorage.getItem('session_token');
  return token ? { Authorization: `Bearer ${token}` } : {};
};

export const useIngredientsStore = create<IngredientsState>((set, get) => ({
  ingredients: [],
  recipes: [],
  savedRecipes: [],
  isLoading: false,
  error: null,

  setIngredients: (ingredients) => set({ ingredients }),
  
  addIngredient: (ingredient) => {
    const { ingredients } = get();
    if (!ingredients.includes(ingredient.toLowerCase())) {
      set({ ingredients: [...ingredients, ingredient.toLowerCase()] });
    }
  },

  removeIngredient: (ingredient) => {
    const { ingredients } = get();
    set({ ingredients: ingredients.filter(i => i !== ingredient) });
  },

  clearIngredients: () => set({ ingredients: [] }),

  fetchIngredients: async () => {
    try {
      set({ isLoading: true, error: null });
      const headers = await getAuthHeader();
      const response = await axios.get(`${API_URL}/api/ingredients`, { headers });
      set({ ingredients: response.data.ingredients || [], isLoading: false });
    } catch (error: any) {
      set({ error: error.message, isLoading: false });
    }
  },

  saveIngredients: async () => {
    try {
      set({ isLoading: true, error: null });
      const { ingredients } = get();
      const headers = await getAuthHeader();
      await axios.post(`${API_URL}/api/ingredients`, { ingredients }, { headers });
      set({ isLoading: false });
    } catch (error: any) {
      set({ error: error.message, isLoading: false });
      throw error;
    }
  },

  generateRecipes: async () => {
    try {
      set({ isLoading: true, error: null, recipes: [] });
      const { ingredients } = get();
      const headers = await getAuthHeader();
      
      const response = await axios.post(
        `${API_URL}/api/recipes/generate`,
        { ingredients },
        { headers, timeout: 60000 }
      );
      
      set({ recipes: response.data.recipes || [], isLoading: false });
    } catch (error: any) {
      const errorMessage = error.response?.data?.detail || error.message || 'Failed to generate recipes';
      set({ error: errorMessage, isLoading: false });
      throw new Error(errorMessage);
    }
  },

  saveRecipe: async (recipe) => {
    try {
      const headers = await getAuthHeader();
      await axios.post(`${API_URL}/api/recipes/save`, recipe, { headers });
      // Refresh saved recipes
      get().fetchSavedRecipes();
    } catch (error: any) {
      throw new Error(error.response?.data?.detail || 'Failed to save recipe');
    }
  },

  fetchSavedRecipes: async () => {
    try {
      set({ isLoading: true, error: null });
      const headers = await getAuthHeader();
      const response = await axios.get(`${API_URL}/api/recipes/saved`, { headers });
      set({ savedRecipes: response.data.recipes || [], isLoading: false });
    } catch (error: any) {
      set({ error: error.message, isLoading: false });
    }
  },

  deleteSavedRecipe: async (recipeId) => {
    try {
      const headers = await getAuthHeader();
      await axios.delete(`${API_URL}/api/recipes/saved/${recipeId}`, { headers });
      // Refresh saved recipes
      get().fetchSavedRecipes();
    } catch (error: any) {
      throw new Error(error.response?.data?.detail || 'Failed to delete recipe');
    }
  }
}));
