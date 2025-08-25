"""
Twilio WhatsApp Business Calling Service
Handles WhatsApp voice calls through Twilio's infrastructure
"""
import asyncio
import logging
import time
import json
from typing import Optional, Dict, Any, List
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Gather, Say, Stream
import aiohttp
from src.models.call import CallInfo, CallStatus

logger = logging.getLogger(__name__)

class TwilioWhatsAppService:
    """
    Twilio WhatsApp Business Calling Service
    
    Manages WhatsApp voice calls through Twilio's platform
    """
    
    def __init__(self, account_sid: str, auth_token: str, whatsapp_number: str, simulate: bool = True):
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.whatsapp_number = whatsapp_number  # Your Twilio WhatsApp number (e.g., whatsapp:+14155238886)
        self.simulate = simulate
        self.client: Optional[Client] = None
        self.webhook_base_url = "https://your-ngrok-url.ngrok.io"  # Will be updated
        
        # Twilio WhatsApp voice call pricing (per minute)
        self.pricing = {
            "inbound": 0.0,  # Free inbound
            "outbound_us": 0.0132,  # $0.0132 per minute for US
            "outbound_other": 0.0132  # Varies by region
        }
        
    async def initialize(self) -> None:
        """Initialize the Twilio WhatsApp service"""
        try:
            if not self.simulate:
                self.client = Client(self.account_sid, self.auth_token)
                await self._test_connection()
            
            logger.info("✅ Twilio WhatsApp Service initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Twilio WhatsApp service: {str(e)}")
            raise
    
    async def cleanup(self) -> None:
        """Cleanup resources"""
        logger.info("🧹 Twilio WhatsApp service cleanup completed")
    
    async def _test_connection(self) -> None:
        """Test connection to Twilio API"""
        if self.simulate:
            logger.info("🧪 Twilio WhatsApp Service running in simulation mode")
            return
        
        try:
            # Test API connection by fetching account info
            account = self.client.api.accounts(self.account_sid).fetch()
            logger.info(f"✅ Twilio API connection successful - Account: {account.friendly_name}")
        
        except Exception as e:
            logger.error(f"❌ Twilio API connection test failed: {str(e)}")
            raise
    
    def generate_twiml_for_incoming_call(self, call_id: str) -> str:
        """
        Generate TwiML response for incoming WhatsApp voice calls
        
        This TwiML will:
        1. Start a bidirectional audio stream
        2. Gather speech input
        3. Handle the voice interaction
        """
        response = VoiceResponse()
        
        # Welcome message
        response.say(
            "Hello! Welcome to our AI voice assistant. Please speak after the tone.",
            voice='Polly.Joanna',
            language='en-US'
        )
        
        # Start bidirectional audio streaming for real-time processing
        stream = Stream(
            name=f'whatsapp_stream_{call_id}',
            url=f'{self.webhook_base_url}/twilio/stream',
            track='both_tracks'  # Capture both inbound and outbound audio
        )
        response.append(stream)
        
        # Gather speech input with extended timeout for conversation
        gather = Gather(
            input='speech',
            action=f'{self.webhook_base_url}/twilio/speech',
            method='POST',
            speech_timeout='auto',
            language='en-US',
            enhanced=True  # Use enhanced speech recognition
        )
        
        gather.say(
            "I'm listening. Please tell me how I can help you today.",
            voice='Polly.Joanna'
        )
        
        response.append(gather)
        
        # Fallback if no speech detected
        response.say(
            "I didn't hear anything. Please call back if you need assistance.",
            voice='Polly.Joanna'
        )
        response.hangup()
        
        return str(response)
    
    def generate_twiml_for_ai_response(self, ai_response_text: str, continue_conversation: bool = True) -> str:
        """
        Generate TwiML to speak AI response and continue conversation
        """
        response = VoiceResponse()
        
        # Speak the AI response
        response.say(
            ai_response_text,
            voice='Polly.Joanna',
            language='en-US'
        )
        
        if continue_conversation:
            # Continue gathering input for ongoing conversation
            gather = Gather(
                input='speech',
                action=f'{self.webhook_base_url}/twilio/speech',
                method='POST',
                speech_timeout='auto',
                language='en-US',
                enhanced=True
            )
            
            gather.say(
                "Is there anything else I can help you with?",
                voice='Polly.Joanna'
            )
            
            response.append(gather)
            
            # Fallback
            response.say("Thank you for calling. Have a great day!")
            response.hangup()
        else:
            # End the conversation
            response.say("Thank you for calling. Goodbye!")
            response.hangup()
        
        return str(response)
    
    async def initiate_outbound_call(self, to_whatsapp_number: str, call_id: str) -> Optional[str]:
        """
        Initiate an outbound WhatsApp voice call
        
        Args:
            to_whatsapp_number: Target WhatsApp number (format: whatsapp:+1234567890)
            call_id: Unique call identifier
            
        Returns:
            Twilio call SID or None if failed
        """
        if self.simulate:
            logger.info(f"🧪 Simulating outbound call to {to_whatsapp_number}")
            return f"simulated_call_sid_{call_id}"
        
        try:
            # Generate TwiML for the outbound call
            twiml = self.generate_twiml_for_incoming_call(call_id)
            
            # Create the call
            call = self.client.calls.create(
                twiml=twiml,
                to=to_whatsapp_number,
                from_=self.whatsapp_number
            )
            
            logger.info(f"✅ Outbound WhatsApp call initiated: {call.sid}")
            return call.sid
            
        except Exception as e:
            logger.error(f"❌ Failed to initiate outbound call: {str(e)}")
            return None
    
    async def handle_call_status_update(self, call_sid: str, call_status: str, call_data: Dict[str, Any]) -> None:
        """
        Handle call status updates from Twilio webhooks
        
        Possible statuses: queued, ringing, in-progress, completed, busy, failed, no-answer, canceled
        """
        logger.info(f"📞 Call {call_sid} status update: {call_status}")
        
        if call_status == 'ringing':
            logger.info(f"🔔 WhatsApp call {call_sid} is ringing")
        elif call_status == 'in-progress':
            logger.info(f"🎵 WhatsApp call {call_sid} answered and in progress")
        elif call_status == 'completed':
            duration = call_data.get('CallDuration', 0)
            logger.info(f"✅ WhatsApp call {call_sid} completed after {duration} seconds")
        elif call_status in ['busy', 'failed', 'no-answer', 'canceled']:
            logger.warning(f"⚠️ WhatsApp call {call_sid} ended with status: {call_status}")
    
    async def handle_speech_input(self, speech_result: str, confidence: float, call_sid: str) -> str:
        """
        Handle speech input from Twilio and return TwiML response
        
        This is where we integrate with our AI pipeline:
        1. Receive speech from Twilio
        2. Process with AI
        3. Return TwiML with AI response
        """
        logger.info(f"🎤 Speech received from call {call_sid}: '{speech_result}' (confidence: {confidence})")
        
        # Here we would integrate with our existing AI pipeline
        # For now, simulate an AI response
        if "hello" in speech_result.lower():
            ai_response = "Hello! I'm your AI assistant. How can I help you today?"
        elif "help" in speech_result.lower():
            ai_response = "I'm here to help! I can assist with account information, answer questions, or connect you with support."
        elif "bye" in speech_result.lower() or "goodbye" in speech_result.lower():
            ai_response = "Thank you for calling. Have a wonderful day!"
            return self.generate_twiml_for_ai_response(ai_response, continue_conversation=False)
        else:
            ai_response = "I understand. Let me help you with that. Could you please provide more details?"
        
        return self.generate_twiml_for_ai_response(ai_response, continue_conversation=True)
    
    async def handle_audio_stream(self, stream_data: Dict[str, Any]) -> None:
        """
        Handle real-time audio streaming from Twilio
        
        This enables real-time audio processing for advanced use cases
        """
        event_type = stream_data.get('event')
        
        if event_type == 'connected':
            logger.info("🎵 Audio stream connected")
        elif event_type == 'start':
            logger.info("🎤 Audio stream started")
        elif event_type == 'media':
            # Real-time audio data
            payload = stream_data.get('media', {}).get('payload')
            # Here we could process real-time audio with our STT service
            logger.debug(f"📡 Received audio data: {len(payload) if payload else 0} bytes")
        elif event_type == 'stop':
            logger.info("🛑 Audio stream stopped")
    
    def get_call_cost_estimate(self, duration_minutes: float, call_type: str = "outbound_us") -> float:
        """
        Estimate call cost based on duration and type
        """
        rate = self.pricing.get(call_type, self.pricing["outbound_other"])
        return duration_minutes * rate
    
    def get_service_info(self) -> Dict[str, Any]:
        """Get service information"""
        return {
            "service": "Twilio WhatsApp Business Calling",
            "simulation_mode": self.simulate,
            "whatsapp_number": self.whatsapp_number,
            "account_sid": self.account_sid[:8] + "..." if self.account_sid else "not_set",
            "features": [
                "Inbound WhatsApp voice calls",
                "Outbound WhatsApp voice calls", 
                "Real-time audio streaming",
                "Enhanced speech recognition",
                "TwiML voice responses",
                "Call status webhooks"
            ],
            "pricing": self.pricing,
            "supported_regions": [
                "United States", "Canada", "United Kingdom", "Germany", 
                "France", "Australia", "Brazil", "India", "Many more..."
            ],
            "status": "initialized" if (self.client or self.simulate) else "not_initialized"
        }

# Factory function for easy service creation
async def create_twilio_whatsapp_service(
    account_sid: str = "test_sid", 
    auth_token: str = "test_token",
    whatsapp_number: str = "whatsapp:+14155238886",
    simulate: bool = True
) -> TwilioWhatsAppService:
    """
    Create and initialize Twilio WhatsApp service
    
    Args:
        account_sid: Twilio Account SID
        auth_token: Twilio Auth Token
        whatsapp_number: Your Twilio WhatsApp number
        simulate: Whether to run in simulation mode
        
    Returns:
        Initialized Twilio WhatsApp service
    """
    service = TwilioWhatsAppService(
        account_sid=account_sid,
        auth_token=auth_token, 
        whatsapp_number=whatsapp_number,
        simulate=simulate
    )
    await service.initialize()
    return service
