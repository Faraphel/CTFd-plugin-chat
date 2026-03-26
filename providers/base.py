import typing

from .. import models

from . import dummy, ollama


def chat(
        provider_type: models.ChatProviderType,
        base_url: str,
        model_name: str,
        token: typing.Optional[str],
        messages: list[models.ChatMessage],
        think: bool = False
) -> typing.Iterator[str]:
    """
    Dispatcher to chat with a provider token per token.
    :param provider_type: the provider type
    :param base_url: the base url
    :param model_name: the model name
    :param token: the token
    :param messages: the conversation messages
    :param think: whether to enable thinking (ollama)
    :return: the iterator of messages
    """

    callback: typing.Callable

    match provider_type:
        case models.ChatProviderType.DUMMY:
            callback = dummy.chat
        case models.ChatProviderType.OLLAMA:
            callback = ollama.chat
        case _:
            raise ValueError("Unknown provider type.")

    return callback(base_url, model_name, token, messages, think)
