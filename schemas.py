from marshmallow import fields as ma_fields, ValidationError

from CTFd.models import ma

from . import models


class ChatProviderTypeField(ma_fields.Field):
    def _deserialize(self, value, attr, data, **kwargs):
        if value is None or value == "":
            raise ValidationError("Missing data for required field.")
        if isinstance(value, models.ChatProviderType):
            return value
        try:
            return models.ChatProviderType(int(value))
        except (ValueError, TypeError):
            raise ValidationError("Not a valid choice.")

    def _serialize(self, value, attr, obj, **kwargs):
        if value is None:
            return None
        return value.value


class ChatProviderSchema(ma.ModelSchema):
    type = ChatProviderTypeField(required=True)

    class Meta:
        model = models.ChatProvider
        include_fk = True
        include_relationships = True
        dump_only = ("id",)


class ChatModelSchema(ma.ModelSchema):
    provider_id = ma_fields.UUID(required=True)

    class Meta:
        model = models.ChatModel
        include_fk = True
        include_relationships = True
        dump_only = ("id",)


class ChatContactSchema(ma.ModelSchema):
    model_id = ma_fields.UUID(required=True)
    avatar_location = ma_fields.Method("get_avatar_location")

    class Meta:
        model = models.ChatContact
        include_fk = True
        include_relationships = True
        dump_only = ("id", "avatar_id", "avatar")

    def get_avatar_location(self, obj):
        return obj.avatar.location if obj.avatar else None


class ChatConversationSchema(ma.ModelSchema):
    class Meta:
        model = models.ChatConversation
        include_fk = True
        dump_only = ("id",)


class ChatMessageSchema(ma.ModelSchema):
    class Meta:
        model = models.ChatMessage
        include_fk = True
        dump_only = ("id",)