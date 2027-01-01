"""Print Git review scope without reading file bodies or changing the checkout."""
import argparse
import subprocess


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf-8", "replace").strip()


def resolve(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--base")
    group.add_argument("--commit")
    parser.add_argument("--head")
    args = parser.parse_args()
    if args.head and not args.base:
        parser.error("--head requires --base")
    if args.base:
        base, head = resolve(args.base), resolve(args.head or "HEAD")
        start = git("merge-base", base, head)
        print("diff", start, head)
        print(git("diff", "--name-status", start, head, "--"))
    elif args.commit:
        tip = resolve(args.commit)
        print("show (first parent for merges)", tip)
        print(git("show", "--diff-merges=first-parent", "--format=", "--name-status", tip, "--"))
    else:
        print("working tree: staged / unstaged / untracked")
        print(git("status", "--short", "--untracked-files=all"))


if __name__ == "__main__":
    main()
