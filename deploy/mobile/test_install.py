import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import deployment_bundle
import install
import release_monitor

class InstallTests(unittest.TestCase):
    def fixture(self, root):
        hashes = {}
        for name in deployment_bundle.FILES:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(name)
            if name in release_monitor.FILES:
                hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        bundle = root / deployment_bundle.NAME
        digest = deployment_bundle.create(root, bundle)
        images = {name: "ghcr.io/gustavoaba/editor-" + name + "@sha256:" + "b" * 64
                  for name in release_monitor.SERVICES}
        return bundle, {"schema": 1, "channel": "stable", "commit": "a" * 40,
                        "sequence": 1, "dataSchema": "v1", "rollbackSafe": True,
                        "bundleDigest": digest, "platforms": ["linux/amd64", "linux/arm64"],
                        "files": hashes, "images": images}

    def test_initial_install_preserves_pending_state_for_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundle, data = self.fixture(root)
            key = root / "public.pem"
            key.write_text("trusted key fixture")
            target = root / "cut-editor"
            install.prepare_directory(target, bundle, data, key, "192.168.1.20", True, 8443)
            first_env = (target / ".env").read_bytes()
            install.prepare_directory(target, bundle, data, key, "192.168.1.20", True, 8443)
            self.assertEqual(first_env, (target / ".env").read_bytes())
            with self.assertRaises(RuntimeError):
                install.prepare_directory(target, bundle, data, key, "192.168.1.21", True, 8443)
            with self.assertRaises(RuntimeError):
                install.prepare_directory(target, bundle, data, key, "192.168.1.20", True, 443)
            (target / "Caddyfile").write_text("changed")
            with self.assertRaisesRegex(RuntimeError, "alterado"):
                install.prepare_directory(target, bundle, data, key, "192.168.1.20", True, 8443)

    def test_lite_install_uses_signed_images_without_build(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundle, data = self.fixture(root)
            key = root / "public.pem"
            key.write_text("trusted key fixture")
            manifest, signature = root / "manifest.json", root / "manifest.sig"
            manifest.write_text(json.dumps(data))
            signature.write_bytes(b"fixture")
            target = root / "cut-editor"
            commands = []
            def fake_run(*args, **kwargs):
                commands.append(args)
                if args[:3] == ("docker", "image", "inspect"):
                    image = args[3]
                    return json.dumps([{"Os": "linux", "Architecture": "arm64", "RepoDigests": [image]}])
            response = Mock()
            response.status = 200
            response.__enter__ = Mock(return_value=response)
            response.__exit__ = Mock(return_value=None)
            opener = Mock()
            opener.open.return_value = response
            with patch.object(install.updater, "verify_signature", return_value=data), \
                 patch.object(install, "preflight", return_value="linux/arm64"), \
                 patch.object(install, "run", side_effect=fake_run), \
                 patch.object(install, "build_opener", return_value=opener):
                install.install(manifest, signature, bundle, key, target, "192.168.1.20", True,
                                https_port=8443)
            self.assertTrue((target / ".cut-editor/active.json").is_file())
            self.assertEqual(json.loads((target / ".cut-editor/active.json").read_text())["httpsPort"], 8443)
            self.assertFalse((target / ".cut-editor/install-pending.json").exists())
            self.assertEqual((target / ".env").stat().st_mode & 0o777, 0o600)
            self.assertTrue(any("--no-build" in command and "--pull" in command for command in commands))
            self.assertFalse(any("build" in command for command in commands))
            with patch.object(install.updater, "verify_signature", return_value=data):
                with self.assertRaisesRegex(RuntimeError, "já ativa"):
                    install.install(manifest, signature, bundle, key, target, "192.168.1.20", True,
                                    https_port=8443)

    def test_boot_request_requires_supported_guest_before_install(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "cut-editor"
            with self.assertRaisesRegex(RuntimeError, "--enable-boot"):
                install.install(Path("missing.json"), Path("missing.sig"), Path("missing.tar.gz"),
                                Path("missing.pem"), target, "192.168.1.20", True, enable_boot=True)
            self.assertFalse(target.exists())

    def test_openrc_starts_in_install_boot_and_keeps_retry_state_on_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            state = target / ".cut-editor"
            state.mkdir()
            active = state / "active.json"
            pending = state / "install-pending.json"
            active.write_text("{}")
            pending.write_text("{}")
            def start_service(*args, **kwargs):
                self.assertEqual(args, ("rc-service", "cut-editor", "start"))
                self.assertTrue(active.is_file())
            with patch.object(install, "configure_openrc_boot") as register, \
                 patch.object(install, "run", side_effect=start_service):
                install.start_openrc_for_current_boot(target, active)
            register.assert_called_once_with(target)
            self.assertTrue(active.exists())
            with patch.object(install, "configure_openrc_boot"), \
                 patch.object(install, "run", side_effect=RuntimeError("start failed")):
                with self.assertRaisesRegex(RuntimeError, "start failed"):
                    install.start_openrc_for_current_boot(target, active)
            self.assertFalse(active.exists())
            self.assertTrue(pending.exists())

if __name__ == "__main__":
    unittest.main()
