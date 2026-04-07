# AI Telegram Bot with GigaChat

Telegram bot with AI capabilities powered by GigaChat API that can analyze text, images, and voice messages.

## Features

- **Text Analysis**: Process and respond to text messages using GigaChat
- **Image Analysis**: Analyze images and provide descriptions/answers
- **Voice Message Processing**: Transcribe voice messages and analyze the content
- **Multi-format Support**: Works with various image formats and Telegram voice messages

## Prerequisites

**For Local Development:**
- Python 3.8+
- FFmpeg (for voice processing)
- GigaChat API credentials (Client ID and Authorization Key)
- Telegram Bot Token

**For Docker Deployment:**
- Docker and Docker Compose
- GigaChat API credentials (Client ID and Authorization Key)
- Telegram Bot Token

## Installation

1. Clone or download the project files
2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables in `.env` file:
```env
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
GIGACHAT_CLIENT_ID=your_gigachat_client_id
GIGACHAT_AUTH_KEY=your_gigachat_auth_key
```

## Configuration

### Getting Telegram Bot Token
1. Talk to [@BotFather](https://t.me/BotFather) on Telegram
2. Create a new bot with `/newbot` command
3. Copy the bot token

### Getting GigaChat API Credentials
1. Register at [GigaChat API](https://developers.sber.ru/portal/gigachat)
2. Get your Client ID and Authorization Key
3. Add them to the `.env` file

## Usage

### Running the Bot

**Method 1: Local Development**
```bash
python main.py
```

**Method 2: Docker Deployment**
```bash
# Build and run with Docker Compose
docker-compose up --build

# Or run in detached mode
docker-compose up -d --build

# Stop the container
docker-compose down

# View logs
docker-compose logs -f
```

**Method 3: Docker Only**
```bash
# Build the image
docker build -t ai-telegram-bot .

# Run the container
docker run --env-file .env --name ai-telegram-bot ai-telegram-bot
```

### Bot Commands
- `/start` - Start the bot and see welcome message
- `/help` - Show available commands and features

### Supported Message Types
- **Text Messages**: Send any text and get AI responses
- **Photos**: Send images with optional captions for analysis
- **Voice Messages**: Send voice notes (Telegram's OGG format) for transcription and analysis
- **Document Images**: Send image files as documents

## Project Structure

```
ai_telegram_bot/
    main.py              # Main bot application
    gigachat_api.py      # GigaChat API integration
    voice_processor.py   # Voice message processing
    requirements.txt     # Python dependencies
    Dockerfile          # Docker configuration
    docker-compose.yml  # Docker Compose configuration
    .dockerignore       # Docker ignore file
    .env                # Environment variables
    README.md           # This file
```

## How It Works

1. **Text Processing**: 
   - User sends text message
   - Bot forwards to GigaChat API
   - Returns AI response

2. **Image Processing**:
   - User sends image
   - Bot converts to base64
   - Sends to GigaChat vision API
   - Returns analysis/response

3. **Voice Processing**:
   - User sends voice message
   - Bot converts OGG to WAV
   - Transcribes using speech recognition
   - Sends transcribed text to GigaChat
   - Returns AI response

## Dependencies

- `python-telegram-bot` - Telegram bot framework
- `aiohttp` - HTTP client for API requests
- `python-dotenv` - Environment variable management
- `pydub` - Audio processing
- `SpeechRecognition` - Voice-to-text conversion
- `Pillow` - Image processing

## Troubleshooting

### Common Issues

1. **Authentication Errors**
   - Check if GigaChat credentials are correct
   - Verify the tokens haven't expired

2. **Voice Recognition Issues**
   - Ensure FFmpeg is installed for audio processing
   - Check microphone quality and speak clearly

3. **Image Processing Errors**
   - Verify image format is supported
   - Check image size (large images may timeout)

### Installing FFmpeg (required for audio processing)

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**Windows:**
Download from [FFmpeg official site](https://ffmpeg.org/download.html)

## Security Notes

- Never share your API tokens or bot tokens publicly
- Keep the `.env` file secure and out of version control
- Use environment variables in production

## License

This project is for educational purposes. Use responsibly and comply with Telegram and GigaChat API terms of service.

## Support

For issues with:
- **GigaChat API**: Check [GigaChat documentation](https://developers.sber.ru/portal/gigachat)
- **Telegram Bot API**: Check [Telegram Bot documentation](https://core.telegram.org/bots/api)
- **This Project**: Create an issue in the repository
