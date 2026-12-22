import hashlib
import json
from urllib.parse import urlsplit

import requests


def eligible(resource, origins):
    try:
        url = urlsplit(resource.get("url") or "")
    except ValueError:
        return False
    return (
        resource.get("url_type") != "upload"
        and (resource.get("format") or "").lower() in ("csv", "application/csv")
        and url.scheme in ("http", "https")
        and url.hostname
        and url.username is None
        and f"{url.scheme}://{url.netloc}" in origins
    )


def sync_resource(resource, cache, action):
    resource_id = resource["id"]
    url = resource["url"]
    fingerprint = hashlib.sha256(url.encode()).hexdigest()
    key = f"unckan:csv:{resource_id}"
    saved = json.loads(cache.get(key) or "{}")
    headers = {}
    if saved.get("url") == fingerprint and resource.get("datastore_active"):
        job = action("xloader_status", resource_id)
        if job["status"] == "complete" and job["job_id"] == saved["job"]:
            headers = saved["headers"]

    # XLoader downloads the body itself. Never follow an unapproved redirect.
    with requests.get(url, headers=headers, stream=True, timeout=(5, 30),
                      allow_redirects=False) as response:
        if response.status_code == 304 and headers:
            return "unchanged"
        if response.status_code != 200:
            raise ValueError(f"HTTP {response.status_code}")
        validators = {}
        for field, condition in (("ETag", "If-None-Match"),
                                 ("Last-Modified", "If-Modified-Since")):
            if response.headers.get(field):
                validators[condition] = response.headers[field]

    cache.delete(key)
    if not action("xloader_submit", resource_id):
        return "skipped"
    if validators:
        job_id = action("xloader_status", resource_id)["job_id"]
        if job_id:
            cache.setex(key, 30 * 86400, json.dumps({
                "url": fingerprint, "job": job_id, "headers": validators,
            }))
    return "submitted"


FREQUENCY_KEY = "unckan_csv_frequency"


def frequency(package):
    return next((item["value"] for item in package.get("extras", [])
                 if item["key"] == FREQUENCY_KEY), "off")


def updated_extras(package, value):
    if value not in ("off", "daily", "weekly"):
        raise ValueError("Invalid frequency")
    extras = [item for item in package.get("extras", [])
              if item["key"] != FREQUENCY_KEY]
    if value != "off":
        extras.append({"key": FREQUENCY_KEY, "value": value})
    return extras


def allowed_resources(package, origins):
    return [resource for resource in package.get("resources", [])
            if eligible(resource, origins)]
