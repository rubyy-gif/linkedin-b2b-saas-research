#!/usr/bin/env python3
"""Move project files to a new folder in 5 commits (20% progress each)."""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parent
DEST = Path(r"c:\Users\rupka\OneDrive\Desktop\linkedin-b2b-saas-research")
REPO_NAME = "linkedin-b2b-saas-research"
GIT_NAME = "rupka"
GIT_EMAIL = "rupka@users.noreply.github.com"

COMMIT_MESSAGES = [
    "Add project scaffold and first 20% of research assets (20%).",
    "Add LinkedIn expert frameworks batch 2 of 5 (40%).",
    "Add LinkedIn expert frameworks batch 3 of 5 (60%).",
    "Add LinkedIn expert frameworks batch 4 of 5 (80%).",
    "Add YouTube transcripts and finalize research library (100%).",
]


def collect_files() -> list[Path]:
    files: list[Path] = []
    for path in sorted(SOURCE.rglob("*")):
        if not path.is_file():
            continue
        if ".git" in path.parts:
            continue
        if path.name == "migrate_incremental.py":
            continue
        files.append(path.relative_to(SOURCE))
    return files


def chunk_files(files: list[Path], parts: int = 5) -> list[list[Path]]:
    total = len(files)
    chunks: list[list[Path]] = []
    for i in range(parts):
        start = math.floor(i * total / parts)
        end = math.floor((i + 1) * total / parts)
        chunks.append(files[start:end])
    return chunks


def run(cmd: list[str], cwd: Path) -> None:
    print(f"\n$ {' '.join(cmd)}")
    subprocess.run(cmd, cwd=cwd, check=True)


def git_commit(cwd: Path, message: str) -> None:
    run(["git", "add", "-A"], cwd)
    run(
        [
            "git",
            "-c",
            f"user.name={GIT_NAME}",
            "-c",
            f"user.email={GIT_EMAIL}",
            "commit",
            "-m",
            message,
        ],
        cwd,
    )


def move_batch(batch: list[Path]) -> None:
    for rel in batch:
        src = SOURCE / rel
        dst = DEST / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not src.exists():
            raise FileNotFoundError(f"Missing source file: {src}")
        shutil.move(str(src), str(dst))
        print(f"  moved: {rel}")


def write_gitignore(dest: Path) -> None:
    dest.joinpath(".gitignore").write_text(
        "\n".join(
            [
                "__pycache__/",
                "*.pyc",
                ".env",
                ".DS_Store",
                "Thumbs.db",
                "",
            ]
        ),
        encoding="utf-8",
    )


def try_github_push() -> bool:
    try:
        subprocess.run(["gh", "auth", "status"], check=True, capture_output=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("\n[SKIP] GitHub CLI not authenticated. Run: gh auth login")
        return False

    try:
        run(
            [
                "gh",
                "repo",
                "create",
                REPO_NAME,
                "--public",
                "--source=.",
                "--remote=origin",
                "--push",
            ],
            DEST,
        )
        return True
    except subprocess.CalledProcessError:
        try:
            run(["git", "push", "-u", "origin", "master"], DEST)
            return True
        except subprocess.CalledProcessError:
            print("\n[SKIP] Could not push to GitHub automatically.")
            return False


def main() -> int:
    files = collect_files()
    if not files:
        print("No files to migrate.")
        return 1

    chunks = chunk_files(files, 5)
    DEST.mkdir(parents=True, exist_ok=True)

    if not (DEST / ".git").exists():
        run(["git", "init"], DEST)
        write_gitignore(DEST)

    print("=" * 60)
    print(f"Migrating {len(files)} files to: {DEST}")
    print("=" * 60)

    for idx, (batch, message) in enumerate(zip(chunks, COMMIT_MESSAGES), start=1):
        pct = idx * 20
        print(f"\n--- Batch {idx}/5 ({pct}%): {len(batch)} files ---")
        move_batch(batch)
        if idx == 5:
            shutil.copy2(SOURCE / "migrate_incremental.py", DEST / "migrate_incremental.py")
            print("  copied: migrate_incremental.py")
        git_commit(DEST, message)
        run(["git", "log", "-1", "--oneline"], DEST)

    print("\n" + "=" * 60)
    print("Migration complete")
    print(f"Commits: {len(chunks)}")
    run(["git", "log", "--oneline"], DEST)

    pushed = try_github_push()
    if pushed:
        print("\n[OK] GitHub repository created and pushed.")
    else:
        print(
            "\n[NEXT] From the new folder, run:\n"
            f'  cd "{DEST}"\n'
            "  gh auth login\n"
            f"  gh repo create {REPO_NAME} --public --source=. --remote=origin --push"
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())
