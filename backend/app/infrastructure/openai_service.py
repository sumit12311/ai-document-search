import logging
from openai import OpenAI
from app.core.config import settings
from app.domain.llm_service import LLMService

logger = logging.getLogger("openai_service")


class OpenAIService(LLMService):
    """Concrete implementation of LLMService utilizing the official OpenAI client SDK."""

    def __init__(self) -> None:
        # Initialize client. Falls back to environment variable OPENAI_API_KEY automatically.
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.embeddings_model = "text-embedding-3-small"
        self.chat_model = "gpt-4-turbo"
        # Dimensions for text-embedding-3-small
        self.embedding_dimension = 1536

    def generate_embedding(self, text: str) -> list[float]:
        try:
            cleaned_text = text.replace("\n", " ")
            response = self.client.embeddings.create(
                input=[cleaned_text],
                model=self.embeddings_model,
            )
            return response.data[0].embedding
        except Exception as e:
            logger.error(f"OpenAI embedding generation failed: {e}")
            raise RuntimeError(f"OpenAI embedding error: {e}") from e

    def generate_embeddings_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
            
        try:
            cleaned_texts = [t.replace("\n", " ") for t in texts]
            response = self.client.embeddings.create(
                input=cleaned_texts,
                model=self.embeddings_model,
            )
            return [data.embedding for data in response.data]
        except Exception as e:
            logger.error(f"OpenAI batch embedding generation failed: {e}")
            raise RuntimeError(f"OpenAI batch embedding error: {e}") from e

    def generate_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.chat_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
            )
            content = response.choices[0].message.content
            return str(content) if content else ""
        except Exception as e:
            logger.error(f"OpenAI chat completion failed: {e}")
            raise RuntimeError(f"OpenAI completion error: {e}") from e
