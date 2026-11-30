"""Generative Pre-trained Transformer with Ollama API client.

Warnings:
    - This module uses a pre-trained transformer to generate predictive responses.
    - Although this feature is enabled by default, please note that machine learning models are memory beasts.
    - Please refer the following minimum requirements before choosing the right model.

**RAM Requirements**
    - 8 GB to run the 7B models
    - 16 GB to run the 13B models
    - 32 GB to run the 33B models

References:
    - Model Artifactory: https://ollama.com/library
    - Alternatives: https://huggingface.co/meta-llama
    - Supported Models: https://github.com/ollama/ollama/blob/main/README.md#model-library
"""

import ollama

from jarvis.modules.logger import logger
from jarvis.modules.models import models
from jarvis.modules.transformer import init


class Ollama:
    """Wrapper for Ollama client that initiates AI integration.

    >>> Ollama

    """

    def __init__(self):
        """Instantiates the Ollama client."""
        self.client = ollama.Client(host=str(models.env.ollama_server))
        self._pick_model()

    def _pick_model(self) -> None:
        """Picks a model for the session.

        See Also:
            If ``GPT_MODEL`` is set to "auto", the first available model in Ollama library is chosen.

        Returns:
            str:
            Returns the model name.
        """
        if models.env.gpt_model != "auto":
            return
        try:
            if ollama_models := self.client.list().models:
                if default_model := ollama_models[0].model:
                    models.env.gpt_model = default_model
                    return
            raise ValueError("No models available")
        except Exception as error:
            logger.error(error)
            raise ValueError(error.__str__())

    def generator(self, phrase: str) -> str | None:
        """Interacts with the chosen Ollama model with a request and returns the response.

        Args:
            phrase: Takes the phrase spoken as an argument.

        Returns:
            str | None:
            Response string from the model.
        """
        generated = self.client.generate(
            model=models.env.gpt_model,
            prompt=phrase,
            system=init.SYSTEM_MESSAGE,
            options=ollama.Options(temperature=0.6, top_p=0.85, num_predict=100, repeat_penalty=1.05, num_ctx=2048),
        )
        return generated.response
