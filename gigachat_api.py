import aiohttp
import base64
import json
import os
import ssl
import io
import asyncio
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from PIL import Image


class GigaChatAPI:
    def __init__(self, client_id: str, auth_key: str):
        self.client_id = client_id
        self.auth_key = auth_key
        self.access_token: Optional[str] = None
        self.token_expires_at: Optional[datetime] = None
        self.base_url = "https://gigachat.devices.sberbank.ru/api/v1"
        self.auth_url = "https://ngw.devices.sberbank.ru:9443/api/v2/oauth"
        self.scope = os.getenv('GIGACHAT_SCOPE', 'GIGACHAT_API_PERS')
        
        # SSL configuration
        self.verify_ssl = os.getenv('GIGACHAT_VERIFY_SSL_CERTS', 'true').lower() == 'true'
        self.ca_bundle_file = os.getenv('GIGACHAT_CA_BUNDLE_FILE')
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 1.0  # Minimum 1 second between requests
        self.rate_limit_lock = asyncio.Lock()
        
    def compress_image(self, image_data: bytes, max_size_kb: int = 50) -> bytes:
        """Compress image to reduce size while maintaining quality"""
        try:
            # Open image from bytes
            img = Image.open(io.BytesIO(image_data))
            
            # Convert to RGB if necessary
            if img.mode in ('RGBA', 'LA', 'P'):
                img = img.convert('RGB')
            
            # Calculate target size
            target_size_bytes = max_size_kb * 1024
            
            # Try different quality levels
            quality = 85
            while quality > 10:
                output = io.BytesIO()
                img.save(output, format='JPEG', quality=quality, optimize=True)
                compressed_data = output.getvalue()
                
                if len(compressed_data) <= target_size_bytes:
                    print(f"Image compressed from {len(image_data)} to {len(compressed_data)} bytes (quality: {quality})")
                    return compressed_data
                
                quality -= 10
            
            # If still too large, resize the image
            width, height = img.size
            scale_factor = 0.8
            
            while scale_factor > 0.3:
                new_width = int(width * scale_factor)
                new_height = int(height * scale_factor)
                resized_img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                
                output = io.BytesIO()
                resized_img.save(output, format='JPEG', quality=75, optimize=True)
                compressed_data = output.getvalue()
                
                if len(compressed_data) <= target_size_bytes:
                    print(f"Image resized from {width}x{height} to {new_width}x{new_height}, size: {len(compressed_data)} bytes")
                    return compressed_data
                
                scale_factor -= 0.1
            
            # Return the smallest compressed version we got
            print(f"Image compressed to minimum size: {len(compressed_data)} bytes")
            return compressed_data
            
        except Exception as e:
            print(f"Image compression failed: {e}")
            return image_data  # Return original if compression fails
    
    async def wait_for_rate_limit(self):
        """Wait if necessary to respect rate limits"""
        async with self.rate_limit_lock:
            current_time = asyncio.get_event_loop().time()
            time_since_last = current_time - self.last_request_time
            
            if time_since_last < self.min_request_interval:
                wait_time = self.min_request_interval - time_since_last
                print(f"Rate limiting: waiting {wait_time:.1f} seconds")
                await asyncio.sleep(wait_time)
            
            self.last_request_time = asyncio.get_event_loop().time()
    
    async def make_request_with_retry(self, session, method, url, max_retries=3, **kwargs):
        """Make HTTP request with retry logic for rate limiting"""
        for attempt in range(max_retries):
            await self.wait_for_rate_limit()
            
            # For POST requests, we need to recreate the body for each attempt
            if method.upper() == 'POST' and 'json' in kwargs:
                # Make a copy of the JSON data to avoid issues with stream consumption
                json_data = kwargs['json']
            
            async with session.request(method, url, **kwargs) as response:
                if response.status == 429:
                    # Rate limited, wait and retry
                    retry_after = int(response.headers.get('Retry-After', 2))
                    print(f"Rate limited (429), retrying after {retry_after} seconds (attempt {attempt + 1}/{max_retries})")
                    await asyncio.sleep(retry_after)
                    continue
                elif response.status >= 500:
                    # Server error, retry
                    if attempt < max_retries - 1:
                        wait_time = 2 ** attempt  # Exponential backoff
                        print(f"Server error {response.status}, retrying after {wait_time} seconds (attempt {attempt + 1}/{max_retries})")
                        await asyncio.sleep(wait_time)
                        continue
                
                # Return the response object for further processing
                return response
        
        raise Exception(f"Request failed after {max_retries} retries")
    
    async def get_access_token(self) -> str:
        if self.access_token and self.token_expires_at and datetime.now() < self.token_expires_at:
            return self.access_token
            
        # Use the auth_key directly as Basic auth (already base64 encoded)
        headers = {
            'Content-Type': 'application/x-www-form-urlencoded',
            'Accept': 'application/json',
            'RqUID': self.client_id,  # Use client_id as RqUID
            'Authorization': f'Basic {self.auth_key}'  # Use auth_key directly
        }
        
        data = f'scope={self.scope}'
        
        print(f"Requesting token from: {self.auth_url}")
        print(f"Scope: {self.scope}")
        print(f"Headers: {headers}")
        
        # SSL configuration
        ssl_context = None
        if not self.verify_ssl:
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
        elif self.ca_bundle_file:
            ssl_context = ssl.create_default_context()
            ssl_context.load_verify_locations(self.ca_bundle_file)
        
        timeout = aiohttp.ClientTimeout(total=30, connect=10)
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                self.auth_url, 
                headers=headers, 
                data=data,
                ssl=ssl_context
            ) as response:
                print(f"Token response status: {response.status}")
                if response.status == 200:
                    token_data = await response.json()
                    print(f"Token data received: {token_data}")
                    self.access_token = token_data['access_token']
                    
                    # Handle expires_at - it can be in milliseconds or seconds
                    expires_at = token_data.get('expires_at', 1800)
                    if isinstance(expires_at, (int, float)) and expires_at > 1000000000000:  # milliseconds timestamp
                        # Convert milliseconds timestamp to seconds from now
                        expires_ms = expires_at
                        current_ms = datetime.now().timestamp() * 1000
                        expires_in_seconds = (expires_ms - current_ms) / 1000
                        self.token_expires_at = datetime.now() + timedelta(seconds=expires_in_seconds - 60)
                    else:
                        # Handle as seconds from now
                        expires_in = int(expires_at) if isinstance(expires_at, (int, float)) else 1800
                        self.token_expires_at = datetime.now() + timedelta(seconds=expires_in - 60)
                    
                    return self.access_token
                else:
                    error_text = await response.text()
                    print(f"Token error response: {error_text}")
                    raise Exception(f"Failed to get access token: {response.status} - {error_text}")
    
    async def chat_completion(self, messages: list, model: str = "GigaChat") -> Dict[str, Any]:
        """Send chat completion request to GigaChat"""
        token = await self.get_access_token()
        
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 1024
        }
        
        print(f"Chat completion request to: {self.base_url}/chat/completions")
        print(f"Payload: {payload}")
        
        # SSL configuration
        ssl_context = None
        if not self.verify_ssl:
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
        elif self.ca_bundle_file:
            ssl_context = ssl.create_default_context()
            ssl_context.load_verify_locations(self.ca_bundle_file)
        
        timeout = aiohttp.ClientTimeout(total=30, connect=10)
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            await self.wait_for_rate_limit()
            
            async with session.post(
                f"{self.base_url}/chat/completions", 
                headers=headers, 
                json=payload,
                ssl=ssl_context
            ) as response:
                print(f"Chat completion response status: {response.status}")
                if response.status == 200:
                    result = await response.json()
                    print(f"Chat completion result: {result}")
                    return result
                elif response.status == 429:
                    error_text = await response.text()
                    print(f"Rate limited (429): {error_text}")
                    raise Exception(f"Rate limited. Please try again in a moment. (429) - {error_text}")
                else:
                    error_text = await response.text()
                    print(f"Chat completion error: {error_text}")
                    raise Exception(f"Chat completion failed: {response.status} - {error_text}")
    
    async def analyze_image(self, image_data: bytes, prompt: str) -> str:
        """Analyze image using GigaChat vision capabilities"""
        token = await self.get_access_token()
        
        # Compress image to reduce size
        print(f"Original image size: {len(image_data)} bytes")
        compressed_image_data = self.compress_image(image_data, max_size_kb=30)
        print(f"Compressed image size: {len(compressed_image_data)} bytes")
        
        # Convert image to base64
        image_base64 = base64.b64encode(compressed_image_data).decode()
        
        headers = {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
        
        # Try different message formats for GigaChat Vision
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image",
                        "image": {
                            "format": "png",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": image_base64
                            }
                        }
                    }
                ]
            }
        ]
        
        payload = {
            "model": "GigaChat",
            "messages": messages,
            "temperature": 0.7,
            "max_tokens": 1024
        }
        
        print(f"Image analysis request to: {self.base_url}/chat/completions")
        print(f"Model: GigaChat")
        print(f"Payload structure: {list(payload.keys())}")
        
        # SSL configuration
        ssl_context = None
        if not self.verify_ssl:
            ssl_context = ssl.create_default_context()
            ssl_context.check_hostname = False
            ssl_context.verify_mode = ssl.CERT_NONE
        elif self.ca_bundle_file:
            ssl_context = ssl.create_default_context()
            ssl_context.load_verify_locations(self.ca_bundle_file)
        
        timeout = aiohttp.ClientTimeout(total=30, connect=10)
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                f"{self.base_url}/chat/completions", 
                headers=headers, 
                json=payload,
                ssl=ssl_context
            ) as response:
                print(f"Image analysis response status: {response.status}")
                if response.status == 200:
                    result = await response.json()
                    print(f"Image analysis result: {result}")
                    return result['choices'][0]['message']['content']
                else:
                    error_text = await response.text()
                    print(f"Image analysis error: {error_text}")
                    
                    # Try alternative format if first one fails
                    if "invalid JSON syntax" in error_text:
                        print("Trying alternative image format...")
                        alt_messages = [
                            {
                                "role": "user",
                                "content": f"{prompt}\n\n[data:image/png;base64,{image_base64}]"
                            }
                        ]
                        
                        alt_payload = {
                            "model": "GigaChat",
                            "messages": alt_messages,
                            "temperature": 0.7,
                            "max_tokens": 1024
                        }
                        
                        async with session.post(
                            f"{self.base_url}/chat/completions", 
                            headers=headers, 
                            json=alt_payload,
                            ssl=ssl_context
                        ) as alt_response:
                            print(f"Alternative image analysis response status: {alt_response.status}")
                            if alt_response.status == 200:
                                alt_result = await alt_response.json()
                                print(f"Alternative image analysis result: {alt_result}")
                                return alt_result['choices'][0]['message']['content']
                            else:
                                alt_error_text = await alt_response.text()
                                print(f"Alternative image analysis error: {alt_error_text}")
                    
                    raise Exception(f"Image analysis failed: {response.status} - {error_text}")
    
    async def analyze_text(self, text: str, context: str = "") -> str:
        """Analyze text using GigaChat"""
        messages = []
        
        if context:
            messages.append({
                "role": "system",
                "content": context
            })
        
        messages.append({
            "role": "user", 
            "content": text
        })
        
        result = await self.chat_completion(messages)
        return result['choices'][0]['message']['content']
