"""Entry point for Kodi's native list-item context menu."""
import sys

from resources.lib.controls import dispatch

if __name__ == "__main__":
    item = getattr(sys, "listitem", None)
    if item is not None:
        dispatch(sys.argv[1:])
