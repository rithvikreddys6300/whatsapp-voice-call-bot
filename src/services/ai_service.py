"""
AI Response Service using OpenAI API
Step 5 of WhatsApp Voice Bot Architecture
"""
import asyncio
import logging
import time
import json
import random
import uuid
from typing import Optional, List, Dict, Any
import openai
from src.models.call import AIResponse, ConversationContext

logger = logging.getLogger(__name__)

class OpenAIService:
    """
    OpenAI AI Response Service
    
    Real implementation with API key simulation for testing
    """
    
    def __init__(self, api_key: str, simulate: bool = True):
        self.api_key = api_key
        self.simulate = simulate
        self.client: Optional[openai.AsyncOpenAI] = None
        self.model = "gpt-4"  # or "gpt-4-turbo", "gpt-3.5-turbo"
        
        # Simulation responses for testing without API key
        self.simulation_responses = {
            # Account related
            "account": [
                "I'd be happy to help you with your account. What specific information do you need?",
                "Let me assist you with your account. Could you please provide more details?",
                "I can help with account-related questions. What would you like to know?"
            ],
            # Balance inquiries
            "balance": [
                "I can help you check your balance. For security, I'll need to verify your identity first.",
                "To check your balance, please provide your account number or phone number for verification.",
                "I'd be glad to help with your balance inquiry. Let me connect you to our secure system."
            ],
            # Payment related
            "payment": [
                "I can assist you with making a payment. What type of payment would you like to make?",
                "Sure, I can help with your payment. Would you like to pay a bill or make a transfer?",
                "I'll help you with your payment. Please let me know the amount and payment method."
            ],
            # Business hours
            "hours": [
                "Our business hours are Monday to Friday, 9 AM to 6 PM, and Saturday 10 AM to 4 PM.",
                "We're open Monday through Friday from 9 to 6, and Saturday from 10 to 4.",
                "You can reach us Monday to Friday 9 AM to 6 PM, and Saturday 10 AM to 4 PM."
            ],
            # Support transfer
            "support": [
                "I'll connect you to our support team right away. Please hold for a moment.",
                "Let me transfer you to a specialist who can better assist you.",
                "I'm transferring you to our support team now. They'll be with you shortly."
            ],
            # General help
            "help": [
                "I'm here to help! What can I assist you with today?",
                "How can I help you today? I'm here to answer your questions.",
                "I'd be happy to assist you. What do you need help with?"
            ],
            # Thank you responses
            "thanks": [
                "You're very welcome! Is there anything else I can help you with?",
                "My pleasure! Feel free to ask if you need any other assistance.",
                "You're welcome! Let me know if there's anything else you need."
            ],
            # Information updates
            "update": [
                "I can help you update your information. What would you like to change?",
                "Sure, I'll assist with updating your details. Which information needs to be updated?",
                "I'll help you update your information. Please let me know what needs to be changed."
            ],
            # Fees and charges
            "fee": [
                "Let me check the fees for that service. Most of our basic services are free.",
                "I can provide information about fees. Which specific service are you asking about?",
                "For fee information, I'll need to know which service you're interested in."
            ],
            # Time estimates
            "time": [
                "Most requests are processed within 2-3 business days.",
                "The typical processing time is 24 to 48 hours for most services.",
                "It usually takes 1-2 business days, depending on the type of request."
            ],
            # Default responses
            "default": [
                "I understand. Let me help you with that right away.",
                "That's a great question. Let me provide you with the information you need.",
                "I'm here to help. Could you provide a bit more detail about what you need?",
                "I'd be happy to assist you. Can you tell me more about your request?",
                "Let me help you with that. What specific information are you looking for?"
            ]
        }
    
    async def initialize(self) -> None:
        """Initialize the AI service"""
        try:
            if not self.simulate:
                self.client = openai.AsyncOpenAI(api_key=self.api_key)
                
                # Test API connection
                await self._test_connection()
            
            logger.info("✅ OpenAI AI Service initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize AI service: {str(e)}")
            raise
    
    async def cleanup(self) -> None:
        """Cleanup resources"""
        if self.client:
            await self.client.close()
            logger.info("🧹 AI service cleanup completed")
    
    async def _test_connection(self) -> None:
        """Test connection to OpenAI API"""
        if self.simulate:
            logger.info("🧪 AI Service running in simulation mode")
            return
        
        try:
            # Test API connection with a simple request
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=5
            )
            logger.info("✅ OpenAI API connection successful")
        
        except Exception as e:
            logger.error(f"❌ OpenAI API connection test failed: {str(e)}")
            raise
    
    async def generate_response(
        self, 
        user_input: str, 
        conversation_context: ConversationContext
    ) -> Optional[AIResponse]:
        """
        Generate AI response to user input
        
        Args:
            user_input: User's transcribed speech
            conversation_context: Conversation history and context
            
        Returns:
            AIResponse or None if generation failed
        """
        start_time = time.time()
        response_id = str(uuid.uuid4())[:8]
        
        try:
            logger.debug(f"🤖 Generating AI response for: '{user_input}'")
            
            if self.simulate:
                # Simulate AI response generation
                ai_response_text = await self._simulate_ai_response(user_input)
            else:
                # Real OpenAI API call
                ai_response_text = await self._real_ai_response(user_input, conversation_context)
            
            if not ai_response_text:
                return None
            
            processing_time = (time.time() - start_time) * 1000
            
            # Create AI response object
            response = AIResponse(
                call_id=conversation_context.call_id,
                response_id=response_id,
                user_input=user_input,
                ai_response=ai_response_text,
                timestamp=time.time(),
                processing_time_ms=processing_time,
                model_used=self.model,
                tokens_used=None,  # Would be filled in real implementation
                conversation_turn=len(conversation_context.messages) // 2 + 1
            )
            
            # Update conversation context
            conversation_context.add_user_message(user_input)
            conversation_context.add_assistant_message(ai_response_text)
            
            logger.info(f"🤖 STEP 5: AI Response generated: '{ai_response_text}' "
                       f"({response.word_count} words, {processing_time:.1f}ms)")
            
            return response
            
        except Exception as e:
            logger.error(f"❌ AI response generation failed: {str(e)}")
            return None
    
    async def _simulate_ai_response(self, user_input: str) -> str:
        """
        Simulate AI response generation for testing without API key
        """
        # Simulate processing delay
        await asyncio.sleep(0.2 + random.uniform(0.1, 0.3))
        
        # Analyze user input to provide contextual responses
        user_lower = user_input.lower()
        
        # Determine response category based on keywords
        if any(word in user_lower for word in ["account", "profile"]):
            category = "account"
        elif any(word in user_lower for word in ["balance", "money", "amount"]):
            category = "balance"
        elif any(word in user_lower for word in ["payment", "pay", "bill"]):
            category = "payment"
        elif any(word in user_lower for word in ["hours", "time", "open", "close"]):
            category = "hours"
        elif any(word in user_lower for word in ["support", "transfer", "help me", "specialist"]):
            category = "support"
        elif any(word in user_lower for word in ["thank", "thanks"]):
            category = "thanks"
        elif any(word in user_lower for word in ["update", "change", "modify"]):
            category = "update"
        elif any(word in user_lower for word in ["fee", "cost", "charge", "price"]):
            category = "fee"
        elif any(word in user_lower for word in ["how long", "when", "time"]):
            category = "time"
        elif any(word in user_lower for word in ["hello", "hi", "help"]):
            category = "help"
        else:
            category = "default"
        
        # Select random response from category
        responses = self.simulation_responses.get(category, self.simulation_responses["default"])
        return random.choice(responses)
    
    async def _real_ai_response(
        self, 
        user_input: str, 
        conversation_context: ConversationContext
    ) -> Optional[str]:
        """
        Real OpenAI API response generation
        """
        try:
            # Get conversation messages for API
            messages = conversation_context.get_messages_for_api()
            
            # Add current user input
            messages.append({"role": "user", "content": user_input})
            
            # Make API request
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=100,  # Keep responses concise for voice
                temperature=0.7,
                presence_penalty=0.1,
                frequency_penalty=0.1
            )
            
            ai_response = response.choices[0].message.content
            
            # Log token usage for monitoring
            if hasattr(response, 'usage'):
                logger.debug(f"🔢 Tokens used: {response.usage.total_tokens}")
            
            return ai_response
        
        except Exception as e:
            logger.error(f"❌ Real AI response generation error: {str(e)}")
            return None
    
    async def generate_batch_responses(
        self, 
        inputs: List[str], 
        conversation_context: ConversationContext
    ) -> List[AIResponse]:
        """
        Generate responses for multiple inputs (for batch processing)
        """
        tasks = [
            self.generate_response(user_input, conversation_context)
            for user_input in inputs
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out None results and exceptions
        responses = []
        for result in results:
            if isinstance(result, AIResponse):
                responses.append(result)
            elif isinstance(result, Exception):
                logger.error(f"❌ Batch AI generation error: {str(result)}")
        
        return responses
    
    def get_service_info(self) -> Dict[str, Any]:
        """Get service information"""
        return {
            "service": "OpenAI AI Response",
            "simulation_mode": self.simulate,
            "model": self.model,
            "max_tokens": 100,
            "temperature": 0.7,
            "response_categories": list(self.simulation_responses.keys()),
            "status": "initialized" if (self.client or self.simulate) else "not_initialized"
        }
    
    def get_conversation_stats(self, conversation_context: ConversationContext) -> Dict[str, Any]:
        """Get conversation statistics"""
        return {
            "call_id": conversation_context.call_id,
            "total_messages": len(conversation_context.messages),
            "user_messages": len([m for m in conversation_context.messages if m["role"] == "user"]),
            "assistant_messages": len([m for m in conversation_context.messages if m["role"] == "assistant"]),
            "conversation_summary": conversation_context.get_conversation_summary()
        }

# Factory function for easy service creation
async def create_ai_service(api_key: str = "test_key", simulate: bool = True) -> OpenAIService:
    """
    Create and initialize AI service
    
    Args:
        api_key: OpenAI API key
        simulate: Whether to run in simulation mode
        
    Returns:
        Initialized AI service
    """
    service = OpenAIService(api_key=api_key, simulate=simulate)
    await service.initialize()
    return service
