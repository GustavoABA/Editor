import hashlib
import io
import json
import stat
import subprocess
import tarfile
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import backup
import updater

class BackupTests(unittest.TestCase):
    def test_receipt_and_corruption(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            volumes={s:"volume-"+s+".tar" for s in backup.REQUIRED}
            names=set(volumes.values())|{"config-env","config-docker-compose.yml","config-Caddyfile","config-compose.lite.yml"}
            files={}
            for name in names:
                p=root/name
                if name.endswith(".tar"):
                    with tarfile.open(p, "w") as archive:
                        data=name.encode()
                        member=tarfile.TarInfo("./data")
                        member.size=len(data)
                        archive.addfile(member, io.BytesIO(data))
                else:
                    p.write_bytes(name.encode())
                files[name]=hashlib.sha256(p.read_bytes()).hexdigest()
            receipt=root/"receipt.json"
            updater.write(receipt,{"schema":1,"complete":True,"files":files,"volumes":volumes,"project":"test"})
            self.assertEqual(backup.verify_receipt(receipt)["project"],"test")
            (root/"config-env").write_text("corrupted")
            with self.assertRaises(ValueError):
                backup.verify_receipt(receipt)

    def test_archive_rejects_traversal_and_truncated_payload(self):
        with tempfile.TemporaryDirectory() as d:
            archive=Path(d)/"bad.tar"
            with tarfile.open(archive,"w") as output:
                member=tarfile.TarInfo("../outside")
                member.size=4
                output.addfile(member,io.BytesIO(b"test"))
            with self.assertRaisesRegex(ValueError,"insegura"):
                backup.verify_archive(archive)
            archive.write_bytes(archive.read_bytes()[:100])
            with self.assertRaises(ValueError):
                backup.verify_archive(archive)

    def run_backup(self, root, *, installed=True, module_running=False, missing=None,
                   missing_config=False, in_use=None):
        env = root/"state"/"modules"/"evolution.env"
        env.parent.mkdir(parents=True)
        if installed and not missing_config:
            env.write_text("EVOLUTION_KEY=unit-test-only")
        for path in backup.CONFIGS:
            source = root/path
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text("test")
        base = {name: "editor_"+name for name in backup.REQUIRED}
        module = {"cut-editor-evolution_"+name: name for name in backup.EVOLUTION_REQUIRED
                  if name != missing} if installed else {}
        mounts = []

        def docker(*args, **kwargs):
            if args[-3:] == ("config", "--format", "json"):
                return json.dumps({"name": "editor",
                    "volumes": {name: {"name": volume} for name,volume in base.items()}})
            if args[-4:] == ("ps", "-a", "-q", "db"):
                return "editor-db"
            if args == ("docker", "inspect", "editor-db"):
                return json.dumps([{"Image": "sha256:"+"a"*64}])
            if args == ("docker", "volume", "ls", "-q"):
                return "\n".join([*base.values(), *module])
            if args[:5] == ("docker", "volume", "ls", "-q", "--filter"):
                self.assertEqual(args[-1], "label=com.docker.compose.project="+backup.EVOLUTION_PROJECT)
                return "\n".join(module)
            if args[:3] == ("docker", "volume", "inspect"):
                volume = args[-1]
                labels = {"com.docker.compose.project": backup.EVOLUTION_PROJECT,
                    "com.docker.compose.volume": module[volume]} if volume in module else {
                    "com.docker.compose.project": "editor"}
                return json.dumps([{"Labels": labels}])
            if args[:4] == ("docker", "ps", "-q", "--filter"):
                return "running" if ((module_running and args[-1].endswith("="+backup.EVOLUTION_PROJECT))
                    or (in_use is not None and args[-1] == "volume="+in_use)) else ""
            self.fail(f"Comando Docker não esperado: {args!r}")

        real_run = subprocess.run

        def archive(args, **kwargs):
            if args[0] == "tar":
                return real_run(args, **kwargs)
            self.assertIn("--read-only", args)
            self.assertEqual(args[args.index("--pull")+1], "never")
            self.assertEqual(args[args.index("--network")+1], "none")
            mount = args[args.index("--mount")+1]
            self.assertTrue(mount.endswith(",readonly"))
            mounts.append(mount)
            with tarfile.open(fileobj=kwargs["stdout"], mode="w") as output:
                output.add(env if env.is_file() else root/".env", arcname="snapshot")
        with patch.object(updater, "ROOT", root), patch.object(updater, "STATE", root/"state"), \
             patch.object(updater, "run", side_effect=docker), \
             patch.object(updater, "active_override", return_value=None), \
             patch.object(backup.subprocess, "run", side_effect=archive):
            backup.backup(root/"out", lite=False)
        return mounts

    def test_backup_includes_evolution_and_checks_module_receipt(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            mounts = self.run_backup(root)
            out = root/"out"
            receipt = out/"receipt.json"
            data = backup.verify_receipt(receipt)
            module = data["modules"]["evolution"]
            self.assertEqual(set(module["volumes"]), backup.EVOLUTION_REQUIRED)
            self.assertEqual(len(mounts), len(backup.REQUIRED)+3)
            env = out/module["env"]
            self.assertEqual(stat.S_IMODE(env.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(out.stat().st_mode), 0o700)
            self.assertNotIn("unit-test-only", receipt.read_text())
            archive_name = module["volumes"]["instances"]
            del data["files"][archive_name]
            updater.write(receipt, data)
            with self.assertRaisesRegex(ValueError, "Evolution incompleto"):
                backup.verify_receipt(receipt)

    def test_backup_without_module(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertEqual(len(self.run_backup(root, installed=False)), len(backup.REQUIRED))
            self.assertEqual(backup.verify_receipt(root/"out"/"receipt.json")["modules"], {})

    def test_refuses_inconsistent_or_active_evolution(self):
        cases = [({"module_running": True}, "Pare todos"),
                 ({"missing": "redis"}, "incompletos"),
                 ({"missing_config": True}, "ausente"),
                 ({"in_use": "cut-editor-evolution_database"}, "ainda em uso")]
        for options, error in cases:
            with self.subTest(options=options), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                with self.assertRaisesRegex(RuntimeError, error):
                    self.run_backup(root, **options)
                self.assertFalse((root/"out").exists())

    def test_path_traversal(self):
        for value in ("../secret","/tmp/foo","a/b","..","-flag"):
            with self.assertRaises(ValueError):
                backup.safe_name(value)

if __name__=="__main__":
    unittest.main()
