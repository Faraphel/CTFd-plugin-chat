import typing

import flask_sqlalchemy

from CTFd.models import db, Challenges, Solves


def get_or_create(
        session,
        model: typing.Type[flask_sqlalchemy.Model],
        defaults=None,
        **kwargs
) -> tuple[flask_sqlalchemy.Model, bool]:
    """
    Try to get an instance of a model from its parameters.
    If not found, create a new one from the parameters and the defaults values.

    :param session: SQLAlchemy session
    :param model: SQLAlchemy model
    :param defaults: optional default values
    :param kwargs: kwargs
    :return: the instance, and whether it was created or not.
    """

    # check if the object already exist
    instance = session.query(model).filter_by(**kwargs).first()
    if instance is not None:
        return instance, False

    # otherwise construct the object
    kwargs |= defaults if defaults is not None else {}
    instance = model(**kwargs)

    with session.begin_nested():
        session.add(instance)
        session.flush()
        return instance, True


def check_contact_requirements(contact, user_id: int, is_admin: bool = False) -> bool:
    """
    Check if a user meets the requirements to access a contact.
    Similar to CTFd's challenge requirements system.

    :param contact: ChatContact model instance
    :param user_id: ID of the user
    :param is_admin: Whether the user is an admin
    :return: True if user can access the contact, False otherwise
    """
    if is_admin:
        return True

    requirements = contact.requirements
    if not requirements:
        return True

    prerequisites = requirements.get("prerequisites", [])
    if not prerequisites:
        return True

    user_solves = set(
        Solves.query.filter_by(user_id=user_id)
        .with_entities(Solves.challenge_id)
        .all()
    )
    user_solves = {s[0] for s in user_solves}

    return set(prerequisites).issubset(user_solves)
