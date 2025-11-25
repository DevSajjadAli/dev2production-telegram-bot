"""LongCat.chat LLM integration"""
import httpx
from typing import Optional, List, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class LLMAdapter:
    """Adapter for LongCat.chat LLM API"""
    
    def __init__(self):
        self.api_key = settings.LONGCAT_API_KEY
        self.api_url = settings.LONGCAT_API_URL
        self.model = settings.LONGCAT_MODEL
        self.max_tokens = settings.LONGCAT_MAX_TOKENS
        self.temperature = settings.LONGCAT_TEMPERATURE
        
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

**Contact:**
- Website: dev2production.tech
- Free consultations available
"""
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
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
            logger.warning("LongCat API key not configured")
            return self._fallback_response()
        
        try:
            messages = self._build_messages(user_message, conversation_history)
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    self.api_url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "messages": messages,
                        "max_tokens": self.max_tokens,
                        "temperature": self.temperature,
                    },
                )
                
                response.raise_for_status()
                data = response.json()
                
                # Extract response from API response
                # Note: Adjust based on actual LongCat API response format
                generated_text = data["choices"][0]["message"]["content"]
                
                logger.info(
                    "LLM response generated",
                    tokens=data.get("usage", {}).get("total_tokens", 0),
                )
                
                return generated_text
                
        except httpx.HTTPError as e:
            logger.error("LLM API HTTP error", error=str(e), exc_info=True)
            return self._fallback_response()
        
        except Exception as e:
            logger.error("LLM generation error", error=str(e), exc_info=True)
            return self._fallback_response()
    
    def _build_messages(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> List[Dict[str, str]]:
        """Build messages array for API request"""
        messages = [
            {"role": "system", "content": self.system_prompt}
        ]
        
        # Add conversation history (limit to last 10 messages to stay under token limit)
        if conversation_history:
            messages.extend(conversation_history[-10:])
        
        # Add current user message
        messages.append({
            "role": "user",
            "content": user_message,
        })
        
        return messages
    
    def _fallback_response(self) -> str:
        """Fallback response when LLM is unavailable"""
        return (
            "I'm having trouble processing your request right now. "
            "Please try again or click 👤 Talk to Human to connect with our team directly."
        )
    
    async def check_quota(self) -> Dict[str, Any]:
        """
        Check LLM API quota/usage
        
        Returns:
            Dict with quota information
        """
        if not self.api_key:
            return {
                "status": "unconfigured",
                "message": "API key not set",
            }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Adjust endpoint based on actual LongCat API
                response = await client.get(
                    f"{self.api_url}/usage",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                    },
                )
                
                response.raise_for_status()
                return response.json()
                
        except Exception as e:
            logger.error("Quota check failed", error=str(e))
            return {
                "status": "error",
                "message": str(e),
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
