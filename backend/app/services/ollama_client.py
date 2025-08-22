"""
Ollama Client Service
Manages local AI model deployment with GPU optimization for RTX 4060
"""

import json
import time
import logging
import requests
import aiohttp
import threading
from typing import Optional, Dict, List, Any, Generator
from datetime import datetime, timezone
from app.config import get_config
from app.services.redis_client import get_redis_client

logger = logging.getLogger(__name__)


class ModelLoadError(Exception):
    """Custom exception for model loading errors"""
    pass


class OllamaClient:
    """Ollama client with GPU memory management"""
    
    def __init__(self, config=None):
        if config is None:
            config = get_config()
        
        self.config = config
        self.redis = get_redis_client()
        
        # Ollama configuration
        self.base_url = self.config.OLLAMA_HOST
        self.default_model = self.config.OLLAMA_DEFAULT_MODEL
        self.default_temperature = self.config.OLLAMA_TEMPERATURE
        self.max_tokens = self.config.OLLAMA_MAX_TOKENS
        
        # GPU memory management (RTX 4060 has 8GB VRAM)
        self.max_gpu_memory = 7.5 * 1024 * 1024 * 1024  # 7.5GB (leaving 0.5GB for system)
        self.model_memory_usage = {}  # Track memory usage per model
        
        # Model cache and switching
        self.active_models = set()
        self.model_cache_ttl = 1800  # 30 minutes
        self.request_timeout = 120  # 2 minutes
        
        # Performance monitoring
        self.response_times = {}
        self.error_counts = {}
        
        self._lock = threading.RLock()
        
        # Initialize connection
        self._initialize_connection()
    
    def _initialize_connection(self):
        """Initialize connection to Ollama server"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                logger.info("✅ Ollama server connection established")
                self._load_available_models()
                return True
            else:
                logger.error(f"❌ Ollama server responded with status {response.status_code}")
                return False
        except requests.exceptions.RequestException as e:
            logger.error(f"❌ Failed to connect to Ollama server: {e}")
            return False
    
    async def health_check(self) -> bool:
        """Check if Ollama server is healthy"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/api/tags", timeout=aiohttp.ClientTimeout(total=5)) as response:
                    return response.status == 200
        except Exception as e:
            logger.error(f"Ollama health check failed: {e}")
            return False
    
    def _load_available_models(self):
        """Load list of available models"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                data = response.json()
                models = [model['name'] for model in data.get('models', [])]
                logger.info(f"📦 Available models: {models}")
                
                # Cache model information in Redis
                self.redis.set("ollama:available_models", models, expire=300)
                return models
            return []
        except Exception as e:
            logger.error(f"Error loading available models: {e}")
            return []
    
    def get_available_models(self) -> List[str]:
        """Get list of available models"""
        # Try Redis cache first
        cached_models = self.redis.get("ollama:available_models")
        if cached_models:
            return cached_models
        
        # Fallback to API call
        return self._load_available_models()
    
    async def list_models(self) -> List[str]:
        """List available models asynchronously"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.base_url}/api/tags") as response:
                    if response.status == 200:
                        data = await response.json()
                        models = [model['name'] for model in data.get('models', [])]
                        logger.info(f"📦 Available models: {models}")
                        return models
                    else:
                        logger.error(f"Failed to list models: {response.status}")
                        return []
        except Exception as e:
            logger.error(f"Error listing models: {e}")
            return []
    
    async def pull_model(self, model_name: str) -> bool:
        """Pull a model from Ollama registry"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/pull",
                    json={"name": model_name},
                    timeout=aiohttp.ClientTimeout(total=600)  # 10 minutes for model download
                ) as response:
                    if response.status == 200:
                        logger.info(f"✅ Successfully pulled model {model_name}")
                        return True
                    else:
                        logger.error(f"❌ Failed to pull model {model_name}: {response.status}")
                        return False
        except Exception as e:
            logger.error(f"❌ Error pulling model {model_name}: {e}")
            return False
    
    def estimate_model_memory(self, model_name: str) -> int:
        """Estimate GPU memory usage for a model"""
        # Rough estimates based on model size (in bytes)
        model_sizes = {
            # 7B models
            'llama3.1:7b': 4.1 * 1024**3,
            'llama3.1:8b': 4.7 * 1024**3,
            'llama2:7b': 3.8 * 1024**3,
            'mistral:7b': 4.1 * 1024**3,
            'codellama:7b': 3.9 * 1024**3,
            
            # 13B models
            'llama2:13b': 7.2 * 1024**3,
            'codellama:13b': 7.4 * 1024**3,
            
            # Smaller models
            'phi:2.7b': 1.6 * 1024**3,
            'gemma:2b': 1.4 * 1024**3,
            'qwen:1.8b': 1.1 * 1024**3,
            
            # Default estimate
            'default': 4.5 * 1024**3
        }
        
        return model_sizes.get(model_name, model_sizes['default'])
    
    def can_load_model(self, model_name: str) -> bool:
        """Check if model can be loaded given current GPU memory usage"""
        with self._lock:
            estimated_size = self.estimate_model_memory(model_name)
            current_usage = sum(self.model_memory_usage.values())
            
            available_memory = self.max_gpu_memory - current_usage
            
            if estimated_size <= available_memory:
                return True
            
            logger.warning(f"Model {model_name} requires {estimated_size/1024**3:.1f}GB but only {available_memory/1024**3:.1f}GB available")
            return False
    
    def load_model(self, model_name: str, force: bool = False) -> bool:
        """Load a model into GPU memory"""
        with self._lock:
            if model_name in self.active_models:
                logger.info(f"Model {model_name} already loaded")
                return True
            
            if not force and not self.can_load_model(model_name):
                # Try to unload least recently used model
                if self._unload_lru_model():
                    if not self.can_load_model(model_name):
                        return False
                else:
                    return False
            
            try:
                # Load model using Ollama API
                logger.info(f"🔄 Loading model {model_name}...")
                
                payload = {
                    "name": model_name,
                    "keep_alive": "30m"  # Keep in memory for 30 minutes
                }
                
                response = requests.post(
                    f"{self.base_url}/api/generate",
                    json={**payload, "prompt": "", "stream": False},
                    timeout=self.request_timeout
                )
                
                if response.status_code == 200:
                    self.active_models.add(model_name)
                    self.model_memory_usage[model_name] = self.estimate_model_memory(model_name)
                    
                    # Cache model load time
                    self.redis.set(f"ollama:model:{model_name}:loaded", 
                                 datetime.now(timezone.utc).isoformat(), 
                                 expire=self.model_cache_ttl)
                    
                    logger.info(f"✅ Model {model_name} loaded successfully")
                    return True
                else:
                    logger.error(f"❌ Failed to load model {model_name}: {response.status_code}")
                    return False
                    
            except Exception as e:
                logger.error(f"❌ Error loading model {model_name}: {e}")
                return False
    
    def _unload_lru_model(self) -> bool:
        """Unload least recently used model"""
        if not self.active_models:
            return False
        
        try:
            # Find LRU model based on Redis timestamps
            lru_model = None
            oldest_time = None
            
            for model in self.active_models:
                load_time_str = self.redis.get(f"ollama:model:{model}:loaded")
                if load_time_str:
                    load_time = datetime.fromisoformat(load_time_str)
                    if oldest_time is None or load_time < oldest_time:
                        oldest_time = load_time
                        lru_model = model
            
            if lru_model:
                return self.unload_model(lru_model)
                
        except Exception as e:
            logger.error(f"Error finding LRU model: {e}")
        
        return False
    
    def unload_model(self, model_name: str) -> bool:
        """Unload a model from GPU memory"""
        with self._lock:
            if model_name not in self.active_models:
                return True
            
            try:
                # Tell Ollama to unload the model
                response = requests.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "name": model_name,
                        "keep_alive": 0,  # Immediately unload
                        "prompt": "",
                        "stream": False
                    },
                    timeout=30
                )
                
                self.active_models.discard(model_name)
                self.model_memory_usage.pop(model_name, 0)
                
                # Remove from Redis cache
                self.redis.delete(f"ollama:model:{model_name}:loaded")
                
                logger.info(f"🗑️ Model {model_name} unloaded")
                return True
                
            except Exception as e:
                logger.error(f"Error unloading model {model_name}: {e}")
                return False
    
    async def generate_text(self, prompt: str, model: Optional[str] = None, 
                           temperature: Optional[float] = None, max_tokens: Optional[int] = None,
                           system_message: Optional[str] = None, stream: bool = False) -> str:
        """Generate text using the specified model (async)"""
        
        model = model or self.default_model
        temperature = temperature if temperature is not None else self.default_temperature
        max_tokens = max_tokens or self.max_tokens
        
        try:
            start_time = time.time()
            
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                }
            }
            
            if system_message:
                payload["system"] = system_message
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/generate",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=self.request_timeout)
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        response_time = time.time() - start_time
                        self._update_performance_metrics(model, response_time, success=True)
                        return result.get('response', '')
                    elif response.status == 404:
                        error_text = await response.text()
                        raise ModelLoadError(f"Failed to load model {model}: 404")
                    else:
                        self._update_performance_metrics(model, time.time() - start_time, success=False)
                        error_text = await response.text()
                        raise Exception(f"Ollama API error: {response.status} - {error_text}")
                        
        except Exception as e:
            if hasattr(self, '_update_performance_metrics'):
                self._update_performance_metrics(model, time.time() - start_time, success=False)
            logger.error(f"Text generation error with model {model}: {e}")
            raise
    
    def generate_text_sync(self, prompt: str, model: Optional[str] = None, 
                          temperature: Optional[float] = None, max_tokens: Optional[int] = None,
                          system_message: Optional[str] = None, stream: bool = False) -> Any:
        """Generate text using the specified model (sync)"""
        
        model = model or self.default_model
        temperature = temperature if temperature is not None else self.default_temperature
        max_tokens = max_tokens or self.max_tokens
        
        # Ensure model is loaded
        if not self.load_model(model):
            raise ModelLoadError(f"Failed to load model {model}")
        
        try:
            start_time = time.time()
            
            payload = {
                "model": model,
                "prompt": prompt,
                "stream": stream,
                "options": {
                    "temperature": temperature,
                    "num_predict": max_tokens,
                }
            }
            
            if system_message:
                payload["system"] = system_message
            
            # Update model last used time
            self.redis.set(f"ollama:model:{model}:loaded", 
                         datetime.now(timezone.utc).isoformat(), 
                         expire=self.model_cache_ttl)
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=self.request_timeout,
                stream=stream
            )
            
            if response.status_code == 200:
                response_time = time.time() - start_time
                self._update_performance_metrics(model, response_time, success=True)
                
                if stream:
                    return self._handle_streaming_response(response)
                else:
                    result = response.json()
                    return {
                        'text': result.get('response', ''),
                        'model': model,
                        'done': result.get('done', False),
                        'response_time': response_time,
                        'total_duration': result.get('total_duration', 0) / 1e9  # Convert to seconds
                    }
            else:
                self._update_performance_metrics(model, time.time() - start_time, success=False)
                raise Exception(f"Ollama API error: {response.status_code} - {response.text}")
                
        except Exception as e:
            self._update_performance_metrics(model, time.time() - start_time, success=False)
            logger.error(f"Text generation error with model {model}: {e}")
            raise
    
    def _handle_streaming_response(self, response) -> Generator[Dict, None, None]:
        """Handle streaming response from Ollama"""
        try:
            for line in response.iter_lines(decode_unicode=True):
                if line:
                    try:
                        data = json.loads(line)
                        yield {
                            'text': data.get('response', ''),
                            'done': data.get('done', False),
                            'model': data.get('model', ''),
                        }
                        
                        if data.get('done', False):
                            break
                            
                    except json.JSONDecodeError:
                        continue
        except Exception as e:
            logger.error(f"Streaming response error: {e}")
            yield {'error': str(e), 'done': True}
    
    async def generate_chat_response(self, messages: List[Dict], model: Optional[str] = None,
                                   temperature: Optional[float] = None, **kwargs) -> str:
        """Generate chat response using conversation format"""
        
        model = model or self.default_model
        
        # Convert messages to prompt format
        system_message = None
        conversation_prompt = ""
        
        for message in messages:
            role = message.get('role', 'user')
            content = message.get('content', '')
            
            if role == 'system':
                system_message = content
            elif role == 'user':
                conversation_prompt += f"Human: {content}\n"
            elif role == 'assistant':
                conversation_prompt += f"Assistant: {content}\n"
        
        # Add prompt for response
        conversation_prompt += "Assistant: "
        
        return await self.generate_text(
            prompt=conversation_prompt,
            model=model,
            temperature=temperature,
            system_message=system_message
        )
    
    def _update_performance_metrics(self, model: str, response_time: float, success: bool):
        """Update performance metrics in Redis"""
        try:
            # Update response times
            if model not in self.response_times:
                self.response_times[model] = []
            
            self.response_times[model].append(response_time)
            
            # Keep only last 100 response times
            if len(self.response_times[model]) > 100:
                self.response_times[model] = self.response_times[model][-100:]
            
            # Update error counts
            if not success:
                self.error_counts[model] = self.error_counts.get(model, 0) + 1
            
            # Store metrics in Redis
            metrics = {
                'avg_response_time': sum(self.response_times[model]) / len(self.response_times[model]),
                'total_requests': len(self.response_times[model]),
                'error_count': self.error_counts.get(model, 0),
                'last_updated': datetime.now(timezone.utc).isoformat()
            }
            
            self.redis.set(f"ollama:metrics:{model}", metrics, expire=3600)
            
        except Exception as e:
            logger.error(f"Error updating performance metrics: {e}")
    
    def get_model_metrics(self, model: str) -> Dict:
        """Get performance metrics for a model"""
        try:
            return self.redis.get(f"ollama:metrics:{model}") or {}
        except Exception as e:
            logger.error(f"Error getting model metrics: {e}")
            return {}
    
    def get_system_status(self) -> Dict:
        """Get overall system status"""
        try:
            with self._lock:
                total_memory_used = sum(self.model_memory_usage.values())
                memory_usage_percent = (total_memory_used / self.max_gpu_memory) * 100
                
                status = {
                    'connected': self._test_connection(),
                    'active_models': list(self.active_models),
                    'available_models': self.get_available_models(),
                    'gpu_memory': {
                        'used_bytes': total_memory_used,
                        'total_bytes': self.max_gpu_memory,
                        'used_percent': round(memory_usage_percent, 1),
                        'available_bytes': self.max_gpu_memory - total_memory_used
                    },
                    'default_model': self.default_model,
                    'timestamp': datetime.now(timezone.utc).isoformat()
                }
                
                return status
                
        except Exception as e:
            logger.error(f"Error getting system status: {e}")
            return {'error': str(e)}
    
    def _test_connection(self) -> bool:
        """Test connection to Ollama server"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def cleanup(self):
        """Clean up resources and unload models"""
        with self._lock:
            logger.info("🧹 Cleaning up Ollama client...")
            
            # Unload all models
            for model in list(self.active_models):
                self.unload_model(model)
            
            logger.info("✅ Ollama client cleanup completed")


# Singleton instance
_ollama_client = None


def get_ollama_client() -> OllamaClient:
    """Get singleton Ollama client"""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client


def cleanup_ollama_client():
    """Cleanup Ollama client resources"""
    global _ollama_client
    if _ollama_client:
        _ollama_client.cleanup()
        _ollama_client = None
