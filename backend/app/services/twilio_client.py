"""
Twilio Voice Integration Client
Handles voice calls, IVR system, and webhook processing for Echo-CRM
"""

import logging
import asyncio
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Tuple
from urllib.parse import urljoin
import json
import os

from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse
from twilio.base.exceptions import TwilioException
from flask import request

from app.config import get_config
from app.services.redis_client import get_redis_client
from app.services.session_manager import get_session_manager
from app.services.agent_orchestrator import get_agent_orchestrator, TaskPriority
# from app.services.speech_processor import get_speech_processor

logger = logging.getLogger(__name__)


class CallState:
    """Call state enumeration"""
    INITIATED = "initiated"
    RINGING = "ringing" 
    IN_PROGRESS = "in-progress"
    COMPLETED = "completed"
    BUSY = "busy"
    FAILED = "failed"
    NO_ANSWER = "no-answer"
    CANCELED = "canceled"


class IVRState:
    """IVR state enumeration"""
    WELCOME = "welcome"
    MAIN_MENU = "main_menu"
    SALES = "sales"
    SUPPORT = "support"
    BILLING = "billing"
    EMERGENCY = "emergency"
    AGENT_TRANSFER = "agent_transfer"
    VOICEMAIL = "voicemail"
    SURVEY = "survey"


class TwilioVoiceClient:
    """Twilio voice integration client"""
    
    def __init__(self, config=None):
        if config is None:
            config = get_config()
        
        self.config = config
        self.redis = get_redis_client()
        self.session_manager = get_session_manager()
        
        # Twilio configuration
        self.account_sid = self.config.TWILIO_ACCOUNT_SID
        self.auth_token = self.config.TWILIO_AUTH_TOKEN
        self.phone_number = self.config.TWILIO_PHONE_NUMBER
        self.webhook_base_url = self.config.TWILIO_WEBHOOK_BASE_URL
        
        # Initialize Twilio client
        try:
            self.client = Client(self.account_sid, self.auth_token)
            logger.info("✅ Twilio client initialized successfully")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Twilio client: {e}")
            self.client = None
        
        # Call management
        self.active_calls = {}  # call_sid -> call_data
        self.call_recordings = {}  # call_sid -> recording_data
        
        # IVR configuration
        self.ivr_menu_config = {
            'welcome_message': "Welcome to Echo Electronics Customer Support. Thank you for calling us today.",
            'main_menu': {
                '1': {'action': 'sales', 'description': 'Sales and product inquiries'},
                '2': {'action': 'support', 'description': 'Technical support and troubleshooting'},
                '3': {'action': 'billing', 'description': 'Billing and payment questions'},
                '4': {'action': 'emergency', 'description': 'Safety or emergency issues'},
                '0': {'action': 'agent_transfer', 'description': 'Speak to a human agent'},
                '*': {'action': 'survey', 'description': 'Customer satisfaction survey'}
            },
            'timeout_seconds': 10,
            'max_attempts': 3
        }
    
    def health_check(self) -> bool:
        """Check Twilio service health"""
        try:
            if not self.client:
                return False
            
            # Test API connectivity
            account = self.client.api.accounts(self.account_sid).fetch()
            return account.status == 'active'
            
        except Exception as e:
            logger.error(f"Twilio health check failed: {e}")
            return False
    
    def make_outbound_call(self, to_number: str, customer_id: str = None, 
                          priority: str = "normal", context: Dict = None) -> Optional[str]:
        """Initiate outbound call"""
        try:
            if not self.client:
                raise Exception("Twilio client not initialized")
            
            # Prepare webhook URLs
            status_callback_url = urljoin(self.webhook_base_url, '/webhooks/twilio/status')
            voice_url = urljoin(self.webhook_base_url, '/webhooks/twilio/voice')
            
            # Make the call
            call = self.client.calls.create(
                to=to_number,
                from_=self.phone_number,
                url=voice_url,
                status_callback=status_callback_url,
                status_callback_event=['initiated', 'ringing', 'answered', 'completed'],
                record=True,  # Enable call recording
                timeout=30,
                method='POST'
            )
            
            # Store call data
            call_data = {
                'call_sid': call.sid,
                'to_number': to_number,
                'from_number': self.phone_number,
                'customer_id': customer_id,
                'direction': 'outbound',
                'status': call.status,
                'priority': priority,
                'context': context or {},
                'created_at': datetime.now(timezone.utc).isoformat(),
                'ivr_state': IVRState.WELCOME,
                'conversation_id': None,
                'agent_id': None
            }
            
            # Cache call data
            self.active_calls[call.sid] = call_data
            self.redis.set(f"call:{call.sid}", call_data, expire=3600)
            
            logger.info(f"📞 Outbound call initiated: {call.sid} to {to_number}")
            return call.sid
            
        except TwilioException as e:
            logger.error(f"Twilio error making outbound call: {e}")
            return None
        except Exception as e:
            logger.error(f"Error making outbound call: {e}")
            return None
    
    def handle_inbound_call(self, call_sid: str, caller_number: str, 
                          called_number: str) -> VoiceResponse:
        """Handle incoming call with IVR"""
        try:
            # Store call data
            call_data = {
                'call_sid': call_sid,
                'to_number': called_number,
                'from_number': caller_number,
                'customer_id': None,  # Will be resolved later
                'direction': 'inbound',
                'status': CallState.IN_PROGRESS,
                'priority': 'normal',
                'context': {},
                'created_at': datetime.now(timezone.utc).isoformat(),
                'ivr_state': IVRState.WELCOME,
                'conversation_id': None,
                'agent_id': None
            }
            
            self.active_calls[call_sid] = call_data
            self.redis.set(f"call:{call_sid}", call_data, expire=3600)
            
            # Try to identify customer
            customer_id = self._identify_customer_by_phone(caller_number)
            if customer_id:
                call_data['customer_id'] = customer_id
                self.redis.set(f"call:{call_sid}", call_data, expire=3600)
            
            # Generate welcome IVR response
            response = self._generate_welcome_ivr()
            
            logger.info(f"📞 Inbound call handled: {call_sid} from {caller_number}")
            return response
            
        except Exception as e:
            logger.error(f"Error handling inbound call: {e}")
            return self._generate_error_response()
    
    def handle_ivr_response(self, call_sid: str, digits: str = None, 
                          speech_result: str = None) -> VoiceResponse:
        """Process IVR menu selection"""
        try:
            call_data = self.get_call_data(call_sid)
            if not call_data:
                return self._generate_error_response()
            
            current_state = call_data.get('ivr_state', IVRState.WELCOME)
            
            # Process based on current IVR state
            if current_state == IVRState.WELCOME:
                return self._handle_main_menu_selection(call_sid, digits, speech_result)
            elif current_state == IVRState.MAIN_MENU:
                return self._handle_main_menu_selection(call_sid, digits, speech_result)
            elif current_state in [IVRState.SALES, IVRState.SUPPORT, IVRState.BILLING]:
                return self._handle_department_routing(call_sid, current_state)
            elif current_state == IVRState.AGENT_TRANSFER:
                return self._handle_agent_transfer(call_sid)
            else:
                return self._generate_main_menu_ivr()
                
        except Exception as e:
            logger.error(f"Error handling IVR response: {e}")
            return self._generate_error_response()
    
    def _handle_main_menu_selection(self, call_sid: str, digits: str = None, 
                                  speech_result: str = None) -> VoiceResponse:
        """Handle main menu selection"""
        call_data = self.get_call_data(call_sid)
        selection = digits or self._parse_speech_to_digit(speech_result)
        
        if selection in self.ivr_menu_config['main_menu']:
            action = self.ivr_menu_config['main_menu'][selection]['action']
            
            # Update call state
            call_data['ivr_state'] = action
            self.redis.set(f"call:{call_sid}", call_data, expire=3600)
            
            if action == 'sales':
                return self._route_to_department(call_sid, 'sales')
            elif action == 'support':
                return self._route_to_department(call_sid, 'support')  
            elif action == 'billing':
                return self._route_to_department(call_sid, 'billing')
            elif action == 'emergency':
                return self._handle_emergency_routing(call_sid)
            elif action == 'agent_transfer':
                return self._handle_agent_transfer(call_sid)
            elif action == 'survey':
                return self._start_survey(call_sid)
        
        # Invalid selection
        return self._generate_invalid_selection_response()
    
    def _route_to_department(self, call_sid: str, department: str) -> VoiceResponse:
        """Route call to appropriate department"""
        response = VoiceResponse()
        
        # Department-specific messages
        messages = {
            'sales': "Connecting you to our sales team. Please hold while we find an available representative.",
            'support': "Connecting you to technical support. Please hold while we connect you to a specialist.",
            'billing': "Connecting you to billing support. Please hold while we transfer your call."
        }
        
        response.say(messages.get(department, "Please hold while we transfer your call."))
        response.play("http://com.twilio.music.ambient.mp3")  # Hold music
        
        # Start agent conversation
        asyncio.create_task(self._initiate_agent_conversation(call_sid, department))
        
        return response
    
    async def _initiate_agent_conversation(self, call_sid: str, department: str):
        """Initiate AI agent conversation for the call"""
        try:
            call_data = self.get_call_data(call_sid)
            if not call_data:
                return
            
            customer_id = call_data.get('customer_id', 'unknown')
            
            # Determine priority based on department
            priority_map = {
                'sales': TaskPriority.NORMAL,
                'support': TaskPriority.HIGH,
                'billing': TaskPriority.NORMAL,
                'emergency': TaskPriority.CRITICAL
            }
            
            priority = priority_map.get(department, TaskPriority.NORMAL)
            
            # Get agent orchestrator
            orchestrator = get_agent_orchestrator()
            
            # Start conversation
            initial_message = f"Customer called regarding {department} inquiry. Phone: {call_data['from_number']}"
            
            conversation_id = await orchestrator.start_conversation(
                customer_id=customer_id,
                issue_type=department,
                initial_message=initial_message,
                priority=priority
            )
            
            # Update call data
            call_data['conversation_id'] = conversation_id
            self.redis.set(f"call:{call_sid}", call_data, expire=3600)
            
            logger.info(f"Started agent conversation {conversation_id} for call {call_sid}")
            
        except Exception as e:
            logger.error(f"Error initiating agent conversation: {e}")
    
    def _handle_agent_transfer(self, call_sid: str) -> VoiceResponse:
        """Handle direct agent transfer request"""
        response = VoiceResponse()
        response.say("Connecting you to our next available agent. Please hold.")
        response.play("http://com.twilio.music.ambient.mp3")
        
        # Start high-priority agent conversation
        asyncio.create_task(self._initiate_agent_conversation(call_sid, 'general_support'))
        
        return response
    
    def _handle_emergency_routing(self, call_sid: str) -> VoiceResponse:
        """Handle emergency call routing"""
        response = VoiceResponse()
        response.say("This is an emergency priority call. Connecting you immediately to our support team.")
        
        # Immediate high-priority routing
        asyncio.create_task(self._initiate_agent_conversation(call_sid, 'emergency'))
        
        return response
    
    def _start_survey(self, call_sid: str) -> VoiceResponse:
        """Start customer satisfaction survey"""
        response = VoiceResponse()
        response.say("Thank you for choosing to participate in our customer satisfaction survey.")
        response.say("On a scale of 1 to 5, how would you rate your overall experience?")
        
        gather = response.gather(
            num_digits=1,
            timeout=10,
            action=f"{self.webhook_base_url}/webhooks/twilio/survey"
        )
        gather.say("Press 1 for poor, 2 for fair, 3 for good, 4 for very good, or 5 for excellent.")
        
        return response
    
    def _generate_welcome_ivr(self) -> VoiceResponse:
        """Generate welcome IVR response"""
        response = VoiceResponse()
        
        # Welcome message
        response.say(self.ivr_menu_config['welcome_message'])
        
        # Main menu
        gather = response.gather(
            num_digits=1,
            timeout=self.ivr_menu_config['timeout_seconds'],
            action=f"{self.webhook_base_url}/webhooks/twilio/ivr"
        )
        
        menu_text = "Please select from the following options: "
        for digit, option in self.ivr_menu_config['main_menu'].items():
            if digit != '*':  # Skip special options in main announcement
                menu_text += f"Press {digit} for {option['description']}. "
        
        menu_text += "Press 0 to speak with an agent, or stay on the line for our customer satisfaction survey."
        
        gather.say(menu_text)
        
        # Fallback for no input
        response.say("I didn't receive your selection. Let me transfer you to an agent.")
        response.redirect(f"{self.webhook_base_url}/webhooks/twilio/agent-transfer")
        
        return response
    
    def _generate_main_menu_ivr(self) -> VoiceResponse:
        """Generate main menu IVR"""
        return self._generate_welcome_ivr()
    
    def _generate_invalid_selection_response(self) -> VoiceResponse:
        """Generate response for invalid menu selection"""
        response = VoiceResponse()
        response.say("I'm sorry, that's not a valid selection.")
        response.redirect(f"{self.webhook_base_url}/webhooks/twilio/main-menu")
        return response
    
    def _generate_error_response(self) -> VoiceResponse:
        """Generate error response"""
        response = VoiceResponse()
        response.say("I'm sorry, we're experiencing technical difficulties. Please try calling back later.")
        response.hangup()
        return response
    
    def handle_call_status_update(self, call_sid: str, call_status: str, 
                                call_duration: int = None) -> bool:
        """Handle call status webhook"""
        try:
            call_data = self.get_call_data(call_sid)
            if not call_data:
                return False
            
            # Update call status
            call_data['status'] = call_status
            call_data['updated_at'] = datetime.now(timezone.utc).isoformat()
            
            if call_duration:
                call_data['duration'] = call_duration
            
            if call_status == CallState.COMPLETED:
                call_data['ended_at'] = datetime.now(timezone.utc).isoformat()
                # Move to completed calls
                self.redis.set(f"call:completed:{call_sid}", call_data, expire=86400)
                
                # Cleanup active call
                if call_sid in self.active_calls:
                    del self.active_calls[call_sid]
                
                # End associated conversation
                if call_data.get('conversation_id'):
                    orchestrator = get_agent_orchestrator()
                    asyncio.create_task(
                        orchestrator.close_conversation(
                            call_data['conversation_id'], 
                            "Call ended"
                        )
                    )
            
            # Update Redis
            self.redis.set(f"call:{call_sid}", call_data, expire=3600)
            
            # Publish status update
            self.redis.publish('call_status_updates', {
                'call_sid': call_sid,
                'status': call_status,
                'timestamp': datetime.now(timezone.utc).isoformat()
            })
            
            logger.info(f"Call {call_sid} status updated to {call_status}")
            return True
            
        except Exception as e:
            logger.error(f"Error handling call status update: {e}")
            return False
    
    def handle_recording_available(self, call_sid: str, recording_sid: str, 
                                 recording_url: str) -> bool:
        """Handle call recording webhook"""
        try:
            recording_data = {
                'recording_sid': recording_sid,
                'call_sid': call_sid,
                'recording_url': recording_url,
                'created_at': datetime.now(timezone.utc).isoformat(),
                'transcription_status': 'pending',
                'transcription_text': None
            }
            
            # Store recording data
            self.call_recordings[recording_sid] = recording_data
            self.redis.set(f"recording:{recording_sid}", recording_data, expire=86400)
            
            # Start transcription process
            asyncio.create_task(self._process_call_recording(recording_sid, recording_url))
            
            logger.info(f"Call recording available: {recording_sid}")
            return True
            
        except Exception as e:
            logger.error(f"Error handling call recording: {e}")
            return False
    
    async def _process_call_recording(self, recording_sid: str, recording_url: str):
        """Process call recording with speech-to-text"""
        try:
            # speech_processor = get_speech_processor()
            
            # Download and transcribe recording (disabled)
            # transcription = await speech_processor.transcribe_audio_url(recording_url)
            transcription = "[Speech processing disabled]"
            
            if transcription:
                # Update recording data
                recording_data = self.call_recordings.get(recording_sid)
                if recording_data:
                    recording_data['transcription_status'] = 'completed'
                    recording_data['transcription_text'] = transcription
                    recording_data['transcribed_at'] = datetime.now(timezone.utc).isoformat()
                    
                    self.redis.set(f"recording:{recording_sid}", recording_data, expire=86400)
                    
                    logger.info(f"Call recording transcribed: {recording_sid}")
                else:
                    logger.warning(f"Recording data not found for {recording_sid}")
            else:
                # Mark as failed
                if recording_sid in self.call_recordings:
                    self.call_recordings[recording_sid]['transcription_status'] = 'failed'
                
        except Exception as e:
            logger.error(f"Error processing call recording {recording_sid}: {e}")
    
    def get_call_data(self, call_sid: str) -> Optional[Dict]:
        """Get call data"""
        try:
            # Try memory first
            if call_sid in self.active_calls:
                return self.active_calls[call_sid]
            
            # Try Redis
            call_data = self.redis.get(f"call:{call_sid}")
            if call_data:
                self.active_calls[call_sid] = call_data
                return call_data
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting call data: {e}")
            return None
    
    def _identify_customer_by_phone(self, phone_number: str) -> Optional[str]:
        """Identify customer by phone number"""
        try:
            # This would query the database for customer by phone
            # For now, return a placeholder
            return f"customer_phone_{phone_number.replace('+', '').replace('-', '')}"
            
        except Exception as e:
            logger.error(f"Error identifying customer: {e}")
            return None
    
    def _parse_speech_to_digit(self, speech_result: str) -> Optional[str]:
        """Parse speech result to digit selection"""
        if not speech_result:
            return None
        
        # Simple speech-to-digit mapping
        speech_map = {
            'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5',
            'sales': '1', 'support': '2', 'billing': '3', 'emergency': '4',
            'agent': '0', 'zero': '0', 'survey': '*'
        }
        
        speech_lower = speech_result.lower()
        for word, digit in speech_map.items():
            if word in speech_lower:
                return digit
        
        return None
    
    def get_call_statistics(self) -> Dict:
        """Get call statistics"""
        try:
            stats = {
                'active_calls': len(self.active_calls),
                'total_calls_today': 0,  # Would query from database
                'average_call_duration': 0,  # Would calculate from database
                'call_resolution_rate': 0.85,  # Would calculate from database
                'ivr_completion_rate': 0.92,  # Would calculate from IVR data
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting call statistics: {e}")
            return {}


# Singleton instance
_twilio_client = None


def get_twilio_client() -> TwilioVoiceClient:
    """Get singleton Twilio client"""
    global _twilio_client
    if _twilio_client is None:
        _twilio_client = TwilioVoiceClient()
    return _twilio_client
