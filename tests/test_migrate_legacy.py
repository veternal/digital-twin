"""Cutover regression fixtures. The transaction model uses local hard links only in tests."""
from contextlib import ExitStack
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import migrate_legacy as m


class CutoverTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.entries = []
        for i in range(9):
            old = self.base / f"old{i}.md"
            target = self.base / f"new{i}.md"
            old.write_bytes(f"original {i}".encode())
            target.write_bytes(f"canonical {i}".encode())
            self.entries.append((old, target, m.v.sha(old.read_bytes())))

    def model(self):
        # Exercise transaction order/retry/rollback independently of Windows token privilege.
        stack = ExitStack()
        stack.enter_context(patch.object(Path, "symlink_to", lambda path, target: os.link(target, path)))
        stack.enter_context(patch.object(m, "correct_link", lambda a, b: a.exists() and b.exists() and a.samefile(b)))
        return stack

    def test_bytes_and_identity_are_separate(self):
        old, target, digest = self.entries[0]
        target.write_bytes(old.read_bytes())
        self.assertEqual(m.inspect(self.entries), ["READY"] * 9)
        self.assertFalse(m.correct_link(old, target))

    def test_changed_original_stops_all(self):
        self.entries[-1][0].write_bytes(b"new user edit")
        with self.assertRaises(ValueError):
            m.install(self.entries)
        self.assertFalse(any(m.backup(old).exists() for old, _, _ in self.entries))
        self.assertEqual(self.entries[-1][0].read_bytes(), b"new user edit")

    def test_link_creation_denied_preserves_all_originals(self):
        with patch.object(Path, "symlink_to", side_effect=PermissionError("no file symlink privilege")):
            with self.assertRaises(PermissionError):
                m.install(self.entries)
        self.assertEqual(m.inspect(self.entries), ["READY"] * 9)

    def test_model_cutover_idempotent_and_crash_recovery(self):
        old, _, _ = self.entries[4]
        old.rename(m.backup(old))
        with self.model():
            self.assertEqual(m.inspect(self.entries)[4], "RECOVERABLE")
            m.install(self.entries)
            m.install(self.entries)
            self.assertEqual(m.inspect(self.entries), ["LINKED"] * 9)
        self.assertFalse(any(m.backup(old).exists() for old, _, _ in self.entries))

    def test_model_rollback_restores_every_byte(self):
        def abort():
            raise RuntimeError("post-switch check failed")
        with self.model(), self.assertRaises(RuntimeError):
            m.install(self.entries, abort)
        for old, _, digest in self.entries:
            self.assertTrue(m.original(old, digest))
            self.assertFalse(m.backup(old).exists())

    def test_native_symlink_if_available(self):
        probe = self.base / "probe"
        try:
            probe.symlink_to(self.entries[0][1])
        except OSError as exc:
            if getattr(exc, "winerror", 0) == 1314:
                self.skipTest("Windows token lacks native symlink privilege (1314)")
            raise
        probe.unlink()
        m.install(self.entries)
        self.assertEqual(m.inspect(self.entries), ["LINKED"] * 9)
        m.install(self.entries)


if __name__ == "__main__":
    unittest.main()
