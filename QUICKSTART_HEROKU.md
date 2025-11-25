# Quick Start - Heroku Deployment

## 1. Install Heroku CLI
```bash
# Windows: Download from https://devcenter.heroku.com/articles/heroku-cli
# Or use: winget install Heroku.HerokuCLI

heroku --version  # Verify installation
```

## 2. Login & Create App
```bash
heroku login
heroku create dev2prod-bot  # Or use any unique name
heroku addons:create heroku-postgresql:essential-0
```

## 3. Set Config Variables
```bash
heroku config:set SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
heroku config:set TELEGRAM_BOT_TOKEN="YOUR_BOT_TOKEN"
heroku config:set TELEGRAM_WEBHOOK_SECRET=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
heroku config:set TELEGRAM_WEBHOOK_URL="https://your-app.herokuapp.com/webhook/telegram"
heroku config:set LONGCAT_API_KEY="YOUR_LONGCAT_KEY"
heroku config:set ENVIRONMENT="production"
```

## 4. Deploy
```bash
git add .
git commit -m "Deploy to Heroku"
git push heroku main
```

## 5. Initialize Database & Set Webhook
```bash
heroku run python -c "import asyncio; from src.db.base import init_db; asyncio.run(init_db())"
heroku run python scripts/set_webhook.py
```

## 6. Test
- Open Telegram
- Search for your bot
- Send `/start`

## Monitor
```bash
heroku logs --tail    # View logs
heroku open           # Open in browser
heroku ps             # Check status
```

See `HEROKU_DEPLOYMENT.md` for detailed guide.
