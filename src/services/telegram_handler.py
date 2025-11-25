"""Telegram update handler"""
from typing import Dict, Any, Optional

from src.core.config import settings
from src.core.logging import get_logger
from src.services.telegram_client import TelegramClient
from src.services.intent_detector import IntentDetector
from src.services.project_intake import ProjectIntakeFlow
from src.services.llm_adapter import LLMAdapter, ConversationContextManager
from src.services.message_analyzer import MessageAnalyzer
from src.services.alert_notifier import AlertNotifier

logger = get_logger(__name__)

# Simple in-memory storage for conversation tracking
conversations = {}


class TelegramHandler:
    """Handles incoming Telegram updates"""
    
    def __init__(self):
        self.telegram_client = TelegramClient(settings.TELEGRAM_BOT_TOKEN)
        self.intent_detector = IntentDetector()
        self.llm_adapter = LLMAdapter()
        self.message_analyzer = MessageAnalyzer()
        self.alert_notifier = AlertNotifier(self.telegram_client)
    
    async def process_update(self, update: Dict[str, Any]):
        """Process incoming Telegram update"""
        
        # Extract message or callback query
        message = update.get("message")
        callback_query = update.get("callback_query")
        
        if message:
            await self.handle_message(message)
        elif callback_query:
            await self.handle_callback_query(callback_query)
        else:
            logger.warning("Unknown update type", update_id=update.get("update_id"))
    
    async def handle_message(self, message: Dict[str, Any]):
        """Handle incoming message"""
        try:
            # Extract message data
            chat_id = message["chat"]["id"]
            telegram_user_id = message["from"]["id"]
            username = message["from"].get("username")
            first_name = message["from"].get("first_name", "")
            last_name = message["from"].get("last_name", "")
            text = message.get("text", "")
            message_id = message["message_id"]
            
            logger.info(
                "Processing message",
                chat_id=chat_id,
                user_id=telegram_user_id,
                text=text[:50] if text else "[no text]",
            )
            
            # Prepare user info for analyzer
            user_info = {
                "user_id": telegram_user_id,
                "username": username,
                "first_name": first_name,
                "last_name": last_name,
                "chat_id": chat_id,
            }
            
            # Track conversation in memory
            if telegram_user_id not in conversations:
                conversations[telegram_user_id] = {
                    "username": username,
                    "messages": []
                }
            
            conversations[telegram_user_id]["messages"].append({
                "text": text,
                "message_id": message_id
            })
            
            # Analyze message for important events
            conversation_history = ConversationContextManager.get_history(telegram_user_id)
            alerts = self.message_analyzer.analyze_message(
                message=message,
                user_info=user_info,
                conversation_context=conversation_history
            )
            
            # Send alerts to admin if any high-priority events detected
            if alerts:
                high_priority_alerts = [a for a in alerts if a.severity == "high"]
                for alert in high_priority_alerts:
                    await self.alert_notifier.send_alert(alert)
                
                logger.info(
                    "Alerts generated",
                    count=len(alerts),
                    high_priority=len(high_priority_alerts),
                    user_id=telegram_user_id
                )
            
            # Handle commands
            if text.startswith("/"):
                await self.handle_command(chat_id, text)
                return
            
            # Check if user is in project intake flow
            current_stage = ProjectIntakeFlow.get_current_stage(telegram_user_id)
            if current_stage:
                next_prompt, is_complete = ProjectIntakeFlow.process_response(
                    telegram_user_id, text
                )
                
                # If intake completed, send alert to admin
                if is_complete:
                    project_data = ProjectIntakeFlow.get_project_data(telegram_user_id)
                    await self.alert_notifier.send_project_completion_alert(
                        project_data=project_data,
                        user_info=user_info
                    )
                
                await self.telegram_client.send_message(
                    chat_id=chat_id,
                    text=next_prompt,
                    parse_mode="Markdown",
                )
                return
            
            # Detect intent and respond
            intent = self.intent_detector.detect_intent(text)
            
            logger.info(
                "Intent detected",
                intent=intent.name,
                confidence=intent.confidence,
                category=intent.category,
            )
            
            # Use canned response if available
            if intent.canned_response and intent.confidence >= 0.7:
                response_text = intent.canned_response
                
                # Add to conversation history
                ConversationContextManager.add_message(telegram_user_id, "user", text)
                ConversationContextManager.add_message(telegram_user_id, "assistant", response_text)
                
                await self.telegram_client.send_message(
                    chat_id=chat_id,
                    text=response_text,
                    parse_mode="Markdown",
                )
            else:
                # Low confidence or no canned response - use LLM
                logger.info("Using LLM for response", intent=intent.name)
                
                # Get conversation history
                history = ConversationContextManager.get_history(telegram_user_id)
                
                # Generate LLM response
                llm_response = await self.llm_adapter.generate_response(
                    user_message=text,
                    conversation_history=history,
                )
                
                # Add to conversation history
                ConversationContextManager.add_message(telegram_user_id, "user", text)
                ConversationContextManager.add_message(telegram_user_id, "assistant", llm_response)
                
                # Parse response for buttons
                response_text, buttons = self._parse_llm_response(llm_response)
                
                await self.telegram_client.send_message(
                    chat_id=chat_id,
                    text=response_text,
                    parse_mode="Markdown",
                    reply_markup=buttons,
                )
            
        except Exception as e:
            logger.error("Error handling message", error=str(e), exc_info=True)
            # Send error message to user
            try:
                await self.telegram_client.send_message(
                    chat_id=chat_id,
                    text=(
                        "I'm having trouble processing your request right now. "
                        "Please try again or click 👤 Talk to Human to connect with our team directly."
                    ),
                )
            except Exception as send_error:
                logger.error("Failed to send error message", error=str(send_error))
    
    async def handle_command(self, chat_id: int, command: str):
        """Handle bot commands"""
        
        if command == "/start":
            await self.handle_start_command(chat_id)
        elif command == "/help":
            await self.handle_help_command(chat_id)
        elif command == "/clear":
            ConversationContextManager.clear_history(chat_id)
            await self.telegram_client.send_message(
                chat_id=chat_id,
                text="✨ Conversation history cleared! Starting fresh.",
            )
        else:
            await self.telegram_client.send_message(
                chat_id=chat_id,
                text=f"Unknown command: {command}",
            )
    
    async def handle_start_command(self, chat_id: int):
        """Handle /start command with inline keyboard"""
        
        welcome_message = (
            "👋 Welcome to Dev2Production!\n\n"
            "I'm your AI assistant for DevOps, Cloud Architecture, "
            "and Custom Software Development.\n\n"
            "How can I help you today?"
        )
        
        keyboard = {
            "inline_keyboard": [
                [{"text": "🚀 Start a Project", "callback_data": "action:start_project"}],
                [{"text": "💬 Ask Questions", "callback_data": "action:ask_questions"}],
                [{"text": "📚 Learn About Services", "callback_data": "action:services"}],
                [{"text": "👤 Talk to Human", "callback_data": "action:escalate"}],
            ]
        }
        
        await self.telegram_client.send_message(
            chat_id=chat_id,
            text=welcome_message,
            reply_markup=keyboard,
        )
    
    async def handle_help_command(self, chat_id: int):
        """Handle /help command"""
        
        help_text = (
            "🤖 *Bot Commands*\n\n"
            "/start - Start conversation\n"
            "/help - Show this help message\n"
            "/clear - Clear conversation history\n\n"
            "*What I can do:*\n"
            "• Answer questions about DevOps & Cloud\n"
            "• Help you start a new project\n"
            "• Connect you with our team\n"
            "• Provide pricing information\n"
            "• Remember our conversation context"
        )
        
        await self.telegram_client.send_message(
            chat_id=chat_id,
            text=help_text,
            parse_mode="Markdown",
        )
    
    async def handle_callback_query(self, callback_query: Dict[str, Any]):
        """Handle inline keyboard button clicks"""
        try:
            query_id = callback_query["id"]
            data = callback_query["data"]
            chat_id = callback_query["message"]["chat"]["id"]
            
            logger.info("Processing callback", data=data, chat_id=chat_id)
            
            # Answer callback query
            await self.telegram_client.answer_callback_query(query_id)
            
            # Handle different actions
            if data == "action:start_project":
                await self.start_project_intake(chat_id)
            elif data.startswith("ai_action:"):
                # Handle AI-generated button actions
                await self.handle_ai_action(chat_id, data, callback_query)
            elif data == "action:ask_questions":
                await self.telegram_client.send_message(
                    chat_id=chat_id,
                    text=(
                        "💬 *Ask me anything!*\n\n"
                        "Try asking about:\n"
                        "• DevOps & CI/CD\n"
                        "• Cloud architecture (AWS, Azure, GCP)\n"
                        "• Kubernetes & containers\n"
                        "• Pricing & timeline\n"
                        "• Our process & methodology\n\n"
                        "Just type your question!"
                    ),
                    parse_mode="Markdown",
                )
            elif data == "action:services":
                # Use intent detector's comprehensive services response
                services_intent = self.intent_detector.detect_intent("what services do you offer")
                await self.telegram_client.send_message(
                    chat_id=chat_id,
                    text=services_intent.canned_response,
                    parse_mode="Markdown",
                )
            elif data == "action:escalate":
                # Notify admin that user wants human support
                user_info = {
                    "user_id": callback_query["from"]["id"],
                    "username": callback_query["from"].get("username"),
                    "first_name": callback_query["from"].get("first_name", ""),
                    "last_name": callback_query["from"].get("last_name", ""),
                    "chat_id": chat_id,
                }
                
                from src.services.message_analyzer import AlertEvent
                from datetime import datetime
                
                human_request_alert = AlertEvent(
                    event_type="HUMAN_REQUEST",
                    severity="high",
                    description="User clicked 'Talk to Human' button",
                    extracted_data={"source": "inline_button"},
                    user_info=user_info,
                    message_text="[User requested human support via button]",
                    timestamp=datetime.utcnow().isoformat()
                )
                
                await self.alert_notifier.send_alert(human_request_alert)
                
                await self.telegram_client.send_message(
                    chat_id=chat_id,
                    text=(
                        "👤 *Connecting you to our team...*\n\n"
                        "Our team has been notified and will reach out to you shortly!\n\n"
                        "Meanwhile, feel free to:\n"
                        "• Share your contact info (email/phone)\n"
                        "• Tell us about your project\n"
                        "• Ask any questions you have\n\n"
                        "We typically respond within a few hours during business hours."
                    ),
                    parse_mode="Markdown",
                )
            
        except Exception as e:
            logger.error("Error handling callback query", error=str(e), exc_info=True)
    
    async def start_project_intake(self, chat_id: int):
        """Start project intake flow for user"""
        # Note: Using chat_id as user_id for simplicity
        prompt = ProjectIntakeFlow.start_intake(chat_id)
        
        await self.telegram_client.send_message(
            chat_id=chat_id,
            text=prompt,
            parse_mode="Markdown",
        )
    
    def _parse_llm_response(self, response: str) -> tuple[str, Optional[Dict]]:
        """Parse LLM response to extract buttons and clean text"""
        import re
        import json
        
        # Check if response contains buttons
        button_pattern = r'\[BUTTONS\]\s*(.+?)\s*\[/BUTTONS\]'
        match = re.search(button_pattern, response, re.DOTALL)
        
        if not match:
            return response, None
        
        # Extract button JSON lines
        button_section = match.group(1)
        clean_text = response[:match.start()].strip()
        
        try:
            # Parse button lines
            buttons = []
            for line in button_section.strip().split('\n'):
                line = line.strip()
                if not line:
                    continue
                try:
                    button_data = json.loads(line)
                    if 'text' in button_data and 'action' in button_data:
                        buttons.append({
                            "text": button_data['text'],
                            "callback_data": f"ai_action:{button_data['action']}"
                        })
                except json.JSONDecodeError:
                    continue
            
            if not buttons:
                return response, None
            
            # Create inline keyboard (2 buttons per row)
            keyboard_rows = []
            for i in range(0, len(buttons), 2):
                row = buttons[i:i+2]
                keyboard_rows.append(row)
            
            keyboard = {"inline_keyboard": keyboard_rows}
            
            logger.info("Parsed AI-generated buttons", count=len(buttons))
            return clean_text, keyboard
            
        except Exception as e:
            logger.error("Failed to parse buttons", error=str(e))
            return response, None
    
    async def handle_ai_action(self, chat_id: int, action_data: str, callback_query: Dict[str, Any]):
        """Handle AI-generated button actions"""
        # Extract action identifier
        action = action_data.replace("ai_action:", "")
        
        logger.info("Handling AI action", action=action, chat_id=chat_id)
        
        # Map common actions
        action_handlers = {
            "view_pricing": self._handle_pricing_request,
            "start_project": lambda cid: self.start_project_intake(cid),
            "schedule_call": self._handle_schedule_call,
            "contact_team": self._handle_contact_team,
            "view_case_studies": self._handle_case_studies,
        }
        
        # Check for specific handler
        if action in action_handlers:
            await action_handlers[action](chat_id)
        elif action.startswith("learn_more_"):
            # Extract topic
            topic = action.replace("learn_more_", "").replace("_", " ")
            await self._handle_learn_more(chat_id, topic)
        else:
            # Generic handler - treat as natural language query
            user_query = action.replace("_", " ")
            
            # Get conversation history
            telegram_user_id = callback_query["from"]["id"]
            history = ConversationContextManager.get_history(telegram_user_id)
            
            # Generate response
            llm_response = await self.llm_adapter.generate_response(
                user_message=user_query,
                conversation_history=history,
            )
            
            # Parse and send
            response_text, buttons = self._parse_llm_response(llm_response)
            await self.telegram_client.send_message(
                chat_id=chat_id,
                text=response_text,
                parse_mode="Markdown",
                reply_markup=buttons,
            )
    
    async def _handle_pricing_request(self, chat_id: int):
        """Handle pricing inquiry"""
        pricing_text = (
            "💰 **Pricing Overview**\n\n"
            "Our pricing is project-based and depends on:\n"
            "• Scope and complexity\n"
            "• Timeline requirements\n"
            "• Technology stack\n"
            "• Team size needed\n\n"
            "**Typical Ranges:**\n"
            "• Small projects: $2,000 - $10,000\n"
            "• Medium projects: $10,000 - $50,000\n"
            "• Enterprise projects: $50,000+\n\n"
            "📞 **Get Accurate Quote:**\n"
            "Let's discuss your specific needs for a detailed estimate!"
        )
        
        keyboard = {
            "inline_keyboard": [
                [{"text": "🚀 Start Project Intake", "callback_data": "action:start_project"}],
                [{"text": "👤 Talk to Expert", "callback_data": "action:escalate"}],
            ]
        }
        
        await self.telegram_client.send_message(
            chat_id=chat_id,
            text=pricing_text,
            parse_mode="Markdown",
            reply_markup=keyboard,
        )
    
    async def _handle_schedule_call(self, chat_id: int):
        """Handle call scheduling request"""
        await self.telegram_client.send_message(
            chat_id=chat_id,
            text=(
                "📞 **Schedule a Consultation**\n\n"
                "Great! Let's set up a call.\n\n"
                "Please share:\n"
                "• Your preferred date/time\n"
                "• Your timezone\n"
                "• Your phone number or email\n\n"
                "Our team will confirm the appointment within a few hours!"
            ),
            parse_mode="Markdown",
        )
    
    async def _handle_contact_team(self, chat_id: int):
        """Handle contact team request"""
        await self.telegram_client.send_message(
            chat_id=chat_id,
            text=(
                "👥 **Contact Our Team**\n\n"
                "📧 **Email:** info@dev2production.tech\n"
                "🌐 **Website:** dev2production.tech\n"
                "💬 **Telegram:** @Dev2Productiontech\n\n"
                "Or simply share your contact details here and we'll reach out!"
            ),
            parse_mode="Markdown",
        )
    
    async def _handle_case_studies(self, chat_id: int):
        """Handle case studies request"""
        await self.telegram_client.send_message(
            chat_id=chat_id,
            text=(
                "📋 **Success Stories**\n\n"
                "🏆 **Enterprise CI/CD Transformation**\n"
                "Reduced deployment time by 80% for Fortune 500 client\n\n"
                "☁️ **Multi-Cloud Migration**\n"
                "Migrated 50+ services to AWS/Azure hybrid architecture\n\n"
                "🔒 **Security & Compliance**\n"
                "Achieved SOC 2 compliance for fintech startup\n\n"
                "🌐 **Visit our website for detailed case studies!**\n"
                "dev2production.tech"
            ),
            parse_mode="Markdown",
        )
    
    async def _handle_learn_more(self, chat_id: int, topic: str):
        """Handle learn more about topic"""
        # Treat as natural language query
        llm_response = await self.llm_adapter.generate_response(
            user_message=f"Tell me more about {topic}",
            conversation_history=[],
        )
        
        response_text, buttons = self._parse_llm_response(llm_response)
        await self.telegram_client.send_message(
            chat_id=chat_id,
            text=response_text,
            parse_mode="Markdown",
            reply_markup=buttons,
        )
