"""
Text-to-Speech Service using ElevenLabs API
Step 6 of WhatsApp Voice Bot Architecture
"""
import asyncio
import logging
import time
import json
import random
import uuid
from typing import Optional, Dict, Any, AsyncGenerator
import aiohttp
from src.models.call import AIResponse

logger = logging.getLogger(__name__)

class AudioResponse:
    """Represents TTS audio response"""
    
    def __init__(self, response_id: str, call_id: str, text: str, audio_data: bytes, 
                 processing_time_ms: float, voice_id: str = "default"):
        self.response_id = response_id
        self.call_id = call_id
        self.text = text
        self.audio_data = audio_data
        self.processing_time_ms = processing_time_ms
        self.voice_id = voice_id
        self.timestamp = time.time()
        self.audio_duration_ms = len(audio_data) * 8 / 16000 * 1000  # Estimate for 16kHz audio
        
    @property
    def audio_size_bytes(self) -> int:
        """Get audio data size in bytes"""
        return len(self.audio_data)
    
    @property
    def is_valid(self) -> bool:
        """Check if audio response is valid"""
        return len(self.audio_data) > 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "response_id": self.response_id,
            "call_id": self.call_id,
            "text": self.text,
            "audio_size_bytes": self.audio_size_bytes,
            "processing_time_ms": self.processing_time_ms,
            "voice_id": self.voice_id,
            "timestamp": self.timestamp,
            "audio_duration_ms": self.audio_duration_ms,
            "is_valid": self.is_valid
        }

class ElevenLabsTTSService:
    """
    ElevenLabs Text-to-Speech Service
    
    Real implementation with API key simulation for testing
    """
    
    def __init__(self, api_key: str, simulate: bool = True):
        self.api_key = api_key
        self.simulate = simulate
        self.session: Optional[aiohttp.ClientSession] = None
        self.voice_id = "21m00Tcm4TlvDq8ikWAM"  # Default ElevenLabs voice
        self.model_id = "eleven_monolingual_v1"
        
        # Voice settings for natural speech
        self.voice_settings = {
            "stability": 0.75,
            "similarity_boost": 0.75,
            "style": 0.0,
            "use_speaker_boost": True
        }
        
        # Simulation audio patterns (representing different audio lengths)
        self.simulation_patterns = {
            "short": b"AUDIO_SHORT_" + b"x" * 1000,      # ~1KB for short responses
            "medium": b"AUDIO_MEDIUM_" + b"x" * 3000,    # ~3KB for medium responses  
            "long": b"AUDIO_LONG_" + b"x" * 5000,        # ~5KB for long responses
        }
    
    async def initialize(self) -> None:
        """Initialize the TTS service"""
        try:
            if not self.simulate:
                self.session = aiohttp.ClientSession()
                await self._test_connection()
            
            logger.info("✅ ElevenLabs TTS Service initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize TTS service: {str(e)}")
            raise
    
    async def cleanup(self) -> None:
        """Cleanup resources"""
        if self.session:
            await self.session.close()
            logger.info("🧹 TTS service cleanup completed")
    
    async def _test_connection(self) -> None:
        """Test connection to ElevenLabs API"""
        if self.simulate:
            logger.info("🧪 TTS Service running in simulation mode")
            return
        
        try:
            # Test API connection with voices endpoint
            url = "https://api.elevenlabs.io/v1/voices"
            headers = {"xi-api-key": self.api_key}
            
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    logger.info("✅ ElevenLabs TTS API connection successful")
                else:
                    raise Exception(f"API returned status {response.status}")
        
        except Exception as e:
            logger.error(f"❌ ElevenLabs TTS API connection test failed: {str(e)}")
            raise
    
    async def text_to_speech(self, ai_response: AIResponse) -> Optional[AudioResponse]:
        """
        Convert AI response text to speech audio
        
        Args:
            ai_response: AI response object containing text to convert
            
        Returns:
            AudioResponse or None if conversion failed
        """
        start_time = time.time()
        audio_response_id = str(uuid.uuid4())[:8]
        
        try:
            logger.info(f"🔊 STEP 6: Converting text to speech: '{ai_response.ai_response}'")
            
            if self.simulate:
                # Simulate TTS conversion
                audio_data = await self._simulate_tts(ai_response.ai_response)
            else:
                # Real ElevenLabs API call
                audio_data = await self._real_tts(ai_response.ai_response)
            
            if not audio_data:
                return None
            
            processing_time = (time.time() - start_time) * 1000
            
            # Create audio response object
            audio_response = AudioResponse(
                response_id=audio_response_id,
                call_id=ai_response.call_id,
                text=ai_response.ai_response,
                audio_data=audio_data,
                processing_time_ms=processing_time,
                voice_id=self.voice_id
            )
            
            logger.info(f"✅ STEP 6: TTS Audio generated: {audio_response.audio_size_bytes} bytes "
                       f"({audio_response.audio_duration_ms:.1f}ms audio, {processing_time:.1f}ms processing)")
            
            return audio_response
            
        except Exception as e:
            logger.error(f"❌ TTS conversion failed: {str(e)}")
            return None
    
    async def _simulate_tts(self, text: str) -> bytes:
        """
        Simulate TTS conversion for testing without API key
        """
        # Simulate processing delay based on text length
        processing_delay = 0.1 + (len(text) / 100) + random.uniform(0.05, 0.15)
        await asyncio.sleep(processing_delay)
        
        # Determine audio size based on text length
        word_count = len(text.split())
        if word_count <= 8:
            pattern_key = "short"
        elif word_count <= 15:
            pattern_key = "medium"
        else:
            pattern_key = "long"
        
        # Generate simulated audio data
        base_audio = self.simulation_patterns[pattern_key]
        
        # Add some variation based on text content
        text_hash = hash(text) % 1000
        variation = f"_HASH_{text_hash}_".encode()
        
        return base_audio + variation
    
    async def _real_tts(self, text: str) -> Optional[bytes]:
        """
        Real ElevenLabs API TTS conversion
        """
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}"
            
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": self.api_key
            }
            
            data = {
                "text": text,
                "model_id": self.model_id,
                "voice_settings": self.voice_settings
            }
            
            async with self.session.post(url, headers=headers, json=data) as response:
                if response.status == 200:
                    audio_data = await response.read()
                    return audio_data
                else:
                    error_text = await response.text()
                    logger.error(f"❌ TTS API error {response.status}: {error_text}")
                    return None
        
        except Exception as e:
            logger.error(f"❌ Real TTS conversion error: {str(e)}")
            return None
    
    async def batch_text_to_speech(self, ai_responses: list[AIResponse]) -> list[AudioResponse]:
        """
        Convert multiple AI responses to speech (for batch processing)
        """
        tasks = [
            self.text_to_speech(ai_response)
            for ai_response in ai_responses
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out None results and exceptions
        audio_responses = []
        for result in results:
            if isinstance(result, AudioResponse):
                audio_responses.append(result)
            elif isinstance(result, Exception):
                logger.error(f"❌ Batch TTS conversion error: {str(result)}")
        
        return audio_responses
    
    def get_service_info(self) -> Dict[str, Any]:
        """Get service information"""
        return {
            "service": "ElevenLabs TTS",
            "simulation_mode": self.simulate,
            "voice_id": self.voice_id,
            "model_id": self.model_id,
            "voice_settings": self.voice_settings,
            "supported_formats": ["mp3", "wav", "pcm"],
            "max_characters": 5000,
            "status": "initialized" if (self.session or self.simulate) else "not_initialized"
        }
    
    async def get_available_voices(self) -> Dict[str, Any]:
        """Get available voices from ElevenLabs"""
        if self.simulate:
            return {
                "voices": [
                    {"voice_id": "21m00Tcm4TlvDq8ikWAM", "name": "Rachel", "category": "premade"},
                    {"voice_id": "AZnzlk1XvdvUeBnXmlld", "name": "Domi", "category": "premade"},
                    {"voice_id": "EXAVITQu4vr4xnSDxMaL", "name": "Bella", "category": "premade"}
                ],
                "simulation_mode": True
            }
        
        try:
            url = "https://api.elevenlabs.io/v1/voices"
            headers = {"xi-api-key": self.api_key}
            
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    return data
                else:
                    return {"error": f"API returned status {response.status}"}
        
        except Exception as e:
            return {"error": str(e)}

# Factory function for easy service creation
async def create_tts_service(api_key: str = "test_key", simulate: bool = True) -> ElevenLabsTTSService:
    """
    Create and initialize TTS service
    
    Args:
        api_key: ElevenLabs API key
        simulate: Whether to run in simulation mode
        
    Returns:
        Initialized TTS service
    """
    service = ElevenLabsTTSService(api_key=api_key, simulate=simulate)
    await service.initialize()
    return service
