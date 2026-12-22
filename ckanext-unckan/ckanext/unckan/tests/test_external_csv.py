from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest import TestCase
from unittest.mock import Mock

from ckanext.unckan.external_csv import eligible, sync_resource


class TestExternalCSV(TestCase):
    def setUp(self):
        self.etag = '"1"'
        self.requests = []
        self.job = {"status": "complete", "job_id": "1"}
        self.submissions = []
        self.store = {}
        self.cache = Mock()
        self.cache.get = self.store.get
        self.cache.delete = lambda key: self.store.pop(key, None)
        self.cache.setex = lambda key, ttl, value: self.store.update({key: value})
        case = self

        class CSVHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                case.requests.append(self.headers)
                if case.etag and self.headers.get("If-None-Match") == case.etag:
                    self.send_response(304)
                else:
                    self.send_response(200)
                    if case.etag:
                        self.send_header("ETag", case.etag)
                        self.send_header("Last-Modified", self.date_time_string(0))
                self.end_headers()

        server = HTTPServer(("127.0.0.1", 0), CSVHandler)
        self.addCleanup(server.server_close)
        Thread(target=server.serve_forever, args=(0.01,), daemon=True).start()
        self.addCleanup(server.shutdown)
        self.origin = f"http://127.0.0.1:{server.server_port}"
        self.resource = dict(id="r", url=self.origin + "/file", format="CSV",
                             datastore_active=True)

    def action(self, name, resource_id):
        if name == "xloader_status":
            return self.job
        self.assertEqual(name, "xloader_submit")
        self.submissions.append(resource_id)
        return True

    def sync(self):
        return sync_resource(self.resource, self.cache, self.action)

    def test_conditional_request(self):
        self.assertEqual(self.sync(), "submitted")
        self.assertEqual(self.sync(), "unchanged")
        self.assertIn("If-Modified-Since", self.requests[-1])
        self.etag = '"2"'
        self.assertEqual(self.sync(), "submitted")
        self.assertEqual(self.submissions, ["r", "r"])

    def test_no_headers(self):
        self.etag = None
        self.sync()
        self.sync()
        self.assertEqual(self.submissions, ["r", "r"])
        self.assertFalse(self.store)

    def test_failed_job_and_changed_url(self):
        self.sync()
        self.job["status"] = "error"
        self.assertEqual(self.sync(), "submitted")
        self.job["status"] = "complete"
        self.resource["url"] += "2"
        self.assertEqual(self.sync(), "submitted")

    def test_filter(self):
        self.assertTrue(eligible(self.resource, [self.origin]))
        self.assertFalse(eligible(self.resource, []))
        self.resource["url_type"] = "upload"
        self.assertFalse(eligible(self.resource, [self.origin]))


class TestCSVSettings(TestCase):
    def test_preserve_superset_settings(self):
        from ckanext.unckan.external_csv import frequency, updated_extras

        original = [{"key": "superset_sync_frequency", "value": "weekly"}]
        package = {"extras": original}
        self.assertEqual(frequency(package), "off")
        for value in ("daily", "weekly", "off"):
            package["extras"] = updated_extras(package, value)
            self.assertEqual(frequency(package), value)
            self.assertIn(original[0], package["extras"])
        self.assertEqual(package["extras"], original)

    def test_invalid_frequency(self):
        from ckanext.unckan.external_csv import updated_extras

        for value in (None, "", "daily\x00", "monthly"):
            with self.assertRaises(ValueError):
                updated_extras({}, value)
