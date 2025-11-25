"""Intent detection and FAQ response system"""
import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class Intent:
    """Detected intent with confidence and response"""
    name: str
    confidence: float
    canned_response: Optional[str] = None
    category: str = "unknown"


class IntentDetector:
    """Detects user intent from messages using regex patterns"""
    
    def __init__(self):
        self.patterns = self._initialize_patterns()
        self.canned_responses = self._initialize_responses()
    
    def _initialize_patterns(self) -> dict:
        """Initialize regex patterns for intent detection"""
        return {
            # General Service Inquiries
            "faq_services": [
                r"\bwhat\s+services\b",
                r"\bwhat\s+do\s+you\s+(do|offer|provide)\b",
                r"\bservices\s+list\b",
                r"\btell\s+me\s+about\s+your\s+services\b",
                r"\bwhat\s+can\s+you\s+help\s+with\b",
            ],
            "faq_devops": [
                r"\bdevops\b",
                r"\bci\s*[/-]?\s*cd\b",
                r"\bcontinuous\s+(integration|deployment)\b",
                r"\bpipeline\b",
                r"\bjenkins\b|\bgitlab\b|\bgithub\s+actions\b",
            ],
            "faq_cloud": [
                r"\bcloud\b",
                r"\baws\b|\bazure\b|\bgcp\b|\bgoogle\s+cloud\b",
                r"\bcloud\s+architecture\b",
                r"\bcloud\s+migration\b",
                r"\binfrastructure\b",
            ],
            "faq_kubernetes": [
                r"\bkubernetes\b|\bk8s\b",
                r"\bdocker\b|\bcontainer\b",
                r"\borchestration\b",
                r"\bhelm\b|\bkustomize\b",
            ],
            
            # Pricing Inquiries
            "faq_pricing_general": [
                r"\bhow\s+much\b",
                r"\bpricing\b|\bprice\b|\bcost\b",
                r"\brates?\b|\bfees?\b",
                r"\bhourly\s+rate\b",
                r"\bbudget\b",
            ],
            "faq_pricing_devops": [
                r"\bdevops\s+(cost|pricing|price)\b",
                r"\bhow\s+much.*devops\b",
                r"\bpipeline.*cost\b",
            ],
            "faq_pricing_cloud": [
                r"\bcloud.*cost\b",
                r"\bmigration.*price\b",
                r"\baws.*cost\b",
            ],
            
            # Process & Timeline
            "faq_timeline": [
                r"\bhow\s+long\b",
                r"\btimeline\b|\btime\s+frame\b|\bduration\b",
                r"\bwhen\s+can\s+you\s+start\b",
                r"\bhow\s+fast\b|\bhow\s+quickly\b",
            ],
            "faq_process": [
                r"\bhow\s+do\s+you\s+work\b",
                r"\bprocess\b|\bworkflow\b|\bmethodology\b",
                r"\bagile\b|\bscrum\b|\bkanban\b",
                r"\bsteps\b|\bprocedure\b",
            ],
            "faq_consultation": [
                r"\bconsultation\b|\bconsult\b",
                r"\bfree\s+consultation\b",
                r"\bmeeting\b|\bcall\b",
                r"\bdiscuss\s+my\s+project\b",
            ],
            
            # Technical Questions
            "faq_tech_stack": [
                r"\btechnology\b|\btech\s+stack\b",
                r"\btools\b|\bframework\b",
                r"\bprogramming\s+language\b",
                r"\bwhat\s+do\s+you\s+use\b",
            ],
            "faq_infrastructure": [
                r"\binfrastructure\s+as\s+code\b",
                r"\bterraform\b|\bansible\b|\bcloudformation\b",
                r"\biac\b",
                r"\bprovisioning\b",
            ],
            "faq_monitoring": [
                r"\bmonitoring\b|\bobservability\b",
                r"\bprometheus\b|\bgrafana\b",
                r"\blogging\b|\bmetrics\b",
                r"\balerts?\b|\balerting\b",
            ],
            "faq_security": [
                r"\bsecurity\b|\bsecure\b",
                r"\bpenetration\s+test\b|\bpentest\b",
                r"\bcompliance\b|\bgdpr\b|\bhipaa\b",
                r"\bvulnerability\b",
            ],
            
            # Support & Maintenance
            "faq_support": [
                r"\bsupport\b|\bmaintenance\b",
                r"\bhelp\b|\bassistance\b",
                r"\bafter\s+deployment\b",
                r"\bongoing\s+support\b",
            ],
            "faq_availability": [
                r"\bavailable\b|\bavailability\b",
                r"\bworking\s+hours\b|\btime\s+zone\b",
                r"\bwhen\s+can\s+i\s+reach\b",
            ],
            
            # Project-Specific
            "intent_start_project": [
                r"\bstart\s+a?\s*project\b",
                r"\bnew\s+project\b",
                r"\bi\s+need\s+(help|a\s+developer)\b",
                r"\bhire\b|\bengage\b",
                r"\bi\s+want\s+to\s+build\b",
            ],
            "intent_get_quote": [
                r"\bquote\b|\bestimate\b",
                r"\bproposal\b",
                r"\bhow\s+much\s+would\s+it\s+cost\b",
            ],
            
            # Escalation
            "intent_escalate": [
                r"\btalk\s+to\s+(human|agent|person|someone)\b",
                r"\bspeak\s+to\s+(human|agent|person|someone)\b",
                r"\bconnect\s+me\s+to\b",
                r"\bi\s+need\s+(a\s+)?human\b",
                r"\breal\s+person\b",
            ],
        }
    
    def _initialize_responses(self) -> dict:
        """Initialize canned responses for each intent"""
        return {
            "faq_services": (
                "🚀 *Our Core Services:*\n\n"
                "1️⃣ *DevOps & CI/CD* - Pipeline automation, GitOps workflows\n"
                "2️⃣ *Cloud Architecture* - AWS, Azure, GCP infrastructure design\n"
                "3️⃣ *Kubernetes & Containers* - Container orchestration & management\n"
                "4️⃣ *Infrastructure as Code* - Terraform, Ansible, CloudFormation\n"
                "5️⃣ *Custom Software Development* - Scalable applications\n"
                "6️⃣ *System Integration* - API development & third-party integrations\n"
                "7️⃣ *Monitoring & Observability* - Prometheus, Grafana, ELK\n"
                "8️⃣ *Security & Compliance* - Security audits, best practices\n\n"
                "💬 Which service interests you most?"
            ),
            
            "faq_devops": (
                "⚙️ *DevOps Services:*\n\n"
                "We specialize in:\n"
                "• CI/CD Pipeline Setup (GitHub Actions, GitLab CI, Jenkins)\n"
                "• Automated Testing & Deployment\n"
                "• Infrastructure Automation\n"
                "• GitOps Workflows (ArgoCD, Flux)\n"
                "• Release Management\n"
                "• DevSecOps Integration\n\n"
                "✨ Benefits: Faster deployments, reduced errors, improved collaboration\n\n"
                "Want to discuss your DevOps needs?"
            ),
            
            "faq_cloud": (
                "☁️ *Cloud Architecture Services:*\n\n"
                "We design and implement:\n"
                "• *AWS* - EC2, ECS, Lambda, RDS, S3\n"
                "• *Azure* - VMs, App Services, AKS\n"
                "• *GCP* - Compute Engine, GKE, Cloud Run\n\n"
                "Services include:\n"
                "✓ Architecture design & review\n"
                "✓ Cloud migration planning\n"
                "✓ Cost optimization\n"
                "✓ High availability & disaster recovery\n"
                "✓ Multi-cloud strategies\n\n"
                "Which cloud platform are you using?"
            ),
            
            "faq_kubernetes": (
                "🐳 *Kubernetes & Container Services:*\n\n"
                "Expertise in:\n"
                "• Kubernetes cluster setup (EKS, AKS, GKE, self-managed)\n"
                "• Container orchestration & management\n"
                "• Helm charts & Kustomize\n"
                "• Service mesh (Istio, Linkerd)\n"
                "• CI/CD for containerized apps\n"
                "• Monitoring & logging\n\n"
                "🎯 We handle the complexity so you can focus on your apps!\n\n"
                "Need help with containers?"
            ),
            
            "faq_pricing_general": (
                "💰 *Pricing Information:*\n\n"
                "Our pricing is flexible and project-based:\n\n"
                "📋 *Project-Based:* Fixed price for defined scope\n"
                "⏱️ *Hourly Rate:* $75-$150/hour (based on complexity)\n"
                "📅 *Monthly Retainer:* For ongoing support & maintenance\n\n"
                "Factors affecting cost:\n"
                "• Project complexity\n"
                "• Timeline requirements\n"
                "• Team size needed\n"
                "• Technology stack\n\n"
                "💬 Want a detailed quote? Tell me about your project!"
            ),
            
            "faq_pricing_devops": (
                "💰 *DevOps Pricing:*\n\n"
                "Typical ranges:\n"
                "• Basic CI/CD Setup: $2,000 - $5,000\n"
                "• Full DevOps Pipeline: $5,000 - $15,000\n"
                "• Enterprise Solution: $15,000+\n\n"
                "Includes:\n"
                "✓ Initial consultation\n"
                "✓ Architecture design\n"
                "✓ Implementation\n"
                "✓ Documentation\n"
                "✓ Training sessions\n\n"
                "Ready to discuss your specific needs?"
            ),
            
            "faq_pricing_cloud": (
                "💰 *Cloud Architecture Pricing:*\n\n"
                "• Architecture Review: $1,500 - $3,000\n"
                "• Cloud Migration: $10,000 - $50,000+\n"
                "• Infrastructure Setup: $5,000 - $20,000\n\n"
                "⚡ We also offer:\n"
                "• Free initial consultation\n"
                "• Detailed project proposals\n"
                "• Phased implementation\n\n"
                "Let's schedule a call to discuss!"
            ),
            
            "faq_timeline": (
                "⏰ *Project Timeline:*\n\n"
                "Typical delivery times:\n"
                "• Quick Setup (CI/CD): 1-2 weeks\n"
                "• Medium Project: 4-8 weeks\n"
                "• Complex Enterprise: 3-6 months\n\n"
                "Our process:\n"
                "1️⃣ Discovery (1-3 days)\n"
                "2️⃣ Planning (3-5 days)\n"
                "3️⃣ Implementation (varies)\n"
                "4️⃣ Testing & QA (1-2 weeks)\n"
                "5️⃣ Deployment & handover\n\n"
                "⚡ Rush projects available with premium pricing\n\n"
                "What's your timeline?"
            ),
            
            "faq_process": (
                "📋 *Our Process:*\n\n"
                "*1. Discovery Call* (Free)\n"
                "   • Understand your needs\n"
                "   • Discuss technical requirements\n\n"
                "*2. Proposal & Planning*\n"
                "   • Detailed scope document\n"
                "   • Timeline & milestones\n"
                "   • Cost breakdown\n\n"
                "*3. Implementation*\n"
                "   • Agile development\n"
                "   • Regular updates\n"
                "   • Sprint demos\n\n"
                "*4. Quality Assurance*\n"
                "   • Comprehensive testing\n"
                "   • Security review\n\n"
                "*5. Deployment & Handover*\n"
                "   • Documentation\n"
                "   • Training\n"
                "   • Ongoing support\n\n"
                "Ready to get started?"
            ),
            
            "faq_consultation": (
                "📞 *Free Consultation:*\n\n"
                "We offer complimentary 30-minute consultation calls!\n\n"
                "During the call:\n"
                "✓ Discuss your project goals\n"
                "✓ Technical requirements analysis\n"
                "✓ Architecture recommendations\n"
                "✓ Ballpark cost estimate\n"
                "✓ Timeline expectations\n\n"
                "📅 Available slots:\n"
                "• Monday-Friday, 9 AM - 6 PM EST\n"
                "• Virtual meetings (Zoom/Google Meet)\n\n"
                "Want to schedule a call? Click 'Talk to Human' below!"
            ),
            
            "faq_tech_stack": (
                "🛠️ *Our Technology Stack:*\n\n"
                "*Cloud Platforms:*\n"
                "AWS, Azure, GCP, DigitalOcean\n\n"
                "*Containers & Orchestration:*\n"
                "Docker, Kubernetes, Helm\n\n"
                "*CI/CD:*\n"
                "GitHub Actions, GitLab CI, Jenkins, ArgoCD\n\n"
                "*IaC:*\n"
                "Terraform, Ansible, CloudFormation\n\n"
                "*Monitoring:*\n"
                "Prometheus, Grafana, ELK Stack, Datadog\n\n"
                "*Languages:*\n"
                "Python, Go, Node.js, Java, .NET\n\n"
                "*Databases:*\n"
                "PostgreSQL, MySQL, MongoDB, Redis\n\n"
                "Using something else? We adapt to your stack!"
            ),
            
            "faq_infrastructure": (
                "🏗️ *Infrastructure as Code (IaC):*\n\n"
                "We build infrastructure using:\n\n"
                "*Terraform* - Multi-cloud provisioning\n"
                "*Ansible* - Configuration management\n"
                "*CloudFormation* - AWS-specific\n"
                "*Pulumi* - Modern IaC with real code\n\n"
                "Benefits:\n"
                "✓ Version-controlled infrastructure\n"
                "✓ Repeatable deployments\n"
                "✓ Reduced manual errors\n"
                "✓ Faster environment setup\n"
                "✓ Infrastructure documentation\n\n"
                "Want to see a sample?"
            ),
            
            "faq_monitoring": (
                "📊 *Monitoring & Observability:*\n\n"
                "We implement comprehensive monitoring:\n\n"
                "*Metrics:* Prometheus + Grafana\n"
                "*Logs:* ELK Stack, Loki\n"
                "*Traces:* Jaeger, Tempo\n"
                "*APM:* New Relic, Datadog\n"
                "*Alerting:* PagerDuty, Slack, Email\n\n"
                "What we monitor:\n"
                "• Application performance\n"
                "• Infrastructure health\n"
                "• Resource utilization\n"
                "• Error rates & exceptions\n"
                "• User experience metrics\n\n"
                "Need better visibility into your systems?"
            ),
            
            "faq_security": (
                "🔒 *Security & Compliance:*\n\n"
                "Our security services:\n\n"
                "• Security audits & assessments\n"
                "• Penetration testing\n"
                "• Vulnerability scanning\n"
                "• Security best practices implementation\n"
                "• Compliance (GDPR, HIPAA, SOC 2)\n"
                "• Secret management (Vault, AWS Secrets)\n"
                "• Network security & firewall config\n"
                "• SSL/TLS certificate management\n\n"
                "🛡️ Security is not optional - it's built-in!\n\n"
                "Have security concerns?"
            ),
            
            "faq_support": (
                "🤝 *Support & Maintenance:*\n\n"
                "We offer post-deployment support:\n\n"
                "*Bronze:* Business hours, email support\n"
                "*Silver:* Extended hours, chat + email\n"
                "*Gold:* 24/7, phone + priority response\n\n"
                "Services include:\n"
                "• Bug fixes\n"
                "• Performance optimization\n"
                "• Security patches\n"
                "• Infrastructure updates\n"
                "• Monitoring & alerting\n"
                "• Monthly reports\n\n"
                "💡 Most clients choose Silver tier\n\n"
                "Need ongoing support?"
            ),
            
            "faq_availability": (
                "📅 *Availability:*\n\n"
                "We're available:\n\n"
                "🕐 *Regular Hours:*\n"
                "Monday - Friday, 9 AM - 6 PM EST\n\n"
                "📧 *Email:* support@dev2production.tech\n"
                "💬 *Chat:* This bot (24/7 automated)\n"
                "📞 *Phone:* By appointment\n\n"
                "⚡ *Emergency Support:*\n"
                "Available for Gold-tier clients\n\n"
                "🌍 *Remote-First:*\n"
                "We work with clients globally\n\n"
                "Best way to reach us? Start a project inquiry!"
            ),
        }
    
    def detect_intent(self, message: str) -> Intent:
        """Detect intent from user message"""
        message_lower = message.lower()
        
        best_match = None
        highest_confidence = 0.0
        
        for intent_name, patterns in self.patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower):
                    # Simple confidence: 0.9 for regex match
                    confidence = 0.9
                    
                    if confidence > highest_confidence:
                        highest_confidence = confidence
                        best_match = intent_name
        
        if best_match:
            category = self._get_category(best_match)
            canned_response = self.canned_responses.get(best_match)
            
            return Intent(
                name=best_match,
                confidence=highest_confidence,
                canned_response=canned_response,
                category=category,
            )
        
        # No match found
        return Intent(
            name="unknown",
            confidence=0.0,
            canned_response=None,
            category="unknown",
        )
    
    def _get_category(self, intent_name: str) -> str:
        """Get category from intent name"""
        if intent_name.startswith("faq_"):
            return "faq"
        elif intent_name.startswith("intent_"):
            return "action"
        return "unknown"
    
    def should_use_llm(self, intent: Intent) -> bool:
        """Determine if LLM should be used for this intent"""
        # Use LLM if:
        # 1. Intent is unknown
        # 2. Confidence is low
        # 3. No canned response available
        
        if intent.confidence < 0.7:
            return True
        
        if intent.canned_response is None:
            return True
        
        return False
