"""
Security utilities for WhatsApp Voice Call Bot
Provides webhook validation, request verification, and security enhancements
"""
import hashlib
import hmac
import base64
import logging
import time
from typing import Optional, Dict, Any
from functools import wraps
from fastapi import HTTPException, Request

logger = logging.getLogger(__name__)

class SecurityValidator:
    """
    Security validation utilities for webhooks and API requests
    """
    
    def __init__(self, twilio_auth_token: str = None):
        self.twilio_auth_token = twilio_auth_token
        self.rate_limit_storage: Dict[str, Dict[str, Any]] = {}
    
    def validate_twilio_request(self, request: Request, body: str) -> bool:
        """
        Validate Twilio webhook request signature
        
        Twilio signs webhook requests to verify they came from Twilio
        """
        if not self.twilio_auth_token or self.twilio_auth_token.startswith('test_'):
            logger.info("🧪 Skipping Twilio signature validation (test mode)")
            return True
        
        try:
            # Get signature from headers
            signature = request.headers.get('X-Twilio-Signature', '')
            if not signature:
                logger.warning("❌ Missing X-Twilio-Signature header")
                return False
            
            # Build the URL (Twilio uses full URL for signature)
            url = str(request.url)
            
            # Create expected signature
            expected_signature = self._compute_twilio_signature(url, body)
            
            # Compare signatures
            is_valid = hmac.compare_digest(signature, expected_signature)
            
            if is_valid:
                logger.info("✅ Twilio signature validation successful")
            else:
                logger.warning("❌ Twilio signature validation failed")
            
            return is_valid
            
        except Exception as e:
            logger.error(f"❌ Error validating Twilio signature: {str(e)}")
            return False
    
    def _compute_twilio_signature(self, url: str, body: str) -> str:
        """
        Compute expected Twilio signature
        """
        # Twilio signature algorithm:
        # 1. Take the full URL (including query string)
        # 2. If POST, append all POST parameters in alphabetical order
        # 3. Hash with HMAC-SHA1 using auth token
        # 4. Base64 encode the result
        
        data = url + body  # For POST requests
        mac = hmac.new(
            self.twilio_auth_token.encode('utf-8'),
            data.encode('utf-8'),
            hashlib.sha1
        )
        return base64.b64encode(mac.digest()).decode('utf-8')
    
    def rate_limit_check(self, identifier: str, max_requests: int = 60, window_seconds: int = 60) -> bool:
        """
        Simple rate limiting based on identifier (IP, phone number, etc.)
        """
        current_time = time.time()
        
        # Clean old entries
        self._cleanup_rate_limit_storage(current_time, window_seconds)
        
        # Check current rate
        if identifier not in self.rate_limit_storage:
            self.rate_limit_storage[identifier] = {
                'count': 1,
                'first_request': current_time,
                'last_request': current_time
            }
            return True
        
        entry = self.rate_limit_storage[identifier]
        
        # Check if window has expired
        if current_time - entry['first_request'] > window_seconds:
            # Reset window
            self.rate_limit_storage[identifier] = {
                'count': 1,
                'first_request': current_time,
                'last_request': current_time
            }
            return True
        
        # Check if within limits
        if entry['count'] < max_requests:
            entry['count'] += 1
            entry['last_request'] = current_time
            return True
        
        # Rate limit exceeded
        logger.warning(f"🚨 Rate limit exceeded for {identifier}: {entry['count']} requests")
        return False
    
    def _cleanup_rate_limit_storage(self, current_time: float, window_seconds: int):
        """
        Clean up old rate limit entries
        """
        expired_keys = [
            key for key, entry in self.rate_limit_storage.items()
            if current_time - entry['first_request'] > window_seconds * 2
        ]
        
        for key in expired_keys:
            del self.rate_limit_storage[key]
    
    def validate_phone_number(self, phone_number: str) -> bool:
        """
        Validate WhatsApp phone number format
        """
        if not phone_number:
            return False
        
        # WhatsApp format: whatsapp:+1234567890
        if not phone_number.startswith('whatsapp:+'):
            return False
        
        # Extract number part
        number = phone_number.replace('whatsapp:+', '')
        
        # Check if it's all digits and reasonable length
        if not number.isdigit() or len(number) < 10 or len(number) > 15:
            return False
        
        return True
    
    def sanitize_input(self, text: str, max_length: int = 1000) -> str:
        """
        Sanitize user input for safe processing
        """
        if not text:
            return ""
        
        # Remove control characters
        sanitized = ''.join(char for char in text if ord(char) >= 32 or char in '\n\r\t')
        
        # Limit length
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length] + "..."
        
        return sanitized.strip()
    
    def is_suspicious_input(self, text: str) -> bool:
        """
        Check for potentially suspicious input patterns
        """
        if not text:
            return False
        
        suspicious_patterns = [
            '<script',
            'javascript:',
            'data:',
            'eval(',
            'alert(',
            'document.',
            'window.',
            'DROP TABLE',
            'SELECT * FROM',
            'UNION SELECT',
            '../',
            '<?php',
            '<%',
            '{%'
        ]
        
        text_lower = text.lower()
        for pattern in suspicious_patterns:
            if pattern in text_lower:
                logger.warning(f"🚨 Suspicious input detected: {pattern}")
                return True
        
        return False

# Security decorators
def require_twilio_signature(security_validator: SecurityValidator):
    """
    Decorator to require valid Twilio signature
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(request: Request, *args, **kwargs):
            # Get request body
            body = await request.body()
            body_str = body.decode('utf-8')
            
            # Validate signature
            if not security_validator.validate_twilio_request(request, body_str):
                raise HTTPException(
                    status_code=401, 
                    detail="Invalid Twilio signature"
                )
            
            return await func(request, *args, **kwargs)
        return wrapper
    return decorator

def require_rate_limit(security_validator: SecurityValidator, max_requests: int = 60):
    """
    Decorator to enforce rate limiting
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(request: Request, *args, **kwargs):
            # Use IP address as identifier
            client_ip = request.client.host
            
            # Check rate limit
            if not security_validator.rate_limit_check(client_ip, max_requests):
                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded"
                )
            
            return await func(request, *args, **kwargs)
        return wrapper
    return decorator

def sanitize_phone_input(security_validator: SecurityValidator):
    """
    Decorator to validate and sanitize phone number inputs
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Check for phone number parameters
            for key, value in kwargs.items():
                if 'phone' in key.lower() or 'number' in key.lower():
                    if isinstance(value, str) and not security_validator.validate_phone_number(value):
                        raise HTTPException(
                            status_code=400,
                            detail=f"Invalid phone number format: {key}"
                        )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator

# Create global security validator instance
def create_security_validator(twilio_auth_token: str = None) -> SecurityValidator:
    """
    Create security validator instance
    """
    return SecurityValidator(twilio_auth_token)