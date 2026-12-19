# Native Kodi Lab replay for TiredEye Local8

For the lab operator, from the isolated Local8 source checkout. This uses the
existing pinned local images, generated media, disposable profiles and an
offline container per lane. Each attempt gets its own evidence directory.

```bash
source_root="$PWD"
harness="${TIREDEYE_HARNESS_ROOT:?Set the local approved Kodi Lab harness path}"
baseline="${TIREDEYE_LOCAL7:?Set the path to the private Local7 baseline ZIP}"
piers="${TIREDEYE_PIERS_ROOT:?Set the pinned Piers bundle root}"
dist="$source_root/dist/local8"
candidate="$dist/script.tiredeye-0.1.6~local8.zip"
evidence=$(mktemp -d "$dist/native-root.XXXXXXXX")

(cd "$dist" && sha256sum -c 'script.tiredeye-0.1.6~local8.zip.sha256') || exit
(cd "$harness" && sha256sum -c harness-inputs.sha256) || exit

failed=0
for phase in presets upgrade-shared upgrade-window; do
    env TIREDEYE_MODE="$phase" \
        TIREDEYE_REFERENCE="$harness/reference" \
        TIREDEYE_LOCAL7="$baseline" TIREDEYE_CANDIDATE="$candidate" \
        TIREDEYE_PIERS_ROOT="$piers" TIREDEYE_EVIDENCE="$evidence" \
        bash "$source_root/tools/native-presets/run-native.sh" matrix nexus omega piers || failed=1
done
find "$evidence" -name status -print -exec cat {} \;
test "$failed" -eq 0
```

- **presets** starts with stock Movies navigation and installs the exact Local8
  ZIP through Kodi. It checks both settings tabs, the default and all eight
  presets, waiting and timeout states, card visibility with the icon off, one
  Down from an expanded card, Context and F12 toggles, an inert legacy
  keybinding, disable/re-enable and cold restart. Nexus runs the service
  renderer. Matrix, Omega and Piers run the script renderer.
- **upgrade-shared** and **upgrade-window** install the qualified Local7 ZIP,
  exercise saved legacy settings and fixture position records, and upgrade
  through Kodi's ZIP installer. They check an initially disabled lens, icon
  and reading preferences, the saved Bottom left or Right center preset,
  an inert legacy keybinding, Context inventory, F12, and unchanged record
  bytes after the upgrade and cold restart.

The Movies driver tries Kodi's `return` route from Home and checks the actual
`videodb://movies/titles/` path. It retries from Home without `return` when
Kodi reopens another Videos directory. That reset was exercised by the
historical Local7 fixture patch. The candidate uses the actual focused movie
to compare the stock and Local8 first Down destinations.

Run `python3 tools/native-presets/test_fixture.py` to check fixture logic
without Kodi. Those results record offline fixture tests.
