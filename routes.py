import typing
import uuid

import flask
import jinja2

from CTFd.models import db, Files, Solves
from CTFd.utils.user import get_current_user, is_admin
from CTFd.utils.uploads import upload_file, delete_file as delete_uploaded_file, get_uploader

from . import providers, models, constants, utils, schemas


blueprint = flask.Blueprint(
    name=constants.PLUGIN_NAME,
    import_name=__name__,
    static_folder=constants.PLUGIN_ASSETS_DIRECTORY,
    template_folder=constants.PLUGIN_TEMPLATES_DIRECTORY,
    url_prefix=constants.PLUGIN_ROUTE,
)


# User Web

@blueprint.route("")
def route_index():
    user = get_current_user()
    if user is None:
        return flask.redirect(flask.url_for("auth.login"))

    user_id = user.id
    is_admin_user = is_admin()

    contacts = db.session.query(models.ChatContact).all()
    accessible_contacts = [
        c for c in contacts
        if utils.models.check_contact_requirements(c, user_id, is_admin_user)
    ]

    if not accessible_contacts:
        return flask.render_template(
            "user/no_contacts.html",
            contacts=[],
        )

    return flask.redirect(flask.url_for(
        f"{constants.PLUGIN_NAME}.route_contact",
        id=accessible_contacts[0].id
    ))


@blueprint.route("/contact/<uuid:id>")
def route_contact(id: uuid.UUID):
    user = get_current_user()
    if user is None:
        return flask.redirect(flask.url_for("auth.login"))

    user_id = user.id
    is_admin_user = is_admin()

    contacts = db.session.query(models.ChatContact).all()
    accessible_contacts = [
        c for c in contacts
        if utils.models.check_contact_requirements(c, user_id, is_admin_user)
    ]

    current_contact = db.session.get(models.ChatContact, ident=id)
    if current_contact is None:
        return flask.abort(404)

    if not utils.models.check_contact_requirements(current_contact, user_id, is_admin_user):
        return flask.abort(403)

    conversation, is_created = utils.models.get_or_create(
        db.session,
        models.ChatConversation,
        contact=current_contact,
        user=user,
    )
    if is_created:
        db.session.commit()

    return flask.render_template(
        "user/conversation.html",
        contacts=accessible_contacts,
        current_contact=current_contact,
        conversation=conversation,
    )


# Admin Web

@blueprint.route("/admin")
def route_admin_index():
    if not is_admin():
        return flask.abort(401)

    return flask.render_template("admin/settings.html")


# Admin API - Providers

@blueprint.route("/api/admin/providers", methods=["GET"])
def route_api_admin_providers_list():
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    providers_list = db.session.query(models.ChatProvider).all()
    schema = schemas.ChatProviderSchema(many=True)
    response = schema.dump(providers_list)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/providers/<uuid:provider_id>", methods=["GET"])
def route_api_admin_providers_get(provider_id: uuid.UUID):
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    provider = db.session.get(models.ChatProvider, ident=provider_id)
    if provider is None:
        return flask.jsonify({"success": False, "message": "Provider not found"}), 404

    schema = schemas.ChatProviderSchema()
    response = schema.dump(provider)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/providers", methods=["POST"])
def route_api_admin_providers_create():
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    req = flask.request.get_json()
    schema = schemas.ChatProviderSchema()
    response = schema.load(req, session=db.session)

    if response.errors:
        return flask.jsonify({"success": False, "errors": response.errors}), 400

    db.session.add(response.data)
    db.session.commit()

    response = schema.dump(response.data)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/providers/<uuid:provider_id>", methods=["PATCH"])
def route_api_admin_providers_update(provider_id: uuid.UUID):
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    provider = db.session.get(models.ChatProvider, ident=provider_id)
    if provider is None:
        return flask.jsonify({"success": False, "message": "Provider not found"}), 404

    req = flask.request.get_json()
    schema = schemas.ChatProviderSchema()
    response = schema.load(req, session=db.session, instance=provider)

    if response.errors:
        return flask.jsonify({"success": False, "errors": response.errors}), 400

    db.session.commit()

    response = schema.dump(response.data)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/providers/<uuid:provider_id>", methods=["DELETE"])
def route_api_admin_providers_delete(provider_id: uuid.UUID):
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    provider = db.session.get(models.ChatProvider, ident=provider_id)
    if provider is None:
        return flask.jsonify({"success": False, "message": "Provider not found"}), 404

    db.session.delete(provider)
    db.session.commit()

    return flask.jsonify({"success": True})


# Admin API - Models

@blueprint.route("/api/admin/models", methods=["GET"])
def route_api_admin_models_list():
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    models_list = db.session.query(models.ChatModel).all()
    schema = schemas.ChatModelSchema(many=True)
    response = schema.dump(models_list)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/models/<uuid:model_id>", methods=["GET"])
def route_api_admin_models_get(model_id: uuid.UUID):
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    model = db.session.get(models.ChatModel, ident=model_id)
    if model is None:
        return flask.jsonify({"success": False, "message": "Model not found"}), 404

    schema = schemas.ChatModelSchema()
    response = schema.dump(model)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/models", methods=["POST"])
def route_api_admin_models_create():
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    req = flask.request.get_json()
    schema = schemas.ChatModelSchema()
    response = schema.load(req, session=db.session)

    if response.errors:
        return flask.jsonify({"success": False, "errors": response.errors}), 400

    db.session.add(response.data)
    db.session.commit()

    response = schema.dump(response.data)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/models/<uuid:model_id>", methods=["PATCH"])
def route_api_admin_models_update(model_id: uuid.UUID):
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    model = db.session.get(models.ChatModel, ident=model_id)
    if model is None:
        return flask.jsonify({"success": False, "message": "Model not found"}), 404

    req = flask.request.get_json()
    schema = schemas.ChatModelSchema()
    response = schema.load(req, session=db.session, instance=model)

    if response.errors:
        return flask.jsonify({"success": False, "errors": response.errors}), 400

    db.session.commit()

    response = schema.dump(response.data)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/models/<uuid:model_id>", methods=["DELETE"])
def route_api_admin_models_delete(model_id: uuid.UUID):
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    model = db.session.get(models.ChatModel, ident=model_id)
    if model is None:
        return flask.jsonify({"success": False, "message": "Model not found"}), 404

    db.session.delete(model)
    db.session.commit()

    return flask.jsonify({"success": True})


# Admin API - Contacts

@blueprint.route("/api/admin/contacts", methods=["GET"])
def route_api_admin_contacts_list():
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    contacts_list = db.session.query(models.ChatContact).all()
    flask.current_app.logger.info(f"Contacts list: {[(c.id, c.name, c.avatar_id, c.avatar.location if c.avatar else None) for c in contacts_list]}")
    schema = schemas.ChatContactSchema(many=True)
    response = schema.dump(contacts_list)
    flask.current_app.logger.info(f"API response data: {[d.get('avatar_location') for d in response.data]}")
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/contacts/<uuid:contact_id>", methods=["GET"])
def route_api_admin_contacts_get(contact_id: uuid.UUID):
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    contact = db.session.get(models.ChatContact, ident=contact_id)
    if contact is None:
        return flask.jsonify({"success": False, "message": "Contact not found"}), 404

    schema = schemas.ChatContactSchema()
    response = schema.dump(contact)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/contacts", methods=["POST"])
def route_api_admin_contacts_create():
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    req = flask.request.get_json()
    schema = schemas.ChatContactSchema()
    response = schema.load(req, session=db.session)

    if response.errors:
        return flask.jsonify({"success": False, "errors": response.errors}), 400

    db.session.add(response.data)
    db.session.commit()

    response = schema.dump(response.data)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/contacts/<uuid:contact_id>", methods=["PATCH"])
def route_api_admin_contacts_update(contact_id: uuid.UUID):
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    contact = db.session.get(models.ChatContact, ident=contact_id)
    if contact is None:
        return flask.jsonify({"success": False, "message": "Contact not found"}), 404

    req = flask.request.get_json()
    schema = schemas.ChatContactSchema()
    response = schema.load(req, session=db.session, instance=contact)

    if response.errors:
        return flask.jsonify({"success": False, "errors": response.errors}), 400

    db.session.commit()

    response = schema.dump(response.data)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/admin/contacts/<uuid:contact_id>", methods=["DELETE"])
def route_api_admin_contacts_delete(contact_id: uuid.UUID):
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    contact = db.session.get(models.ChatContact, ident=contact_id)
    if contact is None:
        return flask.jsonify({"success": False, "message": "Contact not found"}), 404

    if contact.avatar_id:
        delete_uploaded_file(contact.avatar_id)

    db.session.delete(contact)
    db.session.commit()

    return flask.jsonify({"success": True})


@blueprint.route("/api/admin/contacts/<uuid:contact_id>/avatar", methods=["POST"])
def route_api_admin_contacts_upload_avatar(contact_id: uuid.UUID):
    if not is_admin():
        return flask.jsonify({"success": False, "message": "Unauthorized"}), 401

    contact = db.session.get(models.ChatContact, ident=contact_id)
    if contact is None:
        return flask.jsonify({"success": False, "message": "Contact not found"}), 404

    file = flask.request.files.get("avatar")
    if file is None or file.filename == "":
        return flask.jsonify({"success": False, "message": "No file provided"}), 400

    flask.current_app.logger.info(f"Avatar upload START: contact={contact.name} ({contact.id}), current avatar_id={contact.avatar_id}")

    # Delete old avatar file - handle CTFd's FilesystemUploader bug properly
    if contact.avatar_id:
        old_file = db.session.get(Files, contact.avatar_id)
        if old_file:
            flask.current_app.logger.info(f"Avatar upload: deleting old file location={old_file.location}")
            # Get the uploader to delete the file properly (handles both S3 and filesystem correctly)
            uploader = get_uploader()
            # Check if it's the buggy FilesystemUploader
            if uploader.__class__.__name__ == "FilesystemUploader":
                # FilesystemUploader.delete() has a bug that deletes entire directory
                # So manually delete just this file
                import os
                file_path = os.path.join(uploader.base_path, old_file.location)
                if os.path.exists(file_path):
                    os.remove(file_path)
                    flask.current_app.logger.info(f"Avatar upload: deleted file: {file_path}")
            else:
                # S3Uploader and other uploaders have correct delete implementations
                try:
                    uploader.delete(old_file.location)
                except Exception as e:
                    flask.current_app.logger.warning(f"Avatar upload: uploader.delete failed: {e}")
            # Delete from DB
            db.session.delete(old_file)
            db.session.flush()
    
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else "jpg"
    # Use unique directory per contact to avoid FilesystemUploader.delete() bug
    # When delete is called, it removes the entire directory - but each contact has their own
    location = f"avatars_{contact.id}/{contact.id}.{ext}"
    flask.current_app.logger.info(f"Avatar upload: location={location}")
    
    file_obj = upload_file(
        file=file,
        location=location,
    )

    flask.current_app.logger.info(f"Avatar upload: new file id={file_obj.id}, location={file_obj.location}")

    contact.avatar_id = file_obj.id
    db.session.commit()

    flask.current_app.logger.info(f"Avatar upload COMPLETE: contact.avatar_id={contact.avatar_id}")

    return flask.jsonify({"success": True, "data": {"avatar_location": contact.avatar.location if contact.avatar else None}})


# User API

@blueprint.route("/api/contacts", methods=["GET"])
def route_api_user_contacts_list():
    """List contacts that the current user can access based on requirements."""
    user = get_current_user()
    if user is None:
        return flask.jsonify({"success": False, "message": "Unauthenticated"}), 401

    user_id = user.id
    is_admin_user = is_admin()

    contacts = db.session.query(models.ChatContact).all()
    accessible_contacts = [
        c for c in contacts
        if utils.models.check_contact_requirements(c, user_id, is_admin_user)
    ]

    schema = schemas.ChatContactSchema(many=True)
    response = schema.dump(accessible_contacts)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/conversations", methods=["GET"])
def route_api_user_conversations_list():
    user = get_current_user()
    if user is None:
        return flask.jsonify({"success": False, "message": "Unauthenticated"}), 401

    conversations = db.session.query(models.ChatConversation).filter_by(user_id=user.id).all()
    schema = schemas.ChatConversationSchema(many=True)
    response = schema.dump(conversations)
    return flask.jsonify({"success": True, "data": response.data})


@blueprint.route("/api/conversations/<uuid:conversation_id>", methods=["GET"])
def route_api_user_conversation_get(conversation_id: uuid.UUID):
    user = get_current_user()
    if user is None:
        return flask.jsonify({"success": False, "message": "Unauthenticated"}), 401

    conversation = db.session.get(models.ChatConversation, ident=conversation_id)
    if conversation is None:
        return flask.jsonify({"success": False, "message": "Conversation not found"}), 404

    if conversation.user_id != user.id:
        return flask.jsonify({"success": False, "message": "User not allowed"}), 401

    schema = schemas.ChatConversationSchema()
    response = schema.dump(conversation)
    return flask.jsonify({"success": True, "data": response.data})

@blueprint.route("/api/conversation/<uuid:id>/send", methods=["POST"])
def route_api_user_conversation_send(id: uuid.UUID):
    user = get_current_user()
    if user is None:
        return flask.jsonify({"success": False, "message": "Unauthenticated"}), 401

    conversation = db.session.get(models.ChatConversation, ident=id)
    if conversation is None:
        return flask.jsonify({"success": False, "message": "Conversation not found"}), 404

    if conversation.user_id != user.id:
        return flask.jsonify({"success": False, "message": "User not allowed"}), 401

    contact = conversation.contact
    model = contact.model
    provider = model.provider

    data = flask.request.get_json()

    if not data or "content" not in data:
        return flask.jsonify({"success": False, "message": "Missing content"}), 400

    content = data.get("content", "")
    if not isinstance(content, str):
        return flask.jsonify({"success": False, "message": "Content must be a string"}), 400

    content = content.strip()
    if not content:
        return flask.jsonify({"success": False, "message": "Content cannot be empty"}), 400

    if len(content) > models.MESSAGE_LENGTH:
        return flask.jsonify({"success": False, "message": f"Content exceeds maximum length of {models.MESSAGE_LENGTH}"}), 400

    user_solves = db.session.query(Solves.challenge_id).filter_by(user_id=user.id).all()
    solved_challenge_ids = [s[0] for s in user_solves]

    system_message = models.ChatMessage(
        role=models.ChatMessageRole.SYSTEM,
        content=jinja2.Template(contact.system_prompt).render(
            user=user,
            solves=solved_challenge_ids,
        ),
        conversation_id=conversation.id,
    )

    user_message = models.ChatMessage(
        role=models.ChatMessageRole.USER,
        content=content,
        conversation_id=conversation.id,
    )
    db.session.add(user_message)

    chat = providers.chat(
        provider_type=provider.type,
        base_url=provider.base_url,
        token=provider.token,
        model_name=model.name,
        messages=[
            system_message,
            *conversation.messages,
            user_message,
        ],
        think=model.think,
    )

    @flask.stream_with_context
    def chat_wrapper(iterable: typing.Iterable[str]) -> typing.Generator[str, None, None]:
        chunks: list[str] = []
        for chunk in iterable:
            if chunk not in ("[THINKING]", "[/THINKING]"):
                chunks.append(chunk)
            yield chunk

        content = "".join(chunks)
        content = content.replace("[THINKING]", "").replace("[/THINKING]", "")

        assistant_message = models.ChatMessage(
            role=models.ChatMessageRole.ASSISTANT,
            content=content,
            conversation=conversation,
        )

        db.session.add(assistant_message)
        db.session.commit()

    return flask.Response(chat_wrapper(chat), mimetype="text/plain")


@blueprint.route("/api/conversation/<uuid:id>/reset", methods=["POST"])
def route_api_user_conversation_clear(id: uuid.UUID):
    user = get_current_user()
    if user is None:
        return flask.jsonify({"success": False, "message": "Unauthenticated"}), 401

    conversation = db.session.get(models.ChatConversation, ident=id)
    if conversation is None:
        return flask.jsonify({"success": False, "message": "Conversation not found"}), 404

    if conversation.user_id != user.id:
        return flask.jsonify({"success": False, "message": "User not allowed"}), 401

    for message in conversation.messages:
        db.session.delete(message)
    db.session.commit()

    return "", 204
