import http.client
import threading
import unittest
import receiver as app


class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.client = http.client.HTTPConnection(*self.server.server_address, timeout=3)
        self.addCleanup(self.client.close)
        app.frame, app.stamp = None, 0

    def request(self, path, data=None, origin=app.site):
        self.client.request("GET" if data is None else "POST", path, data,
                            {"Host": app.base[7:], "Origin": origin})
        r = self.client.getresponse()
        return r.status, r.read()

    def test_access_and_expiry(self):
        image = b"\xff\xd8test\xff\xd9"
        push = app.prefix + "/push"
        frame = app.prefix + "/frame.jpg"
        self.assertEqual(self.request("/frame.jpg")[0], 404)
        self.assertEqual(self.request(frame)[0], 503)
        self.assertEqual(self.request(push, image, "https://example.org")[0], 403)
        self.assertEqual(self.request(push, b"invalid")[0], 400)
        self.assertEqual(self.request(push, image)[0], 204)
        self.assertEqual(self.request(frame), (200, image))
        app.stamp -= 5
        self.assertEqual(self.request(frame)[0], 503)

    def test_stream(self):
        image = b"\xff\xd8sample\xff\xd9"
        self.request(app.prefix + "/push", image)
        self.client.request("GET", app.prefix + "/live.mjpg", headers={"Host": app.base[7:]})
        r = self.client.getresponse()
        self.assertEqual(r.status, 200)
        self.assertEqual(r.readline(), b"--pic\r\n")
        for _ in range(3):
            r.readline()
        self.assertEqual(r.read(len(image)), image)
        r.close()
