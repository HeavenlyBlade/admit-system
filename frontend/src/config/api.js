/**
 * API Configuration
 * Automatically detects production vs development environment
 */

// Production backend URL (Render)
const PRODUCTION_API_URL = 'https://admit-system-backend.onrender.com';

// Development backend URL (localhost)
const DEVELOPMENT_API_URL = 'http://localhost:8000';

// Auto-detect based on environment
export const API_URL = import.meta.env.PROD 
  ? PRODUCTION_API_URL 
  : (import.meta.env.VITE_API_URL || DEVELOPMENT_API_URL);

console.log('[API Config] Using backend:', API_URL);
