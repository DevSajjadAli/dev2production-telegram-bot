"""Alert notification service to forward important events to admin"""
from typing import List
from src.core.logging import get_logger
from src.services.telegram_client import TelegramClient
from src.services.message_analyzer import AlertEvent
from src.core.config import settings

logger = get_logger(__name__)


class AlertNotifier:
    """Sends alert notifications to admin users"""
    
    # Admin username to notify
    ADMIN_USERNAME = "Dev2Productiontech"
    
    def __init__(self, telegram_client: TelegramClient):
        self.telegram_client = telegram_client
        self.admin_chat_id = None  # Will be resolved when needed
    
    async def send_alert(self, alert: AlertEvent):
        """Send a single alert to admin"""
        try:
            # Resolve admin chat ID if not cached
            if not self.admin_chat_id:
                await self._resolve_admin_chat_id()
            
            if not self.admin_chat_id:
                logger.error("Cannot send alert: Admin chat ID not found")
                return
            
            # Format alert message
            message = self._format_alert_message(alert)
            
            # Send to admin
            await self.telegram_client.send_message(
                chat_id=self.admin_chat_id,
                text=message,
                parse_mode="Markdown",
            )
            
            logger.info(
                "Alert sent to admin",
                event_type=alert.event_type,
                severity=alert.severity,
                username=alert.user_info.get("username"),
            )
            
        except Exception as e:
            logger.error("Failed to send alert", error=str(e), exc_info=True)
    
    async def send_batch_alerts(self, alerts: List[AlertEvent]):
        """Send multiple alerts to admin (batched)"""
        if not alerts:
            return
        
        try:
            # Resolve admin chat ID if not cached
            if not self.admin_chat_id:
                await self._resolve_admin_chat_id()
            
            if not self.admin_chat_id:
                logger.error("Cannot send alerts: Admin chat ID not found")
                return
            
            # Group by severity
            high_priority = [a for a in alerts if a.severity == "high"]
            medium_priority = [a for a in alerts if a.severity == "medium"]
            low_priority = [a for a in alerts if a.severity == "low"]
            
            # Send high priority immediately
            for alert in high_priority:
                await self.send_alert(alert)
            
            # Batch medium and low priority
            if medium_priority:
                batch_message = self._format_batch_message(medium_priority, "Medium")
                await self.telegram_client.send_message(
                    chat_id=self.admin_chat_id,
                    text=batch_message,
                    parse_mode="Markdown",
                )
            
            if low_priority:
                batch_message = self._format_batch_message(low_priority, "Low")
                await self.telegram_client.send_message(
                    chat_id=self.admin_chat_id,
                    text=batch_message,
                    parse_mode="Markdown",
                )
                
        except Exception as e:
            logger.error("Failed to send batch alerts", error=str(e), exc_info=True)
    
    def _format_alert_message(self, alert: AlertEvent) -> str:
        """Format a single alert as a message"""
        
        # Emoji based on severity
        severity_emoji = {
            "high": "🚨",
            "medium": "⚠️",
            "low": "ℹ️"
        }
        
        # Event type emoji
        event_emoji = {
            "CONTACT_INFO_SHARED": "📞",
            "BUDGET_DISCUSSED": "💰",
            "PROJECT_APPROVAL": "✅",
            "URGENT_REQUEST": "🔥",
            "CONTRACT_DISCUSSION": "📄",
            "TECH_REQUIREMENTS": "🔧",
            "FILE_UPLOAD": "📎",
            "DETAILED_MESSAGE": "📝",
            "HUMAN_REQUEST": "👤",
        }
        
        emoji = event_emoji.get(alert.event_type, "📌")
        severity = severity_emoji.get(alert.severity, "ℹ️")
        
        # Build message
        lines = [
            f"{severity} *{alert.event_type.replace('_', ' ').title()}*",
            f"{emoji} {alert.description}",
            "",
            "*User Info:*",
            f"• ID: `{alert.user_info.get('user_id', 'Unknown')}`",
        ]
        
        if alert.user_info.get("username"):
            lines.append(f"• Username: @{alert.user_info['username']}")
        
        if alert.user_info.get("first_name"):
            lines.append(f"• Name: {alert.user_info['first_name']} {alert.user_info.get('last_name', '')}")
        
        lines.append("")
        
        # Add extracted data
        if alert.extracted_data:
            lines.append("*Extracted Data:*")
            
            if "phones" in alert.extracted_data:
                lines.append(f"📱 Phones: {', '.join(alert.extracted_data['phones'])}")
            
            if "emails" in alert.extracted_data:
                lines.append(f"📧 Emails: {', '.join(alert.extracted_data['emails'])}")
            
            if "budget_mentions" in alert.extracted_data:
                lines.append(f"💵 Budget: {', '.join(alert.extracted_data['budget_mentions'])}")
            
            if "approval_indicators" in alert.extracted_data:
                lines.append(f"✓ Approval: {', '.join(alert.extracted_data['approval_indicators'][:3])}")
            
            if "urgent_keywords" in alert.extracted_data:
                lines.append(f"⚡ Urgency: {', '.join(set(alert.extracted_data['urgent_keywords'][:3]))}")
            
            if "media_type" in alert.extracted_data:
                lines.append(f"📎 File: {alert.extracted_data['media_type']}")
                if alert.extracted_data.get("file_name"):
                    lines.append(f"   Name: {alert.extracted_data['file_name']}")
                if alert.extracted_data.get("file_size"):
                    size_kb = alert.extracted_data['file_size'] / 1024
                    lines.append(f"   Size: {size_kb:.1f} KB")
            
            if "requirements" in alert.extracted_data and alert.extracted_data["requirements"]:
                lines.append(f"🔧 Tech: {', '.join(list(set(alert.extracted_data['requirements']))[:5])}")
            
            lines.append("")
        
        # Add message preview
        lines.append("*Message:*")
        message_preview = alert.message_text[:300]
        if len(alert.message_text) > 300:
            message_preview += "..."
        lines.append(f"```\n{message_preview}\n```")
        
        lines.append("")
        lines.append(f"🕒 Time: {alert.timestamp}")
        lines.append("")
        lines.append(f"💬 [Open Chat](tg://user?id={alert.user_info.get('user_id')})")
        
        return "\n".join(lines)
    
    def _format_batch_message(self, alerts: List[AlertEvent], priority: str) -> str:
        """Format multiple alerts as a batch message"""
        
        lines = [
            f"📊 *{priority} Priority Alerts Summary*",
            f"Total: {len(alerts)} events",
            "",
        ]
        
        for i, alert in enumerate(alerts, 1):
            event_name = alert.event_type.replace('_', ' ').title()
            username = alert.user_info.get('username', 'Unknown')
            lines.append(f"{i}. {event_name} - @{username}")
        
        lines.append("")
        lines.append("_Use /alerts to see detailed view_")
        
        return "\n".join(lines)
    
    async def _resolve_admin_chat_id(self):
        """
        Resolve admin chat ID by username
        Note: This requires the admin to have messaged the bot first
        """
        try:
            # In a production environment, you would:
            # 1. Store admin chat ID in environment variables
            # 2. Or have admin send /register_admin command
            # 3. Or use Telegram's getChat API with username
            
            # For now, we'll log and use a placeholder
            # The admin needs to set AGENT_GROUP_CHAT_ID in environment
            
            if settings.AGENT_GROUP_CHAT_ID:
                self.admin_chat_id = settings.AGENT_GROUP_CHAT_ID
                logger.info("Using configured admin chat ID", chat_id=self.admin_chat_id)
            else:
                logger.warning(
                    "Admin chat ID not configured. Set AGENT_GROUP_CHAT_ID in environment. "
                    f"Admin @{self.ADMIN_USERNAME} needs to message the bot first."
                )
                
        except Exception as e:
            logger.error("Failed to resolve admin chat ID", error=str(e))
    
    async def send_project_completion_alert(self, project_data: dict, user_info: dict):
        """Send alert when project intake is completed"""
        try:
            if not self.admin_chat_id:
                await self._resolve_admin_chat_id()
            
            if not self.admin_chat_id:
                logger.error("Cannot send project completion alert: Admin chat ID not found")
                return
            
            message = self._format_project_completion(project_data, user_info)
            
            await self.telegram_client.send_message(
                chat_id=self.admin_chat_id,
                text=message,
                parse_mode="Markdown",
            )
            
            logger.info("Project completion alert sent", user_id=user_info.get("user_id"))
            
        except Exception as e:
            logger.error("Failed to send project completion alert", error=str(e), exc_info=True)
    
    def _format_project_completion(self, project_data: dict, user_info: dict) -> str:
        """Format project intake completion alert"""
        
        lines = [
            "🎉 *New Project Intake Completed!*",
            "",
            "*Client Information:*",
            f"• ID: `{user_info.get('user_id')}`",
        ]
        
        if user_info.get("username"):
            lines.append(f"• Username: @{user_info['username']}")
        
        if user_info.get("first_name"):
            lines.append(f"• Name: {user_info['first_name']} {user_info.get('last_name', '')}")
        
        lines.extend([
            "",
            "*Project Details:*",
            f"• Type: {project_data.get('project_type', 'N/A')}",
            f"• Timeline: {project_data.get('timeline', 'N/A')}",
            f"• Budget: {project_data.get('budget', 'N/A')}",
            "",
            "*Description:*",
            f"{project_data.get('description', 'N/A')}",
            "",
            "*Technical Requirements:*",
            f"{project_data.get('technical_requirements', 'N/A')}",
            "",
            "*Contact:*",
            f"{project_data.get('contact_info', 'N/A')}",
            "",
            f"💬 [Contact Client](tg://user?id={user_info.get('user_id')})",
        ])
        
        return "\n".join(lines)
