import logging
from pathlib import Path
from typing import Optional, List, Dict, Any
from openai import AsyncOpenAI

from core.config import settings

logger = logging.getLogger("Notex.OpenRouter")


# План: добавить промт, историю, защиту от случайных действий


class OpenRouterClient:
    """Base OpenRouter client with shared configuration."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_chat: Optional[str] = None,
        model_audio: Optional[str] = None,
        base_url: str = "https://openrouter.ai/api/v1"
    ):
        """
        Args:
            api_key: API key Openrouter
            model_chat: type model for chat
            model_audio: type model for audio
            base_url: Base URL
        """
        self.api_key = api_key or settings.OPENROUTER_KEY
        self.model_chat = model_chat or settings.OPENROUTER_MODEL
        self.model_audio = model_audio or settings.OPENROUTER_AUDIO
        self.base_url = base_url

        # OpenRouter is optional (voice only). Without a key the client stays
        # disabled and audio() raises a clear error instead of crashing on import.
        if self.api_key:
            self.client = AsyncOpenAI(api_key=self.api_key, base_url=self.base_url)
            logger.info(f"OpenRouter client initialized | Chat: {self.model_chat} | Audio: {self.model_audio}")
        else:
            self.client = None
            logger.warning("OpenRouter API key not set — voice transcription disabled")

    def _get_model_info(self, model: str) -> Dict[str, Any]:
        """
        Get model information from OpenRouter
        """
        # TODO: Implement model info fetching
        pass


class OpenRouterChat(OpenRouterClient):
    """OpenRouter client for chat completions."""

    async def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.3,
        max_tokens: int = 3000,
        tools: Optional[List[Dict[str, Any]]] = None
    ) -> Any:
        """
        Send chat completion request.

        Args:
            messages: [{"role": "user", "content": "..."}]
            temperature: (0-1)
            max_tokens: base 3000
            tools: (Function Calling)

        Returns:
            Chat completion response
        """
        try:
            params = {
                "model": self.model_chat,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens
            }

            if tools:
                params["tools"] = tools
                params["tool_choice"] = "auto"

            response = await self.client.chat.completions.create(**params)

            return response

        except Exception as e:
            logger.error(f"Error in chat: {e}")
            raise


class OpenRouterAudio(OpenRouterClient):
    """OpenRouter client for audio transcription."""

    async def audio(
        self,
        audio_bytes: bytes,
        filename: str = "audio.ogg",
        language: str = "ru",
        prompt: Optional[str] = None
    ) -> str:
        """
        Transcribe audio using OpenRouter audio-capable models.

        Args:
            audio_bytes: Audio data as bytes
            filename: Filename with extension
            language: Language code
            prompt: Optional prompt

        Returns:
            Transcribed text
        """
        if self.client is None:
            raise RuntimeError("OpenRouter API key not configured — voice transcription unavailable")
        try:
            import base64

            # Encode audio to base64
            audio_b64 = base64.b64encode(audio_bytes).decode()

            # Determine format (OpenRouter supports wav, mp3)
            audio_format = Path(filename).suffix.lstrip('.')
            if audio_format == 'ogg':
                audio_format = 'wav'  # Fallback for ogg

            logger.info(f"Transcribing audio: {len(audio_bytes)} bytes, format: {audio_format}")

            # Use chat completions with audio input (OpenRouter format)
            response = await self.client.chat.completions.create(
                model=self.model_audio,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "input_audio",
                                "input_audio": {
                                    "data": audio_b64,
                                    "format": audio_format
                                }
                            },
                            {
                                "type": "text",
                                "text": prompt or "Распознай речь из аудио и верни только текст."
                            }
                        ]
                    }
                ]
            )

            text = response.choices[0].message.content

            logger.info(f"Audio transcribed: {len(text)} chars")

            return text

        except Exception as e:
            logger.error(f"Error transcribing audio: {e}")
            raise


class LLM(OpenRouterChat, OpenRouterAudio):
    """Unified LLM client with chat and audio capabilities."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_chat: Optional[str] = None,
        model_audio: Optional[str] = None,
        base_url: str = "https://openrouter.ai/api/v1"
    ):
        """
        Initialize unified LLM client.

        Args:
            api_key: API key for OpenRouter
            model_chat: Model for text chat
            model_audio: Model for audio transcription
            base_url: Base URL for OpenRouter API
        """
        super().__init__(api_key, model_chat, model_audio, base_url)


# Global instance
llm = LLM()
