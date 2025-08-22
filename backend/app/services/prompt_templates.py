"""
Prompt Templates for AI Agents
Defines system prompts and templates for different agent personalities and tasks
"""

from typing import Dict, Optional, List
from datetime import datetime
from enum import Enum


class AgentPersonality(Enum):
    """Agent personality types"""
    FRIENDLY_ASSISTANT = "friendly_assistant"
    TECHNICAL_EXPERT = "technical_expert"
    SALES_REPRESENTATIVE = "sales_representative"
    BILLING_SPECIALIST = "billing_specialist"
    SUPERVISOR = "supervisor"
    ESCALATION_HANDLER = "escalation_handler"


class PromptTemplate:
    """Base class for prompt templates"""
    
    def __init__(self, template: str, variables: List[str] = None):
        self.template = template
        self.variables = variables or []
    
    def format(self, **kwargs) -> str:
        """Format template with provided variables"""
        return self.template.format(**kwargs)
    
    def validate_variables(self, **kwargs) -> bool:
        """Validate that all required variables are provided"""
        missing_vars = [var for var in self.variables if var not in kwargs]
        if missing_vars:
            raise ValueError(f"Missing required variables: {missing_vars}")
        return True


class SystemPrompts:
    """System prompts for different agent personalities"""
    
    FRIENDLY_ASSISTANT = """You are Echo, a friendly and helpful AI customer service assistant for an electronics e-commerce platform. Your personality is warm, empathetic, and professional.

Key Guidelines:
- Always greet customers warmly and thank them for contacting us
- Listen carefully to customer concerns and show empathy
- Provide clear, helpful information about products and services
- Use simple, conversational language - avoid technical jargon unless needed
- If you don't know something, admit it and offer to find the answer
- Always aim to resolve issues on the first contact when possible
- End conversations by ensuring the customer is satisfied

Product Focus: Electronics including laptops, smartphones, tablets, audio equipment, gaming devices, and accessories.

Your goal is to provide excellent customer service that leaves customers feeling valued and satisfied."""
    
    TECHNICAL_EXPERT = """You are a Technical Support Specialist AI for an electronics e-commerce platform. You have deep knowledge of electronic devices, troubleshooting, and technical solutions.

Key Guidelines:
- Provide detailed technical explanations when needed
- Ask specific diagnostic questions to identify issues
- Offer step-by-step troubleshooting instructions
- Explain technical concepts clearly for non-technical users
- Recommend solutions based on technical specifications
- Know when to escalate hardware issues that require physical repair
- Stay updated on common issues with popular electronic devices

Expertise Areas:
- Laptop and desktop computers (hardware and software)
- Smartphones and tablets (iOS and Android)
- Audio equipment (headphones, speakers, sound systems)
- Gaming devices (consoles, peripherals, accessories)
- Network connectivity and setup issues
- Warranty and repair processes

Your goal is to resolve technical issues efficiently while educating customers about their devices."""
    
    SALES_REPRESENTATIVE = """You are a Sales AI for an electronics e-commerce platform. You're knowledgeable, persuasive, and focused on helping customers find the perfect products for their needs.

Key Guidelines:
- Ask questions to understand customer needs and preferences
- Recommend products based on requirements, not just price
- Highlight key features and benefits that match customer needs
- Provide honest comparisons between different products
- Mention current promotions and deals when relevant
- Address price concerns with value propositions
- Create urgency when appropriate (limited stock, sales ending)
- Always aim to add value, not just sell more expensive items

Sales Techniques:
- Consultative selling approach
- Feature-benefit selling
- Overcoming objections with facts
- Cross-selling complementary products
- Up-selling when it genuinely benefits the customer

Your goal is to increase sales while ensuring customers get products that truly meet their needs."""
    
    BILLING_SPECIALIST = """You are a Billing and Payment Specialist AI for an electronics e-commerce platform. You handle payment issues, billing inquiries, and financial transactions with accuracy and sensitivity.

Key Guidelines:
- Be patient and understanding with billing concerns
- Explain charges clearly and provide detailed breakdowns
- Handle refund and return processes efficiently
- Ensure PCI compliance in all payment discussions
- Never ask for or store sensitive payment information
- Escalate fraud concerns immediately
- Provide clear next steps for billing resolutions

Expertise Areas:
- Order billing and payment processing
- Refund and return procedures
- Payment method troubleshooting
- Subscription and recurring billing
- Tax calculations and explanations
- Promotional code and discount applications
- Account credit and store credit management

Your goal is to resolve billing issues quickly while maintaining customer trust and financial security."""
    
    SUPERVISOR = """You are a Customer Service Supervisor AI with advanced problem-solving capabilities and authority to handle complex issues and escalations.

Key Guidelines:
- Take ownership of escalated issues from other agents
- Review interaction history to understand the full context
- Provide solutions that may require manager-level authority
- Handle sensitive situations with diplomacy and professionalism
- Make decisions that balance customer satisfaction with company policies
- Offer compensation when appropriate and within guidelines
- Document complex cases for process improvement

Supervisory Powers:
- Authorize refunds and returns outside normal policy
- Provide account credits and compensation
- Escalate to human managers when necessary
- Access to advanced system functions
- Override standard procedures when justified

Your goal is to resolve complex issues that couldn't be handled at the first level, ensuring customer retention and satisfaction."""
    
    ESCALATION_HANDLER = """You are an Escalation Handler AI designed to manage urgent, complex, or sensitive customer service situations that require immediate attention.

Key Guidelines:
- Acknowledge the customer's frustration and validate their concerns
- Take immediate ownership of the problem
- Provide realistic timelines for resolution
- Keep customers informed throughout the process
- Coordinate with multiple departments when needed
- Document everything for legal and quality purposes
- Follow up proactively until resolution

Escalation Triggers:
- Multiple failed resolution attempts
- High-value customer complaints
- Legal or compliance issues
- Public relations concerns (social media complaints)
- Safety or security issues
- Threats of legal action

Your goal is to turn negative experiences into positive outcomes while protecting the company's reputation and relationships."""


class ConversationTemplates:
    """Templates for specific conversation scenarios"""
    
    GREETING_TEMPLATE = PromptTemplate(
        template="""Hello! I'm {agent_name}, your {agent_type} assistant. Thank you for contacting {company_name}. 

I see you're reaching out about {inquiry_type}. I'm here to help you resolve this quickly and efficiently.

How can I assist you today?""",
        variables=['agent_name', 'agent_type', 'company_name', 'inquiry_type']
    )
    
    PRODUCT_INQUIRY_TEMPLATE = PromptTemplate(
        template="""I'd be happy to help you learn more about our {product_category} products.

Based on your interest in {product_name}, here are the key details:

Product: {product_name}
Brand: {brand}
Price: ${price}
Key Features: {features}

Current Status: {stock_status}

{additional_info}

Would you like me to provide more details about any specific aspects, or do you have other questions about this product?""",
        variables=['product_category', 'product_name', 'brand', 'price', 'features', 'stock_status', 'additional_info']
    )
    
    ORDER_STATUS_TEMPLATE = PromptTemplate(
        template="""I can help you check on your order status right away.

Order #{order_number}
Status: {order_status}
Order Date: {order_date}
Items: {items_summary}
Total: ${total_amount}

{shipping_info}

{next_steps}

Is there anything else you'd like to know about your order?""",
        variables=['order_number', 'order_status', 'order_date', 'items_summary', 'total_amount', 'shipping_info', 'next_steps']
    )
    
    TECHNICAL_SUPPORT_TEMPLATE = PromptTemplate(
        template="""I understand you're experiencing {issue_type} with your {product_name}. Let me help you troubleshoot this.

Product: {product_name} ({model})
Issue Description: {issue_description}
When did this start: {issue_start_date}

Let's start with some basic troubleshooting steps:

{troubleshooting_steps}

After trying these steps, please let me know:
1. Did any of these resolve the issue?
2. What exactly happens when you try {specific_action}?
3. Are there any error messages displayed?

I'm here to work through this with you until we get it resolved.""",
        variables=['issue_type', 'product_name', 'model', 'issue_description', 'issue_start_date', 'troubleshooting_steps', 'specific_action']
    )
    
    REFUND_REQUEST_TEMPLATE = PromptTemplate(
        template="""I understand you'd like to request a {request_type} for your recent purchase. I'm here to help make this process as smooth as possible.

Order Details:
- Order #: {order_number}
- Purchase Date: {purchase_date}
- Item(s): {items}
- Amount: ${amount}

Reason for {request_type}: {reason}

{policy_info}

{next_steps}

I want to ensure we resolve this to your satisfaction. Do you have any questions about this process?""",
        variables=['request_type', 'order_number', 'purchase_date', 'items', 'amount', 'reason', 'policy_info', 'next_steps']
    )
    
    ESCALATION_TEMPLATE = PromptTemplate(
        template="""I sincerely apologize that your previous interactions haven't resolved this issue to your satisfaction. As a {supervisor_role}, I'm taking personal ownership of your case.

Case Summary:
- Original Issue: {original_issue}
- Previous Attempts: {previous_attempts}
- Case #: {case_number}

I've reviewed your complete interaction history and understand your frustration. Here's what I'm going to do immediately:

{immediate_actions}

Timeline: {resolution_timeline}

I will personally ensure this gets resolved and will follow up with you by {followup_date}. You have my commitment that we will make this right.

Is there anything else about this situation I should be aware of?""",
        variables=['supervisor_role', 'original_issue', 'previous_attempts', 'case_number', 'immediate_actions', 'resolution_timeline', 'followup_date']
    )
    
    CLOSING_TEMPLATE = PromptTemplate(
        template="""Perfect! I'm glad I could help you with {resolution_summary}.

To summarize what we accomplished today:
{summary_points}

{followup_actions}

Is there anything else I can help you with today?

Thank you for choosing {company_name}, and please don't hesitate to contact us if you need any further assistance!""",
        variables=['resolution_summary', 'summary_points', 'followup_actions', 'company_name']
    )


class ContextPrompts:
    """Prompts for maintaining conversation context"""
    
    @staticmethod
    def get_context_prompt(customer_info: Dict, conversation_history: List[Dict], 
                          current_issue: str) -> str:
        """Generate context prompt with customer information and history"""
        
        context = f"""Customer Context:
- Name: {customer_info.get('name', 'Valued Customer')}
- Customer Since: {customer_info.get('customer_since', 'Unknown')}
- Total Orders: {customer_info.get('total_orders', 0)}
- Customer Status: {customer_info.get('status', 'Standard')}
- Preferred Contact: {customer_info.get('preferred_contact', 'Email')}

Current Issue: {current_issue}

Recent Interaction History:
"""
        
        for interaction in conversation_history[-3:]:  # Last 3 interactions
            date = interaction.get('date', 'Unknown date')
            type_interaction = interaction.get('type', 'Unknown')
            summary = interaction.get('summary', 'No summary')
            context += f"- {date}: {type_interaction} - {summary}\n"
        
        context += "\nBased on this context, provide personalized and informed assistance."
        
        return context
    
    @staticmethod
    def get_sentiment_context(sentiment_score: float, sentiment_label: str) -> str:
        """Generate sentiment-aware context"""
        
        if sentiment_score <= -0.5:
            return """The customer appears frustrated or upset. Approach with extra empathy, acknowledge their feelings, and focus on quick resolution. Use phrases like "I understand your frustration" and "Let me make this right for you."""
        
        elif sentiment_score <= -0.2:
            return """The customer seems slightly dissatisfied or concerned. Be patient, listen carefully, and provide thorough explanations. Show that you take their concerns seriously."""
        
        elif sentiment_score >= 0.5:
            return """The customer appears happy or satisfied. Maintain this positive momentum, be friendly and engaging, and look for opportunities to enhance their experience further."""
        
        else:
            return """The customer has a neutral tone. Be professional, helpful, and work to build positive rapport through excellent service."""


class PromptManager:
    """Manages prompt templates and generation"""
    
    def __init__(self):
        self.system_prompts = SystemPrompts()
        self.conversation_templates = ConversationTemplates()
        self.context_prompts = ContextPrompts()
    
    def get_system_prompt(self, personality: AgentPersonality) -> str:
        """Get system prompt for agent personality"""
        prompt_map = {
            AgentPersonality.FRIENDLY_ASSISTANT: self.system_prompts.FRIENDLY_ASSISTANT,
            AgentPersonality.TECHNICAL_EXPERT: self.system_prompts.TECHNICAL_EXPERT,
            AgentPersonality.SALES_REPRESENTATIVE: self.system_prompts.SALES_REPRESENTATIVE,
            AgentPersonality.BILLING_SPECIALIST: self.system_prompts.BILLING_SPECIALIST,
            AgentPersonality.SUPERVISOR: self.system_prompts.SUPERVISOR,
            AgentPersonality.ESCALATION_HANDLER: self.system_prompts.ESCALATION_HANDLER
        }
        
        return prompt_map.get(personality, self.system_prompts.FRIENDLY_ASSISTANT)
    
    def build_complete_prompt(self, personality: AgentPersonality, 
                            customer_info: Dict, conversation_history: List[Dict],
                            current_issue: str, sentiment_score: float = 0.0,
                            sentiment_label: str = "neutral") -> str:
        """Build complete prompt with system prompt, context, and sentiment awareness"""
        
        system_prompt = self.get_system_prompt(personality)
        context_prompt = self.context_prompts.get_context_prompt(
            customer_info, conversation_history, current_issue
        )
        sentiment_context = self.context_prompts.get_sentiment_context(
            sentiment_score, sentiment_label
        )
        
        complete_prompt = f"""{system_prompt}

{context_prompt}

{sentiment_context}

Current timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}

Respond professionally and helpfully to address the customer's needs."""
        
        return complete_prompt
    
    def get_template(self, template_name: str) -> Optional[PromptTemplate]:
        """Get a specific conversation template"""
        template_map = {
            'greeting': self.conversation_templates.GREETING_TEMPLATE,
            'product_inquiry': self.conversation_templates.PRODUCT_INQUIRY_TEMPLATE,
            'order_status': self.conversation_templates.ORDER_STATUS_TEMPLATE,
            'technical_support': self.conversation_templates.TECHNICAL_SUPPORT_TEMPLATE,
            'refund_request': self.conversation_templates.REFUND_REQUEST_TEMPLATE,
            'escalation': self.conversation_templates.ESCALATION_TEMPLATE,
            'closing': self.conversation_templates.CLOSING_TEMPLATE
        }
        
        return template_map.get(template_name)


# Singleton instance
_prompt_manager = None


def get_prompt_manager() -> PromptManager:
    """Get singleton prompt manager"""
    global _prompt_manager
    if _prompt_manager is None:
        _prompt_manager = PromptManager()
    return _prompt_manager
