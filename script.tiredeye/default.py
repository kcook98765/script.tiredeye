import sys

from resources.lib.controls import dispatch

if __name__ == "__main__":
    dispatch(sys.argv[1:] or ["toggle"])
