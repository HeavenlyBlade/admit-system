# CORS Fix Required for Production Backend

## Problem
Frontend on Vercel (`https://admit-system.vercel.app`) is getting "Not Found" or CORS errors when trying to register/login because the backend on Render doesn't allow requests from the Vercel domain.

## Solution
Add the Vercel frontend domain to the backend's CORS allowed origins.

## Steps to Fix (Render Dashboard)

1. Go to: https://dashboard.render.com
2. Find your service: **admit-system-backend**
3. Go to **Environment** tab
4. Find the `ALLOWED_ORIGINS` variable
5. Update it from:
   ```
   http://localhost:5173,http://localhost:3000,http://localhost:5174
   ```
   
   To:
   ```
   http://localhost:5173,http://localhost:3000,http://localhost:5174,https://admit-system.vercel.app
   ```

6. Click **Save Changes**
7. Render will automatically redeploy with the new settings

## Alternative: Use Wildcard (Less Secure)
If you want to allow all origins temporarily for testing:
```
ALLOWED_ORIGINS=*
```

## Verification
After updating, test by:
1. Go to https://admit-system.vercel.app
2. Click "Sign Up"
3. Try registering a new account
4. Should work without "Not Found" or CORS errors

## Current Status
- ✅ Frontend API config updated (uses production backend)
- ✅ Backend .env updated locally
- ⚠️ **ACTION NEEDED:** Update ALLOWED_ORIGINS on Render dashboard

---

**Note:** The `.env` file is not committed to git (security best practice), so production environment variables must be set in the Render dashboard.
