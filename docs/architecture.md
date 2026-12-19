# Implementation and scope

- Kodi starts the add-on's Python service; the Program add-on shortcut toggles its saved enable setting.
- Selection reads the actual focused Kodi list control and standard ListItem labels. It does not install a keymap, attach an action listener, or request remote control. A few Estuary Movie Info controls retain the qualified special behavior; unverified skins fall back to standard metadata.
- Runtime reads Kodi's idle flag and a stable focus signature. It keeps the waiting icon while navigating, animates expansion after the delay, and latches a natural timeout until new Kodi input. Turning the lens off clears its controls.
- The renderer adds only non-focusable image controls and uses a bundled font. Temporary frames are local, use an add-on-owned temporary directory, and are pruned as textures advance. Background polling slows when no overlay is present.
- Both renderer paths use the saved `overlay_corner` enum. Values 1–4 select corners and 5–8 select edge centers. Value 0 uses the built-in position for the view. The card and idle icon use the same preset, and the four edge centers stay anchored while the card expands.
- Diagnostic messages are limited to enable/disable events and the error class. No metadata, credentials, library paths, network access, or picture capture is part of normal runtime.
- The separate Kodi Lab qualification harness is not part of the runtime or package. The source tree contains no personal media, lab filesystem paths, keys, tokens, or configuration.

Build with `python3 tools/package.py`. Test pure layout and metadata rules with `python3 -m unittest discover -s tests -v`. The packager has an explicit runtime allowlist, rejects private host/path literals in Python, and reads back every ZIP member.
