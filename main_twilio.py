"""
WhatsApp Voice Call Bot with Twilio Integration
Complete real-time voice interaction bot using Twilio's WhatsApp Business Calling
"""
import logging
import os
import sys
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException, Form
from fastapi.responses import Response
import uvicorn
from typing import Dict, Any, Optional

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.services.ai_service import create_ai_service, OpenAIService
from src.services.twilio_whatsapp_service import create_twilio_whatsapp_service, TwilioWhatsAppService
from src.handlers.twilio_call_handler import create_twilio_call_handler, TwilioCallHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="WhatsApp Voice Call Bot (Twilio Integration)",
    description="Complete real-time voice call bot using Twilio's WhatsApp Business Platform",
    version="3.1.0"
)

# Global services
ai_service: OpenAIService = None
twilio_service: TwilioWhatsAppService = None
call_handler: TwilioCallHandler = None

# Configuration from environment variables
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "test_account_sid")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "test_auth_token")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "test_openai_key")
SIMULATION_MODE = os.getenv("SIMULATION_MODE", "True").lower() == "true"

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup"""
    global ai_service, twilio_service, call_handler
    
    try:
        logger.info("🚀 Starting WhatsApp Voice Call Bot (Twilio Integration)...")
        
        # Initialize AI service
        logger.info("🤖 Initializing AI service...")
        ai_service = await create_ai_service(
            api_key=OPENAI_API_KEY,
            simulate=SIMULATION_MODE
        )
        
        # Initialize Twilio WhatsApp service
        logger.info("📞 Initializing Twilio WhatsApp service...")
        twilio_service = await create_twilio_whatsapp_service(
            account_sid=TWILIO_ACCOUNT_SID,
            auth_token=TWILIO_AUTH_TOKEN,
            whatsapp_number=TWILIO_WHATSAPP_NUMBER,
            simulate=SIMULATION_MODE
        )
        
        # Initialize call handler
        logger.info("🎯 Initializing Twilio call handler...")
        call_handler = await create_twilio_call_handler(twilio_service, ai_service)
        
        logger.info("✅ All services initialized successfully")
        logger.info("🎉 Twilio WhatsApp Voice Bot ready!")
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {str(e)}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down services...")
    
    if ai_service:
        await ai_service.cleanup()
    
    if twilio_service:
        await twilio_service.cleanup()
    
    logger.info("✅ Shutdown completed")

@app.get("/")
async def root():
    """Service status endpoint"""
    return {
        "status": "running",
        "service": "WhatsApp Voice Call Bot (Twilio Integration)",
        "version": "3.1.0",
        "platform": "Twilio WhatsApp Business",
        "features": [
            "1: Incoming WhatsApp Calls (via Twilio)",
            "2: Built-in STT (Twilio Enhanced Speech Recognition)", 
            "3: AI Response Generation (OpenAI GPT-4)",
            "4: Built-in TTS (Amazon Polly via Twilio)",
            "5: Real-time Audio Streaming",
            "6: Global WhatsApp Reach"
        ],
        "advantages": [
            "No separate STT/TTS API calls needed",
            "Robust Twilio infrastructure", 
            "Global WhatsApp coverage",
            "Built-in call management",
            "Cost-effective pricing",
            "Enterprise-grade reliability"
        ],
        "message": "Complete Twilio-powered WhatsApp voice bot!"
    }

@app.get("/health")
async def health_check():
    """Detailed health check endpoint"""
    ai_info = ai_service.get_service_info() if ai_service else {"status": "not_initialized"}
    twilio_info = twilio_service.get_service_info() if twilio_service else {"status": "not_initialized"}
    
    return {
        "status": "healthy",
        "platform": "Twilio WhatsApp Business",
        "components": {
            "server": "running",
            "ai_service": ai_info,
            "twilio_service": twilio_info,
            "call_handler": "ready" if call_handler else "not_initialized"
        },
        "twilio_endpoints": {
            "incoming_calls": "/twilio/voice (POST)",
            "speech_input": "/twilio/speech (POST)",
            "call_status": "/twilio/status (POST)",
            "audio_stream": "/twilio/stream (WebSocket)"
        },
        "monitoring_endpoints": {
            "active_calls": "/calls",
            "call_details": "/calls/{call_sid}",
            "ai_responses": "/calls/{call_sid}/ai-responses",
            "conversation": "/calls/{call_sid}/conversation"
        }
    }

# Twilio Webhook Endpoints

@app.post("/twilio/voice")
async def handle_incoming_call(request: Request):
    """
    Handle incoming WhatsApp voice calls from Twilio
    
    Twilio sends call data here when a WhatsApp call comes in
    """
    try:
        form_data = await request.form()
        call_sid = form_data.get("CallSid")
        from_number = form_data.get("From")  # whatsapp:+1234567890
        to_number = form_data.get("To")      # whatsapp:+14155238886
        call_status = form_data.get("CallStatus", "ringing")
        
        logger.info(f"📞 Twilio incoming call: {call_sid} from {from_number} to {to_number}")
        
        if not call_handler:
            raise HTTPException(status_code=503, detail="Call handler not initialized")
        
        # Handle the incoming call and get TwiML response
        twiml_response = await call_handler.handle_incoming_call(call_sid, from_number, to_number)
        
        # Return TwiML response to Twilio
        return Response(content=twiml_response, media_type="application/xml")
        
    except Exception as e:
        logger.error(f"❌ Error handling incoming call: {str(e)}")
        error_twiml = '<Response><Say>Sorry, there was an error. Please try again later.</Say><Hangup/></Response>'
        return Response(content=error_twiml, media_type="application/xml")

@app.post("/twilio/speech")
async def handle_speech_input(request: Request):
    """
    Handle speech input from Twilio's STT
    
    Twilio sends transcribed speech here
    """
    try:
        form_data = await request.form()
        call_sid = form_data.get("CallSid")
        speech_result = form_data.get("SpeechResult", "")
        confidence = float(form_data.get("Confidence", 0.0))
        
        logger.info(f"🎤 Speech from {call_sid}: '{speech_result}' (confidence: {confidence})")
        
        if not call_handler:
            raise HTTPException(status_code=503, detail="Call handler not initialized")
        
        # Process speech with AI and get TwiML response
        twiml_response = await call_handler.handle_speech_input(call_sid, speech_result, confidence)
        
        # Return TwiML response to Twilio
        return Response(content=twiml_response, media_type="application/xml")
        
    except Exception as e:
        logger.error(f"❌ Error handling speech input: {str(e)}")
        error_twiml = '<Response><Say>Sorry, I had trouble understanding. Please try again.</Say><Hangup/></Response>'
        return Response(content=error_twiml, media_type="application/xml")

@app.post("/twilio/status")
async def handle_call_status(request: Request):
    """
    Handle call status updates from Twilio
    """
    try:
        form_data = await request.form()
        call_sid = form_data.get("CallSid")
        call_status = form_data.get("CallStatus")
        
        call_data = {
            "CallDuration": form_data.get("CallDuration"),
            "RecordingUrl": form_data.get("RecordingUrl"),
            "From": form_data.get("From"),
            "To": form_data.get("To")
        }
        
        if call_handler:
            await call_handler.handle_call_status_update(call_sid, call_status, call_data)
        
        return {"status": "success"}
        
    except Exception as e:
        logger.error(f"❌ Error handling call status: {str(e)}")
        return {"status": "error", "message": str(e)}

@app.websocket("/twilio/stream")
async def handle_audio_stream(websocket):
    """
    Handle real-time audio streaming from Twilio (WebSocket)
    
    This enables real-time audio processing
    """
    try:
        await websocket.accept()
        logger.info("🎵 Audio stream WebSocket connected")
        
        while True:
            data = await websocket.receive_json()
            
            if call_handler:
                await call_handler.handle_audio_stream(data)
                
    except Exception as e:
        logger.error(f"❌ Audio stream error: {str(e)}")
    finally:
        logger.info("🛑 Audio stream WebSocket disconnected")

# Monitoring and Management Endpoints

@app.get("/calls")
async def get_active_calls():
    """Get information about currently active calls"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    return call_handler.get_all_calls()

@app.get("/calls/{call_sid}")
async def get_call_info(call_sid: str):
    """Get detailed information about a specific call"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    call_info = call_handler.get_call_info(call_sid)
    if call_info:
        return {
            "call_sid": call_sid,
            "call_info": call_info,
            "status": "found"
        }
    else:
        raise HTTPException(status_code=404, detail="Call not found")

@app.get("/calls/{call_sid}/ai-responses")
async def get_call_ai_responses(call_sid: str):
    """Get all AI responses for a specific call"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    ai_responses = call_handler.get_call_ai_responses(call_sid)
    return {
        "call_sid": call_sid,
        "ai_responses": ai_responses,
        "total_count": len(ai_responses)
    }

@app.get("/calls/{call_sid}/conversation")
async def get_call_conversation(call_sid: str):
    """Get complete conversation for a specific call"""
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    conversation = call_handler.get_call_conversation(call_sid)
    return conversation

@app.post("/calls/outbound")
async def initiate_outbound_call(
    to_whatsapp_number: str = Form(...),
    call_id: Optional[str] = Form(None)
):
    """
    Initiate an outbound WhatsApp call
    
    Example: to_whatsapp_number = "whatsapp:+1234567890"
    """
    if not call_handler:
        raise HTTPException(status_code=503, detail="Call handler not initialized")
    
    import uuid
    if not call_id:
        call_id = str(uuid.uuid4())[:8]
    
    call_sid = await call_handler.initiate_outbound_call(to_whatsapp_number, call_id)
    
    if call_sid:
        return {
            "status": "success",
            "call_sid": call_sid,
            "to_number": to_whatsapp_number,
            "message": "Outbound call initiated"
        }
    else:
        raise HTTPException(status_code=500, detail="Failed to initiate outbound call")

@app.get("/twilio/info")
async def get_twilio_info():
    """Get Twilio service information"""
    if not twilio_service:
        raise HTTPException(status_code=503, detail="Twilio service not initialized")
    
    return twilio_service.get_service_info()

@app.get("/test")
async def test_endpoint():
    """Test endpoint with Twilio-specific instructions"""
    return {
        "message": "Twilio WhatsApp Voice Bot - Complete Integration",
        "platform": "Twilio WhatsApp Business",
        "setup_instructions": {
            "1_twilio_setup": "Create Twilio account and get Account SID, Auth Token",
            "2_whatsapp_setup": "Enable WhatsApp Business on Twilio Console",
            "3_webhook_setup": "Configure webhooks to point to this server",
            "4_environment": "Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_NUMBER"
        },
        "webhook_urls": {
            "voice_webhook": "https://your-domain.com/twilio/voice",
            "status_webhook": "https://your-domain.com/twilio/status"
        },
        "test_call": {
            "method": "Send WhatsApp message to your Twilio number",
            "or": "Use /calls/outbound endpoint to initiate call"
        },
        "advantages": [
            "Built-in STT/TTS - no separate API calls",
            "Global WhatsApp reach via Twilio",
            "Enterprise-grade reliability",
            "Real-time audio streaming",
            "Comprehensive call management",
            "Cost-effective pricing"
        ]
    }

if __name__ == "__main__":
    logger.info("🎯 Starting Twilio WhatsApp Voice Call Bot...")
    uvicorn.run(
        "main_twilio:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
