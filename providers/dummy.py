import time
import typing

TOKEN_INTERVAL: float = 0.3


def chat(
    base_url: str,
    model_name: str,
    token: str,
    messages: list,
    think: typing.Optional[bool] = None
) -> typing.Iterator[str]:
    """
    Chat with a dummy provider token per token.
    """

    print(f"dummy: {base_url} {model_name} {messages}")

    for i in range(50):
        time.sleep(TOKEN_INTERVAL)
        yield f"{i} "
