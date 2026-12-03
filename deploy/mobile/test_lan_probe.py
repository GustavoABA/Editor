from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock

import lan_probe

class LanProbeTests(unittest.TestCase):
    def test_checks_phone_ports_and_trusted_https(self):
        with tempfile.TemporaryDirectory() as directory:
            ca = Path(directory) / "root.crt"
            ca.write_text("fixture")
            response = MagicMock()
            response.__enter__.return_value.status = 200
            opener = MagicMock()
            opener.open.return_value = response
            result = lan_probe.probe("192.168.1.20", ca, opener)
            self.assertEqual(set(result["checks"]), {"editorHttp", "mcpHttp", "editorHttps"})
            urls = [call.args[0] for call in opener.open.call_args_list]
            self.assertEqual(urls, ["http://192.168.1.20:3100/api/health",
                                    "http://192.168.1.20:3101/health",
                                    "https://192.168.1.20/api/health"])
            lan_probe.probe("192.168.1.20", ca, opener, https_port=8443)
            self.assertEqual(opener.open.call_args_list[-1].args[0],
                             "https://192.168.1.20:8443/api/health")
            response.__enter__.return_value.status = 503
            with self.assertRaisesRegex(RuntimeError, "503"):
                lan_probe.probe("192.168.1.20", ca, opener)

if __name__ == "__main__":
    unittest.main()
