"""
Twilio Webhook Handlers
Handles incoming webhooks from Twilio for voice calls, IVR, and recordings
"""

import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from flask import Blueprint, request, Response
from twilio.twiml import VoiceResponse
from twilio.request_validator import RequestValidator

from app.config import get_config
from app.services.twilio_client import get_twilio_client
from app.services.speech_processor import get_speech_processor
from app.services.redis_client import get_redis_client

logger = logging.getLogger(__name__)

# Create webhook blueprint
webhooks_bp = Blueprint('webhooks', __name__, url_prefix='/webhooks')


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


@webhooks_bp.route('/twilio/voice', methods=['POST'])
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


@webhooks_bp.route('/twilio/ivr', methods=['POST'])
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


@webhooks_bp.route('/twilio/agent-transfer', methods=['POST'])
@validate_twilio_request
def handle_agent_transfer():
    """Handle agent transfer requests"""
    try:
        call_sid = request.form.get('CallSid')
        
        logger.info(f"🔄 Agent transfer: {call_sid}")
        
        # Get Twilio client
        twilio_client = get_twilio_client()
        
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


@webhooks_bp.route('/twilio/main-menu', methods=['POST'])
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


@webhooks_bp.route('/twilio/survey', methods=['POST'])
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
                # Store in Redis for analytics
                redis_client = get_redis_client()
                survey_data = {
                    'call_sid': call_sid,
                    'rating': rating,
                    'timestamp': datetime.now(timezone.utc).isoformat()
                }
                redis_client.lpush('survey_responses', survey_data)
                
                # Generate thank you response
                twiml_response = VoiceResponse()
                twiml_response.say(f"Thank you for rating us {rating} out of 5. Your feedback is important to us.")
                twiml_response.say("Is there anything else we can help you with today?")
                
                # Offer to transfer to agent
                gather = twiml_response.gather(
                    num_digits=1,
                    timeout=5,
                    action=request.url_root + 'webhooks/twilio/survey-followup'
                )
                gather.say("Press 1 to speak with an agent, or press any other key to end the call.")
                
                # Default to ending call
                twiml_response.say("Thank you for calling Echo Electronics. Have a great day!")
                twiml_response.hangup()
                
            else:
                # Invalid rating
                twiml_response = VoiceResponse()
                twiml_response.say("I'm sorry, that's not a valid rating. Please press a number from 1 to 5.")
                twiml_response.redirect(request.url_root + 'webhooks/twilio/survey')
        else:
            # No or invalid input
            twiml_response = VoiceResponse()
            twiml_response.say("Thank you for your time. Have a great day!")
            twiml_response.hangup()
        
        response = Response(str(twiml_response), content_type='application/xml')
        
        logger.info(f"✅ Survey processed: {call_sid}")
        return response
        
    except Exception as e:
        logger.error(f"Error handling survey: {e}")
        
        # Return thank you TwiML
        twiml_response = VoiceResponse()
        twiml_response.say("Thank you for your feedback. Have a great day!")
        twiml_response.hangup()
        
        return Response(str(twiml_response), content_type='application/xml')


@webhooks_bp.route('/twilio/survey-followup', methods=['POST'])
@validate_twilio_request
def handle_survey_followup():
    """Handle survey followup actions"""
    try:
        call_sid = request.form.get('CallSid')
        digits = request.form.get('Digits')
        
        if digits == '1':
            # Transfer to agent
            logger.info(f"🔄 Survey followup - agent transfer: {call_sid}")
            
            twiml_response = VoiceResponse()
            twiml_response.say("Connecting you to an agent. Please hold.")
            twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
        else:
            # End call
            logger.info(f"👋 Survey followup - end call: {call_sid}")
            
            twiml_response = VoiceResponse()
            twiml_response.say("Thank you for calling Echo Electronics. Have a great day!")
            twiml_response.hangup()
        
        response = Response(str(twiml_response), content_type='application/xml')
        return response
        
    except Exception as e:
        logger.error(f"Error handling survey followup: {e}")
        
        # Default to ending call
        twiml_response = VoiceResponse()
        twiml_response.say("Thank you for calling. Goodbye!")
        twiml_response.hangup()
        
        return Response(str(twiml_response), content_type='application/xml')


@webhooks_bp.route('/twilio/status', methods=['POST'])
@validate_twilio_request
def handle_status_callback():
    """Handle call status updates"""
    try:
        call_sid = request.form.get('CallSid')
        call_status = request.form.get('CallStatus')
        call_duration = request.form.get('CallDuration')
        
        logger.info(f"📋 Status callback: {call_sid} - {call_status} (duration: {call_duration})")
        
        # Get Twilio client
        twilio_client = get_twilio_client()
        
        # Handle status update
        twilio_client.handle_call_status_update(
            call_sid, 
            call_status, 
            int(call_duration) if call_duration else None
        )
        
        logger.info(f"✅ Status callback processed: {call_sid}")
        return Response("OK", status=200)
        
    except Exception as e:
        logger.error(f"Error handling status callback: {e}")
        return Response("Internal Server Error", status=500)


@webhooks_bp.route('/twilio/recording', methods=['POST'])
@validate_twilio_request
def handle_recording_callback():
    """Handle recording available callbacks"""
    try:
        call_sid = request.form.get('CallSid')
        recording_sid = request.form.get('RecordingSid')
        recording_url = request.form.get('RecordingUrl')
        recording_status = request.form.get('RecordingStatus')
        
        logger.info(f"🎵 Recording callback: {recording_sid} for call {call_sid} - {recording_status}")
        
        if recording_status == 'completed' and recording_url:
            # Get Twilio client
            twilio_client = get_twilio_client()
            
            # Handle recording availability
            twilio_client.handle_recording_available(call_sid, recording_sid, recording_url)
        
        logger.info(f"✅ Recording callback processed: {recording_sid}")
        return Response("OK", status=200)
        
    except Exception as e:
        logger.error(f"Error handling recording callback: {e}")
        return Response("Internal Server Error", status=500)


@webhooks_bp.route('/twilio/speech', methods=['POST'])
@validate_twilio_request
def handle_speech_callback():
    """Handle speech recognition callbacks"""
    try:
        call_sid = request.form.get('CallSid')
        speech_result = request.form.get('SpeechResult')
        confidence = request.form.get('Confidence')
        
        logger.info(f"🎤 Speech callback: {call_sid} - '{speech_result}' (confidence: {confidence})")
        
        # Store speech result in Redis for processing
        redis_client = get_redis_client()
        speech_data = {
            'call_sid': call_sid,
            'speech_result': speech_result,
            'confidence': float(confidence) if confidence else 0.0,
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        redis_client.set(f"speech:{call_sid}:latest", speech_data, expire=300)
        
        # Continue with IVR processing using speech result
        twilio_client = get_twilio_client()
        twiml_response = twilio_client.handle_ivr_response(call_sid, None, speech_result)
        
        response = Response(str(twiml_response), content_type='application/xml')
        
        logger.info(f"✅ Speech callback processed: {call_sid}")
        return response
        
    except Exception as e:
        logger.error(f"Error handling speech callback: {e}")
        
        # Return fallback TwiML
        twiml_response = VoiceResponse()
        twiml_response.say("I'm sorry, I didn't understand. Let me transfer you to an agent.")
        twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
        
        return Response(str(twiml_response), content_type='application/xml')


@webhooks_bp.route('/twilio/ai-response', methods=['POST'])
@validate_twilio_request
def handle_ai_response():
    """Handle AI agent responses during calls"""
    try:
        call_sid = request.form.get('CallSid')
        customer_input = request.form.get('SpeechResult') or request.form.get('Digits')
        
        logger.info(f"🤖 AI response webhook: {call_sid} - input: '{customer_input}'")
        
        if not customer_input:
            # No input received
            twiml_response = VoiceResponse()
            twiml_response.say("I'm sorry, I didn't hear anything. Let me transfer you to an agent.")
            twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
            return Response(str(twiml_response), content_type='application/xml')
        
        # Get call data
        twilio_client = get_twilio_client()
        call_data = twilio_client.get_call_data(call_sid)
        
        if not call_data:
            logger.error(f"Call data not found for {call_sid}")
            twiml_response = VoiceResponse()
            twiml_response.say("I'm sorry, we've lost your session. Please call back.")
            twiml_response.hangup()
            return Response(str(twiml_response), content_type='application/xml')
        
        # Process with AI agent if conversation exists
        conversation_id = call_data.get('conversation_id')
        if conversation_id:
            # Get agent orchestrator
            from app.services.agent_orchestrator import get_agent_orchestrator
            orchestrator = get_agent_orchestrator()
            
            try:
                # Process customer input with AI agent
                import asyncio
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                ai_response = loop.run_until_complete(
                    orchestrator.process_message(conversation_id, customer_input)
                )
                
                # Generate TTS for AI response
                speech_processor = get_speech_processor()
                audio_data = loop.run_until_complete(
                    speech_processor.generate_speech(ai_response)
                )
                
                # Create TwiML response
                twiml_response = VoiceResponse()
                
                if audio_data:
                    # Save audio to temporary URL and play it
                    # In production, you'd upload to S3 or similar
                    twiml_response.say(ai_response)  # Fallback to TTS
                else:
                    twiml_response.say(ai_response)
                
                # Continue conversation
                gather = twiml_response.gather(
                    input='speech dtmf',
                    timeout=10,
                    speech_timeout='auto',
                    action=request.url_root + 'webhooks/twilio/ai-response'
                )
                gather.say("How can I help you further?")
                
                # Fallback if no response
                twiml_response.say("Let me transfer you to an agent for further assistance.")
                twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
                
                loop.close()
                
            except Exception as e:
                logger.error(f"Error processing AI response: {e}")
                
                twiml_response = VoiceResponse()
                twiml_response.say("I'm having trouble processing your request. Let me transfer you to an agent.")
                twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
        else:
            # No active conversation, transfer to agent
            twiml_response = VoiceResponse()
            twiml_response.say("Let me connect you with an agent who can assist you.")
            twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
        
        response = Response(str(twiml_response), content_type='application/xml')
        
        logger.info(f"✅ AI response processed: {call_sid}")
        return response
        
    except Exception as e:
        logger.error(f"Error handling AI response: {e}")
        
        # Return error TwiML
        twiml_response = VoiceResponse()
        twiml_response.say("I'm sorry, we're experiencing technical difficulties. Let me transfer you to an agent.")
        twiml_response.redirect(request.url_root + 'webhooks/twilio/agent-transfer')
        
        return Response(str(twiml_response), content_type='application/xml')


@webhooks_bp.route('/health', methods=['GET'])
def webhook_health_check():
    """Health check endpoint for webhooks"""
    try:
        twilio_client = get_twilio_client()
        twilio_healthy = twilio_client.health_check()
        
        speech_processor = get_speech_processor()
        
        # Run speech processor health check in async context
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            speech_healthy = loop.run_until_complete(speech_processor.health_check())
        finally:
            loop.close()
        
        status = {
            'status': 'healthy' if (twilio_healthy and speech_healthy) else 'unhealthy',
            'twilio': 'healthy' if twilio_healthy else 'unhealthy',
            'speech_processor': 'healthy' if speech_healthy else 'unhealthy',
            'timestamp': datetime.now(timezone.utc).isoformat()
        }
        
        return status, 200 if (twilio_healthy and speech_healthy) else 503
        
    except Exception as e:
        logger.error(f"Webhook health check error: {e}")
        return {'status': 'error', 'message': str(e)}, 500
