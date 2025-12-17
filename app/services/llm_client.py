import logging
import json
import os
from groq import AsyncGroq
from typing import Any, Dict
from app.config import settings
logger = logging.getLogger("careercraft.llm")

class LLMClient:
    def __init__(self):
        self.client = AsyncGroq(api_key=settings.GROQ_API_KEY)

        # Make model configurable with fallback
        self.model = getattr(settings, "GROQ_MODEL", "llama-3.1-8b-instant")

    async def generate_text(
        self,
        prompt: str,
        system_role: str = "You are a helpful career coach.",
        max_tokens: int = 1024,
        temperature: float = 0.7
    ) -> str:
        """
        Generate text using Groq-hosted Llama 3.
        """
        try:
            response = await self.client.chat.completions.create(
                messages=[
                    {"role": "system", "content": system_role},
                    {"role": "user", "content": prompt}
                ],
                model=self.model,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=15  # avoid hanging requests
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"LLM Text Generation Failed: {e}")
            return (
                "Our AI service is currently unavailable. "
                "Please retry after a few moments."
            )
    async def generate_json(
            self,
            prompt: str,
            system_role: str = "You are a structured data assistant.",
            max_tokens: int = 1024,
            temperature: float = 0.0
        ) -> Dict[str, Any]:
            """
            Instruct the LLM to produce JSON. Parse and validate.
            """
            try:
                response = await self.client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": system_role + " Output valid JSON only."},
                        {"role": "user", "content": prompt}
                    ],
                    model=self.model,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    timeout=20
                )
                raw = response.choices[0].message.content.strip()

                # Robust parsing: Find first '{' and last '}'
                first = raw.find("{")
                last = raw.rfind("}")
                if first != -1 and last != -1 and last > first:
                    candidate = raw[first:last+1]
                else:
                    candidate = raw

                return json.loads(candidate)

            except Exception as e:
                logger.error("LLM JSON Generation Failed: %s", e)
                return {}
# Singleton instance
llm_client = LLMClient()