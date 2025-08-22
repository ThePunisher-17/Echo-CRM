"""
Twilio Webhook Handlers for Echo-CRM
Handles incoming webhooks from Twilio for voice calls, IVR, and recordings
"""

import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from flask import Blueprint, request, Response, current_app
from twilio.twiml.voice_response import VoiceResponse
from twilio.request_validator import RequestValidator

from app.config import get_config
from app.services.twilio_client import get_twilio_client
# from app.services.speech_processor import get_speech_processor
from app.services.redis_client import get_redis_client
from app.services import get_agent_orchestrator

logger = logging.getLogger(__name__)

# Create Twilio webhooks blueprint
twilio_bp = Blueprint('twilio_webhooks', __name__)


def validate_twilio_request(f):
    """Decorator to validate Twilio webhook requests"""
    def decorated_function(*args, **kwargs):
        try:
            config = get_config()
            validator = RequestValidator(config.TWILIO_AUTH_TOKEN)
            
            # Get request data
            url = request.url
            post_vars = request.form.to_dict()
            signature = request.headers.get('X-Twilio-Signature', '')
            
            # Skip validation in development mode
            if config.DEBUG:
                logger.warning("⚠️ Skipping Twilio signature validation in debug mode")
                return f(*args, **kwargs)
            
            # Validate request
            if validator.validate(url, post_vars, signature):
                return f(*args, **kwargs)
            else:
                logger.error("❌ Invalid Twilio signature")
                return Response("Forbidden", status=403)
                
        except Exception as e:
            logger.error(f"Error validating Twilio request: {e}")
            return Response("Internal Server Error", status=500)
    
    decorated_function.__name__ = f.__name__
    return decorated_function


@twilio_bp.route('/voice', methods=['POST'])
@validate_twilio_request
def handle_voice_webhook():
    """Handle incoming voice call webhook"""
    try:
        # Extract call data from Twilio request
        call_sid = request.form.get('CallSid')
        from_number = request.form.get('From')
        to_number = request.form.get('To')
        call_status = request.form.get('CallStatus')
        
        logger.info(f"📞 Voice webhook: {call_sid} from {from_number} to {to_number} ({call_status})")
        
        # Get Twilio client
        twilio_client = get_twilio_client()
        
        # Handle the inbound call
        twiml_response = twilio_client.handle_inbound_call(call_sid, from_number, to_number)
        
        # Store call information in Redis for tracking
        redis_client = get_redis_client()
        call_data = {
            'call_sid': call_sid,
            'from_number': from_number,
            'to_number': to_number,
            'call_status': call_status,
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'channel': 'voice'
        }
        redis_client.set(f"call:{call_sid}", call_data, expire=86400)  # 24 hours
        
        # Return TwiML response
        response = Response(str(twiml_response), content_type='application/xml')
        
        logger.info(f"✅ Voice webhook processed: {call_sid}")
        return response
        
    except Exception as e:
        logger.error(f"Error handling voice webhook: {e}")
        
        # Return error TwiML
        twiml_response = VoiceResponse()
        twiml_response.say("We're sorry, but we're experiencing technical difficulties. Please try calling back later.")
        twiml_response.hangup()
        
        return Response(str(twiml_response), content_type='application/xml')


@twilio_bp.route('/ivr', methods=['POST'])
@validate_twilio_request
def handle_ivr_webhook():
    """Handle IVR menu selection webhook"""
    try:
        call_sid = request.form.get('CallSid')
        digits = request.form.get('Digits')
        speech_result = request.form.get('SpeechResult')
        
        logger.info(f"🎯 IVR webhook: {call_sid} - digits: {digits}, speech: {speech_result}")
        
        # Get Twilio client
        twilio_client = get_twilio_client()
        
        # Process IVR response
        twiml_response = twilio_client.handle_ivr_response(call_sid, digits, speech_result)
        
        # Update call data in Redis
        redis_client = get_redis_client()
        call_data = redis_client.get(f"call:{call_sid}")
        if call_data:
            call_data['ivr_selection'] = digits or speech_result
            call_data['ivr_timestamp'] = datetime.now(timezone.utc).isoformat()
            redis_client.set(f"call:{call_sid}", call_data, expire=86400)
        
        response = Response(str(twiml_response), content_type='application/xml')
        
        logger.info(f"✅ IVR webhook processed: {call_sid}")
        return response
        
    except Exception as e:
        logger.error(f"Error handling IVR webhook: {e}")
        
        # Return fallback TwiML
        twiml_response = VoiceResponse()
        twiml_response.say("I'm sorry, I didn't understand your selection. Let me transfer you to an agent.")
        twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
        
        return Response(str(twiml_response), content_type='application/xml')


@twilio_bp.route('/agent-transfer', methods=['POST'])
@validate_twilio_request
def handle_agent_transfer():
    """Handle agent transfer requests"""
    try:
        call_sid = request.form.get('CallSid')
        from_number = request.form.get('From')
        
        logger.info(f"🔄 Agent transfer: {call_sid}")
        
        # Get services
        twilio_client = get_twilio_client()
        orchestrator = get_agent_orchestrator()
        
        # Start a conversation with the orchestrator
        if from_number:
            try:
                # For now, skip async conversation start in webhook
                # This would need proper async Flask support or background task
                # conversation_id = await orchestrator.start_conversation(
                #     customer_id=from_number,
                #     issue_type="voice_call",
                #     initial_message="Customer requesting voice support via phone call",
                #     priority="normal",
                #     channel="voice",
                #     metadata={
                #         'call_sid': call_sid,
                #         'from_number': from_number
                #     }
                # )
                conversation_id = f"voice_{call_sid}"
                
                logger.info(f"Voice call setup for {call_sid} (async conversation disabled)")
                
                # Store conversation mapping
                redis_client = get_redis_client()
                redis_client.set(f"call:{call_sid}:conversation", conversation_id, expire=86400)
                
                logger.info(f"Started conversation {conversation_id} for call {call_sid}")
                
            except Exception as e:
                logger.error(f"Error starting conversation for call {call_sid}: {e}")
        
        # Handle agent transfer
        twiml_response = twilio_client._handle_agent_transfer(call_sid)
        
        response = Response(str(twiml_response), content_type='application/xml')
        
        logger.info(f"✅ Agent transfer processed: {call_sid}")
        return response
        
    except Exception as e:
        logger.error(f"Error handling agent transfer: {e}")
        
        # Return error TwiML
        twiml_response = VoiceResponse()
        twiml_response.say("We're connecting you to an agent. Please hold.")
        twiml_response.play("http://com.twilio.music.ambient.mp3")
        
        return Response(str(twiml_response), content_type='application/xml')


@twilio_bp.route('/main-menu', methods=['POST'])
@validate_twilio_request
def handle_main_menu():
    """Handle main menu requests"""
    try:
        call_sid = request.form.get('CallSid')
        
        logger.info(f"📋 Main menu: {call_sid}")
        
        # Get Twilio client
        twilio_client = get_twilio_client()
        
        # Generate main menu IVR
        twiml_response = twilio_client._generate_main_menu_ivr()
        
        response = Response(str(twiml_response), content_type='application/xml')
        
        logger.info(f"✅ Main menu processed: {call_sid}")
        return response
        
    except Exception as e:
        logger.error(f"Error handling main menu: {e}")
        
        # Return fallback TwiML
        twiml_response = VoiceResponse()
        twiml_response.say("Please hold while we transfer you to an agent.")
        twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
        
        return Response(str(twiml_response), content_type='application/xml')


@twilio_bp.route('/survey', methods=['POST'])
@validate_twilio_request
def handle_survey():
    """Handle customer satisfaction survey"""
    try:
        call_sid = request.form.get('CallSid')
        digits = request.form.get('Digits')
        
        logger.info(f"📊 Survey response: {call_sid} - rating: {digits}")
        
        # Store survey response
        if digits and digits.isdigit():
            rating = int(digits)
            if 1 <= rating <= 5:
                redis_client = get_redis_client()
                survey_data = {
                    'call_sid': call_sid,
                    'rating': rating,
                    'timestamp': datetime.now(timezone.utc).isoformat()
                }
                redis_client.set(f"survey:{call_sid}", survey_data, expire=86400)
                
                # Update call data with survey rating
                call_data = redis_client.get(f"call:{call_sid}")
                if call_data:
                    call_data['satisfaction_rating'] = rating
                    call_data['survey_completed'] = True
                    redis_client.set(f"call:{call_sid}", call_data, expire=86400)
                
                logger.info(f"Stored survey rating {rating} for call {call_sid}")
        
        # Generate thank you message
        twiml_response = VoiceResponse()
        if digits and digits.isdigit():
            rating = int(digits)
            if rating >= 4:
                twiml_response.say("Thank you for your positive feedback! We appreciate your business.")
            elif rating >= 2:
                twiml_response.say("Thank you for your feedback. We'll work to improve your experience.")
            else:
                twiml_response.say("Thank you for your feedback. We're sorry for any inconvenience and will work to do better.")
        else:
            twiml_response.say("Thank you for calling. Have a great day!")
        
        twiml_response.hangup()
        
        response = Response(str(twiml_response), content_type='application/xml')
        
        logger.info(f"✅ Survey processed: {call_sid}")
        return response
        
    except Exception as e:
        logger.error(f"Error handling survey: {e}")
        
        # Return thank you TwiML
        twiml_response = VoiceResponse()
        twiml_response.say("Thank you for calling. Have a great day!")
        twiml_response.hangup()
        
        return Response(str(twiml_response), content_type='application/xml')


@twilio_bp.route('/recording', methods=['POST'])
@validate_twilio_request
def handle_recording():
    """Handle call recording webhooks"""
    try:
        call_sid = request.form.get('CallSid')
        recording_sid = request.form.get('RecordingSid')
        recording_url = request.form.get('RecordingUrl')
        recording_duration = request.form.get('RecordingDuration')
        
        logger.info(f"🎙️ Recording webhook: {call_sid} - {recording_sid}")
        
        if recording_url:
            # Process the recording with speech processor (disabled)
            # speech_processor = get_speech_processor()
            
            try:
                # Transcribe the recording (would need async support)
                # transcription = await speech_processor.transcribe_audio_url(recording_url)
                transcription = "[Transcription disabled in sync mode]"
                
                # Store recording data
                redis_client = get_redis_client()
                recording_data = {
                    'call_sid': call_sid,
                    'recording_sid': recording_sid,
                    'recording_url': recording_url,
                    'duration': recording_duration,
                    'transcription': transcription,
                    'timestamp': datetime.now(timezone.utc).isoformat()
                }
                redis_client.set(f"recording:{recording_sid}", recording_data, expire=86400)
                
                # Update call data with recording info
                call_data = redis_client.get(f"call:{call_sid}")
                if call_data:
                    if 'recordings' not in call_data:
                        call_data['recordings'] = []
                    call_data['recordings'].append({
                        'recording_sid': recording_sid,
                        'recording_url': recording_url,
                        'transcription': transcription,
                        'duration': recording_duration
                    })
                    redis_client.set(f"call:{call_sid}", call_data, expire=86400)
                
                logger.info(f"Processed recording {recording_sid} for call {call_sid}")
                
            except Exception as e:
                logger.error(f"Error processing recording {recording_sid}: {e}")
        
        # Return success response
        return Response("OK", status=200)
        
    except Exception as e:
        logger.error(f"Error handling recording webhook: {e}")
        return Response("Internal Server Error", status=500)


@twilio_bp.route('/status', methods=['POST'])
@validate_twilio_request
def handle_call_status():
    """Handle call status change webhooks"""
    try:
        call_sid = request.form.get('CallSid')
        call_status = request.form.get('CallStatus')
        call_duration = request.form.get('CallDuration')
        
        logger.info(f"📋 Call status: {call_sid} - {call_status}")
        
        # Update call data in Redis
        redis_client = get_redis_client()
        call_data = redis_client.get(f"call:{call_sid}")
        
        if call_data:
            call_data['call_status'] = call_status
            call_data['status_timestamp'] = datetime.now(timezone.utc).isoformat()
            
            if call_duration:
                call_data['call_duration'] = call_duration
            
            # If call is completed, close any associated conversation
            if call_status in ['completed', 'busy', 'no-answer', 'failed', 'canceled']:
                call_data['call_ended'] = True
                
                # Close associated conversation
                conversation_id = redis_client.get(f"call:{call_sid}:conversation")
                if conversation_id:
                    try:
                        # Skip async conversation closing for now
                        # orchestrator = get_agent_orchestrator()
                        # await orchestrator.close_conversation(
                        #     conversation_id=conversation_id,
                        #     reason=f"Call ended with status: {call_status}"
                        # )
                        logger.info(f"Call ended - would close conversation {conversation_id} for call {call_sid}")
                    except Exception as e:
                        logger.error(f"Error closing conversation for call {call_sid}: {e}")
            
            redis_client.set(f"call:{call_sid}", call_data, expire=86400)
        
        # Return success response
        return Response("OK", status=200)
        
    except Exception as e:
        logger.error(f"Error handling call status webhook: {e}")
        return Response("Internal Server Error", status=500)


@twilio_bp.route('/ai-response', methods=['POST'])
@validate_twilio_request
def handle_ai_response():
    """Handle AI response generation during call"""
    try:
        call_sid = request.form.get('CallSid')
        speech_result = request.form.get('SpeechResult')
        
        logger.info(f"🤖 AI response request: {call_sid} - speech: {speech_result}")
        
        if not speech_result:
            # Return fallback TwiML
            twiml_response = VoiceResponse()
            twiml_response.say("I'm sorry, I didn't hear anything. Please try again or press 0 to speak with an agent.")
            twiml_response.gather(
                input='speech dtmf',
                timeout=3,
                action=request.url
            )
            return Response(str(twiml_response), content_type='application/xml')
        
        # Get conversation for this call
        redis_client = get_redis_client()
        conversation_id = redis_client.get(f"call:{call_sid}:conversation")
        
        if conversation_id:
            try:
                # Process message through orchestrator (would need async support)
                # orchestrator = get_agent_orchestrator()
                # ai_response = await orchestrator.process_message(
                #     conversation_id=conversation_id,
                #     message=speech_result,
                #     sender='customer'
                # )
                ai_response = "Thank you for your message. Let me connect you with an agent."
                
                # Generate TwiML with AI response
                twiml_response = VoiceResponse()
                twiml_response.say(ai_response)
                
                # Continue gathering input
                gather = twiml_response.gather(
                    input='speech dtmf',
                    timeout=5,
                    action=request.url
                )
                gather.say("Is there anything else I can help you with?")
                
                # Fallback if no input
                twiml_response.say("Thank you for calling. Have a great day!")
                twiml_response.hangup()
                
                logger.info(f"Generated AI response for call {call_sid}")
                return Response(str(twiml_response), content_type='application/xml')
                
            except Exception as e:
                logger.error(f"Error generating AI response for call {call_sid}: {e}")
        
        # Fallback response
        twiml_response = VoiceResponse()
        twiml_response.say("Let me transfer you to an agent who can better assist you.")
        twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
        
        return Response(str(twiml_response), content_type='application/xml')
        
    except Exception as e:
        logger.error(f"Error handling AI response webhook: {e}")
        
        # Return error TwiML
        twiml_response = VoiceResponse()
        twiml_response.say("I'm experiencing technical difficulties. Let me transfer you to an agent.")
        twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
        
        return Response(str(twiml_response), content_type='application/xml')
