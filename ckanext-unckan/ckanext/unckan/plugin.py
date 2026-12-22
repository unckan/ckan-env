import logging
from ckan import plugins
from ckan.plugins import toolkit
from ckanext.unckan.helpers import base, datastore
from .blueprints.csv_sync import csv_sync, show_settings


log = logging.getLogger(__name__)


class UnCKANPlugin(plugins.SingletonPlugin):
    plugins.implements(plugins.IConfigurer)
    plugins.implements(plugins.ITemplateHelpers)
    plugins.implements(plugins.IClick)
    plugins.implements(plugins.IBlueprint)

    def get_blueprint(self):
        return csv_sync

    def get_commands(self):
        from .cli import sync_external_csv

        return [sync_external_csv]

    # IConfigurer

    def update_config(self, config_):
        toolkit.add_template_directory(config_, "templates")
        toolkit.add_public_directory(config_, "public")
        toolkit.add_resource("assets", "unckan")

    # ITemplateHelpers

    def get_helpers(self):
        return {
            "unckan_show_csv_settings": show_settings,
            'get_unckan_version': base.get_unckan_version,
            'get_unckan_latest_datasets': base.get_unckan_latest_datasets,
            'get_unckan_most_visited_datasets': base.get_unckan_most_visited_datasets,
            'sanitize_id': datastore.sanitize_id,
        }
