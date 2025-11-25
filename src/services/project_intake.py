"""Project intake flow management"""
from enum import Enum
from typing import Optional, Dict, Any


class ProjectStage(Enum):
    """Stages in project intake flow"""
    PROJECT_TYPE = "project_type"
    PROJECT_DESCRIPTION = "project_description"
    TIMELINE = "timeline"
    BUDGET = "budget"
    TECHNICAL_REQUIREMENTS = "technical_requirements"
    CONTACT_INFO = "contact_info"
    COMPLETE = "complete"


class ProjectIntakeFlow:
    """Manages multi-step project intake conversation"""
    
    # In-memory storage for active intakes
    active_intakes: Dict[int, Dict[str, Any]] = {}
    
    @classmethod
    def start_intake(cls, user_id: int) -> str:
        """Start new project intake flow"""
        cls.active_intakes[user_id] = {
            "stage": ProjectStage.PROJECT_TYPE,
            "data": {},
        }
        
        return cls._get_project_type_prompt()
    
    @classmethod
    def process_response(cls, user_id: int, response: str) -> tuple[str, bool]:
        """
        Process user response and return next prompt
        
        Returns:
            tuple[str, bool]: (next_prompt, is_complete)
        """
        if user_id not in cls.active_intakes:
            return "No active project intake. Click 🚀 Start a Project to begin.", False
        
        intake = cls.active_intakes[user_id]
        current_stage = intake["stage"]
        
        # Store response in data
        intake["data"][current_stage.value] = response
        
        # Move to next stage
        next_stage = cls._get_next_stage(current_stage)
        
        if next_stage == ProjectStage.COMPLETE:
            # Intake complete
            summary = cls._generate_summary(user_id)
            del cls.active_intakes[user_id]  # Clean up
            return summary, True
        
        # Update stage and get next prompt
        intake["stage"] = next_stage
        next_prompt = cls._get_prompt_for_stage(next_stage)
        
        return next_prompt, False
    
    @classmethod
    def cancel_intake(cls, user_id: int):
        """Cancel active intake flow"""
        if user_id in cls.active_intakes:
            del cls.active_intakes[user_id]
    
    @classmethod
    def get_current_stage(cls, user_id: int) -> Optional[ProjectStage]:
        """Get current stage for user"""
        if user_id in cls.active_intakes:
            return cls.active_intakes[user_id]["stage"]
        return None
    
    @classmethod
    def _get_next_stage(cls, current: ProjectStage) -> ProjectStage:
        """Get next stage in flow"""
        stages = list(ProjectStage)
        current_idx = stages.index(current)
        
        if current_idx + 1 < len(stages):
            return stages[current_idx + 1]
        
        return ProjectStage.COMPLETE
    
    @classmethod
    def _get_prompt_for_stage(cls, stage: ProjectStage) -> str:
        """Get prompt message for stage"""
        prompts = {
            ProjectStage.PROJECT_TYPE: cls._get_project_type_prompt(),
            ProjectStage.PROJECT_DESCRIPTION: (
                "📝 *Project Description*\n\n"
                "Please describe your project in detail:\n"
                "• What problem are you solving?\n"
                "• What are the main features?\n"
                "• Any specific requirements?\n\n"
                "Take your time - the more details, the better!"
            ),
            ProjectStage.TIMELINE: (
                "⏰ *Timeline*\n\n"
                "When do you need this completed?\n\n"
                "Options:\n"
                "• ASAP / Urgent (1-2 weeks)\n"
                "• Normal (4-8 weeks)\n"
                "• Flexible (no rush)\n"
                "• Specific date (please specify)\n\n"
                "Just type your preference."
            ),
            ProjectStage.BUDGET: (
                "💰 *Budget*\n\n"
                "What's your budget range?\n\n"
                "Typical ranges:\n"
                "• Small: $2,000 - $10,000\n"
                "• Medium: $10,000 - $50,000\n"
                "• Large: $50,000+\n"
                "• Not sure / Need estimate\n\n"
                "Your answer helps us provide accurate recommendations."
            ),
            ProjectStage.TECHNICAL_REQUIREMENTS: (
                "🛠️ *Technical Requirements*\n\n"
                "Do you have any specific technical requirements?\n\n"
                "For example:\n"
                "• Preferred cloud platform (AWS, Azure, GCP)\n"
                "• Programming languages\n"
                "• Integration with existing systems\n"
                "• Compliance requirements (HIPAA, GDPR, etc.)\n\n"
                "Type 'None' if you don't have specific requirements."
            ),
            ProjectStage.CONTACT_INFO: (
                "📞 *Contact Information*\n\n"
                "How should we reach you?\n\n"
                "Please provide:\n"
                "• Email address\n"
                "• Company name (optional)\n"
                "• Phone number (optional)\n\n"
                "We'll use this to send you a detailed proposal!"
            ),
        }
        
        return prompts.get(stage, "")
    
    @classmethod
    def _get_project_type_prompt(cls) -> str:
        """Get project type selection prompt with keyboard"""
        return (
            "🚀 *Let's start your project!*\n\n"
            "First, what type of project do you need?\n\n"
            "Common types:\n"
            "• DevOps / CI-CD Pipeline Setup\n"
            "• Cloud Infrastructure / Migration\n"
            "• Kubernetes / Container Orchestration\n"
            "• Custom Software Development\n"
            "• System Integration\n"
            "• Monitoring & Observability\n"
            "• Security & Compliance\n"
            "• Other (please describe)\n\n"
            "Just type the project type or describe it."
        )
    
    @classmethod
    def _generate_summary(cls, user_id: int) -> str:
        """Generate intake summary"""
        intake = cls.active_intakes.get(user_id)
        if not intake:
            return "Error generating summary."
        
        data = intake["data"]
        
        summary = (
            "✅ *Project Intake Complete!*\n\n"
            "Thank you for providing detailed information. Here's a summary:\n\n"
            f"*Project Type:* {data.get('project_type', 'N/A')}\n\n"
            f"*Description:* {data.get('project_description', 'N/A')[:100]}...\n\n"
            f"*Timeline:* {data.get('timeline', 'N/A')}\n\n"
            f"*Budget:* {data.get('budget', 'N/A')}\n\n"
            f"*Technical Requirements:* {data.get('technical_requirements', 'N/A')[:100]}...\n\n"
            f"*Contact:* {data.get('contact_info', 'N/A')}\n\n"
            "━━━━━━━━━━━━━━━━\n\n"
            "🎉 *Next Steps:*\n"
            "1. Our team will review your requirements\n"
            "2. You'll receive a detailed proposal within 24-48 hours\n"
            "3. We'll schedule a consultation call\n\n"
            "📧 You'll receive a confirmation email shortly.\n\n"
            "Questions? Just ask or click 👤 Talk to Human!"
        )
        
        return summary
    
    @classmethod
    def get_project_data(cls, user_id: int) -> Dict[str, Any]:
        """
        Retrieve completed project intake data for a user.
        
        Args:
            user_id: The Telegram user ID
            
        Returns:
            Dictionary containing project data
        """
        intake = cls.active_intakes.get(user_id, {})
        data = intake.get("data", {})
        
        if not data:
            return {}
        
        return {
            "project_type": data.get("project_type", "Not specified"),
            "project_description": data.get("project_description", "Not specified"),
            "timeline": data.get("timeline", "Not specified"),
            "budget": data.get("budget", "Not specified"),
            "technical_requirements": data.get("technical_requirements", "Not specified"),
            "contact_info": data.get("contact_info", "Not specified"),
            "stage": intake.get("stage", ProjectStage.COMPLETE).value if "stage" in intake else "complete",
        }
