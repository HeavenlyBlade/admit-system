# Render Deployment Checklist

## Current Issue
Backend on Render is returning 404 for `/api/auth/login` and `/api/auth/register` endpoints.

## Root Cause
Render may not have auto-deployed the latest backend code that includes the auth routes (commit `b992d1f`).

## What Was Done
1. ✅ Verified auth routes exist in repository (`backend/routers/auth.py`)
2. ✅ Verified auth router is registered in `main.py` (line 117)
3. ✅ Pushed trigger commit to force Render redeploy (`bc6bd98`)
4. ✅ Updated CORS configuration locally

## What You Need to Do

### Step 1: Verify Render Auto-Deploy
1. Go to https://dashboard.render.com
2. Find service: **admit-system-backend**
3. Check **Events** tab
4. Look for recent deployment triggered by commit `bc6bd98`
5. Wait for deployment to complete (~2-3 minutes)

### Step 2: Update CORS Environment Variable
1. In Render dashboard, go to **Environment** tab
2. Find: `ALLOWED_ORIGINS`
3. Update to: `http://localhost:5173,http://localhost:3000,http://localhost:5174,https://admit-system.vercel.app`
4. Save changes (will trigger another redeploy)

### Step 3: Verify Deployment
Test these endpoints manually:

**Health Check:**
```
https://admit-system-backend.onrender.com/health
```
Should return JSON with service info.

**Auth Routes:**
```
https://admit-system-backend.onrender.com/api/auth/register
```
Should return 405 Method Not Allowed (not 404) when accessed with GET.

**API Docs:**
```
https://admit-system-backend.onrender.com/docs
```
Should show FastAPI documentation (if not production mode).

### Step 4: Test Registration
1. Go to: https://admit-system.vercel.app
2. Click **Sign Up**
3. Try registering with:
   - Username: testuser123
   - Password: Test1234
   - Email: (optional)
4. Should successfully create account and redirect to onboarding

## Troubleshooting

### If Still Getting 404
Check Render logs:
1. Render dashboard → **admit-system-backend** → **Logs** tab
2. Look for startup messages showing which routes are registered
3. Should see: `INFO: Application startup complete.`

### If Render Isn't Auto-Deploying
Manual redeploy:
1. Render dashboard → **admit-system-backend**
2. Click **Manual Deploy** → **Deploy latest commit**

### If CORS Errors Persist
Check browser console:
- Should see: `[API Config] Using backend: https://admit-system-backend.onrender.com`
- If CORS error, verify `ALLOWED_ORIGINS` includes your Vercel domain

## Expected Timeline
- Render deployment: 2-3 minutes after push
- CORS update deployment: 2-3 minutes after save
- Total: ~5-6 minutes from trigger to working

## Files Changed
- `backend/DEPLOY_TRIGGER.txt` - Forces redeploy
- `backend/.env` - Local CORS config (not deployed)
- `frontend/src/config/api.js` - Production API URL

## Latest Commits
- `bc6bd98` - Trigger Render redeploy
- `5402a07` - CORS fix documentation
- `33e22af` - Frontend API URL fix
- `b992d1f` - Auth backend implementation

---

**Status:** ⏳ Waiting for Render to deploy latest code with auth routes.
