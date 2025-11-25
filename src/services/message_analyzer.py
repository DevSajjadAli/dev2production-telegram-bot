"""Advanced message analyzer for detecting important events that need human attention"""
import re
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from datetime import datetime

from src.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class AlertEvent:
    """Represents an event that needs human attention"""
    event_type: str
    severity: str  # "high", "medium", "low"
    description: str
    extracted_data: Dict[str, Any]
    user_info: Dict[str, Any]
    message_text: str
    timestamp: str


class MessageAnalyzer:
    """Analyzes messages for important events requiring human attention"""
    
    # Contact information patterns
    PHONE_PATTERNS = [
        r'\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b',  # US format
        r'\b\d{10,11}\b',  # 10-11 digit numbers
        r'\+\d{1,3}[-.\s]?\d{3,4}[-.\s]?\d{3,4}[-.\s]?\d{3,4}\b',  # International
    ]
    
    EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    
    # Budget/pricing patterns
    BUDGET_PATTERNS = [
        r'\$\s*[\d,]+(?:\.\d{2})?',  # $1,000 or $1000.00
        r'[\d,]+\s*(?:dollars?|usd|USD)',  # 1000 dollars
        r'budget\s*(?:is|of)?\s*[\d,]+',  # budget is 5000
        r'(?:spend|pay)\s*(?:up to)?\s*[\d,]+',  # spend 10000
    ]
    
    # Project approval indicators
    APPROVAL_KEYWORDS = [
        r'\b(?:approved?|accept|agreed?|go ahead|lets? start|confirmed?)\b',
        r'\b(?:yes|sure|okay|ok|fine|perfect|great|sounds good)\b.*\b(?:project|proposal|quote|estimate)\b',
        r'\bproceed\b',
        r'\bwhen (?:can|do) (?:we|you) start\b',
    ]
    
    # Urgent/critical keywords
    URGENT_KEYWORDS = [
        r'\b(?:urgent|asap|emergency|critical|immediately|right away)\b',
        r'\b(?:production|live|down|outage|not working)\b',
        r'\b(?:security|breach|hacked|compromised)\b',
    ]
    
    # Contract/legal keywords
    CONTRACT_KEYWORDS = [
        r'\b(?:contract|agreement|nda|terms|legal|sign|signature)\b',
        r'\b(?:lawyer|attorney|review)\b',
    ]
    
    # Technical requirements indicators
    TECH_REQUIREMENT_KEYWORDS = [
        r'\b(?:require|need|must have|looking for)\b.*\b(?:api|database|server|cloud|aws|azure|gcp)\b',
        r'\b(?:technology stack|tech stack|framework|language)\b',
        r'\b(?:integration|migrate|deploy|host)\b',
    ]
    
    def __init__(self):
        self.event_history: List[AlertEvent] = []
    
    def analyze_message(
        self, 
        message: Dict[str, Any], 
        user_info: Dict[str, Any],
        conversation_context: Optional[List[Dict[str, str]]] = None
    ) -> List[AlertEvent]:
        """
        Analyze a message for events requiring human attention
        
        Args:
            message: Telegram message dict
            user_info: User information (id, username, etc.)
            conversation_context: Recent conversation history
            
        Returns:
            List of AlertEvent objects
        """
        alerts = []
        text = message.get("text", "")
        
        if not text:
            # Check for file/media uploads
            if self._has_media(message):
                alerts.append(self._create_media_alert(message, user_info))
            return alerts
        
        # Normalize text for analysis
        text_lower = text.lower()
        
        # 1. Check for contact information
        contact_data = self._extract_contact_info(text)
        if contact_data:
            alerts.append(AlertEvent(
                event_type="CONTACT_INFO_SHARED",
                severity="high",
                description="User shared contact information",
                extracted_data=contact_data,
                user_info=user_info,
                message_text=text,
                timestamp=datetime.utcnow().isoformat()
            ))
        
        # 2. Check for budget/pricing discussion
        budget_info = self._extract_budget_info(text)
        if budget_info:
            alerts.append(AlertEvent(
                event_type="BUDGET_DISCUSSED",
                severity="high",
                description="User mentioned budget/pricing",
                extracted_data=budget_info,
                user_info=user_info,
                message_text=text,
                timestamp=datetime.utcnow().isoformat()
            ))
        
        # 3. Check for project approval
        if self._detect_approval(text_lower):
            alerts.append(AlertEvent(
                event_type="PROJECT_APPROVAL",
                severity="high",
                description="User indicated project approval",
                extracted_data={"approval_indicators": self._find_approval_phrases(text_lower)},
                user_info=user_info,
                message_text=text,
                timestamp=datetime.utcnow().isoformat()
            ))
        
        # 4. Check for urgent requests
        if self._detect_urgency(text_lower):
            alerts.append(AlertEvent(
                event_type="URGENT_REQUEST",
                severity="high",
                description="User has an urgent request",
                extracted_data={"urgent_keywords": self._find_urgent_keywords(text_lower)},
                user_info=user_info,
                message_text=text,
                timestamp=datetime.utcnow().isoformat()
            ))
        
        # 5. Check for contract/legal discussion
        if self._detect_contract_discussion(text_lower):
            alerts.append(AlertEvent(
                event_type="CONTRACT_DISCUSSION",
                severity="medium",
                description="User mentioned contract or legal terms",
                extracted_data={"contract_keywords": self._find_contract_keywords(text_lower)},
                user_info=user_info,
                message_text=text,
                timestamp=datetime.utcnow().isoformat()
            ))
        
        # 6. Check for detailed technical requirements
        tech_requirements = self._extract_tech_requirements(text)
        if tech_requirements and len(tech_requirements) > 0:
            alerts.append(AlertEvent(
                event_type="TECH_REQUIREMENTS",
                severity="medium",
                description="User shared detailed technical requirements",
                extracted_data={"requirements": tech_requirements},
                user_info=user_info,
                message_text=text,
                timestamp=datetime.utcnow().isoformat()
            ))
        
        # 7. Check for long detailed messages (potential project description)
        if len(text.split()) > 100:
            alerts.append(AlertEvent(
                event_type="DETAILED_MESSAGE",
                severity="medium",
                description="User sent a detailed message (100+ words)",
                extracted_data={"word_count": len(text.split())},
                user_info=user_info,
                message_text=text[:500] + "..." if len(text) > 500 else text,
                timestamp=datetime.utcnow().isoformat()
            ))
        
        # 8. Check for request to speak with human
        if self._detect_human_request(text_lower):
            alerts.append(AlertEvent(
                event_type="HUMAN_REQUEST",
                severity="high",
                description="User requested to speak with a human",
                extracted_data={},
                user_info=user_info,
                message_text=text,
                timestamp=datetime.utcnow().isoformat()
            ))
        
        # Store alerts in history
        self.event_history.extend(alerts)
        
        return alerts
    
    def _extract_contact_info(self, text: str) -> Dict[str, Any]:
        """Extract contact information from text"""
        contact_data = {}
        
        # Extract phone numbers
        phones = []
        for pattern in self.PHONE_PATTERNS:
            phones.extend(re.findall(pattern, text))
        if phones:
            contact_data["phones"] = list(set(phones))
        
        # Extract emails
        emails = re.findall(self.EMAIL_PATTERN, text)
        if emails:
            contact_data["emails"] = list(set(emails))
        
        return contact_data if contact_data else None
    
    def _extract_budget_info(self, text: str) -> Optional[Dict[str, Any]]:
        """Extract budget/pricing information"""
        budget_mentions = []
        
        for pattern in self.BUDGET_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            budget_mentions.extend(matches)
        
        if budget_mentions:
            return {"budget_mentions": budget_mentions}
        return None
    
    def _detect_approval(self, text: str) -> bool:
        """Detect project approval indicators"""
        for pattern in self.APPROVAL_KEYWORDS:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    def _find_approval_phrases(self, text: str) -> List[str]:
        """Find specific approval phrases"""
        phrases = []
        for pattern in self.APPROVAL_KEYWORDS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            phrases.extend(matches)
        return phrases
    
    def _detect_urgency(self, text: str) -> bool:
        """Detect urgent requests"""
        for pattern in self.URGENT_KEYWORDS:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    def _find_urgent_keywords(self, text: str) -> List[str]:
        """Find urgent keywords"""
        keywords = []
        for pattern in self.URGENT_KEYWORDS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            keywords.extend(matches)
        return keywords
    
    def _detect_contract_discussion(self, text: str) -> bool:
        """Detect contract/legal discussion"""
        for pattern in self.CONTRACT_KEYWORDS:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    def _find_contract_keywords(self, text: str) -> List[str]:
        """Find contract keywords"""
        keywords = []
        for pattern in self.CONTRACT_KEYWORDS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            keywords.extend(matches)
        return keywords
    
    def _extract_tech_requirements(self, text: str) -> List[str]:
        """Extract technical requirement mentions"""
        requirements = []
        for pattern in self.TECH_REQUIREMENT_KEYWORDS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            requirements.extend(matches)
        return requirements
    
    def _detect_human_request(self, text: str) -> bool:
        """Detect request to speak with human"""
        human_patterns = [
            r'\b(?:speak|talk|chat|connect).*(?:human|person|someone|agent|representative)\b',
            r'\b(?:human|person|agent|representative).*(?:speak|talk|chat)\b',
            r'\bcall me\b',
            r'\bschedule.*(?:call|meeting|demo)\b',
        ]
        
        for pattern in human_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    def _has_media(self, message: Dict[str, Any]) -> bool:
        """Check if message contains media files"""
        media_types = ["document", "photo", "video", "audio", "voice", "animation"]
        return any(media_type in message for media_type in media_types)
    
    def _create_media_alert(self, message: Dict[str, Any], user_info: Dict[str, Any]) -> AlertEvent:
        """Create alert for media uploads"""
        media_type = None
        file_info = {}
        
        for media in ["document", "photo", "video", "audio", "voice", "animation"]:
            if media in message:
                media_type = media
                if media == "photo":
                    file_info = message[media][-1] if isinstance(message[media], list) else message[media]
                else:
                    file_info = message[media]
                break
        
        return AlertEvent(
            event_type="FILE_UPLOAD",
            severity="high",
            description=f"User uploaded {media_type}",
            extracted_data={
                "media_type": media_type,
                "file_id": file_info.get("file_id"),
                "file_size": file_info.get("file_size"),
                "file_name": file_info.get("file_name"),
                "caption": message.get("caption", "")
            },
            user_info=user_info,
            message_text=message.get("caption", f"[{media_type} uploaded]"),
            timestamp=datetime.utcnow().isoformat()
        )
    
    def get_recent_alerts(self, limit: int = 50) -> List[AlertEvent]:
        """Get recent alert events"""
        return self.event_history[-limit:]
    
    def clear_history(self):
        """Clear event history"""
        self.event_history.clear()
