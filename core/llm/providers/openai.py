from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI

from core.config import settings
from core.llm.providers.base import BaseLLMProvider


class OpenAIProvider(BaseLLMProvider):
    def __init__(self, model: str | None = None, temperature: float = 0.7):
        self.model = model or settings.openai_model
        self.temperature = temperature
        self._chat_model: ChatOpenAI | None = None

    def get_chat_model(self) -> BaseChatModel:
        if self._chat_model is None:
            self._chat_model = ChatOpenAI(
                model=self.model,
                temperature=self.temperature,
                api_key=settings.openai_api_key,
            )
        return self._chat_model

    def get_model_name(self) -> str:
        return self.model
