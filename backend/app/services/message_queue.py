"""
Message Queue System
Handles asynchronous task processing and inter-service communication using Redis
"""

import json
import uuid
import time
import logging
import asyncio
import threading
from datetime import datetime, timezone
from typing import Optional, Dict, List, Callable, Any
from enum import Enum
from app.services.redis_client import get_redis_client, get_redis_pubsub
from app.config import get_config

logger = logging.getLogger(__name__)


class TaskPriority(Enum):
    """Task priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class TaskStatus(Enum):
    """Task status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


class MessageQueue:
    """Message queue for asynchronous task processing"""
    
    def __init__(self):
        self.redis = get_redis_client()
        self.pubsub = get_redis_pubsub()
        self.config = get_config()
        
        # Queue names
        self.TASK_QUEUE_PREFIX = "queue:tasks:"
        self.RESULT_QUEUE_PREFIX = "queue:results:"
        self.DLQ_PREFIX = "queue:dlq:"  # Dead Letter Queue
        
        # Priority queues
        self.PRIORITY_QUEUES = {
            TaskPriority.URGENT: f"{self.TASK_QUEUE_PREFIX}urgent",
            TaskPriority.HIGH: f"{self.TASK_QUEUE_PREFIX}high",
            TaskPriority.NORMAL: f"{self.TASK_QUEUE_PREFIX}normal",
            TaskPriority.LOW: f"{self.TASK_QUEUE_PREFIX}low"
        }
        
        # Processing settings
        self.MAX_RETRIES = 3
        self.RETRY_DELAY = 60  # seconds
        self.TASK_TIMEOUT = 300  # 5 minutes
        
        # Worker settings
        self._workers = {}
        self._is_running = False
    
    def generate_task_id(self) -> str:
        """Generate unique task ID"""
        return str(uuid.uuid4())
    
    def enqueue_task(self, task_type: str, payload: Dict, 
                    priority: TaskPriority = TaskPriority.NORMAL,
                    delay: Optional[int] = None) -> str:
        """Enqueue a task for processing"""
        task_id = self.generate_task_id()
        
        task = {
            'id': task_id,
            'type': task_type,
            'payload': payload,
            'priority': priority.value,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'scheduled_at': None,
            'attempts': 0,
            'max_retries': self.MAX_RETRIES,
            'status': TaskStatus.PENDING.value,
            'metadata': {}
        }
        
        try:
            if delay and delay > 0:
                # Schedule for later execution
                scheduled_time = datetime.now(timezone.utc).timestamp() + delay
                task['scheduled_at'] = scheduled_time
                
                # Add to scheduled tasks
                self.redis.sadd("scheduled_tasks", json.dumps(task))
                logger.info(f"Scheduled task {task_id} for execution in {delay} seconds")
            else:
                # Add to immediate processing queue
                queue_name = self.PRIORITY_QUEUES[priority]
                self.redis.lpush(queue_name, json.dumps(task))
                
                # Publish notification for immediate processing
                self.pubsub.publish(f"task:new:{task_type}", {
                    'task_id': task_id,
                    'priority': priority.value,
                    'queue': queue_name
                })
                
                logger.info(f"Enqueued task {task_id} with priority {priority.value}")
            
            # Store task details for tracking
            self.redis.set(f"task:{task_id}", task, expire=86400)  # 24 hours
            
            return task_id
            
        except Exception as e:
            logger.error(f"Error enqueuing task: {e}")
            return None
    
    def get_task(self, task_id: str) -> Optional[Dict]:
        """Get task details"""
        try:
            return self.redis.get(f"task:{task_id}")
        except Exception as e:
            logger.error(f"Error getting task {task_id}: {e}")
            return None
    
    def update_task_status(self, task_id: str, status: TaskStatus, 
                          result: Optional[Dict] = None, error: Optional[str] = None) -> bool:
        """Update task status"""
        try:
            task = self.get_task(task_id)
            if not task:
                return False
            
            task['status'] = status.value
            task['updated_at'] = datetime.now(timezone.utc).isoformat()
            
            if result:
                task['result'] = result
            
            if error:
                task['error'] = error
            
            if status == TaskStatus.COMPLETED:
                task['completed_at'] = datetime.now(timezone.utc).isoformat()
            elif status == TaskStatus.FAILED:
                task['failed_at'] = datetime.now(timezone.utc).isoformat()
            
            # Update task in Redis
            self.redis.set(f"task:{task_id}", task, expire=86400)
            
            # Publish status update
            self.pubsub.publish(f"task:status:{task_id}", {
                'task_id': task_id,
                'status': status.value,
                'timestamp': datetime.now(timezone.utc).isoformat()
            })
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating task {task_id} status: {e}")
            return False
    
    def dequeue_task(self, timeout: int = 10) -> Optional[Dict]:
        """Dequeue next task for processing"""
        try:
            # Check priority queues in order
            for priority in [TaskPriority.URGENT, TaskPriority.HIGH, 
                           TaskPriority.NORMAL, TaskPriority.LOW]:
                queue_name = self.PRIORITY_QUEUES[priority]
                
                # Try to get task from queue
                task_data = self.redis.rpop(queue_name)
                if task_data:
                    task = json.loads(task_data) if isinstance(task_data, str) else task_data
                    
                    # Mark as processing
                    task['status'] = TaskStatus.PROCESSING.value
                    task['processing_started_at'] = datetime.now(timezone.utc).isoformat()
                    task['attempts'] += 1
                    
                    # Update in Redis
                    self.redis.set(f"task:{task['id']}", task, expire=86400)
                    
                    logger.info(f"Dequeued task {task['id']} from {queue_name}")
                    return task
            
            return None
            
        except Exception as e:
            logger.error(f"Error dequeuing task: {e}")
            return None
    
    def retry_task(self, task: Dict) -> bool:
        """Retry a failed task"""
        try:
            if task['attempts'] >= task['max_retries']:
                # Move to dead letter queue
                self._move_to_dlq(task)
                return False
            
            # Add delay before retry
            delay = self.RETRY_DELAY * (task['attempts'] ** 2)  # Exponential backoff
            
            task['status'] = TaskStatus.RETRYING.value
            task['retry_at'] = datetime.now(timezone.utc).timestamp() + delay
            
            # Add to scheduled tasks for retry
            self.redis.sadd("retry_tasks", json.dumps(task))
            
            logger.info(f"Scheduled retry for task {task['id']} in {delay} seconds")
            return True
            
        except Exception as e:
            logger.error(f"Error retrying task {task['id']}: {e}")
            return False
    
    def _move_to_dlq(self, task: Dict) -> bool:
        """Move failed task to dead letter queue"""
        try:
            dlq_name = f"{self.DLQ_PREFIX}{task['type']}"
            task['moved_to_dlq_at'] = datetime.now(timezone.utc).isoformat()
            
            self.redis.lpush(dlq_name, json.dumps(task))
            
            logger.warning(f"Moved task {task['id']} to dead letter queue")
            return True
            
        except Exception as e:
            logger.error(f"Error moving task {task['id']} to DLQ: {e}")
            return False
    
    def process_scheduled_tasks(self):
        """Process scheduled and retry tasks"""
        try:
            current_time = datetime.now(timezone.utc).timestamp()
            
            # Process scheduled tasks
            scheduled_tasks = self.redis.smembers("scheduled_tasks")
            for task_data in scheduled_tasks:
                try:
                    task = json.loads(task_data)
                    if task.get('scheduled_at') and task['scheduled_at'] <= current_time:
                        # Move to appropriate priority queue
                        priority = TaskPriority(task['priority'])
                        queue_name = self.PRIORITY_QUEUES[priority]
                        
                        self.redis.lpush(queue_name, json.dumps(task))
                        self.redis.srem("scheduled_tasks", task_data)
                        
                        logger.info(f"Moved scheduled task {task['id']} to processing queue")
                except Exception as e:
                    logger.error(f"Error processing scheduled task: {e}")
            
            # Process retry tasks
            retry_tasks = self.redis.smembers("retry_tasks")
            for task_data in retry_tasks:
                try:
                    task = json.loads(task_data)
                    if task.get('retry_at') and task['retry_at'] <= current_time:
                        # Move to appropriate priority queue
                        priority = TaskPriority(task['priority'])
                        queue_name = self.PRIORITY_QUEUES[priority]
                        
                        task['status'] = TaskStatus.PENDING.value
                        self.redis.lpush(queue_name, json.dumps(task))
                        self.redis.srem("retry_tasks", task_data)
                        
                        logger.info(f"Moved retry task {task['id']} to processing queue")
                except Exception as e:
                    logger.error(f"Error processing retry task: {e}")
        
        except Exception as e:
            logger.error(f"Error in process_scheduled_tasks: {e}")
    
    def get_queue_stats(self) -> Dict:
        """Get queue statistics"""
        try:
            stats = {
                'queues': {},
                'scheduled_tasks': self.redis.client.scard("scheduled_tasks"),
                'retry_tasks': self.redis.client.scard("retry_tasks"),
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
            # Get queue lengths
            for priority, queue_name in self.PRIORITY_QUEUES.items():
                stats['queues'][priority.value] = self.redis.client.llen(queue_name)
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting queue stats: {e}")
            return {}


class TaskWorker:
    """Worker for processing tasks from the message queue"""
    
    def __init__(self, worker_id: str, task_handlers: Dict[str, Callable]):
        self.worker_id = worker_id
        self.task_handlers = task_handlers
        self.message_queue = MessageQueue()
        self.is_running = False
        self._thread = None
    
    def register_handler(self, task_type: str, handler: Callable):
        """Register a task handler"""
        self.task_handlers[task_type] = handler
        logger.info(f"Registered handler for task type: {task_type}")
    
    def start(self):
        """Start the worker"""
        if self.is_running:
            logger.warning(f"Worker {self.worker_id} is already running")
            return
        
        self.is_running = True
        self._thread = threading.Thread(target=self._run_worker, daemon=True)
        self._thread.start()
        
        logger.info(f"Started task worker: {self.worker_id}")
    
    def stop(self):
        """Stop the worker"""
        self.is_running = False
        if self._thread:
            self._thread.join(timeout=10)
        
        logger.info(f"Stopped task worker: {self.worker_id}")
    
    def _run_worker(self):
        """Main worker loop"""
        while self.is_running:
            try:
                # Process scheduled tasks
                self.message_queue.process_scheduled_tasks()
                
                # Get next task
                task = self.message_queue.dequeue_task(timeout=5)
                if not task:
                    time.sleep(1)
                    continue
                
                # Process task
                self._process_task(task)
                
            except Exception as e:
                logger.error(f"Error in worker {self.worker_id}: {e}")
                time.sleep(5)
    
    def _process_task(self, task: Dict):
        """Process a single task"""
        task_id = task['id']
        task_type = task['type']
        
        try:
            # Check if handler exists
            if task_type not in self.task_handlers:
                error_msg = f"No handler registered for task type: {task_type}"
                logger.error(error_msg)
                self.message_queue.update_task_status(
                    task_id, TaskStatus.FAILED, error=error_msg
                )
                return
            
            handler = self.task_handlers[task_type]
            
            # Execute task
            logger.info(f"Processing task {task_id} of type {task_type}")
            result = handler(task['payload'])
            
            # Mark as completed
            self.message_queue.update_task_status(
                task_id, TaskStatus.COMPLETED, result=result
            )
            
            logger.info(f"Completed task {task_id}")
            
        except Exception as e:
            error_msg = f"Task {task_id} failed: {str(e)}"
            logger.error(error_msg)
            
            # Try to retry or move to DLQ
            if task['attempts'] < task['max_retries']:
                self.message_queue.retry_task(task)
            else:
                self.message_queue.update_task_status(
                    task_id, TaskStatus.FAILED, error=error_msg
                )


class EventBus:
    """Event bus for real-time communication"""
    
    def __init__(self):
        self.pubsub = get_redis_pubsub()
        self._subscribers = {}
        self._is_listening = False
    
    def publish(self, event_type: str, data: Dict) -> bool:
        """Publish an event"""
        try:
            event = {
                'id': str(uuid.uuid4()),
                'type': event_type,
                'data': data,
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'publisher': 'echo-crm-system'
            }
            
            result = self.pubsub.publish(f"event:{event_type}", event)
            logger.debug(f"Published event {event_type} to {result} subscribers")
            return result > 0
            
        except Exception as e:
            logger.error(f"Error publishing event {event_type}: {e}")
            return False
    
    def subscribe(self, event_type: str, handler: Callable):
        """Subscribe to an event type"""
        channel = f"event:{event_type}"
        
        if channel not in self._subscribers:
            self._subscribers[channel] = []
        
        self._subscribers[channel].append(handler)
        
        # Subscribe to Redis channel
        self.pubsub.subscribe(channel)
        
        logger.info(f"Subscribed to event type: {event_type}")
        
        # Start listening if not already
        if not self._is_listening:
            self._start_listening()
    
    def _start_listening(self):
        """Start listening for events"""
        self._is_listening = True
        
        def listen_for_events():
            try:
                for message in self.pubsub.listen():
                    if message['type'] == 'message':
                        channel = message['channel']
                        event_data = message['data']
                        
                        if channel in self._subscribers:
                            for handler in self._subscribers[channel]:
                                try:
                                    handler(event_data)
                                except Exception as e:
                                    logger.error(f"Error in event handler: {e}")
            except Exception as e:
                logger.error(f"Error listening for events: {e}")
        
        # Start in separate thread
        thread = threading.Thread(target=listen_for_events, daemon=True)
        thread.start()
        
        logger.info("Started event bus listening")


# Singleton instances
_message_queue = None
_event_bus = None


def get_message_queue() -> MessageQueue:
    """Get singleton message queue"""
    global _message_queue
    if _message_queue is None:
        _message_queue = MessageQueue()
    return _message_queue


def get_event_bus() -> EventBus:
    """Get singleton event bus"""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus
