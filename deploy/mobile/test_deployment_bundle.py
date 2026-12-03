import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest

import deployment_bundle as bundle
import release_monitor as monitor

class DeploymentBundleTests(unittest.TestCase):
    def test_reproducible_bundle_and_safe_extract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in bundle.FILES:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name)
            a, b = root / "a.tar.gz", root / "b.tar.gz"
            digest = bundle.create(root, a)
            self.assertEqual(digest, bundle.create(root, b))
            self.assertEqual(a.read_bytes(), b.read_bytes())
            hashes = {name: hashlib.sha256(name.encode()).hexdigest() for name in monitor.FILES}
            destination = root / "installed"
            bundle.extract(a, destination, digest, hashes)
            self.assertEqual((destination / "docker-compose.yml").read_text(), "docker-compose.yml")
            with self.assertRaisesRegex(ValueError, "Hash"):
                bundle.extract(a, root / "wrong", "0" * 64, hashes)
            self.assertFalse((root / "wrong").exists())

    def test_rejects_unexpected_archive_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "bad.tar.gz"
            with tarfile.open(path, "w:gz") as archive:
                info = tarfile.TarInfo("../escape")
                info.size = 1
                archive.addfile(info, io.BytesIO(b"x"))
            with self.assertRaisesRegex(ValueError, "inesperada"):
                bundle.extract(path, root / "installed", bundle.sha256(path), {})
            self.assertFalse((root / "installed").exists())

if __name__ == "__main__":
    unittest.main()
