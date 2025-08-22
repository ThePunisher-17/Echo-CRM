"""
Redis Channel Definitions
Defines standardized channels for real-time communication
"""

from enum import Enum
from typing import Dict, Any
from datetime import datetime, timezone
from app.services.redis_client import get_redis_pubsub


class ChannelType(Enum):
    """Channel type enumeration"""
    CHAT = "chat"
    CALL = "call"
    AGENT = "agent"
    SYSTEM = "system"
    TICKET = "ticket"
    ANALYTICS = "analytics"


class ChatChannels:
    """Chat-related channels"""
    
    # Chat message channels
    CHAT_MESSAGE = "chat:message"
    CHAT_TYPING = "chat:typing"
    CHAT_STATUS = "chat:status"
    CHAT_JOIN = "chat:join"
    CHAT_LEAVE = "chat:leave"
    
    # Agent assignment
    CHAT_AGENT_ASSIGNED = "chat:agent:assigned"
    CHAT_AGENT_TRANSFERRED = "chat:agent:transferred"
    
    @classmethod
    def get_chat_room_channel(cls, chat_id: str) -> str:
        """Get chat room specific channel"""
        return f"chat:room:{chat_id}"
    
    @classmethod
    def get_customer_chat_channel(cls, customer_id: str) -> str:
        """Get customer specific chat channel"""
        return f"chat:customer:{customer_id}"
    
    @classmethod
    def get_agent_chat_channel(cls, agent_id: str) -> str:
        """Get agent specific chat channel"""
        return f"chat:agent:{agent_id}"


class CallChannels:
    """Call-related channels"""
    
    # Call status updates
    CALL_INITIATED = "call:initiated"
    CALL_ANSWERED = "call:answered"
    CALL_ENDED = "call:ended"
    CALL_TRANSFERRED = "call:transferred"
    
    # Call quality and monitoring
    CALL_QUALITY_UPDATE = "call:quality:update"
    CALL_RECORDING_READY = "call:recording:ready"
    CALL_TRANSCRIPTION_READY = "call:transcription:ready"
    
    @classmethod
    def get_call_channel(cls, call_id: str) -> str:
        """Get call specific channel"""
        return f"call:{call_id}"
    
    @classmethod
    def get_agent_call_channel(cls, agent_id: str) -> str:
        """Get agent specific call channel"""
        return f"call:agent:{agent_id}"


class AgentChannels:
    """Agent-related channels"""
    
    # Agent status
    AGENT_STATUS_CHANGE = "agent:status:change"
    AGENT_AVAILABLE = "agent:available"
    AGENT_BUSY = "agent:busy"
    AGENT_OFFLINE = "agent:offline"
    
    # Agent assignments
    AGENT_TICKET_ASSIGNED = "agent:ticket:assigned"
    AGENT_CHAT_ASSIGNED = "agent:chat:assigned"
    AGENT_CALL_ASSIGNED = "agent:call:assigned"
    
    # Agent notifications
    AGENT_NOTIFICATION = "agent:notification"
    AGENT_ESCALATION = "agent:escalation"
    
    @classmethod
    def get_agent_channel(cls, agent_id: str) -> str:
        """Get agent specific channel"""
        return f"agent:{agent_id}"
    
    @classmethod
    def get_team_channel(cls, team_name: str) -> str:
        """Get team specific channel"""
        return f"agent:team:{team_name}"


class SystemChannels:
    """System-related channels"""
    
    # System events
    SYSTEM_STARTUP = "system:startup"
    SYSTEM_SHUTDOWN = "system:shutdown"
    SYSTEM_ERROR = "system:error"
    SYSTEM_ALERT = "system:alert"
    
    # Performance monitoring
    SYSTEM_PERFORMANCE = "system:performance"
    SYSTEM_HEALTH = "system:health"
    
    # Configuration updates
    SYSTEM_CONFIG_UPDATE = "system:config:update"
    SYSTEM_MODEL_UPDATE = "system:model:update"


class TicketChannels:
    """Ticket-related channels"""
    
    # Ticket lifecycle
    TICKET_CREATED = "ticket:created"
    TICKET_UPDATED = "ticket:updated"
    TICKET_ASSIGNED = "ticket:assigned"
    TICKET_RESOLVED = "ticket:resolved"
    TICKET_CLOSED = "ticket:closed"
    
    # Ticket escalation
    TICKET_ESCALATED = "ticket:escalated"
    TICKET_OVERDUE = "ticket:overdue"
    
    # Customer feedback
    TICKET_RATING = "ticket:rating"
    TICKET_FEEDBACK = "ticket:feedback"
    
    @classmethod
    def get_ticket_channel(cls, ticket_id: str) -> str:
        """Get ticket specific channel"""
        return f"ticket:{ticket_id}"
    
    @classmethod
    def get_customer_ticket_channel(cls, customer_id: str) -> str:
        """Get customer specific ticket channel"""
        return f"ticket:customer:{customer_id}"


class AnalyticsChannels:
    """Analytics-related channels"""
    
    # Real-time metrics
    ANALYTICS_METRICS_UPDATE = "analytics:metrics:update"
    ANALYTICS_KPI_UPDATE = "analytics:kpi:update"
    
    # Customer insights
    ANALYTICS_CUSTOMER_SENTIMENT = "analytics:customer:sentiment"
    ANALYTICS_CUSTOMER_SATISFACTION = "analytics:customer:satisfaction"
    
    # Agent performance
    ANALYTICS_AGENT_PERFORMANCE = "analytics:agent:performance"
    ANALYTICS_QUEUE_STATUS = "analytics:queue:status"


class ChannelManager:
    """Manages channel subscriptions and publications"""
    
    def __init__(self, redis_client=None):
        self.pubsub = get_redis_pubsub()
        self._active_subscriptions = set()
    
    def publish_chat_message(self, chat_id: str, sender_id: str, sender_type: str, 
                           message: str, timestamp: str = None) -> bool:
        """Publish chat message"""
        if not timestamp:
            timestamp = datetime.now(timezone.utc).isoformat()
        
        data = {
            'chat_id': chat_id,
            'sender_id': sender_id,
            'sender_type': sender_type,
            'message': message,
            'timestamp': timestamp
        }
        
        # Publish to multiple channels
        channels = [
            ChatChannels.CHAT_MESSAGE,
            ChatChannels.get_chat_room_channel(chat_id)
        ]
        
        success = True
        for channel in channels:
            if not self.pubsub.publish(channel, data):
                success = False
        
        return success
    
    async def publish_chat_event(self, event_data: Dict) -> bool:
        """Publish generic chat event"""
        event_data['timestamp'] = datetime.now(timezone.utc).isoformat()
        
        event_type = event_data.get('event_type', 'unknown')
        
        # Determine channels based on event type
        channels = [ChatChannels.CHAT_STATUS]
        
        if event_type == 'conversation_started':
            channels.extend([
                ChatChannels.get_chat_room_channel(event_data['conversation_id']),
                ChatChannels.get_agent_chat_channel(event_data['agent_id'])
            ])
        elif event_type == 'conversation_escalated':
            channels.extend([
                ChatChannels.get_chat_room_channel(event_data['conversation_id']),
                ChatChannels.get_agent_chat_channel(event_data['from_agent']),
                ChatChannels.get_agent_chat_channel(event_data['to_agent'])
            ])
        elif event_type == 'conversation_closed':
            channels.extend([
                ChatChannels.get_chat_room_channel(event_data['conversation_id']),
                ChatChannels.get_agent_chat_channel(event_data['agent_id'])
            ])
        
        success = True
        for channel in channels:
            if not self.pubsub.publish(channel, event_data):
                success = False
        
        return success
    
    def publish_agent_status_change(self, agent_id: str, old_status: str,
                                  new_status: str, metadata: Dict = None) -> bool:
        """Publish agent status change"""
        data = {
            'agent_id': agent_id,
            'old_status': old_status,
            'new_status': new_status,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'metadata': metadata or {}
        }
        
        # Publish to multiple channels
        channels = [
            AgentChannels.AGENT_STATUS_CHANGE,
            AgentChannels.get_agent_channel(agent_id),
            f"agent:status:{new_status}"
        ]
        
        success = True
        for channel in channels:
            if not self.pubsub.publish(channel, data):
                success = False
        
        return success
    
    def publish_call_status(self, call_id: str, status: str, agent_id: str = None,
                           customer_id: str = None, metadata: Dict = None) -> bool:
        """Publish call status update"""
        data = {
            'call_id': call_id,
            'status': status,
            'agent_id': agent_id,
            'customer_id': customer_id,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'metadata': metadata or {}
        }
        
        channels = [CallChannels.get_call_channel(call_id)]
        
        # Add status-specific channels
        if status == 'initiated':
            channels.append(CallChannels.CALL_INITIATED)
        elif status == 'answered':
            channels.append(CallChannels.CALL_ANSWERED)
        elif status == 'ended':
            channels.append(CallChannels.CALL_ENDED)
        
        # Add agent-specific channel if agent involved
        if agent_id:
            channels.append(CallChannels.get_agent_call_channel(agent_id))
        
        success = True
        for channel in channels:
            if not self.pubsub.publish(channel, data):
                success = False
        
        return success
    
    def publish_ticket_update(self, ticket_id: str, action: str, customer_id: str = None,
                            agent_id: str = None, data: Dict = None) -> bool:
        """Publish ticket update"""
        event_data = {
            'ticket_id': ticket_id,
            'action': action,
            'customer_id': customer_id,
            'agent_id': agent_id,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'data': data or {}
        }
        
        channels = [TicketChannels.get_ticket_channel(ticket_id)]
        
        # Add action-specific channels
        if action == 'created':
            channels.append(TicketChannels.TICKET_CREATED)
        elif action == 'updated':
            channels.append(TicketChannels.TICKET_UPDATED)
        elif action == 'assigned':
            channels.append(TicketChannels.TICKET_ASSIGNED)
        elif action == 'resolved':
            channels.append(TicketChannels.TICKET_RESOLVED)
        elif action == 'closed':
            channels.append(TicketChannels.TICKET_CLOSED)
        
        # Add customer-specific channel
        if customer_id:
            channels.append(TicketChannels.get_customer_ticket_channel(customer_id))
        
        success = True
        for channel in channels:
            if not self.pubsub.publish(channel, event_data):
                success = False
        
        return success
    
    def publish_system_alert(self, level: str, message: str, component: str = None,
                           metadata: Dict = None) -> bool:
        """Publish system alert"""
        data = {
            'level': level,
            'message': message,
            'component': component,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'metadata': metadata or {}
        }
        
        return self.pubsub.publish(SystemChannels.SYSTEM_ALERT, data)
    
    def publish_analytics_update(self, metric_type: str, metrics: Dict) -> bool:
        """Publish analytics update"""
        data = {
            'metric_type': metric_type,
            'metrics': metrics,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        
        channels = [AnalyticsChannels.ANALYTICS_METRICS_UPDATE]
        
        if metric_type == 'kpi':
            channels.append(AnalyticsChannels.ANALYTICS_KPI_UPDATE)
        elif metric_type == 'agent_performance':
            channels.append(AnalyticsChannels.ANALYTICS_AGENT_PERFORMANCE)
        elif metric_type == 'queue_status':
            channels.append(AnalyticsChannels.ANALYTICS_QUEUE_STATUS)
        
        success = True
        for channel in channels:
            if not self.pubsub.publish(channel, data):
                success = False
        
        return success
    
    def subscribe_to_channel(self, channel: str) -> bool:
        """Subscribe to a channel"""
        try:
            if channel not in self._active_subscriptions:
                self.pubsub.subscribe(channel)
                self._active_subscriptions.add(channel)
                return True
            return True
        except Exception:
            return False
    
    def unsubscribe_from_channel(self, channel: str) -> bool:
        """Unsubscribe from a channel"""
        try:
            if channel in self._active_subscriptions:
                self.pubsub.unsubscribe(channel)
                self._active_subscriptions.remove(channel)
                return True
            return True
        except Exception:
            return False
    
    def get_active_subscriptions(self) -> set:
        """Get list of active subscriptions"""
        return self._active_subscriptions.copy()


# Singleton instance
_channel_manager = None


def get_channel_manager() -> ChannelManager:
    """Get singleton channel manager"""
    global _channel_manager
    if _channel_manager is None:
        _channel_manager = ChannelManager()
    return _channel_manager


# Channel registry for easy access
CHANNELS = {
    'chat': ChatChannels,
    'call': CallChannels,
    'agent': AgentChannels,
    'system': SystemChannels,
    'ticket': TicketChannels,
    'analytics': AnalyticsChannels
}
