"""
Redis Client Service
Provides Redis connection, pub/sub, and caching functionality
"""

import json
import redis
import logging
from datetime import datetime, timedelta
from typing import Optional, Any, Dict, List
from redis.connection import ConnectionPool
from app.config import get_config

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis client wrapper with connection pooling"""
    
    def __init__(self, config=None):
        if config is None:
            config = get_config()
        
        self.config = config
        self._pool = None
        self._client = None
        self._pubsub = None
        
        self._initialize_connection()
    
    def _initialize_connection(self):
        """Initialize Redis connection pool"""
        try:
            pool_kwargs = {
                'host': self.config.REDIS_HOST,
                'port': self.config.REDIS_PORT,
                'db': self.config.REDIS_DB,
                'decode_responses': True,
                'max_connections': 50,
                'retry_on_timeout': True,
                'socket_keepalive': True,
                'socket_keepalive_options': {},
            }
            
            if self.config.REDIS_PASSWORD:
                pool_kwargs['password'] = self.config.REDIS_PASSWORD
            
            self._pool = ConnectionPool(**pool_kwargs)
            self._client = redis.Redis(connection_pool=self._pool)
            
            # Test connection
            self._client.ping()
            logger.info("✅ Redis connection established successfully")
            
        except redis.ConnectionError as e:
            logger.error(f"❌ Failed to connect to Redis: {e}")
            raise
        except Exception as e:
            logger.error(f"❌ Unexpected Redis error: {e}")
            raise
    
    @property
    def client(self):
        """Get Redis client instance"""
        if not self._client:
            self._initialize_connection()
        return self._client
    
    def ping(self):
        """Test Redis connection"""
        try:
            return self.client.ping()
        except Exception as e:
            logger.error(f"Redis ping failed: {e}")
            return False
    
    def close(self):
        """Close Redis connections"""
        if self._pubsub:
            self._pubsub.close()
        if self._client:
            self._client.close()
    
    # Basic Key-Value Operations
    def set(self, key: str, value: Any, expire: Optional[int] = None) -> bool:
        """Set a key-value pair with optional expiration"""
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            
            result = self.client.set(key, value, ex=expire)
            logger.debug(f"Set key '{key}' with expiration {expire}")
            return result
        except Exception as e:
            logger.error(f"Error setting key '{key}': {e}")
            return False
    
    def get(self, key: str, default=None) -> Any:
        """Get value by key"""
        try:
            value = self.client.get(key)
            if value is None:
                return default
            
            # Try to parse as JSON
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        except Exception as e:
            logger.error(f"Error getting key '{key}': {e}")
            return default
    
    def delete(self, *keys: str) -> int:
        """Delete one or more keys"""
        try:
            return self.client.delete(*keys)
        except Exception as e:
            logger.error(f"Error deleting keys {keys}: {e}")
            return 0
    
    def exists(self, key: str) -> bool:
        """Check if key exists"""
        try:
            return bool(self.client.exists(key))
        except Exception as e:
            logger.error(f"Error checking existence of key '{key}': {e}")
            return False
    
    def expire(self, key: str, seconds: int) -> bool:
        """Set expiration time for a key"""
        try:
            return self.client.expire(key, seconds)
        except Exception as e:
            logger.error(f"Error setting expiration for key '{key}': {e}")
            return False
    
    def keys(self, pattern: str = '*') -> List[str]:
        """Get all keys matching pattern"""
        try:
            return self.client.keys(pattern)
        except Exception as e:
            logger.error(f"Error getting keys with pattern '{pattern}': {e}")
            return []
    
    def info(self, section: Optional[str] = None) -> Dict[str, Any]:
        """Get Redis server information"""
        try:
            return self.client.info(section)
        except Exception as e:
            logger.error(f"Error getting Redis info: {e}")
            return {}
    
    # Hash Operations
    def hset(self, name: str, key: str, value: Any) -> int:
        """Set hash field"""
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            return self.client.hset(name, key, value)
        except Exception as e:
            logger.error(f"Error setting hash field '{key}' in '{name}': {e}")
            return 0
    
    def hget(self, name: str, key: str, default=None) -> Any:
        """Get hash field"""
        try:
            value = self.client.hget(name, key)
            if value is None:
                return default
            
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        except Exception as e:
            logger.error(f"Error getting hash field '{key}' from '{name}': {e}")
            return default
    
    def hgetall(self, name: str) -> Dict[str, Any]:
        """Get all hash fields"""
        try:
            result = self.client.hgetall(name)
            parsed_result = {}
            for key, value in result.items():
                try:
                    parsed_result[key] = json.loads(value)
                except (json.JSONDecodeError, TypeError):
                    parsed_result[key] = value
            return parsed_result
        except Exception as e:
            logger.error(f"Error getting all hash fields from '{name}': {e}")
            return {}
    
    def hdel(self, name: str, *keys: str) -> int:
        """Delete hash fields"""
        try:
            return self.client.hdel(name, *keys)
        except Exception as e:
            logger.error(f"Error deleting hash fields {keys} from '{name}': {e}")
            return 0
    
    # List Operations
    def lpush(self, name: str, *values: Any) -> int:
        """Push values to the left of a list"""
        try:
            serialized_values = []
            for value in values:
                if isinstance(value, (dict, list)):
                    serialized_values.append(json.dumps(value))
                else:
                    serialized_values.append(value)
            return self.client.lpush(name, *serialized_values)
        except Exception as e:
            logger.error(f"Error pushing to list '{name}': {e}")
            return 0
    
    def rpop(self, name: str) -> Any:
        """Pop value from the right of a list"""
        try:
            value = self.client.rpop(name)
            if value is None:
                return None
            
            try:
                return json.loads(value)
            except (json.JSONDecodeError, TypeError):
                return value
        except Exception as e:
            logger.error(f"Error popping from list '{name}': {e}")
            return None
    
    def lrange(self, name: str, start: int, end: int) -> List[Any]:
        """Get range of list items"""
        try:
            values = self.client.lrange(name, start, end)
            result = []
            for value in values:
                try:
                    result.append(json.loads(value))
                except (json.JSONDecodeError, TypeError):
                    result.append(value)
            return result
        except Exception as e:
            logger.error(f"Error getting range from list '{name}': {e}")
            return []
    
    # Set Operations
    def sadd(self, name: str, *values: Any) -> int:
        """Add values to a set"""
        try:
            serialized_values = []
            for value in values:
                if isinstance(value, (dict, list)):
                    serialized_values.append(json.dumps(value))
                else:
                    serialized_values.append(str(value))
            return self.client.sadd(name, *serialized_values)
        except Exception as e:
            logger.error(f"Error adding to set '{name}': {e}")
            return 0
    
    def sismember(self, name: str, value: Any) -> bool:
        """Check if value is in set"""
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value)
            else:
                value = str(value)
            return self.client.sismember(name, value)
        except Exception as e:
            logger.error(f"Error checking membership in set '{name}': {e}")
            return False
    
    def smembers(self, name: str) -> set:
        """Get all members of a set"""
        try:
            return self.client.smembers(name)
        except Exception as e:
            logger.error(f"Error getting members from set '{name}': {e}")
            return set()
    
    def srem(self, name: str, *values: Any) -> int:
        """Remove values from set"""
        try:
            serialized_values = []
            for value in values:
                if isinstance(value, (dict, list)):
                    serialized_values.append(json.dumps(value))
                else:
                    serialized_values.append(str(value))
            return self.client.srem(name, *serialized_values)
        except Exception as e:
            logger.error(f"Error removing from set '{name}': {e}")
            return 0


class RedisPubSub:
    """Redis Pub/Sub wrapper"""
    
    def __init__(self, redis_client: RedisClient):
        self.redis_client = redis_client
        self._pubsub = None
        self._subscriptions = set()
    
    @property
    def pubsub(self):
        """Get pubsub instance"""
        if not self._pubsub:
            self._pubsub = self.redis_client.client.pubsub(ignore_subscribe_messages=True)
        return self._pubsub
    
    def publish(self, channel: str, message: Any) -> int:
        """Publish message to channel"""
        try:
            if isinstance(message, (dict, list)):
                message = json.dumps(message)
            
            result = self.redis_client.client.publish(channel, message)
            logger.debug(f"Published message to channel '{channel}'")
            return result
        except Exception as e:
            logger.error(f"Error publishing to channel '{channel}': {e}")
            return 0
    
    def subscribe(self, *channels: str) -> bool:
        """Subscribe to channels"""
        try:
            self.pubsub.subscribe(*channels)
            self._subscriptions.update(channels)
            logger.info(f"Subscribed to channels: {channels}")
            return True
        except Exception as e:
            logger.error(f"Error subscribing to channels {channels}: {e}")
            return False
    
    def unsubscribe(self, *channels: str) -> bool:
        """Unsubscribe from channels"""
        try:
            self.pubsub.unsubscribe(*channels)
            self._subscriptions.difference_update(channels)
            logger.info(f"Unsubscribed from channels: {channels}")
            return True
        except Exception as e:
            logger.error(f"Error unsubscribing from channels {channels}: {e}")
            return False
    
    def get_message(self, timeout: Optional[float] = None):
        """Get message from subscribed channels"""
        try:
            message = self.pubsub.get_message(timeout=timeout)
            if message and message.get('data'):
                try:
                    message['data'] = json.loads(message['data'])
                except (json.JSONDecodeError, TypeError):
                    pass  # Keep as string if not JSON
            return message
        except Exception as e:
            logger.error(f"Error getting message: {e}")
            return None
    
    def listen(self):
        """Listen for messages (generator)"""
        try:
            for message in self.pubsub.listen():
                if message['type'] == 'message':
                    try:
                        message['data'] = json.loads(message['data'])
                    except (json.JSONDecodeError, TypeError):
                        pass
                    yield message
        except Exception as e:
            logger.error(f"Error listening for messages: {e}")
    
    def close(self):
        """Close pub/sub connection"""
        if self._pubsub:
            self._pubsub.close()
        self._subscriptions.clear()


# Singleton instances
_redis_client = None
_redis_pubsub = None


def get_redis_client() -> RedisClient:
    """Get singleton Redis client"""
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
    return _redis_client


def get_redis_pubsub() -> RedisPubSub:
    """Get singleton Redis pub/sub"""
    global _redis_pubsub
    if _redis_pubsub is None:
        _redis_pubsub = RedisPubSub(get_redis_client())
    return _redis_pubsub


def close_redis_connections():
    """Close all Redis connections"""
    global _redis_client, _redis_pubsub
    
    if _redis_pubsub:
        _redis_pubsub.close()
        _redis_pubsub = None
    
    if _redis_client:
        _redis_client.close()
        _redis_client = None
