"""
Speech Processing Service
Handles speech-to-text (Whisper) and text-to-speech (gTTS/pyttsx3) for Echo-CRM
"""

import logging
import asyncio
import tempfile
import os
import io
import requests
from datetime import datetime, timezone
from typing import Optional, Dict, List, Any, Tuple, Union
from pathlib import Path
import hashlib

import whisper
import pyttsx3
from gtts import gTTS
import pygame
import numpy as np
from pydub import AudioSegment
from pydub.playback import play

from app.config import get_config
from app.services.redis_client import get_redis_client

logger = logging.getLogger(__name__)


class SpeechProcessor:
    """Speech processing service with STT and TTS capabilities"""
    
    def __init__(self, config=None):
        if config is None:
            config = get_config()
        
        self.config = config
        self.redis = get_redis_client()
        
        # Whisper configuration
        self.whisper_model_name = getattr(config, 'WHISPER_MODEL', 'base')
        self.whisper_model = None
        self.whisper_device = getattr(config, 'WHISPER_DEVICE', 'cuda' if self._has_cuda() else 'cpu')
        
        # TTS configuration
        self.tts_engine = getattr(config, 'TTS_ENGINE', 'gtts')  # 'gtts' or 'pyttsx3'
        self.tts_language = getattr(config, 'TTS_LANGUAGE', 'en')
        self.tts_voice_speed = getattr(config, 'TTS_VOICE_SPEED', 150)
        
        # Audio processing settings
        self.audio_cache_ttl = 3600  # 1 hour
        self.max_audio_duration = 300  # 5 minutes
        self.supported_formats = ['.wav', '.mp3', '.m4a', '.ogg', '.flac']
        
        # Initialize components
        self._initialize_whisper()
        self._initialize_tts()
        
        # Cache for processed audio
        self.transcription_cache = {}
        self.tts_cache = {}
    
    def _has_cuda(self) -> bool:
        """Check if CUDA is available"""
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False
    
    def _initialize_whisper(self):
        """Initialize Whisper model"""
        try:
            logger.info(f"🔄 Loading Whisper model '{self.whisper_model_name}' on {self.whisper_device}...")
            
            self.whisper_model = whisper.load_model(
                self.whisper_model_name, 
                device=self.whisper_device
            )
            
            logger.info(f"✅ Whisper model loaded successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to load Whisper model: {e}")
            self.whisper_model = None
    
    def _initialize_tts(self):
        """Initialize TTS engine"""
        try:
            if self.tts_engine == 'pyttsx3':
                self.pyttsx3_engine = pyttsx3.init()
                
                # Configure voice properties
                voices = self.pyttsx3_engine.getProperty('voices')
                if voices:
                    # Prefer female voice for customer service
                    for voice in voices:
                        if 'female' in voice.name.lower() or 'zira' in voice.name.lower():
                            self.pyttsx3_engine.setProperty('voice', voice.id)
                            break
                
                # Set speech rate
                self.pyttsx3_engine.setProperty('rate', self.tts_voice_speed)
                
                logger.info("✅ pyttsx3 TTS engine initialized")
            
            else:
                # gTTS doesn't require initialization
                logger.info("✅ gTTS engine ready")
                
        except Exception as e:
            logger.error(f"❌ Failed to initialize TTS: {e}")
    
    async def transcribe_audio_file(self, file_path: str, language: str = 'en') -> Optional[str]:
        """Transcribe audio file using Whisper"""
        try:
            if not self.whisper_model:
                raise Exception("Whisper model not loaded")
            
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"Audio file not found: {file_path}")
            
            # Check file format
            file_ext = Path(file_path).suffix.lower()
            if file_ext not in self.supported_formats:
                raise ValueError(f"Unsupported audio format: {file_ext}")
            
            # Generate cache key
            cache_key = self._generate_audio_cache_key(file_path)
            
            # Check cache first
            cached_result = self.redis.get(f"transcription:{cache_key}")
            if cached_result:
                logger.info(f"📋 Using cached transcription for {file_path}")
                return cached_result
            
            # Preprocess audio if needed
            processed_file = await self._preprocess_audio(file_path)
            
            # Run transcription in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None, 
                self._transcribe_with_whisper,
                processed_file,
                language
            )
            
            if result and result.get('text'):
                transcription = result['text'].strip()
                
                # Cache the result
                self.redis.set(
                    f"transcription:{cache_key}", 
                    transcription, 
                    expire=self.audio_cache_ttl
                )
                
                # Store transcription metadata
                metadata = {
                    'file_path': file_path,
                    'language': language,
                    'model': self.whisper_model_name,
                    'device': self.whisper_device,
                    'duration': result.get('duration', 0),
                    'confidence': self._calculate_confidence(result),
                    'transcribed_at': datetime.now(timezone.utc).isoformat()
                }
                
                self.redis.set(
                    f"transcription_meta:{cache_key}",
                    metadata,
                    expire=self.audio_cache_ttl
                )
                
                logger.info(f"🎤 Transcribed audio: {len(transcription)} characters")
                return transcription
            
            return None
            
        except Exception as e:
            logger.error(f"Error transcribing audio file {file_path}: {e}")
            return None
        finally:
            # Cleanup processed file if it's different from original
            if 'processed_file' in locals() and processed_file != file_path:
                try:
                    os.unlink(processed_file)
                except:
                    pass
    
    async def transcribe_audio_url(self, audio_url: str, language: str = 'en') -> Optional[str]:
        """Download and transcribe audio from URL"""
        try:
            # Generate cache key from URL
            url_hash = hashlib.md5(audio_url.encode()).hexdigest()
            cache_key = f"url_{url_hash}"
            
            # Check cache first
            cached_result = self.redis.get(f"transcription:{cache_key}")
            if cached_result:
                logger.info(f"📋 Using cached transcription for URL")
                return cached_result
            
            # Download audio file
            temp_file = await self._download_audio(audio_url)
            if not temp_file:
                return None
            
            try:
                # Transcribe downloaded file
                transcription = await self.transcribe_audio_file(temp_file, language)
                
                if transcription:
                    # Cache with URL-based key
                    self.redis.set(
                        f"transcription:{cache_key}",
                        transcription,
                        expire=self.audio_cache_ttl
                    )
                
                return transcription
                
            finally:
                # Cleanup downloaded file
                try:
                    os.unlink(temp_file)
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Error transcribing audio from URL {audio_url}: {e}")
            return None
    
    async def transcribe_audio_data(self, audio_data: bytes, format: str = 'wav', 
                                  language: str = 'en') -> Optional[str]:
        """Transcribe audio from raw data"""
        try:
            # Create temporary file
            with tempfile.NamedTemporaryFile(suffix=f'.{format}', delete=False) as temp_file:
                temp_file.write(audio_data)
                temp_file_path = temp_file.name
            
            try:
                # Transcribe temporary file
                return await self.transcribe_audio_file(temp_file_path, language)
                
            finally:
                # Cleanup
                try:
                    os.unlink(temp_file_path)
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Error transcribing audio data: {e}")
            return None
    
    def _transcribe_with_whisper(self, file_path: str, language: str) -> Optional[Dict]:
        """Internal method to run Whisper transcription"""
        try:
            # Transcribe with Whisper
            result = self.whisper_model.transcribe(
                file_path,
                language=language if language != 'auto' else None,
                task='transcribe',
                verbose=False
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Whisper transcription error: {e}")
            return None
    
    async def generate_speech(self, text: str, voice_settings: Dict = None) -> Optional[bytes]:
        """Generate speech from text"""
        try:
            if not text.strip():
                return None
            
            # Use provided settings or defaults
            settings = voice_settings or {}
            language = settings.get('language', self.tts_language)
            engine = settings.get('engine', self.tts_engine)
            speed = settings.get('speed', self.tts_voice_speed)
            
            # Generate cache key
            cache_key = self._generate_tts_cache_key(text, language, engine, speed)
            
            # Check cache first
            cached_audio = self.redis.get(f"tts:{cache_key}")
            if cached_audio:
                logger.info("🔊 Using cached TTS audio")
                return cached_audio
            
            # Generate speech
            audio_data = None
            
            if engine == 'gtts':
                audio_data = await self._generate_gtts_speech(text, language)
            elif engine == 'pyttsx3':
                audio_data = await self._generate_pyttsx3_speech(text, speed)
            
            if audio_data:
                # Cache the result
                self.redis.set(
                    f"tts:{cache_key}",
                    audio_data,
                    expire=self.audio_cache_ttl
                )
                
                logger.info(f"🔊 Generated TTS audio: {len(audio_data)} bytes")
            
            return audio_data
            
        except Exception as e:
            logger.error(f"Error generating speech: {e}")
            return None
    
    async def _generate_gtts_speech(self, text: str, language: str) -> Optional[bytes]:
        """Generate speech using gTTS"""
        try:
            loop = asyncio.get_event_loop()
            
            def _create_gtts():
                tts = gTTS(text=text, lang=language, slow=False)
                audio_buffer = io.BytesIO()
                tts.write_to_fp(audio_buffer)
                return audio_buffer.getvalue()
            
            return await loop.run_in_executor(None, _create_gtts)
            
        except Exception as e:
            logger.error(f"gTTS generation error: {e}")
            return None
    
    async def _generate_pyttsx3_speech(self, text: str, speed: int) -> Optional[bytes]:
        """Generate speech using pyttsx3"""
        try:
            if not hasattr(self, 'pyttsx3_engine'):
                return None
            
            # Create temporary file for output
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_file:
                temp_file_path = temp_file.name
            
            try:
                # Configure engine
                self.pyttsx3_engine.setProperty('rate', speed)
                
                # Save to file
                self.pyttsx3_engine.save_to_file(text, temp_file_path)
                self.pyttsx3_engine.runAndWait()
                
                # Read file data
                with open(temp_file_path, 'rb') as f:
                    return f.read()
                    
            finally:
                # Cleanup
                try:
                    os.unlink(temp_file_path)
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"pyttsx3 generation error: {e}")
            return None
    
    async def _preprocess_audio(self, file_path: str) -> str:
        """Preprocess audio file for better transcription"""
        try:
            # Load audio
            audio = AudioSegment.from_file(file_path)
            
            # Check duration
            if len(audio) > self.max_audio_duration * 1000:  # pydub uses milliseconds
                logger.warning(f"Audio file too long ({len(audio)/1000:.1f}s), truncating")
                audio = audio[:self.max_audio_duration * 1000]
            
            # Normalize audio
            audio = audio.normalize()
            
            # Convert to mono if stereo
            if audio.channels > 1:
                audio = audio.set_channels(1)
            
            # Ensure 16kHz sample rate (Whisper's native)
            if audio.frame_rate != 16000:
                audio = audio.set_frame_rate(16000)
            
            # Export processed audio
            processed_path = file_path + "_processed.wav"
            audio.export(processed_path, format="wav")
            
            return processed_path
            
        except Exception as e:
            logger.error(f"Error preprocessing audio: {e}")
            return file_path  # Return original if preprocessing fails
    
    async def _download_audio(self, url: str) -> Optional[str]:
        """Download audio file from URL"""
        try:
            loop = asyncio.get_event_loop()
            
            def _download():
                response = requests.get(url, timeout=30)
                response.raise_for_status()
                
                # Create temporary file
                with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
                    temp_file.write(response.content)
                    return temp_file.name
            
            return await loop.run_in_executor(None, _download)
            
        except Exception as e:
            logger.error(f"Error downloading audio from {url}: {e}")
            return None
    
    def _generate_audio_cache_key(self, file_path: str) -> str:
        """Generate cache key for audio file"""
        try:
            # Use file path, size, and modification time for key
            stat = os.stat(file_path)
            key_data = f"{file_path}_{stat.st_size}_{stat.st_mtime}"
            return hashlib.md5(key_data.encode()).hexdigest()
        except:
            # Fallback to just file path hash
            return hashlib.md5(file_path.encode()).hexdigest()
    
    def _generate_tts_cache_key(self, text: str, language: str, engine: str, speed: int) -> str:
        """Generate cache key for TTS"""
        key_data = f"{text}_{language}_{engine}_{speed}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _calculate_confidence(self, whisper_result: Dict) -> float:
        """Calculate transcription confidence score"""
        try:
            if 'segments' in whisper_result:
                # Average confidence from segments
                confidences = []
                for segment in whisper_result['segments']:
                    if 'avg_logprob' in segment:
                        # Convert log probability to confidence (0-1)
                        conf = min(1.0, max(0.0, np.exp(segment['avg_logprob'])))
                        confidences.append(conf)
                
                if confidences:
                    return sum(confidences) / len(confidences)
            
            # Fallback confidence estimation
            return 0.8  # Default confidence
            
        except Exception:
            return 0.5  # Low confidence on error
    
    def get_transcription_stats(self) -> Dict:
        """Get transcription statistics"""
        try:
            stats = {
                'whisper_model': self.whisper_model_name,
                'whisper_device': self.whisper_device,
                'tts_engine': self.tts_engine,
                'supported_formats': self.supported_formats,
                'cache_entries': 0,  # Would count Redis keys
                'model_loaded': self.whisper_model is not None,
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting transcription stats: {e}")
            return {}
    
    async def health_check(self) -> bool:
        """Check speech processor health"""
        try:
            # Test Whisper model
            if not self.whisper_model:
                return False
            
            # Test with small audio sample
            test_text = "Hello, this is a test."
            test_audio = await self.generate_speech(test_text)
            
            if not test_audio:
                return False
            
            # Test transcription with generated audio
            transcription = await self.transcribe_audio_data(test_audio, 'mp3')
            
            # Should get back something similar to the original text
            return transcription is not None and len(transcription) > 0
            
        except Exception as e:
            logger.error(f"Speech processor health check failed: {e}")
            return False
    
    def cleanup(self):
        """Clean up resources"""
        try:
            if hasattr(self, 'pyttsx3_engine'):
                self.pyttsx3_engine.stop()
            
            # Clear caches
            self.transcription_cache.clear()
            self.tts_cache.clear()
            
            logger.info("🧹 Speech processor cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during speech processor cleanup: {e}")


# Singleton instance
_speech_processor = None


def get_speech_processor() -> SpeechProcessor:
    """Get singleton speech processor"""
    global _speech_processor
    if _speech_processor is None:
        _speech_processor = SpeechProcessor()
    return _speech_processor


def cleanup_speech_processor():
    """Cleanup speech processor resources"""
    global _speech_processor
    if _speech_processor:
        _speech_processor.cleanup()
        _speech_processor = None
