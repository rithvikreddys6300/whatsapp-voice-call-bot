"""
Call Handler - Manages WhatsApp call lifecycle with STT, AI, TTS, and Streaming integration
"""
import asyncio
import logging
import time
from typing import Dict, Optional, List
from src.models.call import CallInfo, CallStatus, AudioChunk, AudioFormat, TranscriptionResult, AIResponse, ConversationContext
from src.services.stt_service import ElevenLabsSTTService
from src.services.ai_service import OpenAIService
from src.services.tts_service import ElevenLabsTTSService, AudioResponse
from src.services.whatsapp_streaming_service import WhatsAppStreamingService, StreamingResponse

logger = logging.getLogger(__name__)

class CallHandler:
    """
    Handles WhatsApp call lifecycle and audio processing with STT, AI, TTS, and Streaming
    """
    
    def __init__(self, stt_service: ElevenLabsSTTService, ai_service: OpenAIService, 
                 tts_service: ElevenLabsTTSService, streaming_service: WhatsAppStreamingService):
        self.stt_service = stt_service
        self.ai_service = ai_service
        self.tts_service = tts_service
        self.streaming_service = streaming_service
        self.active_calls: Dict[str, CallInfo] = {}
        self.transcription_buffer: Dict[str, List[TranscriptionResult]] = {}
        self.ai_responses: Dict[str, List[AIResponse]] = {}
        self.audio_responses: Dict[str, List[AudioResponse]] = {}
        self.streaming_responses: Dict[str, List[StreamingResponse]] = {}
        self.conversation_contexts: Dict[str, ConversationContext] = {}
        
    async def handle_incoming_call(self, call_id: str, from_number: str, to_number: str) -> bool:
        """
        STEP 1 & 2: Handle incoming WhatsApp call and accept it
        """
        try:
            logger.info(f"🔔 STEP 1: Incoming call {call_id} from {from_number}")
            
            # Create call info
            call_info = CallInfo.create_new(call_id, from_number, to_number)
            self.active_calls[call_id] = call_info
            
            # STEP 2: Accept the call (simulate WhatsApp API)
            success = await self._accept_whatsapp_call(call_id, from_number)
            
            if success:
                call_info.accept_call()
                logger.info(f"✅ STEP 2: Successfully accepted call {call_id}")
                return True
            else:
                # Remove failed call
                del self.active_calls[call_id]
                return False
                
        except Exception as e:
            logger.error(f"❌ Error handling incoming call {call_id}: {str(e)}")
            return False
    
    async def start_audio_streaming(self, call_id: str) -> bool:
        """
        STEP 3 & 4: Start audio streaming and STT processing
        """
        if call_id not in self.active_calls:
            logger.error(f"❌ Call {call_id} not found for audio streaming")
            return False
        
        try:
            call_info = self.active_calls[call_id]
            call_info.start_streaming()
            
            # Initialize all processing buffers
            self.transcription_buffer[call_id] = []
            self.ai_responses[call_id] = []
            self.audio_responses[call_id] = []
            self.streaming_responses[call_id] = []
            self.conversation_contexts[call_id] = ConversationContext(call_id=call_id, messages=[])
            
            logger.info(f"🎵 STEP 3: Starting audio streaming for call {call_id}")
            logger.info(f"🎤 STEP 4: STT processing ready for call {call_id}")
            
            # Start audio processing task
            asyncio.create_task(self._process_audio_stream(call_id))
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error starting audio streaming for {call_id}: {str(e)}")
            return False
    
    async def end_call(self, call_id: str) -> bool:
        """
        End call and cleanup resources
        """
        if call_id not in self.active_calls:
            logger.warning(f"⚠️ Call {call_id} not found for ending")
            return False
        
        try:
            call_info = self.active_calls[call_id]
            call_info.end_call()
            
            # Stop any active streaming
            await self.streaming_service.stop_streaming(call_id)
            
            # Log call summary
            duration = call_info.get_duration()
            transcription_count = len(self.transcription_buffer.get(call_id, []))
            ai_response_count = len(self.ai_responses.get(call_id, []))
            audio_response_count = len(self.audio_responses.get(call_id, []))
            streaming_count = len(self.streaming_responses.get(call_id, []))
            
            logger.info(f"📴 Call {call_id} ended after {duration:.1f}s")
            logger.info(f"📊 Processed {transcription_count} transcriptions, {ai_response_count} AI responses, "
                       f"{audio_response_count} TTS conversions, {streaming_count} audio streams")
            
            # Cleanup
            del self.active_calls[call_id]
            if call_id in self.transcription_buffer:
                del self.transcription_buffer[call_id]
            if call_id in self.ai_responses:
                del self.ai_responses[call_id]
            if call_id in self.audio_responses:
                del self.audio_responses[call_id]
            if call_id in self.streaming_responses:
                del self.streaming_responses[call_id]
            if call_id in self.conversation_contexts:
                del self.conversation_contexts[call_id]
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Error ending call {call_id}: {str(e)}")
            return False
    
    async def _accept_whatsapp_call(self, call_id: str, from_number: str) -> bool:
        """
        STEP 2: Accept WhatsApp call via API (simulated)
        """
        try:
            logger.info(f"🔄 STEP 2: Accepting WhatsApp call {call_id}...")
            
            # Simulate API call delay
            await asyncio.sleep(0.5)
            
            # In real implementation:
            # url = f"https://graph.facebook.com/v18.0/{phone_number_id}/calls/{call_id}"
            # payload = {"action": "accept"}
            # response = requests.post(url, headers=headers, json=payload)
            # return response.status_code == 200
            
            # Simulate success
            logger.info(f"📋 STEP 2: Call {call_id} accepted, transitioning to in-progress")
            return True
            
        except Exception as e:
            logger.error(f"❌ STEP 2: Failed to accept call {call_id}: {str(e)}")
            return False
    
    async def _process_audio_stream(self, call_id: str) -> None:
        """
        STEP 3 & 4: Process audio stream with STT integration
        """
        try:
            call_info = self.active_calls[call_id]
            chunk_count = 0
            
            logger.info(f"🎵 Starting audio stream processing for call {call_id}")
            
            while call_info.audio_streaming and call_id in self.active_calls:
                chunk_count += 1
                
                # STEP 3: Simulate receiving audio chunk from WhatsApp
                audio_chunk = await self._receive_audio_chunk(call_id, chunk_count)
                
                if audio_chunk:
                    # STEP 4: Process audio chunk through STT
                    await self._process_audio_chunk_stt(audio_chunk)
                
                # Process every 100ms (10 chunks per second)
                await asyncio.sleep(0.1)
                
                # Demo limit: stop after 30 seconds
                if chunk_count >= 300:
                    logger.info(f"🔚 Demo: Stopping audio processing after 30 seconds")
                    break
                    
        except Exception as e:
            logger.error(f"❌ Error in audio stream processing for {call_id}: {str(e)}")
    
    async def _receive_audio_chunk(self, call_id: str, chunk_id: int) -> Optional[AudioChunk]:
        """
        STEP 3: Simulate receiving audio chunk from WhatsApp
        """
        try:
            # Simulate audio data (in real implementation, this comes from WhatsApp stream)
            # Generate realistic audio chunk size for 100ms of 16kHz mono audio
            chunk_size = int(16000 * 0.1 * 2)  # 100ms * sample_rate * 2 bytes per sample
            simulated_audio_data = b'\x00' * chunk_size  # Silence for simulation
            
            audio_chunk = AudioChunk(
                call_id=call_id,
                chunk_id=chunk_id,
                audio_data=simulated_audio_data,
                timestamp=time.time(),
                format=AudioFormat.RAW_PCM,
                sample_rate=16000,
                channels=1
            )
            
            # Log every 10th chunk (every second)
            if chunk_id % 10 == 0:
                logger.debug(f"🎤 STEP 3: Received audio chunk #{chunk_id} ({audio_chunk.size_bytes} bytes)")
            
            return audio_chunk
            
        except Exception as e:
            logger.error(f"❌ Error receiving audio chunk {chunk_id}: {str(e)}")
            return None
    
    async def _process_audio_chunk_stt(self, audio_chunk: AudioChunk) -> None:
        """
        STEP 4: Process audio chunk through STT service
        """
        try:
            # Send audio chunk to STT service
            transcription = await self.stt_service.transcribe_audio_chunk(audio_chunk)
            
            if transcription:
                # Store transcription
                if audio_chunk.call_id in self.transcription_buffer:
                    self.transcription_buffer[audio_chunk.call_id].append(transcription)
                
                # Log meaningful transcriptions and process with AI
                if not transcription.is_empty and transcription.is_confident:
                    logger.info(f"🗣️ STEP 4: STT Transcription: '{transcription.text}' "
                              f"(confidence: {transcription.confidence:.2f}, "
                              f"processing: {transcription.processing_time_ms:.1f}ms)")
                    
                    # STEP 5: Process with AI
                    await self._process_with_ai(transcription)
            
        except Exception as e:
            logger.error(f"❌ STEP 4: STT processing error for chunk {audio_chunk.chunk_id}: {str(e)}")
    
    async def _process_with_ai(self, transcription: TranscriptionResult) -> None:
        """
        STEP 5: Process transcription with AI to generate response
        """
        try:
            call_id = transcription.call_id
            user_input = transcription.text
            
            # Get conversation context
            conversation_context = self.conversation_contexts.get(call_id)
            if not conversation_context:
                logger.error(f"❌ No conversation context found for call {call_id}")
                return
            
            logger.info(f"🤖 STEP 5: Processing AI response for: '{user_input}'")
            
            # Generate AI response
            ai_response = await self.ai_service.generate_response(user_input, conversation_context)
            
            if ai_response:
                # Store AI response
                if call_id in self.ai_responses:
                    self.ai_responses[call_id].append(ai_response)
                
                logger.info(f"✅ STEP 5: AI Response: '{ai_response.ai_response}' "
                           f"({ai_response.word_count} words, {ai_response.processing_time_ms:.1f}ms)")
                
                # Check if response is suitable for speech
                if ai_response.is_suitable_for_speech:
                    logger.info(f"🎤 Ready for STEP 6: TTS conversion of '{ai_response.ai_response}'")
                    
                    # STEP 6: Convert to speech and STEP 7: Stream to WhatsApp
                    await self._process_with_tts_and_streaming(ai_response)
                else:
                    logger.warning(f"⚠️ AI response too long for speech ({ai_response.word_count} words)")
            else:
                logger.error(f"❌ STEP 5: Failed to generate AI response for '{user_input}'")
                
        except Exception as e:
            logger.error(f"❌ STEP 5: AI processing error: {str(e)}")
    
    async def _process_with_tts_and_streaming(self, ai_response: AIResponse) -> None:
        """
        STEP 6 & 7: Convert AI response to speech and stream to WhatsApp
        """
        try:
            call_id = ai_response.call_id
            
            # STEP 6: Convert text to speech
            logger.info(f"🔊 STEP 6: Converting AI response to speech...")
            audio_response = await self.tts_service.text_to_speech(ai_response)
            
            if audio_response:
                # Store audio response
                if call_id in self.audio_responses:
                    self.audio_responses[call_id].append(audio_response)
                
                logger.info(f"✅ STEP 6: TTS completed - {audio_response.audio_size_bytes} bytes, "
                           f"{audio_response.audio_duration_ms:.1f}ms audio")
                
                # STEP 7: Stream audio to WhatsApp call
                logger.info(f"🎯 STEP 7: Streaming audio response to WhatsApp call...")
                streaming_response = await self.streaming_service.stream_audio_to_call(call_id, audio_response)
                
                if streaming_response:
                    # Store streaming response
                    if call_id in self.streaming_responses:
                        self.streaming_responses[call_id].append(streaming_response)
                    
                    logger.info(f"✅ STEP 7: Audio streaming completed - "
                               f"{streaming_response.chunks_sent} chunks, "
                               f"{streaming_response.total_bytes_sent} bytes")
                    
                    logger.info(f"🎵 User should now hear: '{ai_response.ai_response}'")
                else:
                    logger.error(f"❌ STEP 7: Failed to stream audio for call {call_id}")
            else:
                logger.error(f"❌ STEP 6: Failed to convert AI response to speech for call {call_id}")
                
        except Exception as e:
            logger.error(f"❌ TTS and streaming processing error: {str(e)}")
    
    def get_call_info(self, call_id: str) -> Optional[Dict]:
        """Get information about a specific call"""
        if call_id in self.active_calls:
            call_info = self.active_calls[call_id]
            transcriptions = self.transcription_buffer.get(call_id, [])
            ai_responses = self.ai_responses.get(call_id, [])
            audio_responses = self.audio_responses.get(call_id, [])
            streaming_responses = self.streaming_responses.get(call_id, [])
            conversation_context = self.conversation_contexts.get(call_id)
            
            return {
                **call_info.to_dict(),
                "transcription_count": len(transcriptions),
                "ai_response_count": len(ai_responses),
                "audio_response_count": len(audio_responses),
                "streaming_count": len(streaming_responses),
                "conversation_turns": len(conversation_context.messages) // 2 if conversation_context else 0,
                "recent_transcriptions": [
                    t.to_dict() for t in transcriptions[-2:]  # Last 2 transcriptions
                ],
                "recent_ai_responses": [
                    r.to_dict() for r in ai_responses[-2:]  # Last 2 AI responses
                ],
                "recent_audio_responses": [
                    a.to_dict() for a in audio_responses[-2:]  # Last 2 audio responses
                ],
                "recent_streaming": [
                    s.to_dict() for s in streaming_responses[-2:]  # Last 2 streaming responses
                ]
            }
        return None
    
    def get_all_calls(self) -> Dict:
        """Get information about all active calls"""
        return {
            "active_calls": {
                call_id: call_info.to_dict() 
                for call_id, call_info in self.active_calls.items()
            },
            "total_calls": len(self.active_calls),
            "total_transcriptions": sum(
                len(transcriptions) 
                for transcriptions in self.transcription_buffer.values()
            ),
            "total_ai_responses": sum(
                len(responses) 
                for responses in self.ai_responses.values()
            ),
            "total_audio_responses": sum(
                len(responses) 
                for responses in self.audio_responses.values()
            ),
            "total_streaming_responses": sum(
                len(responses) 
                for responses in self.streaming_responses.values()
            ),
            "total_conversation_turns": sum(
                len(context.messages) // 2
                for context in self.conversation_contexts.values()
            )
        }
    
    def get_call_transcriptions(self, call_id: str) -> List[Dict]:
        """Get all transcriptions for a specific call"""
        transcriptions = self.transcription_buffer.get(call_id, [])
        return [t.to_dict() for t in transcriptions]
    
    def get_call_ai_responses(self, call_id: str) -> List[Dict]:
        """Get all AI responses for a specific call"""
        ai_responses = self.ai_responses.get(call_id, [])
        return [r.to_dict() for r in ai_responses]
    
    def get_call_conversation(self, call_id: str) -> Dict:
        """Get complete conversation for a specific call"""
        conversation_context = self.conversation_contexts.get(call_id)
        if conversation_context:
            return conversation_context.to_dict()
        return {"call_id": call_id, "error": "No conversation found"}
    
    def get_call_audio_responses(self, call_id: str) -> List[Dict]:
        """Get all TTS audio responses for a specific call"""
        audio_responses = self.audio_responses.get(call_id, [])
        return [a.to_dict() for a in audio_responses]
    
    def get_call_streaming_responses(self, call_id: str) -> List[Dict]:
        """Get all streaming responses for a specific call"""
        streaming_responses = self.streaming_responses.get(call_id, [])
        return [s.to_dict() for s in streaming_responses]
