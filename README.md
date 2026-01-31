# 🤖 Dev2Production Telegram Bot

An intelligent Telegram bot built with FastAPI and Python for handling customer inquiries, project intake, and automated responses using LLM integration.

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## ✨ Features

### 🎯 Intent Detection System
- **40+ FAQ patterns** covering all major service inquiries
- Regex-based intent matching with confidence scoring
- Smart fallback to LLM for low-confidence intents
- Comprehensive canned responses for services, pricing, technical questions, and more

### 🚀 Project Intake Flow
- **6-step qualification process:**
  1. Project Type selection
  2. Detailed Description
  3. Timeline requirements
  4. Budget range
  5. Technical Requirements
  6. Contact Information
- State machine management with in-memory storage
- Professional summary generation

### 🤖 Dual LLM Integration
- **Primary:** LongCat.chat API
- **Fallback:** Google Gemini API
- Conversation context management (last 20 messages)
- Automatic retry logic with exponential backoff
- Token usage tracking

### 💬 Bot Commands
- `/start` - Welcome message with inline keyboard
- `/help` - Command reference
- `/clear` - Clear conversation history

### 🎮 Inline Keyboard Actions
- 🚀 Start a Project (initiates intake flow)
- 💬 Ask Questions (FAQ mode)
- 📚 Learn About Services
- 👤 Talk to Human (escalation)

## 📁 Project Structure

```
├── src/
│   ├── main.py                 # FastAPI application entry point
│   ├── api/
│   │   ├── health.py           # Health check endpoints
│   │   └── webhooks.py         # Telegram webhook handler
│   ├── core/
│   │   ├── config.py           # Configuration management
│   │   └── logging.py          # Structured logging setup
│   ├── db/
│   │   ├── base.py             # Database base classes
│   │   └── models.py           # Data models
│   └── services/
│       ├── alert_notifier.py   # Alert/notification service
│       ├── conversation_manager.py  # Conversation state management
│       ├── intent_detector.py  # FAQ intent detection
│       ├── llm_adapter.py      # LLM provider abstraction
│       ├── message_analyzer.py # Message analysis
│       ├── project_intake.py   # Project intake flow
│       ├── telegram_client.py  # Telegram API client
│       └── telegram_handler.py # Message handling logic
├── scripts/
│   └── set_webhook.py          # Webhook setup script
├── .env.example                # Environment variables template
├── requirements.txt            # Python dependencies
└── pyproject.toml              # Project configuration
```

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- A Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- LLM API Key (LongCat.chat or Google Gemini)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/dev2production-bot.git
   cd dev2production-bot
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Run the application**
   ```bash
   python -m src.main
   ```

### Setting Up Webhook

For production deployment, set up the Telegram webhook:

```bash
python scripts/set_webhook.py
```

## ⚙️ Configuration

Create a `.env` file based on `.env.example`:

| Variable | Description | Required |
|----------|-------------|----------|
| `TELEGRAM_BOT_TOKEN` | Your Telegram bot token | ✅ |
| `TELEGRAM_WEBHOOK_URL` | Your webhook endpoint URL | ✅ |
| `LONGCAT_API_KEY` | LongCat.chat API key | Optional |
| `GEMINI_API_KEY` | Google Gemini API key | Optional |
| `ENVIRONMENT` | `development` or `production` | ✅ |

## 🔄 Message Flow

```
User Message
    ↓
Command? → Yes → Execute command
    ↓ No
Active Intake? → Yes → Process intake step
    ↓ No
Detect Intent
    ↓
High Confidence (≥70%)? → Yes → Send canned response
    ↓ No
Use LLM for intelligent response
    ↓
Send response to user
```

## 🧪 Intelligence Layers

1. **Layer 1: Commands** - Instant execution, no processing
2. **Layer 2: Intent Detection** - Fast regex matching, canned responses
3. **Layer 3: LLM** - Intelligent, context-aware responses

## 📊 Supported Inquiries

The bot can answer questions about:
- ✅ Services offered (DevOps, Cloud, Kubernetes, etc.)
- ✅ Pricing and budget estimates
- ✅ Project timelines
- ✅ Technical capabilities
- ✅ Support and availability
- ✅ Process and methodology

## 🛠️ Development

### Running in Development Mode

```bash
# With auto-reload
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### Code Quality Tools

```bash
# Format code
black src/

# Lint
flake8 src/

# Type checking
mypy src/
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [python-telegram-bot](https://python-telegram-bot.org/) - Telegram Bot API wrapper
- [LongCat.chat](https://longcat.chat/) - LLM API provider
- [Google Gemini](https://ai.google.dev/) - AI model provider

---

**Made with ❤️ by Dev2Production**
