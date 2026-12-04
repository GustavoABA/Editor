import importlib.util
from contextlib import nullcontext
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("host", Path(__file__).with_name("host.py"))
host = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host)

class HostTests(unittest.TestCase):
    def test_compose_version_gate(self):
        self.assertEqual(host.compose_version("v2.24.4\n"), (2, 24, 4))
        self.assertEqual(host.compose_version("2.40.3"), (2, 40, 3))
        for invalid in ("2.24", "Docker Compose version v2.40.3", "latest"):
            with self.subTest(value=invalid), self.assertRaises(RuntimeError):
                host.compose_version(invalid)
        info = '{"OSType":"linux","Architecture":"aarch64","MemTotal":4294967296}'
        with patch.object(host.shutil, "which", return_value="/usr/bin/docker"), patch.object(host, "docker", side_effect=[info, "2.24.3"]):
            with self.assertRaisesRegex(RuntimeError, "2.24.4"):
                host.preflight()

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            self.assertTrue(host.create_env("192.168.1.10", path))
            first = path.read_text()
            self.assertFalse(host.create_env("192.168.1.11", path))
            self.assertEqual(first, path.read_text())
            self.assertEqual(host.configured_host(path), "192.168.1.10")
            self.assertEqual(host.configured_https_port(path), 443)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_mobile_https_port_keeps_public_url_and_binding_consistent(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            self.assertTrue(host.create_env("192.168.1.20", path, 8443))
            self.assertEqual(host.configured_https_port(path), 8443)
            self.assertIn("CUT_EDITOR_HTTPS_PORT=8443\n", path.read_text())
            self.assertIn("NEXT_PUBLIC_SITE_URL=https://192.168.1.20:8443\n", path.read_text())
        for invalid in (0, 65536, 3100, 3101, "invalid", True):
            with self.subTest(port=invalid), self.assertRaises(ValueError):
                host.https_port(invalid)

    def test_lan_validation(self):
        self.assertEqual(host.lan_host("192.168.1.2"), "192.168.1.2")
        for invalid in ("127.0.0.1", "0.0.0.0", "https://example.com", "ff02::1"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                host.lan_host(invalid)

    def test_secrets(self):
        a, b = host.env_values("192.168.1.3"), host.env_values("192.168.1.3")
        for key in ("BETTER_AUTH_SECRET", "UPSTASH_REDIS_REST_TOKEN", "OPENCUT_LAN_SYNC_TOKEN"):
            self.assertEqual(len(a[key]), 64)
            self.assertNotEqual(a[key], b[key])
        self.assertEqual(a["NEXT_PUBLIC_SITE_URL"], "https://192.168.1.3")

    def test_stop_lite_stops_containers_without_removing_volumes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            host.create_env("192.168.1.20", root / ".env", 8443)
            with patch.object(host, "ROOT", root), patch.object(host, "preflight"), \
                    patch.object(host.updater, "lock", return_value=nullcontext()), \
                    patch.object(host, "docker") as docker, \
                    patch("sys.argv", ["host.py", "stop", "--lite"]):
                host.main()
            commands = [call.args for call in docker.call_args_list]
            self.assertIn(("compose", "-f", "docker-compose.yml", "-f",
                           "deploy/mobile/compose.lite.yml", "stop", "--timeout", "45"), commands)
            self.assertFalse(any("down" in command or "up" in command for command in commands))

if __name__ == "__main__":
    unittest.main()
