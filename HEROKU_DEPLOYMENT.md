# 🚀 Deploy to Heroku - Complete Guide

## Prerequisites
1. Heroku account (free tier available): https://signup.heroku.com
2. Heroku CLI installed: https://devcenter.heroku.com/articles/heroku-cli
3. Git installed
4. Your code pushed to GitHub

## Step 1: Install Heroku CLI

### Windows (PowerShell):
```powershell
# Download and run installer from:
# https://devcenter.heroku.com/articles/heroku-cli#install-the-heroku-cli

# Or use winget:
winget install Heroku.HerokuCLI
```

### Verify Installation:
```bash
heroku --version
```

## Step 2: Login to Heroku
```bash
heroku login
```
This opens a browser for authentication.

## Step 3: Create Heroku App
```bash
# Navigate to your project directory
cd "E:\sajjad's projects\pythonBot"

# Create Heroku app (name must be unique globally)
heroku create dev2prod-bot

# Or let Heroku generate a random name:
heroku create
```

Your app will be available at: `https://dev2prod-bot.herokuapp.com`

## Step 4: Add PostgreSQL Database
```bash
# Add free Heroku Postgres (Essential-0 plan)
heroku addons:create heroku-postgresql:essential-0

# This automatically sets DATABASE_URL config var
```

## Step 5: Set Environment Variables
```bash
# Set all required config vars
heroku config:set SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
heroku config:set TELEGRAM_BOT_TOKEN="your_bot_token_from_botfather"
heroku config:set TELEGRAM_WEBHOOK_SECRET=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
heroku config:set TELEGRAM_WEBHOOK_URL="https://your-app-name.herokuapp.com/webhook/telegram"
heroku config:set LONGCAT_API_KEY="your_longcat_api_key"
heroku config:set ENVIRONMENT="production"
heroku config:set LOG_LEVEL="INFO"

# Optional (for agent features):
heroku config:set AGENT_GROUP_CHAT_ID="-1001234567890"
```

### Get Your Heroku App URL:
```bash
heroku info
# Look for "Web URL"
```

## Step 6: Push to Heroku

### Initialize Git (if not already done):
```bash
git init
git add .
git commit -m "Initial commit - Heroku deployment"
```

### Connect to GitHub (Optional but Recommended):
```bash
# If you want to use GitHub for deployment
git remote add origin https://github.com/Dev2ProductionTech/bot.git
git branch -M main
git push -u origin main
```

### Deploy to Heroku:
```bash
# Add Heroku remote (if using heroku create, this is automatic)
heroku git:remote -a dev2prod-bot

# Push to Heroku
git push heroku main
```

You'll see build logs:
```
Enumerating objects: 50, done.
Counting objects: 100% (50/50), done.
-----> Building on the Heroku-22 stack
-----> Using buildpack: heroku/python
-----> Python app detected
-----> Installing python-3.11.7
-----> Installing pip 23.3.1, setuptools 68.2.2 and wheel 0.41.2
-----> Installing SQLite3
-----> Installing requirements with pip
       Collecting fastapi==0.109.0
       ...
-----> Discovering process types
       Procfile declares types -> web
-----> Compressing...
-----> Launching...
       Released v5
       https://dev2prod-bot.herokuapp.com/ deployed to Heroku
```

## Step 7: Initialize Database
```bash
# Run migrations (creates tables)
heroku run python -c "
import asyncio
from src.db.base import init_db
asyncio.run(init_db())
"
```

## Step 8: Set Telegram Webhook
```bash
# Option 1: Using the script
heroku run python scripts/set_webhook.py

# Option 2: Using curl
curl -X POST "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/setWebhook" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "https://your-app-name.herokuapp.com/webhook/telegram",
    "secret_token": "<YOUR_WEBHOOK_SECRET>",
    "allowed_updates": ["message", "callback_query"]
  }'
```

### Verify Webhook:
```bash
curl "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getWebhookInfo"
```

## Step 9: Test Your Bot! 🎉
1. Open Telegram
2. Search for your bot (e.g., `@dev2prod_bot`)
3. Send `/start`
4. You should see the welcome message with buttons!

## 📊 Monitoring & Management

### View Logs:
```bash
# Real-time logs
heroku logs --tail

# Last 100 lines
heroku logs -n 100

# Filter for errors
heroku logs --tail | grep ERROR
```

### Check App Status:
```bash
heroku ps
```

### View Config Variables:
```bash
heroku config
```

### Open App in Browser:
```bash
heroku open
```

### Access Database:
```bash
# Open PostgreSQL console
heroku pg:psql

# Inside psql:
# \dt                          -- List tables
# SELECT * FROM conversations; -- Query conversations
# SELECT * FROM messages LIMIT 10; -- Query messages
# \q                           -- Exit
```

### View Database Info:
```bash
heroku pg:info
```

## 🔄 Updating Your Bot

### After making code changes:
```bash
git add .
git commit -m "Add new feature"
git push heroku main

# Heroku automatically redeploys
```

### Restart App:
```bash
heroku restart
```

### Scale Dynos:
```bash
# Scale to 1 web dyno (free tier allows 1)
heroku ps:scale web=1

# Check dyno status
heroku ps
```

## 🐛 Troubleshooting

### Check if app is running:
```bash
heroku ps
# Should show: web.1: up
```

### Check logs for errors:
```bash
heroku logs --tail
```

### Common Issues:

#### 1. "Application Error" on opening app
```bash
# Check logs
heroku logs --tail

# Verify Procfile exists
cat Procfile

# Should show: web: uvicorn src.main:app --host 0.0.0.0 --port $PORT
```

#### 2. Database connection errors
```bash
# Verify DATABASE_URL is set
heroku config:get DATABASE_URL

# Re-initialize database
heroku run python -c "import asyncio; from src.db.base import init_db; asyncio.run(init_db())"
```

#### 3. Bot not responding
```bash
# Check webhook status
curl "https://api.telegram.org/bot<TOKEN>/getWebhookInfo"

# Reset webhook
heroku run python scripts/set_webhook.py

# Check logs when sending message to bot
heroku logs --tail
```

#### 4. "No web processes running"
```bash
# Scale up web dyno
heroku ps:scale web=1
```

#### 5. Requirements installation failed
```bash
# Verify requirements.txt exists and is valid
cat requirements.txt

# Push again
git push heroku main --force
```

## 💰 Heroku Pricing

### Free Tier (Eco Dynos - $5/month for 1000 dyno hours):
- 1 web dyno
- Sleeps after 30 min of inactivity
- Wakes up when accessed (2-3 sec delay)
- PostgreSQL: 10,000 rows free
- Good for testing and low-traffic bots

### Basic Plan ($7/month):
- Never sleeps
- Same resources as Eco
- Better for production

### Standard Plan ($25+/month):
- More powerful dynos
- Higher row limits on PostgreSQL
- Performance monitoring

## 🔧 Advanced Configuration

### Enable Always-On (Eco/Basic plans):
The bot automatically starts, but with Eco dynos it sleeps after 30 min.

**Keep it awake (free workaround):**
Use a service like UptimeRobot (free) to ping your health endpoint:
1. Go to https://uptimerobot.com
2. Add monitor: `https://your-app.herokuapp.com/health`
3. Interval: 5 minutes

### Add Custom Domain:
```bash
heroku domains:add yourdomain.com
# Follow DNS configuration instructions
```

### Enable Automatic Deployment from GitHub:
1. Go to Heroku Dashboard: https://dashboard.heroku.com
2. Select your app
3. Click "Deploy" tab
4. Connect to GitHub repository
5. Enable "Automatic deploys" from main branch
6. Every push to GitHub automatically deploys!

### Environment-specific Builds:
Create `heroku.yml` for custom build:
```yaml
build:
  languages:
    - python
run:
  web: uvicorn src.main:app --host 0.0.0.0 --port $PORT
```

### Add Buildpacks:
```bash
# View current buildpacks
heroku buildpacks

# Add custom buildpack
heroku buildpacks:add heroku/python
```

## 📋 Deployment Checklist

- [x] Procfile created
- [x] runtime.txt created
- [x] requirements.txt exists
- [x] Code pushed to Git
- [x] Heroku app created
- [x] PostgreSQL addon added
- [x] All config vars set
- [x] Code deployed to Heroku
- [x] Database initialized
- [x] Webhook configured
- [x] Bot tested on Telegram

## 🎯 Next Steps After Deployment

1. ✅ **Test all features** - /start, /help, buttons
2. 📊 **Monitor logs** - `heroku logs --tail`
3. 🔄 **Add remaining features**:
   - Intent detection (FAQ)
   - LLM integration
   - Project intake flow
4. 📈 **Track usage** - Check Heroku metrics
5. 💾 **Backup database** regularly

## 📚 Useful Commands Reference

```bash
# Deployment
heroku create                              # Create new app
git push heroku main                       # Deploy
heroku open                                # Open app in browser

# Configuration
heroku config                              # View all config vars
heroku config:set KEY=VALUE                # Set config var
heroku config:unset KEY                    # Remove config var

# Monitoring
heroku logs --tail                         # Stream logs
heroku ps                                  # Check dyno status
heroku restart                             # Restart app

# Database
heroku pg:info                             # Database info
heroku pg:psql                             # PostgreSQL console
heroku pg:backups:capture                  # Create backup
heroku pg:backups:download                 # Download backup

# Scaling
heroku ps:scale web=1                      # Scale web dyno
heroku ps:type web=basic                   # Change dyno type

# Maintenance
heroku maintenance:on                      # Enable maintenance mode
heroku maintenance:off                     # Disable maintenance mode
```

## 🆘 Getting Help

- **Heroku Docs:** https://devcenter.heroku.com
- **Heroku Status:** https://status.heroku.com
- **Support:** https://help.heroku.com
- **View logs:** `heroku logs --tail`
- **Check app health:** `https://your-app.herokuapp.com/health`

---

🎊 **Your bot is now live on Heroku!**

App URL: `https://your-app-name.herokuapp.com`
