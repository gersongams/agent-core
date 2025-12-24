from abc import ABC, abstractmethod

from langchain_core.language_models import BaseChatModel


class BaseLLMProvider(ABC):
    @abstractmethod
    def get_chat_model(self) -> BaseChatModel:
        """Return the chat model instance."""
        pass

    @abstractmethod
    def get_model_name(self) -> str:
        """Return the model name."""
        pass
