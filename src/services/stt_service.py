"""
Speech-to-Text Service using ElevenLabs API
Step 4 of WhatsApp Voice Bot Architecture
"""
import asyncio
import logging
import time
import json
import random
from typing import Optional, List, Dict, Any
import aiohttp
from src.models.call import AudioChunk, TranscriptionResult

logger = logging.getLogger(__name__)

class ElevenLabsSTTService:
    """
    ElevenLabs Speech-to-Text Service
    
    Real implementation with API key simulation for testing
    """
    
    def __init__(self, api_key: str, simulate: bool = True):
        self.api_key = api_key
        self.simulate = simulate
        self.base_url = "https://api.elevenlabs.io/v1"
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Simulation data for testing without API key
        self.simulation_phrases = [
            "Hello, I need help with my account",
            "Can you check my balance please?",
            "I want to make a payment",
            "What are your business hours?",
            "I have a question about my order",
            "Can you transfer me to support?",
            "Thank you for your help",
            "I need to update my information",
            "Is there a fee for this service?",
            "How long will this take?"
        ]
        self.phrase_index = 0
    
    async def initialize(self) -> None:
        """Initialize the STT service"""
        try:
            if not self.simulate:
                self.session = aiohttp.ClientSession(
                    headers={
                        "xi-api-key": self.api_key,
                        "Content-Type": "audio/wav"
                    },
                    timeout=aiohttp.ClientTimeout(total=10)
                )
                
                # Test API connection
                await self._test_connection()
            
            logger.info("✅ ElevenLabs STT Service initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize STT service: {str(e)}")
            raise
    
    async def cleanup(self) -> None:
        """Cleanup resources"""
        if self.session:
            await self.session.close()
            logger.info("🧹 STT service cleanup completed")
    
    async def _test_connection(self) -> None:
        """Test connection to ElevenLabs API"""
        if self.simulate:
            logger.info("🧪 STT Service running in simulation mode")
            return
        
        try:
            # Real API test - get available models
            url = f"{self.base_url}/models"
            async with self.session.get(url) as response:
                if response.status == 200:
                    logger.info("✅ ElevenLabs API connection successful")
                else:
                    raise Exception(f"API test failed with status {response.status}")
        
        except Exception as e:
            logger.error(f"❌ ElevenLabs API connection test failed: {str(e)}")
            raise
    
    async def transcribe_audio_chunk(self, audio_chunk: AudioChunk) -> Optional[TranscriptionResult]:
        """
        Transcribe audio chunk to text using ElevenLabs STT
        
        Args:
            audio_chunk: Audio chunk to transcribe
            
        Returns:
            TranscriptionResult or None if transcription failed
        """
        start_time = time.time()
        
        try:
            logger.debug(f"🎤 Processing audio chunk {audio_chunk.chunk_id} for call {audio_chunk.call_id}")
            
            if self.simulate:
                # Simulate STT processing
                result = await self._simulate_transcription(audio_chunk, start_time)
            else:
                # Real ElevenLabs STT API call
                result = await self._real_transcription(audio_chunk, start_time)
            
            if result and not result.is_empty:
                logger.info(f"📝 STT Result: '{result.text}' (confidence: {result.confidence:.2f})")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ STT transcription failed for chunk {audio_chunk.chunk_id}: {str(e)}")
            return None
    
    async def _simulate_transcription(self, audio_chunk: AudioChunk, start_time: float) -> TranscriptionResult:
        """
        Simulate STT transcription for testing without API key
        """
        # Simulate processing delay
        await asyncio.sleep(0.1 + random.uniform(0.05, 0.15))
        
        # Simulate realistic transcription behavior
        if audio_chunk.chunk_id % 3 == 0:  # Every 3rd chunk has speech
            text = self.simulation_phrases[self.phrase_index % len(self.simulation_phrases)]
            self.phrase_index += 1
            confidence = random.uniform(0.75, 0.95)
        else:  # Other chunks are silence or noise
            text = ""
            confidence = random.uniform(0.1, 0.3)
        
        processing_time = (time.time() - start_time) * 1000
        
        return TranscriptionResult(
            call_id=audio_chunk.call_id,
            chunk_id=audio_chunk.chunk_id,
            text=text,
            confidence=confidence,
            timestamp=audio_chunk.timestamp,
            processing_time_ms=processing_time,
            language="en"
        )
    
    async def _real_transcription(self, audio_chunk: AudioChunk, start_time: float) -> Optional[TranscriptionResult]:
        """
        Real ElevenLabs STT API transcription
        """
        try:
            # ElevenLabs STT API endpoint
            url = f"{self.base_url}/speech-to-text"
            
            # Prepare audio data
            # Note: ElevenLabs expects specific audio format
            audio_data = self._prepare_audio_data(audio_chunk)
            
            # API request payload
            data = {
                "model_id": "eleven_multilingual_v2",  # or another STT model
                "language": "en",
                "optimize_streaming_latency": 3,  # For real-time processing
                "output_format": "json"
            }
            
            # Make API request
            async with self.session.post(
                url,
                data=audio_data,
                params=data
            ) as response:
                
                if response.status == 200:
                    result_data = await response.json()
                    
                    processing_time = (time.time() - start_time) * 1000
                    
                    return TranscriptionResult(
                        call_id=audio_chunk.call_id,
                        chunk_id=audio_chunk.chunk_id,
                        text=result_data.get("text", ""),
                        confidence=result_data.get("confidence", 0.0),
                        timestamp=audio_chunk.timestamp,
                        processing_time_ms=processing_time,
                        language=result_data.get("language", "en")
                    )
                else:
                    error_text = await response.text()
                    logger.error(f"❌ STT API error {response.status}: {error_text}")
                    return None
        
        except Exception as e:
            logger.error(f"❌ Real STT transcription error: {str(e)}")
            return None
    
    def _prepare_audio_data(self, audio_chunk: AudioChunk) -> bytes:
        """
        Prepare audio data for ElevenLabs API
        
        ElevenLabs expects:
        - WAV format
        - 16kHz sample rate
        - 16-bit PCM
        - Mono channel
        """
        # In real implementation, convert audio_chunk.audio_data to proper format
        # For now, assume it's already in the correct format
        
        # If audio_chunk is raw PCM, convert to WAV
        if audio_chunk.format.value == "raw_pcm":
            # Convert raw PCM to WAV format
            wav_data = self._pcm_to_wav(
                audio_chunk.audio_data,
                audio_chunk.sample_rate,
                audio_chunk.channels
            )
            return wav_data
        
        return audio_chunk.audio_data
    
    def _pcm_to_wav(self, pcm_data: bytes, sample_rate: int, channels: int) -> bytes:
        """
        Convert raw PCM data to WAV format
        """
        import wave
        import io
        
        # Create WAV file in memory
        wav_buffer = io.BytesIO()
        
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(channels)
            wav_file.setsampwidth(2)  # 16-bit = 2 bytes
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(pcm_data)
        
        wav_buffer.seek(0)
        return wav_buffer.getvalue()
    
    async def transcribe_batch(self, audio_chunks: List[AudioChunk]) -> List[TranscriptionResult]:
        """
        Transcribe multiple audio chunks in parallel
        """
        tasks = [
            self.transcribe_audio_chunk(chunk)
            for chunk in audio_chunks
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out None results and exceptions
        transcriptions = []
        for result in results:
            if isinstance(result, TranscriptionResult):
                transcriptions.append(result)
            elif isinstance(result, Exception):
                logger.error(f"❌ Batch transcription error: {str(result)}")
        
        return transcriptions
    
    def get_service_info(self) -> Dict[str, Any]:
        """Get service information"""
        return {
            "service": "ElevenLabs STT",
            "simulation_mode": self.simulate,
            "api_base_url": self.base_url,
            "supported_formats": ["wav", "raw_pcm"],
            "sample_rate": 16000,
            "channels": 1,
            "status": "initialized" if (self.session or self.simulate) else "not_initialized"
        }

# Factory function for easy service creation
async def create_stt_service(api_key: str = "test_key", simulate: bool = True) -> ElevenLabsSTTService:
    """
    Create and initialize STT service
    
    Args:
        api_key: ElevenLabs API key
        simulate: Whether to run in simulation mode
        
    Returns:
        Initialized STT service
    """
    service = ElevenLabsSTTService(api_key=api_key, simulate=simulate)
    await service.initialize()
    return service
