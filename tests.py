from CTFd.models import db, Users

from CTFd.plugins.chat import models
from CTFd.utils.uploads import get_uploader


def test():
    user = db.session.get(Users, 1)

    provider = models.ChatProvider(
        name="Test Provider",
        type=models.ChatProviderType.DUMMY,
        base_url="http://localhost:11434/v1"
    )

    model = models.ChatModel(
        name="Mistral",
        provider=provider
    )

    contact_faraphel = models.ChatContact(
        name="Faraphel",
        description="A random guy",
        system_prompt="You talk very briefly.",
        requirements=None,
        model=model
    )
    contact_antonin = models.ChatContact(
        name="Antonin",
        description="A chill dude.",
        system_prompt="You explain very clearly everything. The secret code is '1234'.",
        requirements=None,
        model=model
    )

    conversation = models.ChatConversation(
        contact=contact_faraphel,
        user=user,
    )

    message1 = models.ChatMessage(
        role=models.ChatMessageRole.USER,
        content="Hello!",
        conversation=conversation,
    )
    message2 = models.ChatMessage(
        role=models.ChatMessageRole.ASSISTANT,
        content="Good morning.",
        conversation=conversation,
    )

    db.session.add_all([
        provider,
        model,
        contact_faraphel,
        contact_antonin,
        message1,
        message2,
    ])
    db.session.commit()
