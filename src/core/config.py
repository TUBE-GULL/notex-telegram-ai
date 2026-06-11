from os import getenv
from typing import Optional


class ConfigurationError(Exception):
    """Raised when required configuration is missing."""
    pass


class Settings:
    """Application settings with validation."""

    def __init__(self):

        self.TOKEN: str = self._get_required('TOKEN')
        # OpenRouter is only used for voice transcription -> optional.
        self.OPENROUTER_KEY: str = getenv('API_KEY_OPENROUTER')
        self.OPENROUTER_MODEL: str = getenv('OPENROUTER_MODEL')
        self.OPENROUTER_AUDIO: str = getenv('OPENROUTER_AUDIO')

        # DeepSeek settings
        self.DEEPSEEK_KEY: str = self._get_required_api_key('API_KEY_DEEPSEEK')
        # self.DEEPSEEK_MODEL: str = getenv('DEEPSEEK_MODEL', 'deepseek-chat')

        # LM Studio settings
        self.LMSTUDIO_URL: str = getenv('LMSTUDIO_URL', 'http://localhost:1234/v1')
        self.LMSTUDIO_MODEL: str = getenv('LMSTUDIO_MODEL', 'local-model')


        self.DB_HOST: str = getenv('DB_HOST', 'localhost')
        self.DB_PORT: int = int(getenv('DB_PORT', '5432'))
        self.DB_NAME: str = getenv('DB_NAME', 'notex_db')
        self.DB_USER: str = getenv('DB_USER', 'notex_user')
        self.DB_PASSWORD: str = getenv('DB_PASSWORD', 'notex_password')

        
        self.REDIS_HOST: str = getenv('REDIS_HOST', 'localhost')
        self.REDIS_PORT: int = int(getenv('REDIS_PORT', '6379'))


    def _get_required(self, key: str) -> str:
        value = getenv(key)
        if not value:
            raise ConfigurationError(
                f" ==> !!! TOKEN not found '{key}' !!!\n"
            )
        return value

    def _get_required_api_key(self, key:str) -> str:
        value = getenv(key)
        if not value:
            raise ConfigurationError(
                f"==> !!! API KEY not foud '{key}' !!!\n"
            )
        return value

    @property
    def database_url(self) -> str:
        """PostgreSQL connection URL."""
        return f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def redis_url(self) -> str:
        """Redis connection URL."""
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/0"

settings = Settings()