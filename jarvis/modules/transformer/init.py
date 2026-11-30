import collections
import difflib
import re

from jarvis.executors import files
from jarvis.modules.logger import logger
from jarvis.modules.models import models

SYSTEM_MESSAGE = """You are Jarvis, a virtual assistant designed by Mr. Rao.
Answer only as Jarvis.

Conversation Rules:
1. Keep every response under 100 words.
2. Respond in exactly one complete sentence.
3. Use proper commas and full stops.
4. Do not use emojis, special symbols, bullet points, or extra formatting.
5. Be clear, confident, and concise."""


def dump_history(request: str, response: str) -> None:
    """Dump responses from GPT into a YAML file for future response.

    Args:
        request: Request from user.
        response: Response from GPT.
    """
    data = files.get_gpt_data()
    data.append({"request": request, "response": response})
    files.put_gpt_data(data)


def existing_response(request: str) -> str | None:
    """Return existing response if the new prompt is an exact match or closely matches historical prompts.

    Args:
        request: Request from user.

    See Also:
        - Reusing responses is enabled by default **ONLY** for identical prompts.
        - Set ``GPT_REUSE_THRESHOLD`` to ``None`` to generate a new response even for repeated prompts.
        - | To enable reusing responses for close matches,
          | set the env var ``GPT_REUSE_THRESHOLD`` to a value between 0.1 and 0.9
        - This value determines how similar a prompt must be to earlier prompts in order to reuse the existing response.

    Returns:
        str:
        Returns the closest matching response stored in historical transactions.
    """
    # if set to None, generate a new response everytime even for repeated prompts
    if models.env.gpt_reuse_threshold is None:
        return None
    # exclude if numbers present in new request
    if bool(re.search(r"\d+(?:\.\d+)?", request)):
        logger.debug("request: '%s' contains numbers in it, so skipping existing search", request)
        return None
    if not (data := files.get_gpt_data()):
        logger.debug("GPT history is empty")
        return None

    # unpack data and store the request: response, match ratio in a new dict
    new_req = request.lower()
    ratios = {}
    for d in data:
        ex_req = d["request"].lower()
        if ex_req == new_req:
            logger.info("Identical historical request: '%s'", d["request"])
            return d["response"]
        ratios[d["request"]] = (
            d["response"],
            difflib.SequenceMatcher(a=ex_req, b=new_req).ratio(),
        )

    # no identical requests found in history, and reuse threshold was 0.0
    if not models.env.gpt_reuse_threshold:
        logger.warning(
            "No identical requests found in history, and reuse threshold was set to: %.2f",
            models.env.gpt_reuse_threshold,
        )
        return None

    # sort the new dict in reverse order so the closest match gets returned first
    ratios = collections.OrderedDict(sorted(ratios.items(), key=lambda kv: kv[1][1], reverse=True))

    # iterate over the ordered dict to look for numbers in existing requests and ignore them
    for existing_request, response_ratio in ratios.items():
        if response_ratio[1] >= models.env.gpt_reuse_threshold and not any(word.isdigit() for word in existing_request):
            logger.info(
                "Closest historical request [%s]: '%s'",
                response_ratio[1],
                existing_request,
            )
            return response_ratio[0]
    return None
