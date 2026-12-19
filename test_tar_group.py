import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

CLI = Path(__file__).with_name("tar_group.py")


class TarGroup(unittest.TestCase):
    def check(self, files, *args):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.tgz"
            with tarfile.open(path, "w:gz") as tar:
                for name, data in files:
                    item = tarfile.TarInfo(name)
                    item.size = len(data)
                    tar.addfile(item, io.BytesIO(data))
                link = tarfile.TarInfo("package/symlink")
                link.type = tarfile.SYMTYPE
                link.linkname = "/unrelated"
                tar.addfile(link)
            result = subprocess.run([sys.executable, str(CLI), str(path), *args],
                                    capture_output=True, text=True, timeout=10)
            return result.returncode, json.loads(result.stdout) if result.stdout else None, path.stat().st_size

    def test_byte_groups_and_duplicate_manifest(self):
        code, report, size = self.check([
            ("package/dist/custom-elements.json", b"{}"),
            ("package/cdn/custom-elements.json", b"{}"),
            ("package/cdn/index.js.map", b"map"),
            ("package/cdn/index.js", b"js"),
            ("package/skills/install/SKILL.md", b"notes")])
        self.assertEqual(code, 0)
        self.assertEqual(report["packed_bytes"], size)
        self.assertEqual(report["unpacked_regular_file_bytes"], 14)
        self.assertEqual(report["groups"]["element_manifests"], {"bytes": 4, "files": 2})
        self.assertEqual(report["groups"]["source_maps"]["bytes"], 3)
        self.assertEqual(report["groups"]["skills"]["bytes"], 5)
        self.assertEqual(report["duplicate_extra_raw_bytes"], 2)

    def test_same_size_is_not_duplication(self):
        _, report, _ = self.check([("package/a.js", b"aa"), ("package/b.js", b"bb")])
        self.assertEqual(report["exact_duplicates"], [])

    def test_empty_files_do_not_create_duplicates(self):
        _, report, _ = self.check([("package/a", b""), ("package/b", b"")])
        self.assertEqual(report["exact_duplicates"], [])

    def test_repeated_archive_path_is_rejected(self):
        self.assertEqual(self.check([("package/a", b"a"), ("package/a", b"b")])[0], 2)

    def test_unpacked_limit(self):
        self.assertEqual(self.check([("package/a", b"a" * 1048577)], "--max-unpacked-mib", "1")[0], 2)


if __name__ == "__main__":
    unittest.main()
