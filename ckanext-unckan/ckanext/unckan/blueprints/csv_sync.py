from flask import Blueprint
from ckan.common import current_user, request
from ckan.plugins import toolkit as tk

from ..external_csv import allowed_resources, frequency, updated_extras


csv_sync = Blueprint("unckan_csv", __name__)


def resources(package):
    origins = tk.config.get("unckan.csv.origins", "").split()
    return allowed_resources(package, origins)


def show_settings(package):
    return frequency(package) != "off" or bool(resources(package))


@csv_sync.route("/dataset/<package_id>/csv-sync", methods=["GET", "POST"])
def settings(package_id):
    if not current_user.is_authenticated:
        tk.abort(403)
    context = {"user": current_user.name}
    try:
        package = tk.get_action("package_show")(context.copy(), {"id": package_id})
        tk.check_access("package_update", context.copy(), {"id": package["id"]})
    except tk.ObjectNotFound:
        tk.abort(404)
    except tk.NotAuthorized:
        tk.abort(403)

    selected = resources(package)
    if request.method == "POST":
        value = request.form.get("frequency")
        if value != "off" and not selected:
            tk.abort(400)
        try:
            extras = updated_extras(package, value)
        except ValueError:
            tk.abort(400)
        try:
            tk.get_action("package_patch")(context, {"id": package["id"], "extras": extras})
        except tk.NotAuthorized:
            tk.abort(403)
        except tk.ValidationError:
            tk.h.flash_error(tk._("No se pudo guardar la frecuencia."))
        else:
            tk.h.flash_success(tk._("Se guardó la frecuencia de sincronización."))
        return tk.redirect_to("unckan_csv.settings", package_id=package["id"])

    return tk.render("package/csv_sync.html", {
        "pkg": package, "pkg_dict": package, "dataset_type": package["type"],
        "frequency": frequency(package), "csv_resources": selected,
    })
