/**
 * Authentication service for user login/register
 * Handles JWT token storage and user profile management
 */
import { API_URL } from '../config/api';

export const authService = {
  /**
   * Register a new user
   * @param {string} username - Username (3-50 chars)
   * @param {string} password - Password (min 6 chars)
   * @param {string} email - Email address (optional)
   * @returns {Promise<Object>} User data with access token
   */
  register: async (username, password, email) => {
    const response = await fetch(`${API_URL}/api/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password, email: email || undefined })
    });
    
    if (!response.ok) {
      let msg = 'Registration failed';
      try {
        const errJson = await response.json();
        msg = errJson.detail || msg;
      } catch {
        const errorText = await response.text();
        if (errorText) msg = errorText;
      }
      throw new Error(msg);
    }
    
    const data = await response.json();
    localStorage.setItem('admit_user_token', data.access_token);
    localStorage.setItem('admit_user', JSON.stringify(data.user));
    return data;
  },

  /**
   * Login user
   * @param {string} username - Username
   * @param {string} password - Password
   * @param {boolean} rememberMe - Use localStorage (true) or sessionStorage (false)
   * @returns {Promise<Object>} User data with access token
   */
  login: async (username, password, rememberMe = false) => {
    const response = await fetch(`${API_URL}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    });
    
    if (!response.ok) {
      throw new Error('Invalid credentials');
    }
    
    const data = await response.json();
    const storage = rememberMe ? localStorage : sessionStorage;
    storage.setItem('admit_user_token', data.access_token);
    storage.setItem('admit_user', JSON.stringify(data.user));
    return data;
  },

  /**
   * Logout user
   */
  logout: () => {
    localStorage.removeItem('admit_user_token');
    localStorage.removeItem('admit_user');
    sessionStorage.removeItem('admit_user_token');
    sessionStorage.removeItem('admit_user');
  },

  /**
   * Get current user from backend
   * @returns {Promise<Object|null>} User data or null
   */
  getCurrentUser: async () => {
    const token = authService.getToken();
    if (!token) return null;
    
    try {
      const response = await fetch(`${API_URL}/api/auth/me`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (!response.ok) {
        authService.logout();
        return null;
      }
      
      const user = await response.json();
      const storage = localStorage.getItem('admit_user_token') ? localStorage : sessionStorage;
      storage.setItem('admit_user', JSON.stringify(user));
      return user;
    } catch (error) {
      console.error('Error fetching current user:', error);
      authService.logout();
      return null;
    }
  },

  /**
   * Update user profile (education level)
   * @param {string} education_level - One of: preschool, elementary, junior_high, senior_high, college
   * @returns {Promise<Object>} Updated user data
   */
  updateProfile: async (education_level) => {
    const token = authService.getToken();
    if (!token) throw new Error('Not authenticated');
    
    const response = await fetch(`${API_URL}/api/auth/profile`, {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      },
      body: JSON.stringify({ education_level })
    });
    
    if (!response.ok) {
      throw new Error('Failed to update profile');
    }
    
    const user = await response.json();
    const storage = localStorage.getItem('admit_user_token') ? localStorage : sessionStorage;
    storage.setItem('admit_user', JSON.stringify(user));
    return user;
  },

  /**
   * Get stored JWT token
   * @returns {string|null} JWT token
   */
  getToken: () => {
    return localStorage.getItem('admit_user_token') || sessionStorage.getItem('admit_user_token');
  },

  /**
   * Get stored user data
   * @returns {Object|null} User object
   */
  getUser: () => {
    const userStr = localStorage.getItem('admit_user') || sessionStorage.getItem('admit_user');
    return userStr ? JSON.parse(userStr) : null;
  },

  /**
   * Check if user is authenticated
   * @returns {boolean}
   */
  isAuthenticated: () => {
    return !!authService.getToken();
  }
};
