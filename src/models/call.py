"""
Call models for WhatsApp Voice Bot
"""
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from enum import Enum
import time

class CallStatus(Enum):
    """Call status enumeration"""
    RINGING = "ringing"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in-progress"
    STREAMING = "streaming"
    ENDED = "ended"

class AudioFormat(Enum):
    """Audio format enumeration"""
    WAV = "wav"
    MP3 = "mp3"
    RAW_PCM = "raw_pcm"

@dataclass
class CallInfo:
    """Information about a WhatsApp call"""
    call_id: str
    from_number: str
    to_number: str
    status: CallStatus
    start_time: float
    audio_streaming: bool = False
    end_time: Optional[float] = None
    
    @classmethod
    def create_new(cls, call_id: str, from_number: str, to_number: str) -> 'CallInfo':
        """Create a new call info instance"""
        return cls(
            call_id=call_id,
            from_number=from_number,
            to_number=to_number,
            status=CallStatus.RINGING,
            start_time=time.time(),
            audio_streaming=False
        )
    
    def accept_call(self) -> None:
        """Mark call as accepted"""
        self.status = CallStatus.ACCEPTED
    
    def start_streaming(self) -> None:
        """Start audio streaming"""
        self.status = CallStatus.STREAMING
        self.audio_streaming = True
    
    def end_call(self) -> None:
        """End the call"""
        self.status = CallStatus.ENDED
        self.audio_streaming = False
        self.end_time = time.time()
    
    def get_duration(self) -> float:
        """Get call duration in seconds"""
        end_time = self.end_time or time.time()
        return end_time - self.start_time
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "call_id": self.call_id,
            "from_number": self.from_number,
            "to_number": self.to_number,
            "status": self.status.value,
            "start_time": self.start_time,
            "audio_streaming": self.audio_streaming,
            "end_time": self.end_time,
            "duration": self.get_duration()
        }

@dataclass
class AudioChunk:
    """Represents an audio chunk from WhatsApp call"""
    call_id: str
    chunk_id: int
    audio_data: bytes
    timestamp: float
    format: AudioFormat = AudioFormat.RAW_PCM
    sample_rate: int = 16000
    channels: int = 1
    
    @property
    def size_bytes(self) -> int:
        """Get size of audio data in bytes"""
        return len(self.audio_data)
    
    @property
    def duration_ms(self) -> float:
        """Get duration of audio chunk in milliseconds"""
        # For 16-bit PCM: bytes = samples * 2 * channels
        samples = len(self.audio_data) // (2 * self.channels)
        return (samples / self.sample_rate) * 1000
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary (excluding binary data)"""
        return {
            "call_id": self.call_id,
            "chunk_id": self.chunk_id,
            "timestamp": self.timestamp,
            "format": self.format.value,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "size_bytes": self.size_bytes,
            "duration_ms": self.duration_ms
        }

@dataclass
class TranscriptionResult:
    """Result from speech-to-text processing"""
    call_id: str
    chunk_id: int
    text: str
    confidence: float
    timestamp: float
    processing_time_ms: float
    language: Optional[str] = None
    
    @property
    def is_confident(self) -> bool:
        """Check if transcription confidence is high enough"""
        return self.confidence >= 0.7
    
    @property
    def is_empty(self) -> bool:
        """Check if transcription is empty or just whitespace"""
        return not self.text or self.text.strip() == ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "call_id": self.call_id,
            "chunk_id": self.chunk_id,
            "text": self.text,
            "confidence": self.confidence,
            "timestamp": self.timestamp,
            "processing_time_ms": self.processing_time_ms,
            "language": self.language,
            "is_confident": self.is_confident,
            "is_empty": self.is_empty
        }

@dataclass
class AIResponse:
    """AI-generated response from OpenAI"""
    call_id: str
    response_id: str
    user_input: str
    ai_response: str
    timestamp: float
    processing_time_ms: float
    model_used: str
    tokens_used: Optional[int] = None
    conversation_turn: int = 1
    
    @property
    def is_empty(self) -> bool:
        """Check if AI response is empty"""
        return not self.ai_response or self.ai_response.strip() == ""
    
    @property
    def word_count(self) -> int:
        """Get word count of AI response"""
        return len(self.ai_response.split()) if self.ai_response else 0
    
    @property
    def is_suitable_for_speech(self) -> bool:
        """Check if response is suitable for text-to-speech"""
        # Responses should be concise for voice calls (under 50 words)
        return self.word_count <= 50 and not self.is_empty
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses"""
        return {
            "call_id": self.call_id,
            "response_id": self.response_id,
            "user_input": self.user_input,
            "ai_response": self.ai_response,
            "timestamp": self.timestamp,
            "processing_time_ms": self.processing_time_ms,
            "model_used": self.model_used,
            "tokens_used": self.tokens_used,
            "conversation_turn": self.conversation_turn,
            "word_count": self.word_count,
            "is_suitable_for_speech": self.is_suitable_for_speech
        }

class ConversationContext:
    """Manages conversation context for AI responses"""
    
    def __init__(self, call_id: str, messages: List[Dict[str, str]] = None, max_history: int = 10):
        self.call_id = call_id
        self.messages = messages or []
        self.max_history = max_history
    
    def add_user_message(self, text: str) -> None:
        """Add user message to context"""
        self.messages.append({"role": "user", "content": text})
        self._trim_history()
    
    def add_assistant_message(self, text: str) -> None:
        """Add assistant message to context"""
        self.messages.append({"role": "assistant", "content": text})
        self._trim_history()
    
    def _trim_history(self) -> None:
        """Keep only the last max_history messages"""
        if len(self.messages) > self.max_history:
            # Keep system message (if exists) and recent messages
            system_messages = [msg for msg in self.messages if msg["role"] == "system"]
            recent_messages = self.messages[-self.max_history:]
            self.messages = system_messages + recent_messages
    
    def get_messages_for_api(self) -> List[Dict[str, str]]:
        """Get messages formatted for OpenAI API"""
        # Always include system message for voice calls
        system_message = {
            "role": "system",
            "content": "You are a helpful AI assistant in a voice call. Keep responses concise and conversational, suitable for speech. Be friendly, helpful, and respond naturally as if speaking to someone on the phone. Limit responses to 1-2 sentences when possible."
        }
        
        # Combine system message with conversation history
        return [system_message] + self.messages
    
    def get_conversation_summary(self) -> str:
        """Get a summary of the conversation"""
        if not self.messages:
            return "No conversation yet"
        
        user_messages = [msg["content"] for msg in self.messages if msg["role"] == "user"]
        assistant_messages = [msg["content"] for msg in self.messages if msg["role"] == "assistant"]
        
        return f"User messages: {len(user_messages)}, Assistant messages: {len(assistant_messages)}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "call_id": self.call_id,
            "message_count": len(self.messages),
            "conversation_summary": self.get_conversation_summary(),
            "messages": self.messages
        }
