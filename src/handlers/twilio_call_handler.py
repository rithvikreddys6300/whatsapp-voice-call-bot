"""
Twilio Call Handler - Manages WhatsApp call lifecycle through Twilio
Integrates with existing AI pipeline (STT, AI, TTS) via Twilio's infrastructure
"""
import asyncio
import logging
import time
from typing import Dict, Optional, List
from src.models.call import CallInfo, CallStatus, AIResponse, ConversationContext
from src.services.twilio_whatsapp_service import TwilioWhatsAppService
from src.services.ai_service import OpenAIService

logger = logging.getLogger(__name__)

class TwilioCallHandler:
    """
    Handles WhatsApp call lifecycle through Twilio with AI integration
    
    This handler bridges Twilio's WhatsApp calling with our AI pipeline:
    - Receives calls via Twilio webhooks
    - Uses Twilio's built-in STT instead of ElevenLabs
    - Processes with our AI service
    - Responds via Twilio's TTS (Polly voices)
    """
    
    def __init__(self, twilio_service: TwilioWhatsAppService, ai_service: OpenAIService):
        self.twilio_service = twilio_service
        self.ai_service = ai_service
        self.active_calls: Dict[str, CallInfo] = {}
        self.ai_responses: Dict[str, List[AIResponse]] = {}
        self.conversation_contexts: Dict[str, ConversationContext] = {}
        
        logger.info("📞 Twilio Call Handler initialized")
    
    async def handle_incoming_call(self, call_sid: str, from_number: str, to_number: str) -> str:
        """
        Handle incoming WhatsApp call via Twilio
        
        Returns TwiML response for Twilio
        """
        try:
            logger.info(f"🔔 TWILIO STEP 1: Incoming WhatsApp call {call_sid} from {from_number}")
            
            # Create call info
            call_info = CallInfo(
                call_id=call_sid,
                from_number=from_number,
                to_number=to_number,
                status=CallStatus.RINGING,
                start_time=time.time()
            )
            
            self.active_calls[call_sid] = call_info
            self.ai_responses[call_sid] = []
            self.conversation_contexts[call_sid] = ConversationContext(call_id=call_sid, messages=[])
            
            logger.info(f"✅ TWILIO STEP 2: Call {call_sid} accepted, generating TwiML")
            
            # Generate TwiML response for Twilio
            twiml_response = self.twilio_service.generate_twiml_for_incoming_call(call_sid)
            
            return twiml_response
            
        except Exception as e:
            logger.error(f"❌ Error handling incoming call {call_sid}: {str(e)}")
            # Return error TwiML
            return '<Response><Say>Sorry, there was an error. Please try again later.</Say><Hangup/></Response>'
    
    async def handle_speech_input(self, call_sid: str, speech_result: str, confidence: float) -> str:
        """
        Handle speech input from Twilio's STT and generate AI response
        
        This replaces our ElevenLabs STT with Twilio's built-in STT
        """
        try:
            logger.info(f"🎤 TWILIO STEP 3: STT from Twilio: '{speech_result}' (confidence: {confidence})")
            
            if call_sid not in self.active_calls:
                logger.error(f"❌ Call {call_sid} not found in active calls")
                return '<Response><Say>Sorry, there was an error.</Say><Hangup/></Response>'
            
            # Update call status
            self.active_calls[call_sid].status = CallStatus.IN_PROGRESS
            
            # Get conversation context
            conversation_context = self.conversation_contexts[call_sid]
            
            # STEP 4: Process with AI (same as before, but triggered by Twilio STT)
            logger.info(f"🤖 TWILIO STEP 4: Processing AI response for: '{speech_result}'")
            
            ai_response = await self.ai_service.generate_response(speech_result, conversation_context)
            
            if ai_response:
                # Store AI response
                self.ai_responses[call_sid].append(ai_response)
                
                logger.info(f"✅ TWILIO STEP 4: AI Response: '{ai_response.ai_response}' "
                           f"({ai_response.word_count} words, {ai_response.processing_time_ms:.1f}ms)")
                
                # STEP 5 & 6: Generate TwiML with AI response (Twilio handles TTS)
                logger.info(f"🔊 TWILIO STEP 5: Generating TwiML with TTS for: '{ai_response.ai_response}'")
                
                # Determine if conversation should continue
                continue_conversation = not any(
                    word in ai_response.ai_response.lower() 
                    for word in ['goodbye', 'bye', 'thank you for calling', 'have a great day']
                )
                
                twiml_response = self.twilio_service.generate_twiml_for_ai_response(
                    ai_response.ai_response, 
                    continue_conversation=continue_conversation
                )
                
                logger.info(f"✅ TWILIO STEP 6: TwiML generated, Twilio will handle TTS and streaming")
                
                return twiml_response
            else:
                logger.error(f"❌ Failed to generate AI response for '{speech_result}'")
                return self.twilio_service.generate_twiml_for_ai_response(
                    "I'm sorry, I didn't understand that. Could you please repeat?",
                    continue_conversation=True
                )
                
        except Exception as e:
            logger.error(f"❌ Error processing speech input: {str(e)}")
            return '<Response><Say>Sorry, there was an error processing your request.</Say><Hangup/></Response>'
    
    async def handle_call_status_update(self, call_sid: str, call_status: str, call_data: Dict) -> None:
        """
        Handle call status updates from Twilio
        """
        try:
            await self.twilio_service.handle_call_status_update(call_sid, call_status, call_data)
            
            if call_sid in self.active_calls:
                if call_status == 'in-progress':
                    self.active_calls[call_sid].status = CallStatus.IN_PROGRESS
                elif call_status == 'completed':
                    await self._handle_call_ended(call_sid, call_data)
                elif call_status in ['busy', 'failed', 'no-answer', 'canceled']:
                    await self._handle_call_ended(call_sid, call_data)
                    
        except Exception as e:
            logger.error(f"❌ Error handling call status update: {str(e)}")
    
    async def _handle_call_ended(self, call_sid: str, call_data: Dict) -> None:
        """
        Handle call completion and cleanup
        """
        try:
            if call_sid in self.active_calls:
                call_info = self.active_calls[call_sid]
                call_info.status = CallStatus.ENDED
                call_info.end_time = time.time()
                
                # Log call summary
                duration = call_info.get_duration()
                ai_response_count = len(self.ai_responses.get(call_sid, []))
                conversation_turns = len(self.conversation_contexts.get(call_sid, ConversationContext(call_sid, [])).messages) // 2
                
                logger.info(f"📴 Twilio call {call_sid} ended after {duration:.1f}s")
                logger.info(f"📊 Processed {ai_response_count} AI responses, {conversation_turns} conversation turns")
                
                # Calculate cost estimate
                duration_minutes = duration / 60
                cost_estimate = self.twilio_service.get_call_cost_estimate(duration_minutes)
                logger.info(f"💰 Estimated call cost: ${cost_estimate:.4f}")
                
                # Cleanup
                del self.active_calls[call_sid]
                if call_sid in self.ai_responses:
                    del self.ai_responses[call_sid]
                if call_sid in self.conversation_contexts:
                    del self.conversation_contexts[call_sid]
                    
        except Exception as e:
            logger.error(f"❌ Error handling call end: {str(e)}")
    
    async def handle_audio_stream(self, stream_data: Dict) -> Optional[Dict]:
        """
        Handle real-time audio streaming from Twilio
        
        This could be used for advanced real-time processing
        """
        try:
            await self.twilio_service.handle_audio_stream(stream_data)
            
            # Here we could integrate real-time audio processing
            # For example, real-time sentiment analysis or interruption detection
            
            return None  # No response needed for audio streams
            
        except Exception as e:
            logger.error(f"❌ Error handling audio stream: {str(e)}")
            return None
    
    async def initiate_outbound_call(self, to_whatsapp_number: str, call_id: str) -> Optional[str]:
        """
        Initiate an outbound WhatsApp call via Twilio
        """
        try:
            logger.info(f"📞 Initiating outbound WhatsApp call to {to_whatsapp_number}")
            
            call_sid = await self.twilio_service.initiate_outbound_call(to_whatsapp_number, call_id)
            
            if call_sid:
                # Create call info for outbound call
                call_info = CallInfo(
                    call_id=call_sid,
                    from_number=self.twilio_service.whatsapp_number,
                    to_number=to_whatsapp_number,
                    status=CallStatus.RINGING,
                    start_time=time.time()
                )
                
                self.active_calls[call_sid] = call_info
                self.ai_responses[call_sid] = []
                self.conversation_contexts[call_sid] = ConversationContext(call_id=call_sid, messages=[])
                
                logger.info(f"✅ Outbound call initiated: {call_sid}")
                return call_sid
            else:
                logger.error("❌ Failed to initiate outbound call")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error initiating outbound call: {str(e)}")
            return None
    
    def get_call_info(self, call_sid: str) -> Optional[Dict]:
        """Get information about a specific call"""
        if call_sid in self.active_calls:
            call_info = self.active_calls[call_sid]
            ai_responses = self.ai_responses.get(call_sid, [])
            conversation_context = self.conversation_contexts.get(call_sid)
            
            return {
                **call_info.to_dict(),
                "ai_response_count": len(ai_responses),
                "conversation_turns": len(conversation_context.messages) // 2 if conversation_context else 0,
                "recent_ai_responses": [
                    r.to_dict() for r in ai_responses[-3:]  # Last 3 AI responses
                ],
                "platform": "Twilio WhatsApp Business",
                "features_used": [
                    "Twilio STT (Speech-to-Text)",
                    "OpenAI AI Responses", 
                    "Twilio TTS (Amazon Polly)",
                    "WhatsApp Voice Calling"
                ]
            }
        return None
    
    def get_all_calls(self) -> Dict:
        """Get information about all active calls"""
        return {
            "active_calls": {
                call_sid: call_info.to_dict() 
                for call_sid, call_info in self.active_calls.items()
            },
            "total_calls": len(self.active_calls),
            "total_ai_responses": sum(
                len(responses) 
                for responses in self.ai_responses.values()
            ),
            "total_conversation_turns": sum(
                len(context.messages) // 2
                for context in self.conversation_contexts.values()
            ),
            "platform": "Twilio WhatsApp Business",
            "advantages": [
                "Built-in STT/TTS (no separate API calls needed)",
                "Robust WhatsApp integration",
                "Global reach and reliability",
                "Real-time audio streaming",
                "Comprehensive call management",
                "Cost-effective pricing"
            ]
        }
    
    def get_call_ai_responses(self, call_sid: str) -> List[Dict]:
        """Get all AI responses for a specific call"""
        ai_responses = self.ai_responses.get(call_sid, [])
        return [r.to_dict() for r in ai_responses]
    
    def get_call_conversation(self, call_sid: str) -> Dict:
        """Get complete conversation for a specific call"""
        conversation_context = self.conversation_contexts.get(call_sid)
        if conversation_context:
            return {
                **conversation_context.to_dict(),
                "platform": "Twilio WhatsApp Business",
                "stt_provider": "Twilio (Enhanced Speech Recognition)",
                "tts_provider": "Amazon Polly (via Twilio)"
            }
        return {"call_id": call_sid, "error": "No conversation found"}

# Factory function
async def create_twilio_call_handler(
    twilio_service: TwilioWhatsAppService,
    ai_service: OpenAIService
) -> TwilioCallHandler:
    """
    Create Twilio call handler with services
    """
    return TwilioCallHandler(twilio_service, ai_service)
