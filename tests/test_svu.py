"""Exercise the public CLI without SystemView or a desktop session."""

import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "svu.py"


class ProjectTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.folder = Path(workspace.name)

    def cli(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(SCRIPT), *args],
            cwd=self.folder,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr)
        if success:
            return json.loads(result.stdout)

    def check_project(self, mode, offset, count, tokens, wires, samples):
        path = self.folder / (mode + ".svu")
        result = self.cli(mode, path.name)
        data = path.read_bytes()
        self.assertEqual(result["bytes"], len(data))
        report = self.cli("inspect", path.name)
        self.assertEqual(
            (report["tokens"], report["wires"], report["samples"]),
            (tokens, wires, samples),
        )
        self.assertEqual(struct.unpack_from("<h", data, offset)[0] + 1, count)
        start = offset + 2 + 6 * count
        size = struct.calcsize("<4h32sfi4h")
        self.assertEqual(
            struct.unpack_from("<4h", data, start + size), (155, 8050, 450, 2420)
        )
        pos = start + size * count
        length = struct.unpack_from("<i", data, pos)[0] + 1
        notes = data[pos + 4 : pos + 4 + length].decode("utf-16le").split("\0")
        self.assertEqual(len(notes), count)
        self.assertEqual(notes[1], "Created by WYJ")
        self.assertEqual(notes.count(notes[1]), 1)
        self.cli(mode, path.name, success=False)
        self.assertEqual(path.read_bytes(), data)

    def test_sine(self):
        self.check_project("sine", 2924, 7, 4, 3, 601)

    def test_am(self):
        self.check_project("am", 5932, 15, 12, 12, 1441)

    def test_dsb(self):
        self.check_project("dsb", 5932, 15, 12, 12, 1441)

    def test_invalid_parameters(self):
        self.cli("am", "bad.svu", "--mu", "0", success=False)
        self.cli("sine", "bad.svu", "--rate", "12", success=False)
        self.assertFalse((self.folder / "bad.svu").exists())
