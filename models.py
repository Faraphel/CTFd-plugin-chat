import enum
import uuid
import datetime

from CTFd.models import db, Users


MESSAGE_LENGTH: int = 4096  # the length of a message


class UUID(db.TypeDecorator):
    """
    UUID type for the database
    internally stored as a binary to save space
    """

    impl = db.BINARY(16)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if isinstance(value, uuid.UUID):
            return value.bytes

        return uuid.UUID(value).bytes

    def process_result_value(self, value, dialect):
        if value is None:
            return value

        return uuid.UUID(bytes=value)


class ChatProviderType(enum.IntEnum):
    """
    Types of model providers
    """

    DUMMY = 0
    OLLAMA = 1


class ChatProvider(db.Model):
    """
    Represent an model provider
    """

    __tablename__ = "chat_providers"

    id = db.Column(UUID, primary_key=True, default=uuid.uuid4)

    name = db.Column(db.String(length=64), nullable=False)

    type = db.Column(db.Enum(ChatProviderType), nullable=False)
    base_url = db.Column(db.String(length=128), nullable=False)
    token = db.Column(db.String(length=128), nullable=True)


class ChatModel(db.Model):
    """
    Represent an AI model
    """

    __tablename__ = "chat_models"

    id = db.Column(UUID, primary_key=True, default=uuid.uuid4)

    name = db.Column(db.String(length=64), nullable=False)
    think = db.Column(db.Boolean, nullable=False, default=False)

    provider_id = db.Column(
        UUID,
        db.ForeignKey(ChatProvider.id, ondelete="CASCADE"),
        nullable=False
    )
    provider = db.relationship(ChatProvider, backref="models", lazy=True)


class ChatContact(db.Model):
    """
    Represent a contact
    """

    __tablename__ = "chat_contacts"

    id = db.Column(UUID, primary_key=True, default=uuid.uuid4)

    name = db.Column(db.String(length=64), nullable=False)
    avatar_id = db.Column(db.Integer, db.ForeignKey("files.id", ondelete="SET NULL"), nullable=True)
    avatar = db.relationship("Files", foreign_keys=[avatar_id], lazy=True)
    description = db.Column(db.String(length=256), nullable=True)

    system_prompt = db.Column(db.String(length=MESSAGE_LENGTH), nullable=False)

    # TODO(Faraphel): see CTFd/api/v1/challenges.py:197
    requirements = db.Column(db.JSON, nullable=True)

    model_id = db.Column(
        UUID,
        db.ForeignKey(ChatModel.id, ondelete="CASCADE"),
        nullable=False
    )
    model = db.relationship(ChatModel, backref="contacts", lazy=True)


class ChatConversation(db.Model):
    """
    Represent a conversation
    """

    __tablename__ = "chat_conversations"

    id = db.Column(UUID, primary_key=True, default=uuid.uuid4)

    timestamp = db.Column(db.DateTime, nullable=False, default=lambda: datetime.datetime.now(datetime.UTC))

    contact_id = db.Column(
        UUID,
        db.ForeignKey(ChatContact.id, ondelete="CASCADE"),
        nullable=False
    )
    contact = db.relationship(ChatContact, backref="conversations", lazy=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey(Users.id, ondelete="CASCADE"),
        nullable=False
    )
    user = db.relationship(Users, lazy=True)


class ChatMessageRole(enum.IntEnum):
    """
    Types of chat message roles
    """

    SYSTEM = 0
    USER = 1
    ASSISTANT = 2


class ChatMessage(db.Model):
    """
    Represent a message with a contact
    """

    __tablename__ = "chat_messages"

    id = db.Column(UUID, primary_key=True, default=uuid.uuid4)

    role = db.Column(db.Enum(ChatMessageRole), nullable=False)
    content = db.Column(db.String(length=MESSAGE_LENGTH), nullable=False)
    timestamp = db.Column(db.DateTime, nullable=False, default=lambda: datetime.datetime.now(datetime.UTC))

    conversation_id = db.Column(
        UUID,
        db.ForeignKey(ChatConversation.id, ondelete="CASCADE"),
        nullable=False
    )
    conversation = db.relationship(ChatConversation, backref="messages", lazy=True)

    def __repr__(self):
        return f"<{self.__class__.__name__} {self.id} {self.role.name} {self.content[:64]!r}>"
