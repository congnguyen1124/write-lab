import sys

from writelab.desktop import run

if __name__ == "__main__":
    if sys.argv[1:] == ["--self-check"]:
        from writelab.check import check
        check()
    else:
        run()
