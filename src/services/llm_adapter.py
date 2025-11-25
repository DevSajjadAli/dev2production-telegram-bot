"""Google Gemini LLM integration"""
import httpx
from typing import Optional, List, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class LLMAdapter:
    """Adapter for Google Gemini API"""
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.base_url = settings.GEMINI_BASE_URL
        self.model = settings.GEMINI_MODEL
        self.max_tokens = settings.GEMINI_MAX_TOKENS
        self.temperature = settings.GEMINI_TEMPERATURE
        self.timeout = settings.GEMINI_TIMEOUT
        
        self.system_prompt = self._build_system_prompt()
    
    def _build_system_prompt(self) -> str:
        """Build system prompt for LLM"""
        return """You are an AI assistant for Dev2Production, a DevOps and Cloud Architecture consultancy.

**Company Overview:**
Dev2Production specializes in:
- DevOps & CI/CD Pipeline Setup
- Cloud Architecture (AWS, Azure, GCP)
- Kubernetes & Container Orchestration
- Infrastructure as Code (Terraform, Ansible)
- Custom Software Development
- System Integration & API Development
- Monitoring & Observability
- Security & Compliance

**Your Role:**
1. Answer technical questions about services
2. Provide helpful recommendations
3. Guide users through project inquiries
4. Be professional yet friendly
5. Use emojis sparingly but appropriately
6. Generate contextual quick-action buttons to help users navigate

**Tone:**
- Professional and knowledgeable
- Helpful and patient
- Clear and concise
- Avoid overly technical jargon unless asked

**Important:**
- If you don't know something, say so
- Don't make up pricing - direct to consultation
- For complex technical questions, suggest talking to team
- Keep responses under 300 words unless detailed explanation needed

**Interactive Buttons:**
When appropriate, suggest 2-4 relevant quick-action buttons at the END of your response using this EXACT format:

[BUTTONS]
{"text": "Button Label", "action": "button_action_id"}
{"text": "Another Button", "action": "another_action"}
[/BUTTONS]

Button Guidelines:
- Use when user needs to make a choice
- Provide logical next steps
- Keep labels short (2-4 words)
- Common actions: view_pricing, start_project, schedule_call, learn_more_[topic], contact_team, view_case_studies, compare_services
- Always include emoji in button text
- Don't use buttons for simple yes/no - use for navigation/actions

Examples:
- After explaining DevOps: Buttons for "💰 View Pricing", "🚀 Start Project", "📞 Schedule Call"
- After cloud discussion: "☁️ AWS Details", "☁️ Azure Details", "☁️ GCP Details", "💬 Compare Options"
- After service overview: "📋 See Case Studies", "💵 Get Quote", "👤 Talk to Expert"

**Contact:**
- Website: dev2production.tech
- Free consultations available
"""
    
    @retry(
        stop=stop_after_attempt(2),  # Reduced from 3 to 2 for faster response
        wait=wait_exponential(multiplier=1, min=1, max=5),  # Faster retries
    )
    async def generate_response(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """
        Generate response from LLM
        
        Args:
            user_message: Current user message
            conversation_history: Previous messages [{"role": "user/assistant", "content": "..."}]
        
        Returns:
            Generated response text
        """
        if not self.api_key:
            logger.warning("Gemini API key not configured")
            return self._fallback_response()
        
        try:
            # Build prompt with conversation context
            prompt = self._build_gemini_prompt(user_message, conversation_history)
            
            # Gemini API endpoint
            api_url = f"{self.base_url}/models/{self.model}:generateContent?key={self.api_key}"
            
            async with httpx.AsyncClient(timeout=float(self.timeout)) as client:
                response = await client.post(
                    api_url,
                    headers={
                        "Content-Type": "application/json",
                    },
                    json={
                        "contents": [{
                            "parts": [{"text": prompt}]
                        }],
                        "generationConfig": {
                            "temperature": self.temperature,
                            "maxOutputTokens": self.max_tokens,
                        },
                    },
                )
                
                response.raise_for_status()
                data = response.json()
                
                # Extract response from Gemini API response
                generated_text = data["candidates"][0]["content"]["parts"][0]["text"]
                
                logger.info(
                    "Gemini response generated",
                    model=self.model,
                    has_buttons="[BUTTONS]" in generated_text,
                )
                
                return generated_text
                
        except httpx.HTTPError as e:
            logger.error(
                "LLM API HTTP error", 
                error=str(e),
                status_code=getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None,
                response_text=e.response.text if hasattr(e, 'response') else None,
                exc_info=True
            )
            return self._fallback_response()
        
        except KeyError as e:
            logger.error("LLM response format error - missing expected key", error=str(e), exc_info=True)
            return self._fallback_response()
        
        except Exception as e:
            logger.error("LLM generation error", error=str(e), exc_info=True)
            return self._fallback_response()
    
    def _build_gemini_prompt(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """Build prompt for Gemini API (combines system prompt, history, and user message)"""
        prompt_parts = [self.system_prompt, "\n\n---\n\n"]
        
        # Add conversation history (limit to last 6 messages for context)
        if conversation_history:
            prompt_parts.append("**Conversation History:**\n")
            for msg in conversation_history[-6:]:
                role = "User" if msg["role"] == "user" else "Assistant"
                prompt_parts.append(f"{role}: {msg['content']}\n")
            prompt_parts.append("\n")
        
        # Add current user message
        prompt_parts.append(f"**Current User Message:**\n{user_message}\n\n")
        prompt_parts.append("**Your Response:**")
        
        return "".join(prompt_parts)
    
    def _fallback_response(self) -> str:
        """Fallback response when LLM is unavailable"""
        return (
            "I'm having trouble processing your request right now. "
            "Please try again in a moment.\n\n"
            "Meanwhile, here are some quick options:\n\n"
            "[BUTTONS]\n"
            '{\"text\": \"🚀 Start a Project\", \"action\": \"start_project\"}\n'
            '{\"text\": \"💰 View Pricing\", \"action\": \"view_pricing\"}\n'
            '{\"text\": \"👤 Talk to Human\", \"action\": \"contact_team\"}\n'
            "[/BUTTONS]"
        )
    
    async def check_quota(self) -> Dict[str, Any]:
        """
        Check Gemini API status
        
        Returns:
            Dict with status information
        """
        if not self.api_key:
            return {
                "status": "unconfigured",
                "message": "API key not set",
            }
        
        return {
            "status": "configured",
            "model": self.model,
            "message": "Gemini API ready",
        }


class ConversationContextManager:
    """Manages conversation context for LLM"""
    
    # In-memory storage for conversation history
    conversations: Dict[int, List[Dict[str, str]]] = {}
    
    @classmethod
    def add_message(cls, user_id: int, role: str, content: str):
        """Add message to conversation history"""
        if user_id not in cls.conversations:
            cls.conversations[user_id] = []
        
        cls.conversations[user_id].append({
            "role": role,
            "content": content,
        })
        
        # Keep only last 20 messages (10 exchanges) to manage memory
        if len(cls.conversations[user_id]) > 20:
            cls.conversations[user_id] = cls.conversations[user_id][-20:]
    
    @classmethod
    def get_history(cls, user_id: int) -> List[Dict[str, str]]:
        """Get conversation history for user"""
        return cls.conversations.get(user_id, [])
    
    @classmethod
    def clear_history(cls, user_id: int):
        """Clear conversation history for user"""
        if user_id in cls.conversations:
            del cls.conversations[user_id]
    
    @classmethod
    def get_context_summary(cls, user_id: int) -> str:
        """Get summary of conversation context"""
        history = cls.get_history(user_id)
        
        if not history:
            return "No conversation history"
        
        return f"{len(history)} messages in history"
