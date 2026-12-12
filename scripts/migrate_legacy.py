"""Switch only the nine approved legacy files to native file symlinks (Windows)."""
import argparse
from contextlib import contextmanager
import ctypes
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import validate as v

KB = Path(r"E:\knowledge\程群的知识库")
LEGACY = {
    "plan": Path(r"E:\projects\myDev\数字分身落地方案_V1.4.3.md"),
    "rules": KB / "_meta" / "数字分身规则.md",
    **{key: KB / "10-原始资料/操作记录/数字分身方法" / Path(v.CANONICAL[key]).name for key in ("risk", "growth")},
    **{"template:" + name: KB / "40-模板" / name for name in v.TEMPLATES},
}


def exists(path):
    return os.path.lexists(path)


def backup(old):
    return old.with_name("." + old.name + ".digital-twin-cutover.bak")


def original(path, digest):
    return path.is_file() and not path.is_symlink() and v.sha(path.read_bytes()) == digest


def correct_link(old, target):
    return old.is_symlink() and target.is_file() and old.is_file() and old.resolve(strict=True) == target and old.samefile(target)


def inspect(entries):
    states = []
    for old, target, digest in entries:
        saved = backup(old)
        v.require(old.parent.resolve(strict=True) == old.parent and target.resolve(strict=True) == target,
                  "redirected parent or canonical file: " + str(old))
        if exists(saved):
            v.require(original(saved, digest), "unrecognized recovery file: " + str(saved))
        if correct_link(old, target):
            state = "LINKED"
        elif not exists(old) and exists(saved):
            state = "RECOVERABLE"
        else:
            v.require(not exists(saved) and original(old, digest), "legacy file missing, redirected, or changed: " + str(old))
            state = "READY"
        states.append(state)
    return states


def install(entries, verify=None):
    states = inspect(entries)
    prepared = {}
    touched = []
    try:
        # All links must be creatable and readable before moving the first original.
        for (old, target, digest), state in zip(entries, states):
            if state == "LINKED":
                continue
            pending = old.with_name("." + old.name + ".digital-twin-pending.link")
            if not exists(pending):
                pending.symlink_to(target)
            else:
                v.require(correct_link(pending, target), "unrecognized staged link: " + str(pending))
            prepared[old] = (pending, target)
            v.require(correct_link(pending, target), "invalid staged link: " + str(old))
        for (old, target, digest), state in zip(entries, states):
            if state == "LINKED":
                continue
            saved = backup(old)
            if state == "READY":
                # On Windows rename refuses to overwrite an existing destination.
                old.rename(saved)
            touched.append((old, target, digest))
            v.require(original(saved, digest), "original changed during cutover: " + str(old))
            prepared[old][0].rename(old)
        v.require(all(state == "LINKED" for state in inspect(entries)), "cutover verification failed")
        if verify:
            verify()
    except BaseException:
        for old, target, digest in reversed(touched):
            saved = backup(old)
            if exists(saved) and correct_link(old, target):
                old.unlink()
            if exists(saved) and not exists(old):
                saved.rename(old)
        raise
    finally:
        for pending, target in prepared.values():
            if correct_link(pending, target):
                pending.unlink()
    # Cleanup only after all nine paths resolve to the designated files.
    for old, target, digest in entries:
        saved = backup(old)
        if exists(saved):
            v.require(correct_link(old, target) and original(saved, digest), "recovery copy changed: " + str(saved))
            saved.unlink()


@contextmanager
def lock():
    # A named mutex serializes local cutovers and is released if the process dies.
    import ctypes.wintypes as w
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (w.LPVOID, w.BOOL, w.LPCWSTR)
    kernel.CreateMutexW.restype = w.HANDLE
    kernel.WaitForSingleObject.argtypes = (w.HANDLE, w.DWORD)
    kernel.WaitForSingleObject.restype = w.DWORD
    kernel.ReleaseMutex.argtypes = (w.HANDLE,)
    kernel.CloseHandle.argtypes = (w.HANDLE,)
    handle = kernel.CreateMutexW(None, False, r"Local\digital-twin-authority-cutover")
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        v.require(kernel.WaitForSingleObject(handle, 0) in (0, 128), "another cutover is running")
        try:
            yield
        finally:
            kernel.ReleaseMutex(handle)
    finally:
        kernel.CloseHandle(handle)


def run(apply):
    root = v.ROOT
    cfg = root / "config/sources.json"
    check = v.package(root)
    v.require(not check["errors"], "package integrity: " + str(check["errors"]))
    live = v.live(cfg)
    canonical_errors = [err for err in live["errors"] if not err.startswith("legacy:")]
    v.require(not canonical_errors, "canonical validation: " + str(canonical_errors))
    data = v.config(cfg)
    entries = []
    for e in data["sources"]:
        old, target = Path(e["legacy_path"]), root / e["source_path"]
        v.require(old == LEGACY[e["id"]], "unapproved legacy path")
        entries.append((old, target, e["legacy_sha256"]))
    if apply:
        v.require(os.name == "nt", "cutover requires Windows")
        def verify():
            for result in (v.package(root), v.live(cfg), v.redirects(cfg)):
                v.require(not result["errors"], "postcutover verification: " + str(result["errors"]))

        with lock():
            install(entries, verify)
    states = inspect(entries)
    return dict(status="LINKED" if all(s == "LINKED" for s in states) else "READY_TO_SWITCH",
                applied=apply, sources=[dict(path=str(e[0]), state=s) for e, s in zip(entries, states)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="replace the approved original paths with verified file symlinks")
    args = parser.parse_args()
    try:
        print(json.dumps(run(args.apply), ensure_ascii=True, indent=2))
    except (OSError, KeyError, ValueError, TypeError, RuntimeError) as exc:
        print(json.dumps(dict(status="HOLD", error=str(exc)), ensure_ascii=True))
        sys.exit(1)
