"""Isolated regression tests. No real REQ or installed source is changed."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("dt_validator", ROOT / "scripts" / "validate.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


class ValidatorTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.cfg = v.read_json(ROOT / "config/sources.json")
        self.cfg["task_root"] = str(self.base / "tasks")
        Path(self.cfg["task_root"]).mkdir()
        self.repo = self.base / "repository"
        self.cfg_file = self.repo / "config/sources.json"
        self.cfg_file.parent.mkdir(parents=True)
        paths = {key: self.repo / value for key, value in v.CANONICAL.items()}
        self.paths = paths
        for e in self.cfg["sources"]:
            name = e["id"]
            p = paths[name]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(name, encoding="utf-8")
            e["legacy_path"] = str(self.base / "legacy" / p.name)
        task = str(self.base / "tasks" / "<REQ-ID>") + "\\"
        self.rules = f"""# 数字分身规则

此文件是数字分身规则层唯一正本。方案来源：数字分身落地方案 V1.4.3（仓库根相对路径 {chr(96)}{v.CANONICAL['plan']}{chr(96)}）
## 1. 原则与偏好
内容
## 2. 工作规范
{task}
## 3. AI 协作规则
内容
## 4. 风险规则
methods/{paths['risk'].name} {v.sha(b'risk')[:12]}
## 5. 场景触发规则清单
内容
## 6. 能力成长长期原则
methods/{paths['growth'].name} {v.sha(b'growth')[:12]}
## 7. 版本记录
| 日期 | 对应方案版本 | 变更摘要 | 确认人 |
|---|---|---|---|
| 2026-11-05 | V1.4.3 | 变更 | 用户 |
"""
        self.plan = f"""# 数字分身落地方案 V1.4.3
## 3A.1 单一权威文件
authority/_meta/数字分身规则.md
## 3C.4 两种工作目录必须区分
{task}
"""
        self.paths["plan"].write_text(self.plan, encoding="utf-8")
        self.paths["rules"].write_text(self.rules, encoding="utf-8")

    def live(self, cfg=None):
        path = self.cfg_file
        path.write_text(json.dumps(cfg or self.cfg), encoding="utf-8")
        return v.live(path)

    def test_live_structure_never_implies_approval(self):
        self.assertEqual(self.live()["status"], "REQUIRES_MANUAL_REVIEW")

    def test_missing_empty_method_or_rule(self):
        for name in ("risk", "rules"):
            with self.subTest(name=name):
                path = self.paths[name]
                original = path.read_bytes()
                for content in (None, b"   "):
                    path.unlink() if content is None else path.write_bytes(content)
                    self.assertEqual(self.live()["status"], "FAIL")
                path.write_bytes(original)

    def test_date_version_identity_and_last_physical_row(self):
        for before, after in [
            ("2026-11-05", "2026-02-30"), ("此文件是数字分身规则层唯一正本", "副本"),
            ("| 变更 | 用户 |", "| 变更 |  |"), ("methods/", "旧目录/"),
            ("## 5. 场景触发规则清单", "## 废弃"), ("| V1.4.3 | 变更", "| V1.4.2 | 变更"),
            ("| 变更 | 用户 |", "| 变更 | 用户 |\n| 2026-12-01 | | 修订 | 用户 |"),
        ]:
            with self.subTest(after=after):
                self.paths["rules"].write_text(self.rules.replace(before, after), encoding="utf-8")
                self.assertEqual(self.live()["status"], "FAIL")

    def test_changed_history_is_review(self):
        self.paths["rules"].write_text(self.rules.replace("2026-11-05", "2026-10-01"), encoding="utf-8")
        result = self.live()
        self.assertEqual(result["status"], "REQUIRES_MANUAL_REVIEW")
        self.assertTrue(any(w.startswith("historical_version_changed") for w in result["warnings"]))

    def test_existing_wrong_root(self):
        self.cfg["task_root"] = str(self.base)
        self.assertEqual(self.live()["status"], "FAIL")

    def test_configuration_cardinality_and_alias(self):
        cfg = deepcopy(self.cfg)
        cfg["sources"].pop()
        with self.assertRaises(ValueError):
            self.live(cfg)
        cfg = deepcopy(self.cfg)
        cfg["sources"][1]["source_path"] = cfg["sources"][0]["source_path"]
        with self.assertRaises(ValueError):
            self.live(cfg)

    def test_t5_change_reported_for_review(self):
        result = self.live()
        for name in v.TEMPLATES:
            self.assertIn("historical_hash_changed:template:" + name, result["warnings"])

    def test_same_bytes_at_old_path_still_block_cutover(self):
        e = self.cfg["sources"][2]
        old = Path(e["legacy_path"])
        old.parent.mkdir()
        old.write_bytes(self.paths["risk"].read_bytes())
        self.assertIn("legacy:risk:INDEPENDENT_FILE", self.live()["errors"])
        self.assertEqual(v.redirects(self.cfg_file)["status"], "FAIL")

    def test_stale_external_config_rejected(self):
        self.cfg.update(schema_version=1, authority_mode="external-live")
        with self.assertRaises(ValueError):
            self.live()

    def test_snapshot_substitution(self):
        cfg = deepcopy(self.cfg)
        cfg["sources"][1]["source_path"] = str(ROOT / cfg["sources"][1]["snapshot_path"])
        with self.assertRaises(ValueError):
            self.live(cfg)

    def test_package_enumeration(self):
        release = self.base / "release"
        shutil.copytree(ROOT, release, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        manifest = v.read_json(release / "manifest.json")
        (release / ".git").mkdir()
        (release / ".git" / "config").write_text("git metadata", encoding="utf-8")
        self.assertEqual(v.package(release)["status"], "PASS")
        (release / "tests" / "manifest.json").write_text("{}", encoding="utf-8")
        self.assertIn("missing_or_unlisted:tests/manifest.json", v.package(release)["errors"])
        (release / "SKILL.md").write_text("[missing](lost.md)", encoding="utf-8")
        self.assertIn("hash_mismatch:SKILL.md", v.package(release)["errors"])
        self.assertIn("broken_link:SKILL.md:lost.md", v.package(release)["errors"])
        del manifest["files"][v.HISTORICAL["risk"]]
        (release / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaises(ValueError):
            v.package(release)


if __name__ == "__main__":
    unittest.main()
