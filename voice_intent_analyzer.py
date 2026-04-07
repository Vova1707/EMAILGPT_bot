#!/usr/bin/env python3
"""
Voice Intent Analyzer - Analyzes transcribed voice messages for email requests
"""

import re
from typing import Dict, List, Optional, Tuple

class VoiceIntentAnalyzer:
    """Analyzes voice message text to detect email-related requests"""
    
    def __init__(self):
        # Email-related keywords and patterns
        self.email_patterns = {
            'check_email': [
                r'(?i)(?:check|checking|checked|show|see|look at)\s+(?:my\s+)?(?:email|mail|emails|mails|inbox)',
                r'(?i)(?:email|mail|emails|mails|inbox)\s+(?:check|checking|checked|show|see|look at)',
                r'(?i)(?:what\s+)?(?:do\s+I\s+)?(?:have\s+)?(?:any\s+)?(?:new\s+)?(?:email|mail|emails|mails)',
                r'(?i)(?:any\s+)?(?:new\s+)?(?:email|mail|emails|mails)\?',
                r'(?i)(?:check|show|see)\s+(?:my\s+)?(?:inbox|messages)',
            ],
            'send_email': [
                r'(?i)(?:send|write|create)\s+(?:an?\s+)?(?:email|mail)',
                r'(?i)(?:email|mail)\s+(?:to|for)\s+[\w\.-]+@[\w\.-]+\.\w+',
                r'(?i)(?:reply|respond)\s+(?:to\s+)?(?:the\s+)?(?:email|mail)',
            ],
            'email_setup': [
                r'(?i)(?:setup|configure|add)\s+(?:my\s+)?(?:email|mail)',
                r'(?i)(?:connect|link)\s+(?:my\s+)?(?:email|mail)',
                r'(?i)(?:add\s+)?(?:email|mail)\s+(?:account|address)',
            ],
            'email_stats': [
                r'(?i)(?:how\s+many|count|number)\s+(?:of\s+)?(?:email|mail|emails|mails)',
                r'(?i)(?:email|mail)\s+(?:statistics|stats|summary)',
                r'(?i)(?:show|tell)\s+(?:me\s+)?(?:about\s+)?(?:my\s+)?(?:email|mail)',
            ]
        }
        
        # User data request patterns
        self.data_request_patterns = [
            r'(?i)(?:what\s+)?(?:email|mail)\s+(?:address|account)',
            r'(?i)(?:what\s+)?(?:server|provider)\s+(?:do\s+)?(?:you\s+)?(?:use|need)',
            r'(?i)(?:what\s+)?(?:information|data)\s+(?:do\s+)?(?:you\s+)?(?:need|require)',
            r'(?i)(?:what\s+)?(?:credentials|password|login)\s+(?:do\s+)?(?:you\s+)?(?:need)',
        ]
        
        # Positive confirmation patterns
        self.confirmation_patterns = [
            r'(?i)(?:yes|yeah|yep|sure|ok|okay|correct|right)',
            r'(?i)(?:that\'s?\s+)?(?:correct|right|it)',
            r'(?i)(?:I\s+)?(?:agree|confirm)',
        ]
        
        # Negative patterns
        self.negative_patterns = [
            r'(?i)(?:no|nope|not|never|don\'t|cannot)',
            r'(?i)(?:I\s+)?(?:don\'t|cannot|won\'t)',
        ]
    
    def analyze_intent(self, text: str) -> Dict[str, any]:
        """Analyze text to detect email-related intent"""
        text = text.strip().lower()
        
        # Check for email-related intents
        detected_intent = None
        confidence = 0.0
        
        for intent, patterns in self.email_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text):
                    detected_intent = intent
                    confidence = 0.8
                    break
            if detected_intent:
                break
        
        # Check for data requests
        data_request = any(re.search(pattern, text) for pattern in self.data_request_patterns)
        
        return {
            'intent': detected_intent,
            'confidence': confidence,
            'data_request': data_request,
            'text': text,
            'is_email_related': detected_intent is not None
        }
    
    def extract_email_address(self, text: str) -> Optional[str]:
        """Extract email address from text"""
        email_pattern = r'\b[\w\.-]+@[\w\.-]+\.\w+\b'
        match = re.search(email_pattern, text)
        return match.group() if match else None
    
    def needs_user_data(self, intent_result: Dict[str, any]) -> bool:
        """Check if user data is needed for the intent"""
        if not intent_result['is_email_related']:
            return False
        
        intent = intent_result['intent']
        
        # These intents typically require user setup first
        setup_required_intents = ['check_email', 'send_email', 'email_stats']
        
        return (intent in setup_required_intents and 
                intent_result['data_request'])
    
    def generate_response(self, intent_result: Dict[str, any], user_has_email_config: bool) -> str:
        """Generate appropriate response based on intent and user data"""
        intent = intent_result['intent']
        text = intent_result['text']
        
        if not intent_result['is_email_related']:
            return None  # Not email-related, let main bot handle
        
        if intent == 'check_email':
            if user_has_email_config:
                return " checking your emails now..."
            else:
                return (" I need to set up your email first. "
                       "What's your email address and what email provider do you use "
                       "(Gmail, Outlook, Yahoo, etc.)?")
        
        elif intent == 'send_email':
            email_addr = self.extract_email_address(text)
            if user_has_email_config:
                if email_addr:
                    return f" preparing to send email to {email_addr}. What's the subject and message?"
                else:
                    return " What email address should I send to? And what's the subject and message?"
            else:
                return (" I need to set up your email first before sending. "
                       "What's your email address and provider?")
        
        elif intent == 'email_setup':
            return (" I can help you set up email! What's your email address and "
                   "what provider do you use (Gmail, Outlook, Yahoo, etc.)?")
        
        elif intent == 'email_stats':
            if user_has_email_config:
                return " getting your email statistics..."
            else:
                return (" I need to set up your email first. "
                       "What's your email address and provider?")
        
        return None
    
    def parse_setup_response(self, text: str) -> Dict[str, str]:
        """Parse user's response to setup questions"""
        result = {'email': None, 'provider': None}
        
        # Extract email address
        email_pattern = r'\b[\w\.-]+@[\w\.-]+\.\w+\b'
        email_match = re.search(email_pattern, text)
        if email_match:
            result['email'] = email_match.group()
        
        # Extract provider
        providers = {
            'gmail': 'gmail',
            'google': 'gmail', 
            'outlook': 'outlook',
            'hotmail': 'outlook',
            'yahoo': 'yahoo',
            'yandex': 'yandex',
            'mail': 'mail.ru',
            'proton': 'proton',
            'icloud': 'icloud'
        }
        
        text_lower = text.lower()
        for provider_name, provider_key in providers.items():
            if provider_name in text_lower:
                result['provider'] = provider_key
                break
        
        return result
    
    def is_confirmation(self, text: str) -> bool:
        """Check if text is a confirmation"""
        return any(re.search(pattern, text) for pattern in self.confirmation_patterns)
    
    def is_negative(self, text: str) -> bool:
        """Check if text is negative"""
        return any(re.search(pattern, text) for pattern in self.negative_patterns)
