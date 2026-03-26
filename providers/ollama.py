import enum
import json
import typing

import requests

from .. import models


class ModelState(enum.IntEnum):
    NONE = 0
    THINKING = 1
    CONTENT = 2


def role_stringify(role: models.ChatMessageRole) -> str:
    """
    Return the ollama string for this role
    """

    match role:
        case models.ChatMessageRole.SYSTEM:
            return "system"
        case models.ChatMessageRole.USER:
            return "user"
        case models.ChatMessageRole.ASSISTANT:
            return "assistant"
        case _:
            raise ValueError("Unknown chat message role.")


def chat(base_url: str, model_name: str, token: str, messages: list[models.ChatMessage], think: bool = False) -> typing.Iterator[str]:
    """
    Chat with an ollama server token per token.
    """

    with requests.post(
        base_url + "/chat",
        json={
            "model": model_name,
            "messages": [
                {
                    "role": role_stringify(message.role),
                    "content": message.content,
                }
                for message in messages
            ],
            "stream": True,
            "think": think,
        },
        stream=True,
        timeout=60,  # TODO(Faraphel): configurable?
    ) as response:
        state = ModelState.NONE

        for chunk in response.iter_lines():
            data: dict = json.loads(chunk)

            message = data.get("message")
            if message is None:
                continue

            thinking = message.get("thinking")
            if (thinking is None or len(thinking) == 0) and state == ModelState.THINKING:
                state = ModelState.NONE
                yield "[/THINKING]"

            if thinking is not None and len(thinking) > 0 and state != ModelState.THINKING:
                state = ModelState.THINKING
                yield "[THINKING]"

            content = message.get("content")
            if content is not None and len(content) > 0 and state != ModelState.THINKING:
                state = ModelState.CONTENT
                yield content
