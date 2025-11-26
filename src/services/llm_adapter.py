"""LLM integration with LongCat.chat (primary) and Google Gemini (fallback)"""
import httpx
from typing import Optional, List, Dict, Any
from tenacity import retry, stop_after_attempt, wait_exponential

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


class LLMAdapter:
    """Adapter for LLM providers with automatic fallback"""
    
    def __init__(self):
        # LongCat.chat (Primary)
        self.longcat_api_key = settings.LONGCAT_API_KEY
        self.longcat_base_url = settings.LONGCAT_BASE_URL
        self.longcat_model = settings.LONGCAT_MODEL
        self.longcat_max_tokens = settings.LONGCAT_MAX_TOKENS
        self.longcat_temperature = settings.LONGCAT_TEMPERATURE
        self.longcat_timeout = settings.LONGCAT_TIMEOUT
        
        # Gemini (Fallback)
        self.gemini_api_key = settings.GEMINI_API_KEY
        self.gemini_base_url = settings.GEMINI_BASE_URL
        self.gemini_model = settings.GEMINI_MODEL
        self.gemini_max_tokens = settings.GEMINI_MAX_TOKENS
        self.gemini_temperature = settings.GEMINI_TEMPERATURE
        self.gemini_timeout = settings.GEMINI_TIMEOUT
        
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
        Generate response from LLM with automatic fallback
        Tries: LongCat.chat -> Gemini -> Fallback message
        
        Args:
            user_message: Current user message
            conversation_history: Previous messages [{"role": "user/assistant", "content": "..."}]
        
        Returns:
            Generated response text
        """
        # Try LongCat.chat first
        if self.longcat_api_key:
            try:
                logger.info("Attempting LongCat.chat API")
                response = await self._generate_with_longcat(user_message, conversation_history)
                logger.info("LongCat.chat response successful")
                return response
            except Exception as e:
                logger.warning(f"LongCat.chat failed: {str(e)}, falling back to Gemini")
        
        # Fallback to Gemini
        if self.gemini_api_key:
            try:
                logger.info("Attempting Gemini API (fallback)")
                response = await self._generate_with_gemini(user_message, conversation_history)
                logger.info("Gemini response successful")
                return response
            except Exception as e:
                logger.error(f"Gemini also failed: {str(e)}")
        
        # Both failed - return fallback
        logger.error("All LLM providers failed, using fallback response")
        return self._fallback_response()
    
    async def _generate_with_longcat(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """Generate response using LongCat.chat API (OpenAI-compatible)"""
        # Try multiple possible endpoint formats
        possible_endpoints = [
            f"{self.longcat_base_url}/v1/chat/completions",
            f"{self.longcat_base_url}/chat/completions",
            f"https://api.longcat.chat/v1/chat/completions",
        ]
        
        # Build messages array
        messages = [{"role": "system", "content": self.system_prompt}]
        
        # Add conversation history
        if conversation_history:
            for msg in conversation_history[-6:]:
                messages.append({
                    "role": msg["role"],
                    "content": msg["content"]
                })
        
        # Add current message
        messages.append({"role": "user", "content": user_message})
        
        last_error = None
        
        for api_url in possible_endpoints:
            try:
                async with httpx.AsyncClient(timeout=float(self.longcat_timeout)) as client:
                    response = await client.post(
                        api_url,
                        headers={
                            "Authorization": f"Bearer {self.longcat_api_key}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "model": self.longcat_model,
                            "messages": messages,
                            "temperature": self.longcat_temperature,
                            "max_tokens": self.longcat_max_tokens,
                        },
                    )
                    
                    if response.status_code == 404:
                        last_error = f"404 at {api_url}"
                        continue
                    
                    response.raise_for_status()
                    data = response.json()
                    
                    # Extract response from OpenAI-compatible format
                    generated_text = data["choices"][0]["message"]["content"]
                    
                    logger.info(
                        "LongCat response generated",
                        model=self.longcat_model,
                        endpoint=api_url,
                        has_buttons="[BUTTONS]" in generated_text,
                    )
                    
                    return generated_text
                    
            except httpx.HTTPStatusError as e:
                if e.response.status_code != 404:
                    raise
                last_error = f"HTTP {e.response.status_code} at {api_url}"
                continue
            except Exception as e:
                last_error = str(e)
                continue
        
        # All endpoints failed
        raise Exception(f"All LongCat endpoints failed. Last error: {last_error}")
    
    async def _generate_with_gemini(
        self,
        user_message: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """Generate response using Gemini API"""
        # Build prompt with conversation context
        prompt = self._build_gemini_prompt(user_message, conversation_history)
        
        # Gemini API endpoint
        api_url = f"{self.gemini_base_url}/models/{self.gemini_model}:generateContent?key={self.gemini_api_key}"
        
        async with httpx.AsyncClient(timeout=float(self.gemini_timeout)) as client:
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
                        "temperature": self.gemini_temperature,
                        "maxOutputTokens": self.gemini_max_tokens,
                    },
                },
            )
            
            response.raise_for_status()
            data = response.json()
            
            # Extract response from Gemini API response
            generated_text = data["candidates"][0]["content"]["parts"][0]["text"]
            
            logger.info(
                "Gemini response generated",
                model=self.gemini_model,
                has_buttons="[BUTTONS]" in generated_text,
            )
            
            return generated_text
    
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
        Check LLM providers status
        
        Returns:
            Dict with status information
        """
        longcat_status = "configured" if self.longcat_api_key else "unconfigured"
        gemini_status = "configured" if self.gemini_api_key else "unconfigured"
        
        return {
            "primary": {
                "provider": "LongCat.chat",
                "status": longcat_status,
                "model": self.longcat_model if longcat_status == "configured" else None,
            },
            "fallback": {
                "provider": "Google Gemini",
                "status": gemini_status,
                "model": self.gemini_model if gemini_status == "configured" else None,
            },
            "message": f"Primary: {longcat_status}, Fallback: {gemini_status}",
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
