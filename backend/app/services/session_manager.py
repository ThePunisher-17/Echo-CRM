"""
Session Manager
Handles user sessions, conversation contexts, and state management using Redis
"""

import json
import uuid
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, List, Any
from app.services.redis_client import get_redis_client
from app.config import get_config

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages user sessions and conversation contexts"""
    
    def __init__(self, redis_client=None):
        self.redis = redis_client or get_redis_client()
        self.config = get_config()
        
        # Session key prefixes
        self.SESSION_PREFIX = "session:"
        self.CONVERSATION_PREFIX = "conversation:"
        self.CHAT_PREFIX = "chat:"
        self.CALL_PREFIX = "call:"
        self.AGENT_PREFIX = "agent:"
        self.CUSTOMER_PREFIX = "customer:"
        
        # Default expiration times
        self.SESSION_TIMEOUT = self.config.CHAT_SESSION_TIMEOUT  # 1 hour
        self.CONVERSATION_TIMEOUT = 7200  # 2 hours
        self.AGENT_STATUS_TIMEOUT = 300   # 5 minutes
    
    def generate_session_id(self) -> str:
        """Generate unique session ID"""
        return str(uuid.uuid4())
    
    async def create_session(self, customer_id: str, conversation_id: str, metadata: Dict = None) -> str:
        """Create a session for agent orchestrator"""
        return self.create_user_session(customer_id, "customer", metadata)
    
    async def cleanup_session(self, session_id: str) -> bool:
        """Cleanup session for agent orchestrator"""
        return self.end_session(session_id)
    
    # User Session Management
    def create_user_session(self, user_id: str, user_type: str = "customer", 
                          metadata: Optional[Dict] = None) -> str:
        """Create a new user session"""
        session_id = self.generate_session_id()
        
        session_data = {
            'session_id': session_id,
            'user_id': user_id,
            'user_type': user_type,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'last_activity': datetime.now(timezone.utc).isoformat(),
            'is_active': True,
            'metadata': metadata or {}
        }
        
        session_key = f"{self.SESSION_PREFIX}{session_id}"
        user_sessions_key = f"{user_type}:{user_id}:sessions"
        
        try:
            # Store session data
            self.redis.set(session_key, session_data, expire=self.SESSION_TIMEOUT)
            
            # Add to user's session list
            self.redis.sadd(user_sessions_key, session_id)
            
            logger.info(f"Created session {session_id} for {user_type} {user_id}")
            return session_id
            
        except Exception as e:
            logger.error(f"Error creating session: {e}")
            return None
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """Get session data"""
        try:
            session_key = f"{self.SESSION_PREFIX}{session_id}"
            return self.redis.get(session_key)
        except Exception as e:
            logger.error(f"Error getting session {session_id}: {e}")
            return None
    
    def update_session(self, session_id: str, data: Dict) -> bool:
        """Update session data"""
        try:
            session_key = f"{self.SESSION_PREFIX}{session_id}"
            session = self.get_session(session_id)
            
            if not session:
                return False
            
            # Update data and last activity
            session.update(data)
            session['last_activity'] = datetime.now(timezone.utc).isoformat()
            
            # Extend expiration
            self.redis.set(session_key, session, expire=self.SESSION_TIMEOUT)
            return True
            
        except Exception as e:
            logger.error(f"Error updating session {session_id}: {e}")
            return False
    
    def end_session(self, session_id: str) -> bool:
        """End user session"""
        try:
            session_key = f"{self.SESSION_PREFIX}{session_id}"
            session = self.get_session(session_id)
            
            if session:
                # Mark as inactive
                session['is_active'] = False
                session['ended_at'] = datetime.now(timezone.utc).isoformat()
                
                # Store with shorter expiration for history
                self.redis.set(session_key, session, expire=3600)  # 1 hour
                
                # Remove from active sessions
                user_sessions_key = f"{session['user_type']}:{session['user_id']}:sessions"
                self.redis.srem(user_sessions_key, session_id)
                
                logger.info(f"Ended session {session_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error ending session {session_id}: {e}")
            return False
    
    # Conversation Context Management
    def create_conversation(self, session_id: str, conversation_type: str = "chat",
                          participant_ids: List[str] = None) -> str:
        """Create a new conversation context"""
        conversation_id = self.generate_session_id()
        
        conversation_data = {
            'conversation_id': conversation_id,
            'session_id': session_id,
            'type': conversation_type,
            'participant_ids': participant_ids or [],
            'created_at': datetime.now(timezone.utc).isoformat(),
            'last_activity': datetime.now(timezone.utc).isoformat(),
            'messages': [],
            'context': {},
            'status': 'active'
        }
        
        try:
            conversation_key = f"{self.CONVERSATION_PREFIX}{conversation_id}"
            self.redis.set(conversation_key, conversation_data, expire=self.CONVERSATION_TIMEOUT)
            
            # Link to session
            if session_id:
                self.update_session(session_id, {'conversation_id': conversation_id})
            
            logger.info(f"Created conversation {conversation_id} for session {session_id}")
            return conversation_id
            
        except Exception as e:
            logger.error(f"Error creating conversation: {e}")
            return None
    
    def get_conversation(self, conversation_id: str) -> Optional[Dict]:
        """Get conversation data"""
        try:
            conversation_key = f"{self.CONVERSATION_PREFIX}{conversation_id}"
            return self.redis.get(conversation_key)
        except Exception as e:
            logger.error(f"Error getting conversation {conversation_id}: {e}")
            return None
    
    def add_message_to_conversation(self, conversation_id: str, message: Dict) -> bool:
        """Add message to conversation"""
        try:
            conversation = self.get_conversation(conversation_id)
            if not conversation:
                return False
            
            # Add timestamp if not present
            if 'timestamp' not in message:
                message['timestamp'] = datetime.now(timezone.utc).isoformat()
            
            # Add to messages
            conversation['messages'].append(message)
            conversation['last_activity'] = datetime.now(timezone.utc).isoformat()
            
            # Limit message history
            max_messages = self.config.MAX_CHAT_HISTORY
            if len(conversation['messages']) > max_messages:
                conversation['messages'] = conversation['messages'][-max_messages:]
            
            # Update conversation
            conversation_key = f"{self.CONVERSATION_PREFIX}{conversation_id}"
            self.redis.set(conversation_key, conversation, expire=self.CONVERSATION_TIMEOUT)
            
            return True
            
        except Exception as e:
            logger.error(f"Error adding message to conversation {conversation_id}: {e}")
            return False
    
    def update_conversation_context(self, conversation_id: str, context: Dict) -> bool:
        """Update conversation context"""
        try:
            conversation = self.get_conversation(conversation_id)
            if not conversation:
                return False
            
            conversation['context'].update(context)
            conversation['last_activity'] = datetime.now(timezone.utc).isoformat()
            
            conversation_key = f"{self.CONVERSATION_PREFIX}{conversation_id}"
            self.redis.set(conversation_key, conversation, expire=self.CONVERSATION_TIMEOUT)
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating conversation context {conversation_id}: {e}")
            return False
    
    def end_conversation(self, conversation_id: str) -> bool:
        """End conversation"""
        try:
            conversation = self.get_conversation(conversation_id)
            if not conversation:
                return False
            
            conversation['status'] = 'ended'
            conversation['ended_at'] = datetime.now(timezone.utc).isoformat()
            
            conversation_key = f"{self.CONVERSATION_PREFIX}{conversation_id}"
            self.redis.set(conversation_key, conversation, expire=3600)  # Keep for 1 hour
            
            logger.info(f"Ended conversation {conversation_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error ending conversation {conversation_id}: {e}")
            return False
    
    # Chat Session Management
    def create_chat_session(self, customer_id: str, agent_id: Optional[str] = None) -> str:
        """Create a new chat session"""
        chat_id = self.generate_session_id()
        
        chat_data = {
            'chat_id': chat_id,
            'customer_id': customer_id,
            'agent_id': agent_id,
            'status': 'active',
            'created_at': datetime.now(timezone.utc).isoformat(),
            'last_activity': datetime.now(timezone.utc).isoformat(),
            'messages': [],
            'metadata': {}
        }
        
        try:
            chat_key = f"{self.CHAT_PREFIX}{chat_id}"
            self.redis.set(chat_key, chat_data, expire=self.SESSION_TIMEOUT)
            
            # Add to customer's active chats
            customer_chats_key = f"{self.CUSTOMER_PREFIX}{customer_id}:active_chats"
            self.redis.sadd(customer_chats_key, chat_id)
            
            # Add to agent's active chats if assigned
            if agent_id:
                agent_chats_key = f"{self.AGENT_PREFIX}{agent_id}:active_chats"
                self.redis.sadd(agent_chats_key, chat_id)
            
            logger.info(f"Created chat session {chat_id} for customer {customer_id}")
            return chat_id
            
        except Exception as e:
            logger.error(f"Error creating chat session: {e}")
            return None
    
    def get_chat_session(self, chat_id: str) -> Optional[Dict]:
        """Get chat session data"""
        try:
            chat_key = f"{self.CHAT_PREFIX}{chat_id}"
            return self.redis.get(chat_key)
        except Exception as e:
            logger.error(f"Error getting chat session {chat_id}: {e}")
            return None
    
    def add_chat_message(self, chat_id: str, sender_id: str, sender_type: str, 
                        content: str, message_type: str = "text") -> bool:
        """Add message to chat session"""
        message = {
            'id': str(uuid.uuid4()),
            'sender_id': sender_id,
            'sender_type': sender_type,
            'content': content,
            'type': message_type,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'read': False
        }
        
        try:
            chat = self.get_chat_session(chat_id)
            if not chat:
                return False
            
            chat['messages'].append(message)
            chat['last_activity'] = datetime.now(timezone.utc).isoformat()
            
            # Limit message history
            if len(chat['messages']) > self.config.MAX_CHAT_HISTORY:
                chat['messages'] = chat['messages'][-self.config.MAX_CHAT_HISTORY:]
            
            chat_key = f"{self.CHAT_PREFIX}{chat_id}"
            self.redis.set(chat_key, chat, expire=self.SESSION_TIMEOUT)
            
            return True
            
        except Exception as e:
            logger.error(f"Error adding chat message to {chat_id}: {e}")
            return False
    
    # Agent Status Management
    def set_agent_status(self, agent_id: str, status: str, metadata: Dict = None) -> bool:
        """Set agent status"""
        try:
            agent_key = f"{self.AGENT_PREFIX}{agent_id}:status"
            status_data = {
                'agent_id': agent_id,
                'status': status,
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'metadata': metadata or {}
            }
            
            self.redis.set(agent_key, status_data, expire=self.AGENT_STATUS_TIMEOUT)
            
            # Add to status-based sets for quick lookup
            status_set_key = f"agents:status:{status}"
            self.redis.sadd(status_set_key, agent_id)
            
            return True
            
        except Exception as e:
            logger.error(f"Error setting agent {agent_id} status: {e}")
            return False
    
    def get_agent_status(self, agent_id: str) -> Optional[Dict]:
        """Get agent status"""
        try:
            agent_key = f"{self.AGENT_PREFIX}{agent_id}:status"
            return self.redis.get(agent_key)
        except Exception as e:
            logger.error(f"Error getting agent {agent_id} status: {e}")
            return None
    
    def get_available_agents(self) -> List[str]:
        """Get list of available agents"""
        try:
            return list(self.redis.smembers("agents:status:available"))
        except Exception as e:
            logger.error(f"Error getting available agents: {e}")
            return []
    
    # Cleanup and Maintenance
    def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions and conversations"""
        cleaned = 0
        try:
            # This would typically be done by Redis TTL, but we can add custom cleanup logic
            current_time = datetime.now(timezone.utc)
            
            # Add custom cleanup logic here if needed
            logger.info(f"Cleanup completed, removed {cleaned} expired sessions")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
        
        return cleaned
    
    def get_session_stats(self) -> Dict:
        """Get session statistics"""
        try:
            stats = {
                'active_sessions': 0,
                'active_conversations': 0,
                'active_chats': 0,
                'available_agents': len(self.get_available_agents()),
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
            # Count active sessions by scanning Redis keys
            # Note: In production, we'd maintain counters instead of scanning
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting session stats: {e}")
            return {}


# Singleton instance
_session_manager = None


def get_session_manager(redis_client=None) -> SessionManager:
    """Get singleton session manager"""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager(redis_client)
    return _session_manager
