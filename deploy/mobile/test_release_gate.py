import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import release_gate as gate
import release_monitor as monitor
import deployment_bundle
import installer_zipapp

SHA="a"*40
def evidence():
    return [{"id":i+1,"name":name,"head_sha":SHA,"head_branch":"main","event":"push","status":"completed","conclusion":"success"} for i,name in enumerate(sorted(gate.REQUIRED_CI))]

class ReleaseGateTests(unittest.TestCase):
    def test_exact_commit_ci(self):
        gate.validate_ci(evidence(),SHA)
        for patch in ({"head_sha":"b"*40},{"event":"pull_request"},{"conclusion":"failure"},{"status":"in_progress"}):
            rows=evidence()
            rows[0].update(patch)
            with self.assertRaises(ValueError): gate.validate_ci(rows,SHA)
        rows=evidence()
        rows.append({**rows[0],"id":999,"conclusion":"failure"})
        with self.assertRaises(ValueError): gate.validate_ci(rows,SHA)

    def test_external_pins(self):
        config={"services":{s:{"image":s+"@sha256:"+"b"*64} for s in gate.EXTERNAL}}
        gate.verify_external_pins(config)
        both=json.dumps({"manifests":[{"platform":{"os":"linux","architecture":arch}} for arch in ("amd64","arm64")]})
        gate.verify_external_platforms(config,inspect=lambda image: both)
        amd64=json.dumps({"manifests":[{"platform":{"os":"linux","architecture":"amd64"}}]})
        with self.assertRaisesRegex(ValueError,"lacks AMD64/ARM64"):
            gate.verify_external_platforms(config,inspect=lambda image: amd64)
        config["services"]["db"]["image"]="postgres:17"
        with self.assertRaises(ValueError): gate.verify_external_pins(config)

    def test_manifest_requires_approval_and_matching_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            hashes={}
            for name in deployment_bundle.FILES:
                p=root/name
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(name)
                if name in monitor.FILES:
                    hashes[name]=hashlib.sha256(p.read_bytes()).hexdigest()
            bundle=root/deployment_bundle.NAME
            deployment_bundle.create(root,bundle)
            installer=root/installer_zipapp.NAME
            installer_zipapp.create(root,installer)
            data={"schema":1,"channel":"candidate","commit":SHA,
                  "platforms":["linux/amd64","linux/arm64"],
                  "images":{s:"ghcr.io/gustavoaba/editor-"+s+"@sha256:"+"b"*64 for s in monitor.SERVICES},"files":hashes}
            with self.assertRaises(ValueError): gate.make_manifest(data,SHA,root,2,"v1",False,bundle,installer)
            prepared=gate.make_manifest(data,SHA,root,2,"v1",True,bundle,installer)
            self.assertEqual(prepared["channel"],"stable")
            self.assertEqual(prepared["bundleDigest"],deployment_bundle.sha256(bundle))
            self.assertEqual(prepared["installerDigest"],deployment_bundle.sha256(installer))
            (root/"deploy/mobile/install.py").write_text("unexpected installer code")
            with self.assertRaisesRegex(ValueError,"Instalador diverge"):
                gate.make_manifest(data,SHA,root,2,"v1",True,bundle,installer)
            (root/"Caddyfile").write_text("different")
            with self.assertRaises(ValueError): gate.validate_candidate(data,SHA,root)

if __name__=="__main__":
    unittest.main()
