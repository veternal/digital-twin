#!/usr/bin/env python3
"""Read-only checks of the package and its configured live sources."""
import argparse
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ("项目页模板.md", "研发Plan模板.md", "AI执行任务包模板.md", "GitDiff复核模板.md", "研发任务总结模板.md")
HISTORICAL = {
    "plan": "references/snapshots/数字分身落地方案_V1.4.3.md",
    "rules": "references/snapshots/数字分身规则.md",
    "risk": "references/snapshots/个人研发风险与质量控制_V3.1.md",
    "growth": "references/snapshots/个人能力成长与数字分身边界_V3.1.md",
    **{"template:" + name: "assets/template-snapshots/" + name for name in TEMPLATES},
}
CANONICAL = {
    "plan": "authority/数字分身落地方案_V1.4.3.md",
    "rules": "authority/_meta/数字分身规则.md",
    "risk": "authority/methods/个人研发风险与质量控制_V3.1.md",
    "growth": "authority/methods/个人能力成长与数字分身边界_V3.1.md",
    **{"template:" + name: "authority/40-模板/" + name for name in TEMPLATES},
}
ROUTES = ("INDEX", "01-start", "02-analysis", "03-plan-dispatch", "04-execute", "05-review", "06-close", "07-integration")
REQUIRED = {"SKILL.md", "README.md", "config/sources.json", "scripts/validate.py", "tests/ACCEPTANCE.md",
            "docs/SOURCE-AUDIT.md", *HISTORICAL.values(), *CANONICAL.values(), "scripts/migrate_legacy.py", *("references/" + s + ".md" for s in ROUTES)}
VERSION = r"V\d+(?:\.\d+)+"
DIGEST = r"[a-f0-9]{64}"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def distinct(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key: " + key)
        result[key] = value
    return result


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=distinct)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def config(path):
    data = read_json(path)
    root = path.resolve().parents[1]
    require(data["schema_version"] == 2 and data["authority_mode"] == "repository-live", "invalid source schema/authority")
    require(Path(data["task_root"]).is_absolute(), "task_root must be absolute")
    require(re.fullmatch(VERSION, data["expected_scheme"]), "invalid comparison scheme")
    date.fromisoformat(data["last_reported_rule_date"])
    sources = data["sources"]
    require(isinstance(sources, list) and len(sources) == len(HISTORICAL), "expected four policies and five templates")
    require({e["id"] for e in sources} == set(HISTORICAL), "missing, duplicate or unknown source id")
    paths = set()
    for e in sources:
        name = e["id"]
        require(e["snapshot_path"] == HISTORICAL[name] and re.fullmatch(DIGEST, e["snapshot_sha256"]), "invalid snapshot: " + name)
        require(e["source_path"] == CANONICAL[name], "unexpected canonical source: " + name)
        canonical = root / e["source_path"]
        require(canonical.resolve() == canonical, "linked canonical source: " + name)
        legacy = Path(e["legacy_path"])
        require(legacy.is_absolute() and legacy not in paths and not legacy.is_relative_to(root)
                and legacy.name == canonical.name and re.fullmatch(DIGEST, e["legacy_sha256"]), "invalid legacy source: " + name)
        paths.add(legacy)
        if name.startswith("template:"):
            require(re.fullmatch(DIGEST, e["previously_reported_live_sha256"]), "invalid T5 hash: " + name)
        if name in ("risk", "growth"):
            require(re.fullmatch(r"[a-f0-9]{12}", e["reported_prefix"]), "invalid method prefix: " + name)
    return data


def walk_error(exc):
    raise exc


def package(root):
    manifest = read_json(root / "manifest.json")
    cfg = config(root / "config/sources.json")
    require(manifest["authority_mode"] == cfg["authority_mode"], "manifest authority mismatch")
    files = manifest["files"]
    require(isinstance(files, dict) and REQUIRED <= files.keys(), "required release files missing from manifest")
    actual = set()
    errors = []
    for directory, dirs, names in os.walk(root, onerror=walk_error):
        here = Path(directory)
        if here == root and ".git" in dirs:
            dirs.remove(".git")
        for entry in [*dirs, *names]:
            p = here / entry
            if p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction()):
                errors.append("linked_package_entry:" + p.relative_to(root).as_posix())
                if entry in dirs:
                    dirs.remove(entry)
        for name in names:
            rel = (here / name).relative_to(root).as_posix()
            if rel not in ("manifest.json", ".git") and not re.fullmatch(r"(scripts|tests)/__pycache__/[\w.-]+\.pyc", rel):
                actual.add(rel)
    for key in sorted(actual ^ files.keys()):
        errors.append("missing_or_unlisted:" + key)
    # Only open observed, in-root paths. The manifest cannot redirect a read.
    for key in sorted(actual & files.keys()):
        path = root / key
        if not path.resolve().is_relative_to(root.resolve()) or sha(path.read_bytes()) != files[key]:
            errors.append("hash_mismatch:" + key)
    for e in cfg["sources"]:
        if files.get(e["snapshot_path"]) != e["snapshot_sha256"]:
            errors.append("snapshot_mismatch:" + e["id"])
    for key in {"README.md", "SKILL.md", *("references/" + s + ".md" for s in ROUTES)} & actual:
        for dest in re.findall(r"\[[^\]\n]*\]\(([^)\s]+)\)", (root / key).read_text(encoding="utf-8-sig")):
            dest = dest.partition("#")[0]
            if not dest or dest.startswith(("https://", "http://")):
                continue
            target = ((root / key).parent / dest).resolve()
            if not target.is_relative_to(root.resolve()) or not target.exists():
                errors.append("broken_link:" + key + ":" + dest)
    return dict(mode="package", status="FAIL" if errors else "PASS", checked_files=len(files), snapshots=len(HISTORICAL), errors=errors)


def heading(text, pattern):
    start = list(re.finditer(r"^##[ \t]+" + pattern + r"[ \t]*$", text, re.M))
    require(len(start) == 1, "missing or duplicate section: " + pattern)
    return re.split(r"^#{1,2}[ \t]+", text[start[0].end():], maxsplit=1, flags=re.M)[0]


def versions(section):
    rows = []
    for line in section.splitlines():
        row = line.strip()
        if row.startswith("|") or re.match(r"^\d{4}-\d{2}-\d{2}\s*\|", row):
            rows.append(row)
    cells = [row.strip("|").split("|") for row in rows]
    require(len(cells) >= 3 and [s.strip() for s in cells[0]] == ["日期", "对应方案版本", "变更摘要", "确认人"], "invalid version table header")
    require(len(cells[1]) == 4 and all(re.fullmatch(r":?-{3,}:?", s.strip()) for s in cells[1]), "invalid version table separator")
    for row in cells[2:]:
        require(len(row) == 4 and all(s.strip() for s in row), "incomplete rule version record")
        when, scheme, summary, signer = (s.strip() for s in row)
        require(re.fullmatch(r"\d{4}-\d{2}-\d{2}", when) and re.fullmatch(VERSION, scheme), "invalid date/scheme in version table")
        date.fromisoformat(when)
    return when, scheme


def task_path(section):
    matches = re.findall(r"([A-Za-z]:[\\/][^\x60\r\n<>]*?)[\\/]<REQ-ID>", section)
    paths = {Path(p).resolve() for p in matches}
    require(len(paths) == 1, "missing or conflicting task root declaration")
    return paths.pop()


def verify_authority(data, texts, paths, hashes):
    rules, plan = texts["rules"], texts["plan"]
    for n, label in enumerate(("原则与偏好", "工作规范", "AI 协作规则", "风险规则", "场景触发规则清单", "能力成长长期原则", "版本记录"), 1):
        heading(rules, rf"{n}[.、][ \t]*{label}[^\n]*")
    intro = rules.split("##", 1)[0]
    require("此文件是数字分身规则层唯一正本" in intro, "unknown rules identity")
    plan_body = re.sub(r"\A---\n.*?\n---\n", "", plan, count=1, flags=re.S)
    plan_title = re.match(r"#\s*数字分身落地方案\s+(" + VERSION + r")[ \t]*$", plan_body.lstrip(), re.M)
    require(plan_title, "unrecognized plan title")
    when, scheme = versions(heading(rules, r"7[.、]\s*版本记录"))
    require(plan_title[1] == scheme and re.search(r"方案来源[：:]\s*数字分身落地方案\s+" + re.escape(scheme) + r"(?![\d.])", intro), "scheme version mismatch")
    declared_plans = re.findall(r"仓库根相对路径\s*\x60([^\x60\n]+)\x60", intro)
    require(declared_plans == [CANONICAL["plan"]], "rules do not identify configured plan")
    rule_binding = re.findall(r"^([^\n\x60]+[\\/]数字分身规则\.md)[ \t]*$", heading(plan, r"3A\.1[ \t]+单一权威文件"), re.M)
    require(len(rule_binding) == 1, "expected one rules reference in plan")
    rule_name = Path(rule_binding[0])
    require(rule_name == Path(CANONICAL["rules"]), "plan does not identify configured rules")
    knowledge = paths["rules"].parent.parent
    for n, name in [(4, "risk"), (6, "growth")]:
        body = heading(rules, rf"{n}[.、][^\n]+")
        rel = paths[name].relative_to(knowledge).as_posix()
        require(any(rel in line and hashes[name][:12] in line for line in body.splitlines()), "method path/hash differs from rules: " + name)
    for template in TEMPLATES:
        require(paths["template:" + template] == (knowledge / "40-模板" / template).resolve(), "unexpected template identity: " + template)
    task = Path(data["task_root"]).resolve()
    require(task == task_path(heading(rules, r"2[.、][^\n]+")) == task_path(heading(plan, r"3C\.4[^\n]+")), "configured task root differs from rules or plan")
    return when, scheme


def legacy_status(item, target):
    old = Path(item["legacy_path"])
    try:
        if old.is_symlink():
            if old.resolve(strict=True) == target and old.samefile(target):
                return "LINKED"
            return "WRONG_TARGET"
        if old.exists():
            return "INDEPENDENT_FILE"
        return "MISSING"
    except (OSError, RuntimeError):
        return "UNRESOLVED"


def redirects(cfg):
    data = config(cfg)
    root = cfg.resolve().parents[1]
    items = []
    for item in data["sources"]:
        target = root / item["source_path"]
        items.append(dict(id=item["id"], old=item["legacy_path"], target=str(target), state=legacy_status(item, target)))
    errors = [x["id"] + ":" + x["state"] for x in items if x["state"] != "LINKED"]
    return dict(mode="legacy", status="FAIL" if errors else "PASS", sources=items, errors=errors)


def live(cfg):
    data = config(cfg)
    texts, paths, hashes = {}, {}, {}
    results, errors, warnings = [], [], []
    for e in data["sources"]:
        name = e["id"]
        path = cfg.resolve().parents[1] / e["source_path"]
        item = dict(id=name, path=str(path))
        try:
            raw = path.read_bytes()
            body = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
            require(body.strip(), "empty source")
            texts[name], paths[name], hashes[name] = body, path, sha(raw)
            item.update(sha256=hashes[name], bytes=len(raw), snapshot_match=hashes[name] == e["snapshot_sha256"])
            previous = e.get("previously_reported_live_sha256", e.get("reported_prefix"))
            if previous and not hashes[name].startswith(previous):
                warnings.append("historical_hash_changed:" + name)
        except (OSError, ValueError) as exc:
            item["error"] = str(exc)
            errors.append("unreadable_or_empty:" + name)
        results.append(item)
    when = scheme = None
    if not errors:
        try:
            when, scheme = verify_authority(data, texts, paths, hashes)
            if scheme != data["expected_scheme"] or when != data["last_reported_rule_date"]:
                warnings.append("historical_version_changed:verify approval and change record")
        except ValueError as exc:
            errors.append(str(exc))
    # On the migration host independent old files would expose a second apparent authority.
    if any(Path(e["legacy_path"]).parent.is_dir() for e in data["sources"]):
        errors.extend("legacy:" + issue for issue in redirects(cfg)["errors"])
    if not Path(data["task_root"]).is_dir():
        errors.append("task_root_unavailable")
    return dict(mode="live", status="FAIL" if errors else "REQUIRES_MANUAL_REVIEW", rule_date=when, scheme=scheme,
                task_root=data["task_root"], sources=results, errors=errors, warnings=warnings)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["package", "live", "legacy"], default="package")
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    try:
        require(not args.config or args.mode != "package", "--config applies only to live or legacy checks")
        cfg_path = args.config or ROOT / "config/sources.json"
        if args.mode == "package":
            result = package(ROOT)
        elif args.mode == "legacy":
            result = redirects(cfg_path)
        else:
            result = live(cfg_path)
    except (OSError, KeyError, ValueError, TypeError, AttributeError, RuntimeError) as exc:
        result = dict(mode=args.mode, status="FAIL", errors=[str(exc)])
    print(json.dumps(result, ensure_ascii=True, indent=2))
    sys.exit(int(result["status"] == "FAIL"))
