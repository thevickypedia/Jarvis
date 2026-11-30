"""Generative Pre-trained Transformer with OpenAI client.

References:
    - Source: https://github.com/openai/openai-python
    - Supported Models: https://developers.openai.com/api/docs/models
"""

import os

import openai
from openai.types.chat import (
    ChatCompletionSystemMessageParam,
    ChatCompletionUserMessageParam,
)

from jarvis.modules.models import models
from jarvis.modules.transformer import init


class OpenAI:
    """Wrapper for the OpenAI client that initiates AI integration.

    >>> OpenAI

    """

    def __init__(self):
        """Instantiates the OpenAI client."""
        self.client = openai.OpenAI(
            base_url=str(models.env.openai_server), api_key=models.env.openai_apikey or os.getenv("OPENAI_API_KEY")
        )

    def generator(self, phrase: str) -> str | None:
        """Interacts with the chosen OpenAI model with a request and returns the response.

        Args:
            phrase: Takes the phrase spoken as an argument.

        Returns:
            str | None:
            Response string from the model.
        """
        response = self.client.chat.completions.create(
            model=models.env.openai_model,
            messages=[
                ChatCompletionSystemMessageParam(role="system", content=init.SYSTEM_MESSAGE),
                ChatCompletionUserMessageParam(role="user", content=phrase),
            ],
        )
        return response.choices[0].message.content
