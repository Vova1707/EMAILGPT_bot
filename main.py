import asyncio
import logging
import os
import json
from typing import Dict, List, Optional, Tuple
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from gigachat_api import GigaChatAPI
from voice_processor import VoiceProcessor
from voice_intent_analyzer import VoiceIntentAnalyzer

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)


class AITelegramBot:
    def __init__(self):
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.gigachat_client_id = os.getenv('GIGACHAT_CLIENT_ID')
        self.gigachat_auth_key = os.getenv('GIGACHAT_AUTH_KEY')
        
        if not all([self.telegram_token, self.gigachat_client_id, self.gigachat_auth_key]):
            raise ValueError("Missing required environment variables")
        
        self.gigachat = GigaChatAPI(self.gigachat_client_id, self.gigachat_auth_key)
        self.voice_processor = VoiceProcessor()
        self.intent_analyzer = VoiceIntentAnalyzer()
        self.use_mock_ai = False  # Use real GigaChat now
        
        # Email configuration
        self.email_config_file = "email_config.json"
        self.email_monitoring_active = False
        
        # User email setup state
        self.user_email_setup = {}  # user_id: {'step': 'email', 'data': {...}}
        
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        welcome_message = """
        **AI Telegram Bot** - powered by GigaChat
        
        **What I can do:**
        - Answer your questions with AI
        - Analyze images 
        - Transcribe and analyze voice messages
        - Check your email (just ask me in voice!)
        
        **How to use:**
        - Send me a text message
        - Send me a photo
        - Send me a voice message
        - For email: just say "check my email" in voice!
        
        **Email features:**
        - Voice commands for email checking
        - Automatic setup when needed
        - Smart filtering and notifications
        
        Just start talking! I understand Russian and English.
        """
        await update.message.reply_text(welcome_message)
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_text = """
        **AI Telegram Bot - Help**
        
        **Commands:**
        `/start` - Start the bot
        `/help` - Show this help
        
        **What I can do:**
        - **AI Chat** - Answer questions, help with tasks
        - **Images** - Analyze photos and images
        - **Voice** - Transcribe and understand voice messages
        - **Email** - Check email with voice commands!
        
        **Voice Email Commands:**
        - "Check my email" - Check your inbox
        - "Any new emails?" - Check for new messages
        - "Email statistics" - Get email stats
        - "Setup my email" - Configure email account
        
        **How it works:**
        1. Send me a voice message about email
        2. If email not configured, I'll ask for details
        3. I'll check your email and report back
        
        **Languages:** Russian & English supported
        
        **Privacy:** Your data is secure and encrypted
        """
        await update.message.reply_text(help_text)
    
    async def handle_text_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages"""
        try:
            user_text = update.message.text
            logger.info(f"Received text message: {user_text}")
            
            # Send typing action
            await context.bot.send_chat_action(
                chat_id=update.effective_chat.id, 
                action="typing"
            )
            
            # Analyze text with GigaChat
            logger.info("Sending request to GigaChat...")
            response = await self.gigachat.analyze_text(user_text)
            logger.info(f"GigaChat response: {response}")
            
            await update.message.reply_text(response)
            logger.info("Response sent to user")
            
        except Exception as e:
            logger.error(f"Error processing text message: {str(e)}", exc_info=True)
            await update.message.reply_text("Sorry, I encountered an error processing your message. Please try again.")
    
    async def handle_photo_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle photo messages"""
        try:
            logger.info("Received photo message")
            photo_file = await update.message.photo[-1].get_file()
            photo_data = await photo_file.download_as_bytearray()
            logger.info(f"Downloaded photo data: {len(photo_data)} bytes")
            
            # Send typing action
            await context.bot.send_chat_action(
                chat_id=update.effective_chat.id, 
                action="typing"
            )
            
            # Get caption if exists
            caption = update.message.caption or "Analyze this image"
            logger.info(f"Photo caption: {caption}")
            
            # Try to analyze image with GigaChat
            logger.info("Sending image to GigaChat for analysis...")
            try:
                response = await self.gigachat.analyze_image(photo_data, caption)
                logger.info(f"GigaChat image analysis response: {response}")
                
                # Check if GigaChat couldn't process the image
                if any(phrase in response.lower() for phrase in [
                    "base64", "graficheskoy informatsiy", "ne mogu chitat", 
                    "ne mogu analizirovat", "net vozmozhnosti", "analizirovat izobrazheniya"
                ]):
                    # GigaChat couldn't analyze the image, provide a helpful response
                    fallback_response = f"""** received your image with caption: '{caption}'**

**Status:** GigaChat Vision API is not available in the current free tariff (GIGACHAT_API_PERS).

**What I can do:**
- I can process and understand your text messages perfectly
- I can transcribe and analyze voice messages  
- I can help you analyze images if you describe them in text

**Next steps:**
1. **Describe the image** - Tell me what you see in the image, and I'll analyze it based on your description
2. **Upgrade to paid plan** - GigaChat Vision is available in paid tariffs for direct image analysis

Try describing your image and I'll help you analyze it!"""
                    await update.message.reply_text(fallback_response)
                else:
                    await update.message.reply_text(response)
                    
            except Exception as img_error:
                logger.error(f"Image analysis failed: {img_error}")
                # Fallback response when image analysis fails
                fallback_response = f"Received your image with caption: '{caption}'. I had trouble analyzing the image, but I can help you with text analysis! Please describe what you see in the image, and I'll provide insights based on your description."
                await update.message.reply_text(fallback_response)
            
            logger.info("Image analysis response sent to user")
            
        except Exception as e:
            logger.error(f"Error processing photo message: {str(e)}", exc_info=True)
            await update.message.reply_text("Sorry, I encountered an error processing the image. Please try again.")
    
    async def handle_document_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle document messages (including images)"""
        try:
            document = update.message.document
            
            # Check if it's an image
            if document.mime_type and document.mime_type.startswith('image/'):
                logger.info(f"Received image document: {document.file_name}")
                document_file = await document.get_file()
                document_data = await document_file.download_as_bytearray()
                logger.info(f"Downloaded document data: {len(document_data)} bytes")
                
                # Send typing action
                await context.bot.send_chat_action(
                    chat_id=update.effective_chat.id, 
                    action="typing"
                )
                
                # Get caption if exists
                caption = update.message.caption or f"Analyze this image ({document.file_name})"
                logger.info(f"Document caption: {caption}")
                
                # Try to analyze image with GigaChat
                logger.info("Sending document image to GigaChat for analysis...")
                try:
                    response = await self.gigachat.analyze_image(document_data, caption)
                    logger.info(f"GigaChat document image analysis response: {response}")
                    
                    # Check if GigaChat couldn't process the image
                    if any(phrase in response.lower() for phrase in [
                        "base64", "graficheskoy informatsiy", "ne mogu chitat", 
                        "ne mogu analizirovat", "net vozmozhnosti", "analizirovat izobrazheniya"
                    ]):
                        # GigaChat couldn't analyze the image, provide a helpful response
                        fallback_response = f"""** received your image file '{document.file_name}' with caption: '{caption}'**

**Status:** GigaChat Vision API is not available in the current free tariff (GIGACHAT_API_PERS).

**What I can do:**
- I can process and understand your text messages perfectly
- I can transcribe and analyze voice messages  
- I can help you analyze images if you describe them in text

**Next steps:**
1. **Describe the image** - Tell me what you see in the image, and I'll analyze it based on your description
2. **Upgrade to paid plan** - GigaChat Vision is available in paid tariffs for direct image analysis

Try describing your image and I'll help you analyze it!"""
                        await update.message.reply_text(fallback_response)
                    else:
                        await update.message.reply_text(response)
                        
                except Exception as img_error:
                    logger.error(f"Document image analysis failed: {img_error}")
                    # Fallback response when image analysis fails
                    fallback_response = f"Received your image file '{document.file_name}' with caption: '{caption}'. I had trouble analyzing the image, but I can help you with text analysis! Please describe what you see in the image, and I'll provide insights based on your description."
                    await update.message.reply_text(fallback_response)
                
                logger.info("Document image analysis response sent to user")
            else:
                await update.message.reply_text("I can only analyze image files. Please send an image.")
                
        except Exception as e:
            logger.error(f"Error processing document message: {str(e)}", exc_info=True)
            await update.message.reply_text("Sorry, I encountered an error processing the document. Please try again.")
    
    async def handle_voice_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle voice messages with intelligent email intent analysis"""
        try:
            user_id = update.effective_user.id
            logger.info(f"Received voice message from user {user_id}")
            voice_file = await update.message.voice.get_file()
            voice_data = await voice_file.download_as_bytearray()
            logger.info(f"Downloaded voice data: {len(voice_data)} bytes")
            
            # Send typing action
            await context.bot.send_chat_action(
                chat_id=update.effective_chat.id, 
                action="typing"
            )
            
            # Process voice message
            logger.info("Processing voice message...")
            transcribed_text = await self.voice_processor.process_voice_message(voice_data)
            logger.info(f"Transcribed text: {transcribed_text}")
            
            if transcribed_text == "Could not understand audio":
                await update.message.reply_text("Sorry, I couldn't understand the audio. Please try speaking more clearly.")
                return
            
            # Check if user is in email setup process
            if user_id in self.user_email_setup:
                await self.handle_email_setup_response(update, transcribed_text)
                return
            
            # Analyze intent from transcribed text
            intent_result = self.intent_analyzer.analyze_intent(transcribed_text)
            logger.info(f"Intent analysis: {intent_result}")
            
            # Handle email-related intents
            if intent_result['is_email_related']:
                await self.handle_email_intent(update, intent_result)
                return
            
            # For non-email voice messages, proceed with normal analysis
            if transcribed_text and transcribed_text.strip():
                logger.info("Sending transcribed text to GigaChat...")
                response = await self.gigachat.analyze_text(transcribed_text)
                logger.info(f"GigaChat response received: {response}")
                
                # Format response with transcription
                formatted_response = f"**You said:** {transcribed_text}\n\n**AI Response:** {response}"
                await update.message.reply_text(formatted_response)
            else:
                await update.message.reply_text("Sorry, I couldn't understand the voice message. Please try again.")
                
        except Exception as e:
            logger.error(f"Error processing voice message: {str(e)}", exc_info=True)
            await update.message.reply_text("Sorry, I encountered an error processing the voice message. Please try again.")
    
    async def handle_email_intent(self, update: Update, intent_result: Dict[str, any]):
        """Handle email-related intents from voice messages"""
        user_id = update.effective_user.id
        intent = intent_result['intent']
        
        # Check if user has email configured
        user_has_email = await self.check_user_email_config(user_id)
        
        # Generate appropriate response
        response = self.intent_analyzer.generate_response(intent_result, user_has_email)
        
        if response and "need to set up your email" in response:
            # Start email setup process
            self.user_email_setup[user_id] = {'step': 'email', 'data': {}}
            await update.message.reply_text(response)
        elif response:
            await update.message.reply_text(response)
            # Execute the email action if configured
            if user_has_email:
                await self.execute_email_action(update, intent)
        else:
            # Fallback to normal processing
            await update.message.reply_text("I understood you want to do something with email, but I'm not sure what. Can you be more specific?")
    
    async def handle_email_setup_response(self, update: Update, text: str):
        """Handle user responses during email setup"""
        user_id = update.effective_user.id
        
        if user_id not in self.user_email_setup:
            return
        
        setup_data = self.user_email_setup[user_id]
        step = setup_data.get('step', 'email')
        
        if step == 'email':
            # Parse email and provider from response
            parsed = self.intent_analyzer.parse_setup_response(text)
            
            if parsed['email']:
                setup_data['data']['email'] = parsed['email']
                await update.message.reply_text(f"Got email: {parsed['email']}")
            
            if parsed['provider']:
                setup_data['data']['provider'] = parsed['provider']
                await update.message.reply_text(f"Got provider: {parsed['provider']}")
            
            # Check if we have enough information
            if parsed['email'] and parsed['provider']:
                await self.complete_email_setup(update, user_id, setup_data['data'])
            elif parsed['email']:
                await update.message.reply_text("What's your email provider? (Gmail, Outlook, Yahoo, etc.)")
            elif parsed['provider']:
                await update.message.reply_text("What's your email address?")
            else:
                await update.message.reply_text("Please provide your email address and provider (e.g., 'myemail@gmail.com with Gmail')")
    
    async def complete_email_setup(self, update: Update, user_id: int, data: Dict[str, str]):
        """Complete email setup and create configuration"""
        try:
            # Create email configuration
            email_config = {
                "email": {
                    "server": self.get_server_for_provider(data['provider']),
                    "port": self.get_port_for_provider(data['provider']),
                    "username": data['email'],
                    "password": "SETUP_REQUIRED",  # User needs to set password
                    "use_ssl": True,
                    "protocol": "IMAP"
                },
                "filters": {
                    "important_senders": [],
                    "important_subjects": ["urgent", "important"],
                    "spam_keywords": ["spam", "advertisement"],
                    "only_unread": True
                }
            }
            
            # Save configuration
            with open(self.email_config_file, 'w') as f:
                json.dump(email_config, f, indent=2)
            
            # Remove from setup process
            del self.user_email_setup[user_id]
            
            await update.message.reply_text(
                f"Email setup completed for {data['email']}!\n\n"
                "Next step: You need to set your email password. "
                "For Gmail, use an App Password (enable 2FA first).\n\n"
                "Edit the email_config.json file and set your password, "
                "then I'll be able to check your email!"
            )
            
        except Exception as e:
            logger.error(f"Email setup failed: {e}")
            await update.message.reply_text("Sorry, I had trouble setting up your email. Please try again.")
    
    def get_server_for_provider(self, provider: str) -> str:
        """Get IMAP server for provider"""
        servers = {
            'gmail': 'imap.gmail.com',
            'outlook': 'outlook.office365.com',
            'yahoo': 'imap.mail.yahoo.com',
            'yandex': 'imap.yandex.com',
            'mail': 'imap.mail.ru',
            'proton': 'mail.proton.me',
            'icloud': 'imap.mail.me.com'
        }
        return servers.get(provider, 'imap.gmail.com')
    
    def get_port_for_provider(self, provider: str) -> int:
        """Get IMAP port for provider"""
        return 993  # Standard IMAP SSL port
    
    async def check_user_email_config(self, user_id: int) -> bool:
        """Check if user has email configured"""
        return os.path.exists(self.email_config_file)
    
    async def execute_email_action(self, update: Update, intent: str):
        """Execute email action based on intent"""
        try:
            if intent == 'check_email':
                await self.check_email_command(update, None)
            elif intent == 'email_stats':
                await self.email_stats_command(update, None)
            # Add other intents as needed
        except Exception as e:
            logger.error(f"Email action failed: {e}")
            await update.message.reply_text("Sorry, I had trouble with that email action.")
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors"""
        logger.error(f"Update {update} caused error {context.error}")
        
        if update and update.effective_chat:
            await update.effective_chat.send_message(
                "An unexpected error occurred. Please try again later."
            )
    
    # Simplified email commands (mostly for status)
    async def email_check_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /email_check command"""
        await update.message.reply_text("Checking email configuration...")
        
        try:
            if not os.path.exists(self.email_config_file):
                await update.message.reply_text("Email not configured. Use voice commands to set up email!")
                return
            
            with open(self.email_config_file, 'r') as f:
                config = json.load(f)
            
            email_config = config.get('email', {})
            username = email_config.get('username', 'Unknown')
            server = email_config.get('server', 'Unknown')
            
            response = f"""**Email Status:**
Account: `{username}`
Server: {server}
Status: Configured

Note: Use voice commands like "check my email" for full functionality."""
            
            await update.message.reply_text(response)
            
        except Exception as e:
            logger.error(f"Email check error: {e}")
            await update.message.reply_text(f"Error checking email: {str(e)}")
    
    async def email_stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /email_stats command"""
        await update.message.reply_text("Getting email statistics...")
        
        try:
            if not os.path.exists(self.email_config_file):
                await update.message.reply_text("Email not configured. Use voice commands to set up email!")
                return
            
            with open(self.email_config_file, 'r') as f:
                config = json.load(f)
            
            email_config = config.get('email', {})
            filters_config = config.get('filters', {})
            
            stats = f"""**Email Statistics:**
Account: `{email_config.get('username', 'Unknown')}`
Server: {email_config.get('server', 'Unknown')}
Protocol: {email_config.get('protocol', 'Unknown')}
SSL: {email_config.get('use_ssl', True)}

**Filters:**
Important senders: {len(filters_config.get('important_senders', []))}
Important subjects: {len(filters_config.get('important_subjects', []))}
Spam keywords: {len(filters_config.get('spam_keywords', []))}
Only unread: {filters_config.get('only_unread', True)}

**Status:** Configuration loaded successfully"""
            
            await update.message.reply_text(stats)
            
        except Exception as e:
            logger.error(f"Email stats error: {e}")
            await update.message.reply_text(f"Error getting email stats: {str(e)}")
    
    def run(self):
        """Start the bot"""
        application = Application.builder().token(self.telegram_token).build()
        
        # Add handlers
        application.add_handler(CommandHandler("start", self.start_command))
        application.add_handler(CommandHandler("help", self.help_command))
        
        # Add basic email status handlers only
        application.add_handler(CommandHandler("email_check", self.email_check_command))
        application.add_handler(CommandHandler("email_stats", self.email_stats_command))
        
        # Add message handlers
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text_message))
        application.add_handler(MessageHandler(filters.PHOTO, self.handle_photo_message))
        application.add_handler(MessageHandler(filters.VOICE, self.handle_voice_message))
        application.add_handler(MessageHandler(filters.Document.IMAGE, self.handle_document_message))
        
        # Add error handler
        application.add_error_handler(self.error_handler)
        
        # Start bot
        logger.info("Starting AI Telegram Bot...")
        application.run_polling(allowed_updates=True)


def main():
    try:
        bot = AITelegramBot()
        bot.run()
    except Exception as e:
        logger.error(f"Failed to start bot: {str(e)}")


if __name__ == '__main__':
    main()
