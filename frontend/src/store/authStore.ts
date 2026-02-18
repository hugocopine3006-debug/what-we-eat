import { create } from 'zustand';
import AsyncStorage from '@react-native-async-storage/async-storage';
import axios from 'axios';
import Constants from 'expo-constants';

const API_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL || '';

export interface User {
  user_id: string;
  email: string;
  name: string;
  first_name?: string;
  last_name?: string;
  picture?: string;
  email_verified: boolean;
  created_at: string;
}

interface AuthState {
  user: User | null;
  sessionToken: string | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  setUser: (user: User | null) => void;
  setSessionToken: (token: string | null) => void;
  setLoading: (loading: boolean) => void;
  login: (sessionId: string) => Promise<void>;
  logout: () => Promise<void>;
  checkAuth: () => Promise<boolean>;
  updateProfile: (data: { first_name?: string; last_name?: string; picture?: string }) => Promise<void>;
  deleteAccount: () => Promise<void>;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  sessionToken: null,
  isLoading: true,
  isAuthenticated: false,

  setUser: (user) => set({ user, isAuthenticated: !!user }),
  setSessionToken: (sessionToken) => set({ sessionToken }),
  setLoading: (isLoading) => set({ isLoading }),

  login: async (sessionId: string) => {
    try {
      set({ isLoading: true });
      
      const response = await axios.post(`${API_URL}/api/auth/google/callback`, {
        session_id: sessionId
      });
      
      const { user, session_token } = response.data;
      
      await AsyncStorage.setItem('session_token', session_token);
      
      set({
        user,
        sessionToken: session_token,
        isAuthenticated: true,
        isLoading: false
      });
    } catch (error) {
      console.error('Login error:', error);
      set({ isLoading: false });
      throw error;
    }
  },

  logout: async () => {
    try {
      const { sessionToken } = get();
      if (sessionToken) {
        await axios.post(`${API_URL}/api/auth/logout`, {}, {
          headers: { Authorization: `Bearer ${sessionToken}` }
        });
      }
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      await AsyncStorage.removeItem('session_token');
      set({
        user: null,
        sessionToken: null,
        isAuthenticated: false
      });
    }
  },

  checkAuth: async () => {
    try {
      set({ isLoading: true });
      
      const token = await AsyncStorage.getItem('session_token');
      if (!token) {
        set({ isLoading: false, isAuthenticated: false });
        return false;
      }
      
      const response = await axios.get(`${API_URL}/api/auth/me`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      set({
        user: response.data,
        sessionToken: token,
        isAuthenticated: true,
        isLoading: false
      });
      
      return true;
    } catch (error) {
      await AsyncStorage.removeItem('session_token');
      set({
        user: null,
        sessionToken: null,
        isAuthenticated: false,
        isLoading: false
      });
      return false;
    }
  },

  updateProfile: async (data) => {
    const { sessionToken } = get();
    if (!sessionToken) throw new Error('Not authenticated');
    
    const response = await axios.put(`${API_URL}/api/auth/profile`, data, {
      headers: { Authorization: `Bearer ${sessionToken}` }
    });
    
    set({ user: response.data });
  },

  deleteAccount: async () => {
    const { sessionToken } = get();
    if (!sessionToken) throw new Error('Not authenticated');
    
    await axios.delete(`${API_URL}/api/auth/account`, {
      headers: { Authorization: `Bearer ${sessionToken}` }
    });
    
    await AsyncStorage.removeItem('session_token');
    set({
      user: null,
      sessionToken: null,
      isAuthenticated: false
    });
  }
}));
