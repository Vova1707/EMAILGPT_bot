import io
import tempfile
import os
from pydub import AudioSegment
from pydub.utils import make_chunks
import speech_recognition as sr
from typing import Optional


class VoiceProcessor:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        
    async def convert_ogg_to_wav(self, ogg_data: bytes) -> bytes:
        """Convert OGG audio data to WAV format"""
        try:
            # Create temporary files for conversion
            with tempfile.NamedTemporaryFile(suffix='.ogg', delete=False) as ogg_file:
                ogg_file.write(ogg_data)
                ogg_path = ogg_file.name
            
            # Convert OGG to WAV
            audio = AudioSegment.from_ogg(ogg_path)
            wav_path = ogg_path.replace('.ogg', '.wav')
            audio.export(wav_path, format='wav')
            
            # Read WAV data
            with open(wav_path, 'rb') as wav_file:
                wav_data = wav_file.read()
            
            # Clean up temporary files
            os.unlink(ogg_path)
            os.unlink(wav_path)
            
            return wav_data
            
        except Exception as e:
            raise Exception(f"Audio conversion failed: {str(e)}")
    
    async def transcribe_audio(self, audio_data: bytes, language: str = "ru-RU") -> str:
        """Transcribe audio data to text using speech recognition"""
        try:
            # Convert bytes to audio file
            audio_file = io.BytesIO(audio_data)
            
            # Use speech recognition
            with sr.AudioFile(audio_file) as source:
                audio = self.recognizer.record(source)
                
            # Recognize speech
            text = self.recognizer.recognize_google(audio, language=language)
            return text
            
        except sr.UnknownValueError:
            return "Could not understand audio"
        except sr.RequestError as e:
            raise Exception(f"Speech recognition service error: {str(e)}")
        except Exception as e:
            raise Exception(f"Audio transcription failed: {str(e)}")
    
    async def process_voice_message(self, voice_data: bytes, language: str = "ru-RU") -> str:
        """Process voice message from Telegram (OGG format)"""
        try:
            # Convert OGG to WAV
            wav_data = await self.convert_ogg_to_wav(voice_data)
            
            # Transcribe to text
            text = await self.transcribe_audio(wav_data, language)
            
            return text
            
        except Exception as e:
            raise Exception(f"Voice message processing failed: {str(e)}")
