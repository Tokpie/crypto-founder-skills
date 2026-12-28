"""Offline CLI for Python 3.10+ on POSIX systems."""
import argparse
from contextlib import contextmanager
import os
import re
import stat
import sys

from profile_data import parse, require
from reports import ROOT, SKILLS, build

LIMIT = 128 * 1024


def label(value):
    require(re.fullmatch("[a-z0-9][a-z0-9_-]{0,47}", value), "use a simple lowercase label")
    return value


@contextmanager
def directory(parent, name, create=False):
    if create:
        os.mkdir(name, mode=0o700, dir_fd=parent)
    fd = os.open(name, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def read_input(src, filename, limit=LIMIT):
    require(filename in {"project.json", "terms.csv", "schedule.csv", "reserves.csv", "draft.csv"},
            "unexpected input file")
    fd = os.open(filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=src)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "expected ordinary input file")
        raw = stream.read(limit + 1)
        require(len(raw) <= limit, f"{filename} too large")
        return raw.decode("utf-8-sig")


def load(root, sample, name):
    with directory(root, "examples" if sample else "private") as base, directory(base, label(name)) as src:
        return parse(read_input(src, "project.json"), sample)


def write(root, name, files):
    label(name)
    allowed = {filename for _, filename in SKILLS.values()} | {"project.json"}
    allowed.update({"vesting.md", "comparison.csv", "expected.csv"})
    allowed.update({"supply.md", "wallets.csv"})
    require(files.keys() <= allowed, "unexpected output file")
    try:
        os.mkdir("out", mode=0o700, dir_fd=root)
    except FileExistsError:
        pass
    with directory(root, "out") as out, directory(out, name, create=True) as dest:
        for filename, body in files.items():
            fd = os.open(filename, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY,
                         0o600, dir_fd=dest)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
                stream.write(body)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["check", "build"])
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--sample", choices=["evm", "solana", "native"])
    source.add_argument("--project", help="read private/NAME/project.json")
    cli.add_argument("--out", help="new folder name inside out/")
    cli.add_argument("--only", choices=list(SKILLS) + ["all"], default="all")
    args = cli.parse_args()
    if (args.action == "build") != (args.out is not None):
        cli.error("use --out with build only")
    try:
        with directory(None, ROOT) as root:
            parsed = load(root, args.sample is not None, args.sample or args.project)
            print("Valid structure.", len(parsed[2]), "conflict(s). Evidence requires human review.")
            if args.action == "build":
                write(root, args.out, build(parsed, args.only))
                print(f"Saved locally in out/{args.out}/")
    except (ValueError, OSError, RecursionError) as err:
        message = str(err) if type(err) is ValueError else type(err).__name__
        print(f"Stopped: {message}. Check input and choose a fresh output label.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
