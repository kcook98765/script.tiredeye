# Changelog

## 0.1.7 Alpha

- Add 90% and 75% reading sizes for closer viewing. Both scale the text and the whole card. The 100% default and all existing size choices are unchanged.

## 0.1.6 Alpha

- Offer four corner and four edge-center presets, plus Default (by view).
- Remove experimental manual placement. Upgrades keep the selected preset, lens and idle-icon preferences. Earlier position records stay in the profile for rollback.
- Toggle from Kodi's item Context menu, the Program add-on or an optional keyboard or remote shortcut.

## 0.1.5 Alpha

- Use one renderer lifecycle on Kodi 20 Nexus to avoid the shutdown crash on stock Ubuntu 20.5. The reading card and normal installation stay the same.
- Keep Movie Info working on Kodi builds that bundle Python 3.8, and use the older Pillow text measurement API where Kodi ships it.
- Fix SQLite renderer locking on older bundled Python versions, including Kodi 19 Matrix.
- Use the same add-on ZIP for Matrix, Nexus, Omega, and Piers RC2.

## 0.1.3 Alpha

- Separate the overlay renderer from Kodi's add-on service shutdown. A quick re-enable keeps the same renderer; after a settled disable it removes its own overlay.
- Include the Kodi forum link in add-on metadata.

## 0.1.2 Alpha candidate

- Adjustable pause before auto-minimize after reaching the last line: 1–10 seconds, default 3.

## 0.1.1 Alpha candidate

- Optional finish-scrolling override for auto-minimize. Long text scrolls once, then holds the last lines before closing.

## 0.1.0 Alpha candidate

- First standalone TiredEye package, based on the tested Focus Lens experiment.
- Local background lens and persistent on/off setting. No Kodi Lab requirement.
- Large-print contextual reading card for standard list items, including movies, TV and music.
- Navigation-aware icon, animated expansion, reading timeout, and four fixed corners.
- Original TiredEye artwork and bundled font notices.
