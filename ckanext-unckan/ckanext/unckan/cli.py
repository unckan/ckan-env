from datetime import datetime, timezone

import click
from redis import Redis
from ckan import model
from ckan.plugins import toolkit as tk

from .external_csv import FREQUENCY_KEY, eligible, sync_resource


def _due_dataset_ids():
    frequencies = ["daily"]
    if datetime.now(timezone.utc).weekday() == 0:
        frequencies.append("weekly")
    extra = model.PackageExtra
    rows = model.Session.query(extra.package_id, extra.value).join(
        model.Package, model.Package.id == extra.package_id
    ).filter(
        model.Package.state == "active",
        extra.state == "active",
        extra.key == FREQUENCY_KEY,
    )
    return {pid for pid, value in rows if value in frequencies}


@click.command("sync-external-csv")
def sync_external_csv():
    """Check configured external CSV resources and enqueue XLoader."""
    datasets = _due_dataset_ids()
    if not datasets:
        click.echo("No hay datasets con sincronización CSV programada para hoy.")
        return
    origins = tk.config.get("unckan.csv.origins", "").split()
    if not origins:
        raise click.ClickException("Missing unckan.csv.origins")
    cache = Redis.from_url(tk.config["ckan.redis.url"])
    user = tk.get_action("get_site_user")({"ignore_auth": True}, {})["name"]
    context = {"user": user, "ignore_auth": True}

    def action(name, resource_id):
        return tk.get_action(name)(context.copy(), {"resource_id": resource_id})

    failures = 0
    for dataset in sorted(datasets):
        try:
            package = tk.get_action("package_show")(context.copy(), {"id": dataset})
        except Exception as exc:
            click.echo(f"{dataset}: {type(exc).__name__}", err=True)
            failures += 1
            continue
        for resource in package["resources"]:
            try:
                if eligible(resource, origins):
                    result = sync_resource(resource, cache, action)
                    click.echo(f"{resource['id']}: {result}")
            except Exception as exc:
                click.echo(f"{resource['id']}: {type(exc).__name__}", err=True)
                failures += 1
    if failures:
        raise click.ClickException(f"Failed checks: {failures}")
