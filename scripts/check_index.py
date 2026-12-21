"""Conservative pre-publication checks of the Git index, without printing file contents."""

import re
import subprocess
from pathlib import PurePosixPath

blocked = {
    ".venv",
    "__pycache__",
    "backups",
    ".env",
    "node_modules",
    ".ruff_cache",
    "dist",
    "build",
}
suffixes = {
    ".log",
    ".key",
    ".pfx",
    ".pem",
    ".json",
    ".jsonl",
    ".db",
    ".sqlite",
    ".exe",
    ".dll",
    ".zip",
    ".whl",
    ".pyc",
    ".apk",
    ".tmp",
    ".bak",
}
markers = re.compile(
    rb"(?i)[a-z]:[\\/]users[\\/][^\\/\s]+[\\/]|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|github_pat_[\w]{20,}|gh[pousr]_[a-z0-9]{32,}|sk-proj-[a-z0-9_-]{25,}"
)


def git(*args):
    return subprocess.check_output(["git", *args])


def main():
    rejected = []
    entries = git("ls-files", "--stage", "-z").split(b"\0")
    for entry in filter(None, entries):
        meta, raw = entry.split(b"\t", 1)
        mode, oid, stage = meta.decode().split()
        path = PurePosixPath(raw.decode("utf8"))
        if (
            mode not in {"100644", "100755"}
            or stage != "0"
            or blocked.intersection(i.lower() for i in path.parts)
            or path.suffix.lower() in suffixes
            or path.name.lower().startswith(".env.")
            or path.name in {"app.lock", ".qq_digest_start"}
        ):
            rejected.append(path)
            continue
        content = git("cat-file", "blob", oid)
        if len(content) > 2_000_000 or markers.search(content):
            rejected.append(path)
    if rejected:
        for path in rejected:
            print("Review staged path:", path)
        raise SystemExit(1)
    print(
        "Checked",
        len(entries) - 1,
        "tracked files. Review screenshots and the diff manually too.",
    )


if __name__ == "__main__":
    main()
