import flask

from CTFd import plugins
from CTFd.plugins import migrations

from . import constants, routes, tests


def load(application: flask.Flask):
    # update the database
    migrations.upgrade(plugin_name=constants.PLUGIN_NAME)

    # tests.test()

    application.register_blueprint(routes.blueprint)

    plugins.register_user_page_menu_bar("Chat", constants.PLUGIN_ROUTE)

