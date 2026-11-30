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

import time
from multiprocessing.pool import ThreadPool
from threading import Thread

from jarvis.executors import static_responses
from jarvis.modules.audio import speaker
from jarvis.modules.logger import logger
from jarvis.modules.models import enums, models
from jarvis.modules.transformer import init, ollama_mod, openai_mod
from jarvis.modules.utils import support


def query(phrase: str) -> None:
    """Queries the Ollama api with the request and speaks the response.

    Args:
        phrase: Takes the phrase spoken as an argument.

    See Also:
        This plugin can fetch responses from a mapping file for, reusability when requests are identical.
    """
    if response := init.existing_response(request=phrase):
        logger.info("GPT: Rendering response from existing results.")
        speaker.speak(text=response)
        return
    logger.debug("GPT: Generating response from: %s", models.env.ollama_model)
    try:
        start_time = time.time()
        if instance and isinstance(instance, ollama_mod.Ollama):
            model = models.env.ollama_model
            process = ThreadPool(processes=1).apply_async(instance.generator, args=(phrase,))
        elif instance and isinstance(instance, openai_mod.OpenAI):
            model = models.env.openai_model
            process = ThreadPool(processes=1).apply_async(instance.generator, args=(phrase,))
        else:
            raise Exception(f"GPT instance is either invalid or null - {instance}")
        model_response = process.get(models.env.gpt_timeout)
        token_gen = support.time_converter(time.time() - start_time)
        logger.info("GPT: Finished generating response from: %s in %s", model, token_gen)
    except Exception as error:
        logger.error("%s - %s", type(error), error)
        static_responses.un_processable()
        return
    if model_response:
        Thread(target=init.dump_history, args=(phrase, model_response)).start()
        speaker.speak(text=model_response)
    else:
        logger.error("Unable to process response for %s", phrase)
        static_responses.un_processable()


instance: ollama_mod.Ollama | openai_mod.OpenAI | None = None
if models.startup_gpt:
    if models.env.gpt_reuse_threshold:
        start = (
            f"Initiating GPT instance for {models.settings.pname.value!r} with a "
            f"reuse threshold of '{models.env.gpt_reuse_threshold:.2f}'"
        )
    else:
        start = f"Initiating GPT instance for {models.settings.pname.value!r}"
    logger.info(start)
    if models.settings.pname == enums.ProcessNames.jarvis:
        support.write_screen(start)
    try:
        if models.env.openai_server:
            instance = openai_mod.OpenAI()
        elif models.env.ollama_server:
            instance = ollama_mod.Ollama()
        else:
            raise ValueError("No GPT instance configured")
        finish = f"GPT instance has been loaded for {models.settings.pname.value!r}"
        if models.settings.pname == enums.ProcessNames.jarvis:
            support.write_screen(finish)
        logger.info(finish)
    except ValueError as start_error:
        logger.error("Failed to load GPT instance for '%s'", models.settings.pname)
        if models.settings.pname == enums.ProcessNames.jarvis:
            support.write_screen(f"Failed to load GPT instance: {start_error.__str__()!r}")
            time.sleep(3)
else:
    logger.debug("Startup disabled for GPT")
