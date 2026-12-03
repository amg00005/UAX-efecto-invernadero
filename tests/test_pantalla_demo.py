import http.client
import importlib.util
import sys
import threading
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class DemoScreenTests(unittest.TestCase):
    def test_requires_token_and_uses_strict_csp(self):
        spec = importlib.util.spec_from_file_location("pantalla_demo", Path("tools/pantalla_demo.py"))
        module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
        make_server = module.make_server
        with TemporaryDirectory() as directory:
            server = make_server(Path(directory), token="token-prueba", port=0)
            thread = threading.Thread(target=server.serve_forever); thread.start()
            try:
                connection = http.client.HTTPConnection("127.0.0.1", server.server_port)
                connection.request("GET", "/"); response = connection.getresponse()
                self.assertEqual(response.status, 401); response.read()
                connection.request("GET", "/?token=token-prueba"); response = connection.getresponse(); page = response.read().decode()
                self.assertEqual(response.status, 200); self.assertIn("default-src 'self'", response.getheader("Content-Security-Policy"))
                self.assertNotIn("innerHTML", page); self.assertNotIn("<img", page)
            finally:
                server.shutdown(); thread.join(); server.server_close()
