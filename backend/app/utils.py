"""
Utility functions for Echo-CRM
Common helper functions and decorators
"""

import asyncio
import functools
import logging
from typing import Any, Callable, Coroutine

logger = logging.getLogger(__name__)


def run_async(coro: Coroutine) -> Any:
    """
    Run an async coroutine in a sync context
    Handles event loop management safely
    """
    try:
        # Try to get the current event loop
        loop = asyncio.get_running_loop()
        # If we're in an async context, we can't use run_until_complete
        # This shouldn't happen in Flask routes, but just in case
        logger.warning("Already in async context, creating new thread")
        import concurrent.futures
        import threading
        
        def run_in_thread():
            new_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(new_loop)
            try:
                return new_loop.run_until_complete(coro)
            finally:
                new_loop.close()
        
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(run_in_thread)
            return future.result(timeout=30)  # 30 second timeout
            
    except RuntimeError:
        # No event loop running, we can create one
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        try:
            return loop.run_until_complete(coro)
        except Exception as e:
            logger.error(f"Error running async function: {e}")
            raise


def async_route(f: Callable) -> Callable:
    """
    Decorator to allow async functions in Flask routes
    """
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        coro = f(*args, **kwargs)
        if asyncio.iscoroutine(coro):
            return run_async(coro)
        else:
            return coro
    return wrapper


def safe_get_dict_value(data: dict, key: str, default: Any = None) -> Any:
    """Safely get a value from a dictionary"""
    try:
        return data.get(key, default) if isinstance(data, dict) else default
    except Exception:
        return default


def validate_json_data(data: dict, required_fields: list) -> tuple[bool, str]:
    """Validate that required fields are present in JSON data"""
    if not data:
        return False, "No data provided"
    
    if not isinstance(data, dict):
        return False, "Invalid data format"
    
    missing_fields = []
    for field in required_fields:
        if field not in data or data[field] is None or (isinstance(data[field], str) and not data[field].strip()):
            missing_fields.append(field)
    
    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}"
    
    return True, ""


def sanitize_string(value: str, max_length: int = None) -> str:
    """Sanitize a string value"""
    if not isinstance(value, str):
        value = str(value) if value is not None else ""
    
    # Basic sanitization
    value = value.strip()
    
    if max_length and len(value) > max_length:
        value = value[:max_length]
    
    return value


def format_error_response(error: str, status_code: int = 400) -> tuple[dict, int]:
    """Format a standardized error response"""
    return {
        'error': error,
        'timestamp': get_current_timestamp(),
        'status': status_code
    }, status_code


def format_success_response(data: dict, message: str = None) -> dict:
    """Format a standardized success response"""
    response = {
        'success': True,
        'timestamp': get_current_timestamp(),
        **data
    }
    
    if message:
        response['message'] = message
    
    return response


def get_current_timestamp() -> str:
    """Get current timestamp in ISO format"""
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()


class AsyncTaskManager:
    """Manager for running async tasks in background"""
    
    def __init__(self):
        self._tasks = {}
    
    def run_task(self, task_id: str, coro: Coroutine, callback: Callable = None) -> None:
        """Run an async task in the background"""
        def task_done_callback(future):
            try:
                result = future.result()
                if callback:
                    callback(task_id, result, None)
            except Exception as e:
                logger.error(f"Background task {task_id} failed: {e}")
                if callback:
                    callback(task_id, None, e)
            finally:
                self._tasks.pop(task_id, None)
        
        try:
            loop = asyncio.get_event_loop()
            task = loop.create_task(coro)
            task.add_done_callback(task_done_callback)
            self._tasks[task_id] = task
        except RuntimeError:
            # No event loop, run in thread
            import threading
            
            def run_in_thread():
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    result = loop.run_until_complete(coro)
                    if callback:
                        callback(task_id, result, None)
                except Exception as e:
                    logger.error(f"Background task {task_id} failed: {e}")
                    if callback:
                        callback(task_id, None, e)
                finally:
                    loop.close()
                    self._tasks.pop(task_id, None)
            
            thread = threading.Thread(target=run_in_thread, daemon=True)
            thread.start()
            self._tasks[task_id] = thread
    
    def get_task_status(self, task_id: str) -> str:
        """Get the status of a background task"""
        if task_id not in self._tasks:
            return "not_found"
        
        task = self._tasks[task_id]
        if hasattr(task, 'done'):
            return "completed" if task.done() else "running"
        else:
            return "running"  # Thread
    
    def cancel_task(self, task_id: str) -> bool:
        """Cancel a background task"""
        if task_id not in self._tasks:
            return False
        
        task = self._tasks[task_id]
        try:
            if hasattr(task, 'cancel'):
                task.cancel()
            self._tasks.pop(task_id, None)
            return True
        except Exception as e:
            logger.error(f"Error canceling task {task_id}: {e}")
            return False


# Global task manager instance
task_manager = AsyncTaskManager()
