"""
AI Agent Orchestration System
Manages multi-agent conversations, task delegation, and agent collaboration
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
from dataclasses import dataclass, asdict
import uuid

from .ollama_client import OllamaClient
from .prompt_templates import PromptManager, AgentPersonality
from .redis_client import RedisClient
from .session_manager import SessionManager
from .message_queue import MessageQueue
from .redis_channels import ChannelManager
# from ..database.models import Customer, Agent, Interaction, Ticket

logger = logging.getLogger(__name__)


class TaskPriority(Enum):
    """Task priority levels"""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4
    CRITICAL = 5


class AgentStatus(Enum):
    """Agent status types"""
    AVAILABLE = "available"
    BUSY = "busy"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"


class ConversationState(Enum):
    """Conversation state types"""
    ACTIVE = "active"
    WAITING = "waiting"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"


@dataclass
class AgentInfo:
    """Agent information"""
    agent_id: str
    personality: AgentPersonality
    name: str
    status: AgentStatus
    current_load: int
    max_concurrent: int
    specialties: List[str]
    performance_metrics: Dict[str, Any]
    last_active: datetime


@dataclass
class ConversationContext:
    """Conversation context information"""
    conversation_id: str
    customer_id: str
    session_id: str
    state: ConversationState
    current_agent_id: str
    issue_type: str
    priority: TaskPriority
    sentiment_score: float
    sentiment_label: str
    created_at: datetime
    last_activity: datetime
    escalation_level: int
    metadata: Dict[str, Any]


@dataclass
class TaskRequest:
    """Task request for agent processing"""
    task_id: str
    conversation_id: str
    agent_id: str
    task_type: str
    content: str
    context: Dict[str, Any]
    priority: TaskPriority
    created_at: datetime
    timeout: int  # seconds


class AgentOrchestrator:
    """Orchestrates multiple AI agents for customer service"""
    
    def __init__(self, ollama_client: OllamaClient, redis_client: RedisClient,
                 session_manager: SessionManager, message_queue: MessageQueue):
        self.ollama_client = ollama_client
        self.redis_client = redis_client
        self.session_manager = session_manager
        self.message_queue = message_queue
        self.prompt_manager = PromptManager()
        self.channel_manager = ChannelManager(redis_client)
        
        # Agent configuration
        self.agents: Dict[str, AgentInfo] = {}
        self.active_conversations: Dict[str, ConversationContext] = {}
        self.agent_assignments: Dict[str, List[str]] = {}  # agent_id -> conversation_ids
        
        # Performance tracking
        self.performance_metrics = {
            'total_conversations': 0,
            'successful_resolutions': 0,
            'escalations': 0,
            'average_response_time': 0.0,
            'customer_satisfaction': 0.0
        }
        
        self._initialize_agents()
        self._start_background_tasks()
    
    def _initialize_agents(self):
        """Initialize default agents"""
        default_agents = [
            {
                'agent_id': 'echo-assistant',
                'personality': AgentPersonality.FRIENDLY_ASSISTANT,
                'name': 'Echo',
                'max_concurrent': 5,
                'specialties': ['general_support', 'product_info', 'order_status']
            },
            {
                'agent_id': 'tech-expert',
                'personality': AgentPersonality.TECHNICAL_EXPERT,
                'name': 'TechBot',
                'max_concurrent': 3,
                'specialties': ['technical_support', 'troubleshooting', 'device_setup']
            },
            {
                'agent_id': 'sales-rep',
                'personality': AgentPersonality.SALES_REPRESENTATIVE,
                'name': 'SalesBot',
                'max_concurrent': 4,
                'specialties': ['sales', 'product_recommendations', 'upselling']
            },
            {
                'agent_id': 'billing-specialist',
                'personality': AgentPersonality.BILLING_SPECIALIST,
                'name': 'BillBot',
                'max_concurrent': 3,
                'specialties': ['billing', 'refunds', 'payment_issues']
            },
            {
                'agent_id': 'supervisor',
                'personality': AgentPersonality.SUPERVISOR,
                'name': 'SupervisorBot',
                'max_concurrent': 2,
                'specialties': ['escalations', 'complex_issues', 'complaints']
            }
        ]
        
        for agent_config in default_agents:
            agent_info = AgentInfo(
                agent_id=agent_config['agent_id'],
                personality=agent_config['personality'],
                name=agent_config['name'],
                status=AgentStatus.AVAILABLE,
                current_load=0,
                max_concurrent=agent_config['max_concurrent'],
                specialties=agent_config['specialties'],
                performance_metrics={
                    'conversations_handled': 0,
                    'average_response_time': 0.0,
                    'resolution_rate': 0.0,
                    'customer_satisfaction': 0.0
                },
                last_active=datetime.now()
            )
            
            self.agents[agent_info.agent_id] = agent_info
            self.agent_assignments[agent_info.agent_id] = []
            
            logger.info(f"Initialized agent: {agent_info.name} ({agent_info.agent_id})")
    
    def _start_background_tasks(self):
        """Start background tasks"""
        # Skip background tasks during initialization
        # These will be started when needed by the application
        pass
    
    async def start_conversation(self, customer_id: str, issue_type: str,
                               initial_message: str, priority: TaskPriority = TaskPriority.NORMAL,
                               preferred_agent: Optional[str] = None) -> str:
        """Start a new conversation with appropriate agent"""
        
        conversation_id = str(uuid.uuid4())
        session_id = await self.session_manager.create_session(
            customer_id, conversation_id, {"issue_type": issue_type}
        )
        
        # Analyze initial message for sentiment and complexity
        sentiment_score, sentiment_label = await self._analyze_sentiment(initial_message)
        
        # Select appropriate agent
        agent_id = await self._select_agent(
            issue_type, priority, sentiment_score, preferred_agent
        )
        
        # Create conversation context
        context = ConversationContext(
            conversation_id=conversation_id,
            customer_id=customer_id,
            session_id=session_id,
            state=ConversationState.ACTIVE,
            current_agent_id=agent_id,
            issue_type=issue_type,
            priority=priority,
            sentiment_score=sentiment_score,
            sentiment_label=sentiment_label,
            created_at=datetime.now(),
            last_activity=datetime.now(),
            escalation_level=0,
            metadata={}
        )
        
        self.active_conversations[conversation_id] = context
        self.agent_assignments[agent_id].append(conversation_id)
        self.agents[agent_id].current_load += 1
        
        # Generate initial response
        response = await self._process_message(
            conversation_id, initial_message, is_initial=True
        )
        
        # Publish conversation started event
        await self.channel_manager.publish_chat_event({
            'event_type': 'conversation_started',
            'conversation_id': conversation_id,
            'customer_id': customer_id,
            'agent_id': agent_id,
            'issue_type': issue_type,
            'priority': priority.value
        })
        
        logger.info(f"Started conversation {conversation_id} with agent {agent_id}")
        return conversation_id
    
    async def process_message(self, conversation_id: str, message: str) -> str:
        """Process customer message in existing conversation"""
        return await self._process_message(conversation_id, message)
    
    async def _process_message(self, conversation_id: str, message: str,
                             is_initial: bool = False) -> str:
        """Internal message processing"""
        
        if conversation_id not in self.active_conversations:
            raise ValueError(f"Conversation {conversation_id} not found")
        
        context = self.active_conversations[conversation_id]
        context.last_activity = datetime.now()
        
        # Update sentiment analysis
        sentiment_score, sentiment_label = await self._analyze_sentiment(message)
        context.sentiment_score = sentiment_score
        context.sentiment_label = sentiment_label
        
        # Check for escalation triggers
        if await self._should_escalate(context, message):
            await self._escalate_conversation(conversation_id, "Automated escalation triggered")
        
        # Get agent and generate response
        agent = self.agents[context.current_agent_id]
        response = await self._generate_agent_response(
            agent, context, message, is_initial
        )
        
        # Store interaction
        await self._store_interaction(context, message, response)
        
        # Update metrics
        self._update_conversation_metrics(context)
        
        return response
    
    async def _generate_agent_response(self, agent: AgentInfo, context: ConversationContext,
                                     message: str, is_initial: bool = False) -> str:
        """Generate response from specific agent"""
        
        # Get customer information
        customer_info = await self._get_customer_info(context.customer_id)
        
        # Get conversation history
        conversation_history = await self._get_conversation_history(context.conversation_id)
        
        # Build complete prompt
        complete_prompt = self.prompt_manager.build_complete_prompt(
            personality=agent.personality,
            customer_info=customer_info,
            conversation_history=conversation_history,
            current_issue=context.issue_type,
            sentiment_score=context.sentiment_score,
            sentiment_label=context.sentiment_label
        )
        
        # Generate response using Ollama
        try:
            response = await self.ollama_client.generate_chat_response(
                model="llama3.1:8b",
                messages=[
                    {"role": "system", "content": complete_prompt},
                    {"role": "user", "content": message}
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            # Update agent metrics
            agent.performance_metrics['conversations_handled'] += 1
            agent.last_active = datetime.now()
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating response for agent {agent.agent_id}: {e}")
            return "I apologize, but I'm experiencing technical difficulties. Let me connect you with another agent."
    
    async def _select_agent(self, issue_type: str, priority: TaskPriority,
                          sentiment_score: float, preferred_agent: Optional[str] = None) -> str:
        """Select the best agent for the conversation"""
        
        if preferred_agent and preferred_agent in self.agents:
            agent = self.agents[preferred_agent]
            if agent.status == AgentStatus.AVAILABLE and agent.current_load < agent.max_concurrent:
                return preferred_agent
        
        # Agent selection criteria
        available_agents = [
            (agent_id, agent) for agent_id, agent in self.agents.items()
            if agent.status == AgentStatus.AVAILABLE and agent.current_load < agent.max_concurrent
        ]
        
        if not available_agents:
            # All agents busy, assign to least loaded
            return min(self.agents.keys(), key=lambda aid: self.agents[aid].current_load)
        
        # Score agents based on specialties and performance
        best_agent = None
        best_score = -1
        
        for agent_id, agent in available_agents:
            score = 0
            
            # Specialty match
            if any(specialty in issue_type.lower() for specialty in agent.specialties):
                score += 50
            
            # Load balancing (favor less loaded agents)
            load_factor = (agent.max_concurrent - agent.current_load) / agent.max_concurrent
            score += load_factor * 30
            
            # Performance metrics
            score += agent.performance_metrics.get('resolution_rate', 0.5) * 20
            
            # Priority handling (supervisors for high priority)
            if priority in [TaskPriority.URGENT, TaskPriority.CRITICAL]:
                if agent.personality in [AgentPersonality.SUPERVISOR, AgentPersonality.ESCALATION_HANDLER]:
                    score += 30
            
            # Sentiment handling (supervisors for negative sentiment)
            if sentiment_score < -0.3:
                if agent.personality in [AgentPersonality.SUPERVISOR, AgentPersonality.ESCALATION_HANDLER]:
                    score += 20
            
            if score > best_score:
                best_score = score
                best_agent = agent_id
        
        return best_agent or available_agents[0][0]
    
    async def _should_escalate(self, context: ConversationContext, message: str) -> bool:
        """Determine if conversation should be escalated"""
        
        escalation_triggers = [
            # Sentiment based
            context.sentiment_score < -0.7,
            
            # Keyword based escalation
            any(keyword in message.lower() for keyword in [
                'manager', 'supervisor', 'complaint', 'unacceptable',
                'lawsuit', 'legal action', 'terrible', 'worst'
            ]),
            
            # Conversation length (too many exchanges without resolution)
            len(await self._get_conversation_history(context.conversation_id)) > 10,
            
            # Priority based
            context.priority == TaskPriority.CRITICAL,
            
            # Multiple escalations
            context.escalation_level >= 2
        ]
        
        return any(escalation_triggers)
    
    async def _escalate_conversation(self, conversation_id: str, reason: str):
        """Escalate conversation to higher-level agent"""
        
        context = self.active_conversations[conversation_id]
        current_agent = self.agents[context.current_agent_id]
        
        # Find escalation target
        escalation_agents = [
            agent_id for agent_id, agent in self.agents.items()
            if agent.personality in [AgentPersonality.SUPERVISOR, AgentPersonality.ESCALATION_HANDLER]
            and agent.status == AgentStatus.AVAILABLE
            and agent.current_load < agent.max_concurrent
        ]
        
        if not escalation_agents:
            logger.warning(f"No escalation agents available for conversation {conversation_id}")
            return
        
        # Select best escalation agent
        new_agent_id = min(escalation_agents, 
                          key=lambda aid: self.agents[aid].current_load)
        
        # Transfer conversation
        self.agent_assignments[context.current_agent_id].remove(conversation_id)
        self.agents[context.current_agent_id].current_load -= 1
        
        context.current_agent_id = new_agent_id
        context.state = ConversationState.ESCALATED
        context.escalation_level += 1
        
        self.agent_assignments[new_agent_id].append(conversation_id)
        self.agents[new_agent_id].current_load += 1
        
        # Publish escalation event
        await self.channel_manager.publish_chat_event({
            'event_type': 'conversation_escalated',
            'conversation_id': conversation_id,
            'from_agent': current_agent.agent_id,
            'to_agent': new_agent_id,
            'reason': reason,
            'escalation_level': context.escalation_level
        })
        
        logger.info(f"Escalated conversation {conversation_id} from {current_agent.name} to {self.agents[new_agent_id].name}")
    
    async def close_conversation(self, conversation_id: str, resolution_summary: str):
        """Close a conversation"""
        
        if conversation_id not in self.active_conversations:
            return
        
        context = self.active_conversations[conversation_id]
        context.state = ConversationState.CLOSED
        
        # Free up agent
        self.agent_assignments[context.current_agent_id].remove(conversation_id)
        self.agents[context.current_agent_id].current_load -= 1
        
        # Update metrics
        self.performance_metrics['total_conversations'] += 1
        if 'resolved' in resolution_summary.lower():
            self.performance_metrics['successful_resolutions'] += 1
        
        # Cleanup
        await self.session_manager.cleanup_session(context.session_id)
        del self.active_conversations[conversation_id]
        
        # Publish conversation closed event
        await self.channel_manager.publish_chat_event({
            'event_type': 'conversation_closed',
            'conversation_id': conversation_id,
            'agent_id': context.current_agent_id,
            'resolution_summary': resolution_summary,
            'duration_minutes': (datetime.now() - context.created_at).total_seconds() / 60
        })
        
        logger.info(f"Closed conversation {conversation_id}")
    
    async def _analyze_sentiment(self, text: str) -> Tuple[float, str]:
        """Analyze sentiment of text (placeholder implementation)"""
        # This would integrate with a sentiment analysis model
        # For now, simple keyword-based analysis
        
        positive_keywords = ['happy', 'satisfied', 'great', 'excellent', 'love', 'perfect']
        negative_keywords = ['angry', 'frustrated', 'terrible', 'awful', 'hate', 'worst', 'unacceptable']
        
        text_lower = text.lower()
        positive_count = sum(1 for word in positive_keywords if word in text_lower)
        negative_count = sum(1 for word in negative_keywords if word in text_lower)
        
        if negative_count > positive_count:
            score = -0.6 if negative_count > 2 else -0.3
            label = "negative"
        elif positive_count > negative_count:
            score = 0.6 if positive_count > 2 else 0.3
            label = "positive"
        else:
            score = 0.0
            label = "neutral"
        
        return score, label
    
    async def _get_customer_info(self, customer_id: str) -> Dict:
        """Get customer information"""
        # This would query the database
        return {
            'name': 'Valued Customer',
            'customer_since': '2023-01-01',
            'total_orders': 5,
            'status': 'Premium',
            'preferred_contact': 'Chat'
        }
    
    async def _get_conversation_history(self, conversation_id: str) -> List[Dict]:
        """Get conversation history"""
        # This would query the database for interaction history
        return []
    
    async def _store_interaction(self, context: ConversationContext, 
                               customer_message: str, agent_response: str):
        """Store interaction in database"""
        # This would create Interaction records in the database
        pass
    
    def _update_conversation_metrics(self, context: ConversationContext):
        """Update conversation metrics"""
        agent = self.agents[context.current_agent_id]
        # Update agent-specific metrics
        # This would involve more complex calculations in a real implementation
        pass
    
    async def _monitor_conversations(self):
        """Background task to monitor conversation health"""
        while True:
            try:
                now = datetime.now()
                stale_threshold = timedelta(minutes=30)
                
                for conv_id, context in list(self.active_conversations.items()):
                    if now - context.last_activity > stale_threshold:
                        await self.close_conversation(
                            conv_id, "Conversation closed due to inactivity"
                        )
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in conversation monitor: {e}")
                await asyncio.sleep(60)
    
    async def _update_agent_metrics(self):
        """Background task to update agent performance metrics"""
        while True:
            try:
                # Update agent performance metrics
                for agent_id, agent in self.agents.items():
                    # Store metrics in Redis for persistence
                    await self.redis_client.set(
                        f"agent_metrics:{agent_id}",
                        json.dumps(agent.performance_metrics),
                        expire=86400  # 24 hours
                    )
                
                await asyncio.sleep(300)  # Update every 5 minutes
                
            except Exception as e:
                logger.error(f"Error updating agent metrics: {e}")
                await asyncio.sleep(300)
    
    async def _cleanup_stale_conversations(self):
        """Background task to cleanup stale conversations"""
        while True:
            try:
                await asyncio.sleep(3600)  # Run every hour
                # Cleanup logic would go here
                
            except Exception as e:
                logger.error(f"Error in cleanup task: {e}")
                await asyncio.sleep(3600)
    
    def get_agent_status(self) -> Dict[str, Dict]:
        """Get status of all agents"""
        return {
            agent_id: {
                'name': agent.name,
                'personality': agent.personality.value,
                'status': agent.status.value,
                'current_load': agent.current_load,
                'max_concurrent': agent.max_concurrent,
                'utilization': agent.current_load / agent.max_concurrent,
                'specialties': agent.specialties,
                'last_active': agent.last_active.isoformat()
            }
            for agent_id, agent in self.agents.items()
        }
    
    def get_system_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics"""
        active_conversations_count = len(self.active_conversations)
        total_agent_capacity = sum(agent.max_concurrent for agent in self.agents.values())
        total_agent_load = sum(agent.current_load for agent in self.agents.values())
        
        return {
            'active_conversations': active_conversations_count,
            'total_agents': len(self.agents),
            'available_agents': len([a for a in self.agents.values() if a.status == AgentStatus.AVAILABLE]),
            'system_utilization': total_agent_load / total_agent_capacity if total_agent_capacity > 0 else 0,
            'performance_metrics': self.performance_metrics.copy()
        }


# Singleton instance
_orchestrator = None


def get_agent_orchestrator(ollama_client: OllamaClient = None,
                          redis_client: RedisClient = None,
                          session_manager: SessionManager = None,
                          message_queue: MessageQueue = None) -> AgentOrchestrator:
    """Get singleton agent orchestrator"""
    global _orchestrator
    if _orchestrator is None:
        if not all([ollama_client, redis_client, session_manager, message_queue]):
            raise ValueError("All dependencies required for first initialization")
        _orchestrator = AgentOrchestrator(
            ollama_client, redis_client, session_manager, message_queue
        )
    return _orchestrator
