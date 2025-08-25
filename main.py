"""
WhatsApp Voice Call Bot - Organized Main Application
Steps 1-4 Implementation: Call Handling + STT Integration
"""
import asyncio
import logging
import sys
import os
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import PlainTextResponse
import uvicorn
from typing import Dict, Any

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.services.stt_service import create_stt_service, ElevenLabsSTTService
from src.services.ai_service import create_ai_service, OpenAIService
from src.services.tts_service import create_tts_service, ElevenLabsTTSService
from src.services.whatsapp_streaming_service import create_whatsapp_streaming_service, WhatsAppStreamingService
from src.handlers.call_handler import CallHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="WhatsApp Voice Call Bot (Complete Steps 1-7)",
    description="Complete real-time voice call bot with STT + AI + TTS + Streaming - All Steps 1-7",
    version="3.0.0"
)

# Global services
stt_service: ElevenLabsSTTService = None
ai_service: OpenAIService = None
tts_service: ElevenLabsTTSService = None
streaming_service: WhatsAppStreamingService = None
call_handler: CallHandler = None

# Test webhook verify token
WEBHOOK_VERIFY_TOKEN = "test_verify_token_123"

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global stt_service, ai_service, tts_service, streaming_service, call_handler
    
    try:
        logger.info("🚀 Starting WhatsApp Voice Call Bot (Complete Steps 1-7)...")
        
        # Initialize STT service (simulation mode)
        logger.info("🎤 Initializing STT service...")
        stt_service = await create_stt_service(
            api_key="test_elevenlabs_key",
            simulate=True  # Set to False when you have real API key
        )
        
        # Initialize AI service (simulation mode)
        logger.info("🤖 Initializing AI service...")
        ai_service = await create_ai_service(
            api_key="test_openai_key",
            simulate=True  # Set to False when you have real API key
        )
        
        # Initialize TTS service (simulation mode)
        logger.info("🔊 Initializing TTS service...")
        tts_service = await create_tts_service(
            api_key="test_elevenlabs_tts_key",
            simulate=True  # Set to False when you have real API key
        )
        
        # Initialize WhatsApp streaming service (simulation mode)
        logger.info("📡 Initializing WhatsApp streaming service...")
        streaming_service = await create_whatsapp_streaming_service(
            whatsapp_token="test_whatsapp_token",
            simulate=True  # Set to False when you have real API key
        )
        
        # Initialize call handler with all services
        logger.info("📞 Initializing call handler...")
        call_handler = CallHandler(stt_service, ai_service, tts_service, streaming_service)
        
        logger.info("✅ All services initialized successfully")
        logger.info("🎉 Complete WhatsApp Voice Bot ready - Steps 1-7 implemented!")
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {str(e)}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down services...")
    
    if stt_service:
        await stt_service.cleanup()
    
    if ai_service:
        await ai_service.cleanup()
    
    if tts_service:
        await tts_service.cleanup()
    
    if streaming_service:
        await streaming_service.cleanup()
    
    logger.info("✅ Shutdown completed")

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "service": "WhatsApp Voice Call Bot (Complete Steps 1-7)",
        "version": "3.0.0",
        "steps_implemented": [
            "1: Incoming Call", 
            "2: Call Acceptance", 
            "3: Audio Streaming", 
            "4: STT Processing",
            "5: AI Response Generation",
            "6: Text-to-Speech (TTS)",
            "7: Audio Response Streaming"
        ],
        "message": "Complete voice bot implementation - All Steps 1-7 working!"
    }

@app.get("/webhook")
async def verify_webhook(request: Request):
    """Webhook verification endpoint for WhatsApp Business Platform"""
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")
    
    logger.info(f"Webhook verification request: mode={mode}, token={token}")
    
    if mode == "subscribe" and token == WEBHOOK_VERIFY_TOKEN:
        logger.info("✅ Webhook verified successfully")
        return PlainTextResponse(challenge)
    else:
        logger.error("❌ Webhook verification failed")
        raise HTTPException(status_code=403, detail="Forbidden")

@app.post("/webhook")
async def handle_webhook(request: Request):
    """Handle incoming WhatsApp webhook events"""
    try:
        body = await request.json()
        logger.info(f"📨 Received webhook: {body}")
        
        # Process webhook events
        if "entry" in body:
            for entry in body["entry"]:
                if "changes" in entry:
                    for change in entry["changes"]:
                        field = change.get("field")
                        value = change.get("value", {})
                        
                        if field == "calls":
                            await handle_call_event(value)
                        elif field == "messages":
                            await handle_message_event(value)
                        else:
                            logger.info(f"📋 Unhandled webhook field: {field}")
        
        return {"status": "success", "message": "Webhook processed"}
    
    except Exception as e:
        logger.error(f"❌ Error handling webhook: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")

async def handle_call_event(call_data: Dict[str, Any]) -> None:
    """Handle incoming call events - Steps 1-4 Implementation"""
    try:
        calls = call_data.get("calls", [])
        
        for call in calls:
            call_id = call.get("id")
            call_status = call.get("status")
            from_number = call.get("from")
            to_number = call.get("to")
            
            logger.info(f"📞 Call Event - ID: {call_id}, Status: {call_status}, From: {from_number}")
            
            if call_status == "ringing":
                # STEPS 1 & 2: Handle incoming call and accept it
                await call_handler.handle_incoming_call(call_id, from_number, to_number)
                
            elif call_status == "in-progress":
                # STEPS 3 & 4: Start audio streaming and STT processing
                await call_handler.start_audio_streaming(call_id)
                
            elif call_status == "ended":
                # Cleanup call
                await call_handler.end_call(call_id)
    
    except Exception as e:
        logger.error(f"❌ Error handling call event: {str(e)}")

async def handle_message_event(message_data: Dict[str, Any]) -> None:
    """Handle incoming message events"""
    try:
        messages = message_data.get("messages", [])
        
        for message in messages:
            message_type = message.get("type")
            from_number = message.get("from")
            message_id = message.get("id")
            
            logger.info(f"💬 Message Event - ID: {message_id}, Type: {message_type}, From: {from_number}")
            
            if message_type == "text":
                text_content = message.get("text", {}).get("body", "")
                logger.info(f"📝 Text message: '{text_content}'")
                
                if text_content.lower() in ["call me", "start call", "voice chat"]:
                    logger.info(f"🎯 Call request from {from_number}")
    
    except Exception as e:
        logger.error(f"❌ Error handling message event: {str(e)}")

# API Endpoints for monitoring and testing

@app.get("/health")
async def health_check():
    """Detailed health check endpoint"""
    stt_info = stt_service.get_service_info() if stt_service else {"status": "not_initialized"}
    ai_info = ai_service.get_service_info() if ai_service else {"status": "not_initialized"}
    tts_info = tts_service.get_service_info() if tts_service else {"status": "not_initialized"}
    streaming_info = streaming_service.get_service_info() if streaming_service else {"status": "not_initialized"}
    
    return {
        "status": "healthy",
        "components": {
            "server": "running",
            "stt_service": stt_info,
            "ai_service": ai_info,
            "tts_service": tts_info,
            "streaming_service": streaming_info,
            "call_handler": "ready" if call_handler else "not_initialized"
        },
        "endpoints": {
            "webhook_verification": "/webhook (GET)",
            "webhook_handler": "/webhook (POST)",
            "calls": "/calls",
            "transcriptions": "/calls/{call_id}/transcriptions",
            "ai_responses": "/calls/{call_id}/ai-responses",
            "audio_responses": "/calls/{call_id}/audio-responses",
            "streaming": "/calls/{call_id}/streaming",
            "conversation": "/calls/{call_id}/conversation"
        }
    }

@app.get("/calls")
async def get_active_calls():
    """Get information about currently active calls"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    return call_handler.get_all_calls()

@app.get("/calls/{call_id}")
async def get_call_info(call_id: str):
    """Get information about a specific call"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    call_info = call_handler.get_call_info(call_id)
    if call_info:
        return {
            "call_id": call_id,
            "call_info": call_info,
            "status": "found"
        }
    else:
        raise HTTPException(status_code=404, detail="Call not found")

@app.get("/calls/{call_id}/transcriptions")
async def get_call_transcriptions(call_id: str):
    """Get all transcriptions for a specific call"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    transcriptions = call_handler.get_call_transcriptions(call_id)
    return {
        "call_id": call_id,
        "transcriptions": transcriptions,
        "total_count": len(transcriptions)
    }

@app.get("/stt/info")
async def get_stt_info():
    """Get STT service information"""
    if not stt_service:
        raise HTTPException(status_code=503, detail="STT service not initialized")
    
    return stt_service.get_service_info()

@app.get("/ai/info")
async def get_ai_info():
    """Get AI service information"""
    if not ai_service:
        raise HTTPException(status_code=503, detail="AI service not initialized")
    
    return ai_service.get_service_info()

@app.get("/calls/{call_id}/ai-responses")
async def get_call_ai_responses(call_id: str):
    """Get all AI responses for a specific call"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    ai_responses = call_handler.get_call_ai_responses(call_id)
    return {
        "call_id": call_id,
        "ai_responses": ai_responses,
        "total_count": len(ai_responses)
    }

@app.get("/calls/{call_id}/conversation")
async def get_call_conversation(call_id: str):
    """Get complete conversation for a specific call"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    conversation = call_handler.get_call_conversation(call_id)
    return conversation

@app.get("/tts/info")
async def get_tts_info():
    """Get TTS service information"""
    if not tts_service:
        raise HTTPException(status_code=503, detail="TTS service not initialized")
    
    return tts_service.get_service_info()

@app.get("/streaming/info")
async def get_streaming_info():
    """Get streaming service information"""
    if not streaming_service:
        raise HTTPException(status_code=503, detail="Streaming service not initialized")
    
    return streaming_service.get_service_info()

@app.get("/calls/{call_id}/audio-responses")
async def get_call_audio_responses(call_id: str):
    """Get all TTS audio responses for a specific call"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    audio_responses = call_handler.get_call_audio_responses(call_id)
    return {
        "call_id": call_id,
        "audio_responses": audio_responses,
        "total_count": len(audio_responses)
    }

@app.get("/calls/{call_id}/streaming")
async def get_call_streaming_responses(call_id: str):
    """Get all streaming responses for a specific call"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    streaming_responses = call_handler.get_call_streaming_responses(call_id)
    return {
        "call_id": call_id,
        "streaming_responses": streaming_responses,
        "total_count": len(streaming_responses)
    }

@app.get("/streaming/active")
async def get_active_streams():
    """Get all active streaming sessions"""
    if not streaming_service:
        raise HTTPException(status_code=503, detail="Streaming service not initialized")
    
    return streaming_service.get_active_streams()

@app.get("/test")
async def test_endpoint():
    """Test endpoint for manual testing"""
    return {
        "message": "Complete WhatsApp Voice Bot - All Steps 1-7 Implemented!",
        "webhook_verify_token": WEBHOOK_VERIFY_TOKEN,
        "test_instructions": {
            "webhook_verification": "GET /webhook?hub.mode=subscribe&hub.verify_token=test_verify_token_123&hub.challenge=test_challenge",
            "test_call_flow": "POST /webhook with call event JSON (ringing -> in-progress -> ended)",
            "monitor_calls": "GET /calls to see active calls",
            "view_transcriptions": "GET /calls/{call_id}/transcriptions",
            "view_ai_responses": "GET /calls/{call_id}/ai-responses",
            "view_audio_responses": "GET /calls/{call_id}/audio-responses",
            "view_streaming": "GET /calls/{call_id}/streaming",
            "view_conversation": "GET /calls/{call_id}/conversation",
            "active_streams": "GET /streaming/active"
        },
        "architecture_steps": {
            "step_1": "✅ Incoming WhatsApp Call detection",
            "step_2": "✅ WhatsApp Business Platform call acceptance",
            "step_3": "✅ Python Application audio streaming",
            "step_4": "✅ Speech-to-Text with ElevenLabs (simulated)",
            "step_5": "✅ AI Response Generation with OpenAI (simulated)",
            "step_6": "✅ Text-to-Speech with ElevenLabs (simulated)",
            "step_7": "✅ Audio Response Streaming to WhatsApp (simulated)"
        }
    }

if __name__ == "__main__":
    logger.info("🎯 Starting Complete WhatsApp Voice Call Bot (Steps 1-7)...")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
