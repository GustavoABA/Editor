"""Real Docker archive smoke with synthetic projects; no WhatsApp credentials."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

import backup
import updater


@unittest.skipUnless(
    shutil.which("docker") and
    (os.environ.get("GITHUB_ACTIONS") == "true" or os.environ.get("CUT_EDITOR_DOCKER_BACKUP_SMOKE") == "1"),
    "requires Docker; set CUT_EDITOR_DOCKER_BACKUP_SMOKE=1 on an isolated test host",
)
class DockerBackupTests(unittest.TestCase):
    def test_archives_real_compose_volumes_without_starting_or_modifying_them(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            suffix = uuid4().hex[:12]
            base = "editor-backup-smoke-" + suffix
            evolution = "evolution-backup-smoke-" + suffix
            image = "alpine:3.22"

            def docker(*args):
                result = subprocess.run(["docker", *args], cwd=root,
                    capture_output=True, text=True, timeout=120)
                if result.returncode:
                    raise RuntimeError("Docker smoke: " + result.stderr.strip())
                return result

            def compose(project, volumes, filename):
                path = root/filename
                path.write_text(json.dumps({
                    "services": {"db": {"image": image,
                        "volumes": [name+":/fixture/"+name for name in sorted(volumes)]}},
                    "volumes": {name: {} for name in volumes},
                }))
                return ("compose", "-p", project, "-f", str(path))

            editor_args = compose(base, backup.REQUIRED, "editor-smoke.yml")
            module_args = compose(evolution, backup.EVOLUTION_REQUIRED, "module-smoke.yml")
            for name in backup.CONFIGS:
                config = root/name
                config.parent.mkdir(parents=True, exist_ok=True)
                config.write_text("SMOKE_FIXTURE=1\n" if name == ".env" else "test fixture\n")
            state = root/".cut-editor"
            env = state/"modules"/"evolution.env"
            env.parent.mkdir(parents=True)
            env.write_text("EVOLUTION_KEY=synthetic-only\n")

            docker("pull", image)
            try:
                docker(*editor_args, "create", "--pull", "never", "db")
                docker(*module_args, "create", "--pull", "never", "db")
                for name in backup.EVOLUTION_REQUIRED:
                    docker("run", "--rm", "--pull", "never", "--network", "none",
                        "--mount", f"type=volume,src={evolution}_{name},dst=/fixture",
                        image, "sh", "-c", "printf '%s' \"$1\" > /fixture/snapshot", "sh", name)
                with patch.object(updater, "ROOT", root), patch.object(updater, "STATE", state), \
                     patch.object(updater, "active_override", return_value=None), \
                     patch.object(updater, "compose", return_value=["docker", *editor_args]), \
                     patch.object(backup, "EVOLUTION_PROJECT", evolution):
                    destination = root/"out"
                    backup.backup(destination, lite=False)
                    data = backup.verify_receipt(destination/"receipt.json")
                self.assertEqual(data["project"], base)
                for name, filename in data["modules"]["evolution"]["volumes"].items():
                    with tarfile.open(destination/filename) as archive:
                        snapshot, = [entry for entry in archive if entry.name in {"./snapshot", "snapshot"}]
                        self.assertEqual(archive.extractfile(snapshot).read(), name.encode())
                for args in (editor_args, module_args):
                    self.assertEqual(docker(*args, "ps", "-q").stdout, "")
            finally:
                for args in (module_args, editor_args):
                    subprocess.run(["docker", *args, "down", "--volumes"], cwd=root,
                        capture_output=True, text=True, timeout=120)
