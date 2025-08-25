"""
WhatsApp Audio Streaming Service
Step 7 of WhatsApp Voice Bot Architecture - Stream audio responses back to caller
"""
import asyncio
import logging
import time
import json
from typing import Optional, Dict, Any, List
import aiohttp
from src.services.tts_service import AudioResponse

logger = logging.getLogger(__name__)

class StreamingResponse:
    """Represents a streaming response to WhatsApp"""
    
    def __init__(self, call_id: str, audio_response: AudioResponse, stream_id: str):
        self.call_id = call_id
        self.audio_response = audio_response
        self.stream_id = stream_id
        self.timestamp = time.time()
        self.chunks_sent = 0
        self.total_bytes_sent = 0
        self.streaming_duration_ms = 0
        self.status = "pending"  # pending, streaming, completed, failed
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "call_id": self.call_id,
            "stream_id": self.stream_id,
            "audio_response_id": self.audio_response.response_id,
            "text": self.audio_response.text,
            "chunks_sent": self.chunks_sent,
            "total_bytes_sent": self.total_bytes_sent,
            "streaming_duration_ms": self.streaming_duration_ms,
            "status": self.status,
            "timestamp": self.timestamp
        }

class WhatsAppStreamingService:
    """
    WhatsApp Audio Streaming Service
    
    Handles streaming TTS audio responses back to WhatsApp callers
    """
    
    def __init__(self, whatsapp_token: str, simulate: bool = True):
        self.whatsapp_token = whatsapp_token
        self.simulate = simulate
        self.session: Optional[aiohttp.ClientSession] = None
        self.base_url = "https://graph.facebook.com/v18.0"
        self.chunk_size = 1024  # 1KB chunks for streaming
        
        # Track active streams
        self.active_streams: Dict[str, StreamingResponse] = {}
    
    async def initialize(self) -> None:
        """Initialize the streaming service"""
        try:
            if not self.simulate:
                self.session = aiohttp.ClientSession()
                await self._test_connection()
            
            logger.info("✅ WhatsApp Streaming Service initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize WhatsApp streaming service: {str(e)}")
            raise
    
    async def cleanup(self) -> None:
        """Cleanup resources"""
        if self.session:
            await self.session.close()
            logger.info("🧹 WhatsApp streaming service cleanup completed")
    
    async def _test_connection(self) -> None:
        """Test connection to WhatsApp Business API"""
        if self.simulate:
            logger.info("🧪 WhatsApp Streaming Service running in simulation mode")
            return
        
        try:
            # Test API connection with a simple request
            url = f"{self.base_url}/me"
            headers = {"Authorization": f"Bearer {self.whatsapp_token}"}
            
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    logger.info("✅ WhatsApp Business API connection successful")
                else:
                    raise Exception(f"API returned status {response.status}")
        
        except Exception as e:
            logger.error(f"❌ WhatsApp Business API connection test failed: {str(e)}")
            raise
    
    async def stream_audio_to_call(self, call_id: str, audio_response: AudioResponse) -> Optional[StreamingResponse]:
        """
        Stream TTS audio response back to WhatsApp call
        
        Args:
            call_id: WhatsApp call ID
            audio_response: TTS audio response to stream
            
        Returns:
            StreamingResponse or None if streaming failed
        """
        stream_id = f"stream_{call_id}_{audio_response.response_id}"
        start_time = time.time()
        
        try:
            logger.info(f"🎯 STEP 7: Streaming audio to WhatsApp call {call_id}")
            logger.info(f"📡 Audio size: {audio_response.audio_size_bytes} bytes, "
                       f"Duration: {audio_response.audio_duration_ms:.1f}ms")
            
            # Create streaming response tracker
            streaming_response = StreamingResponse(call_id, audio_response, stream_id)
            self.active_streams[stream_id] = streaming_response
            
            if self.simulate:
                # Simulate streaming to WhatsApp
                success = await self._simulate_streaming(streaming_response)
            else:
                # Real WhatsApp API streaming
                success = await self._real_streaming(streaming_response)
            
            streaming_response.streaming_duration_ms = (time.time() - start_time) * 1000
            
            if success:
                streaming_response.status = "completed"
                logger.info(f"✅ STEP 7: Audio streaming completed for call {call_id}")
                logger.info(f"📊 Streamed {streaming_response.chunks_sent} chunks, "
                           f"{streaming_response.total_bytes_sent} bytes in "
                           f"{streaming_response.streaming_duration_ms:.1f}ms")
            else:
                streaming_response.status = "failed"
                logger.error(f"❌ STEP 7: Audio streaming failed for call {call_id}")
            
            return streaming_response
            
        except Exception as e:
            logger.error(f"❌ Audio streaming error for call {call_id}: {str(e)}")
            if stream_id in self.active_streams:
                self.active_streams[stream_id].status = "failed"
            return None
        finally:
            # Cleanup completed streams after a delay
            asyncio.create_task(self._cleanup_stream(stream_id, delay=30))
    
    async def _simulate_streaming(self, streaming_response: StreamingResponse) -> bool:
        """
        Simulate streaming audio to WhatsApp for testing
        """
        try:
            streaming_response.status = "streaming"
            audio_data = streaming_response.audio_response.audio_data
            
            # Simulate streaming in chunks
            total_chunks = (len(audio_data) + self.chunk_size - 1) // self.chunk_size
            
            for i in range(total_chunks):
                start_idx = i * self.chunk_size
                end_idx = min(start_idx + self.chunk_size, len(audio_data))
                chunk = audio_data[start_idx:end_idx]
                
                # Simulate network delay
                await asyncio.sleep(0.01)  # 10ms per chunk
                
                streaming_response.chunks_sent += 1
                streaming_response.total_bytes_sent += len(chunk)
                
                # Log progress for larger files
                if total_chunks > 10 and i % (total_chunks // 5) == 0:
                    progress = (i / total_chunks) * 100
                    logger.debug(f"📡 Streaming progress: {progress:.1f}% ({streaming_response.chunks_sent}/{total_chunks} chunks)")
            
            # Simulate final confirmation from WhatsApp
            await asyncio.sleep(0.05)
            
            logger.info(f"🎵 Simulated audio playback to caller on call {streaming_response.call_id}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Simulation streaming error: {str(e)}")
            return False
    
    async def _real_streaming(self, streaming_response: StreamingResponse) -> bool:
        """
        Real WhatsApp API audio streaming
        """
        try:
            # This would implement the actual WhatsApp Business Platform Calling API
            # for streaming audio back to the caller
            
            call_id = streaming_response.call_id
            audio_data = streaming_response.audio_response.audio_data
            
            # WhatsApp Calling API endpoint (example structure)
            url = f"{self.base_url}/{call_id}/audio"
            headers = {
                "Authorization": f"Bearer {self.whatsapp_token}",
                "Content-Type": "audio/mpeg"
            }
            
            streaming_response.status = "streaming"
            
            # Stream audio in chunks
            total_chunks = (len(audio_data) + self.chunk_size - 1) // self.chunk_size
            
            for i in range(total_chunks):
                start_idx = i * self.chunk_size
                end_idx = min(start_idx + self.chunk_size, len(audio_data))
                chunk = audio_data[start_idx:end_idx]
                
                # Send chunk to WhatsApp
                async with self.session.post(url, headers=headers, data=chunk) as response:
                    if response.status != 200:
                        logger.error(f"❌ Chunk {i} failed with status {response.status}")
                        return False
                
                streaming_response.chunks_sent += 1
                streaming_response.total_bytes_sent += len(chunk)
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Real streaming error: {str(e)}")
            return False
    
    async def _cleanup_stream(self, stream_id: str, delay: int = 30) -> None:
        """Cleanup completed stream after delay"""
        await asyncio.sleep(delay)
        if stream_id in self.active_streams:
            del self.active_streams[stream_id]
            logger.debug(f"🧹 Cleaned up stream {stream_id}")
    
    async def stop_streaming(self, call_id: str) -> bool:
        """
        Stop all active streaming for a call
        """
        try:
            streams_to_stop = [
                stream_id for stream_id, stream_resp in self.active_streams.items()
                if stream_resp.call_id == call_id and stream_resp.status == "streaming"
            ]
            
            for stream_id in streams_to_stop:
                self.active_streams[stream_id].status = "stopped"
                logger.info(f"🛑 Stopped streaming {stream_id} for call {call_id}")
            
            return len(streams_to_stop) > 0
            
        except Exception as e:
            logger.error(f"❌ Error stopping streaming for call {call_id}: {str(e)}")
            return False
    
    def get_active_streams(self) -> Dict[str, Dict[str, Any]]:
        """Get information about active streams"""
        return {
            stream_id: stream_resp.to_dict()
            for stream_id, stream_resp in self.active_streams.items()
        }
    
    def get_call_streams(self, call_id: str) -> List[Dict[str, Any]]:
        """Get all streams for a specific call"""
        return [
            stream_resp.to_dict()
            for stream_resp in self.active_streams.values()
            if stream_resp.call_id == call_id
        ]
    
    def get_service_info(self) -> Dict[str, Any]:
        """Get service information"""
        return {
            "service": "WhatsApp Audio Streaming",
            "simulation_mode": self.simulate,
            "base_url": self.base_url,
            "chunk_size": self.chunk_size,
            "active_streams": len(self.active_streams),
            "supported_formats": ["mp3", "wav", "pcm"],
            "status": "initialized" if (self.session or self.simulate) else "not_initialized"
        }

# Factory function for easy service creation
async def create_whatsapp_streaming_service(
    whatsapp_token: str = "test_token", 
    simulate: bool = True
) -> WhatsAppStreamingService:
    """
    Create and initialize WhatsApp streaming service
    
    Args:
        whatsapp_token: WhatsApp Business API token
        simulate: Whether to run in simulation mode
        
    Returns:
        Initialized streaming service
    """
    service = WhatsAppStreamingService(whatsapp_token=whatsapp_token, simulate=simulate)
    await service.initialize()
    return service
