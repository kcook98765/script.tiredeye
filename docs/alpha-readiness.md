# TiredEye Alpha readiness

## 0.1.2: Shield smoke test passed; GitHub Alpha released

The owner confirmed the private 0.1.2 build works on Shield. Disposable Kodi 21.3 also verified the default three-second and configured ten-second pauses after the last line, short-text timeout, and normal navigation. Eight unit tests passed. The exact install ZIP is identified by SHA-256 `3e733d457b3313cdc54f57daebb32c496109acf4bad3f68a784859fcdbb6d3af`.

The known Kodi-level disable/re-enable stall reproduced on the first rapid cycle with the 0.1.2 card expanded. Both enable endpoints acknowledged the change and JSON-RPC Ping responded, but Kodi stopped answering the subsequent GUI info-label call. The root cause has not been established. This was a separate lifecycle test, not a failure of ordinary navigation or of the in-add-on **Enable TiredEye** control. Keep [issue #4](https://github.com/kcook98765/script.tiredeye/issues/4) open. The exact ZIP is available as a [GitHub Alpha prerelease](https://github.com/kcook98765/script.tiredeye/releases/tag/v0.1.2-alpha) with this limitation disclosed. The same ZIP is listed in the [kcook-lab-repo Kodi 21 Omega catalog](https://kcook98765.github.io/kcook-lab-repo/) under **Services**. Site readback and a disposable Kodi install from the matching preview passed. The rapid-toggle result remains a failure.

## 0.1.0: Historical readiness record

**GO for Kyle’s private test on Kodi 21.3 Omega. NO-GO for public Alpha today.** Clean install and normal use passed, but one back-to-back Kodi-level disable/re-enable attempt stalled that disposable Kodi session. A separate run that waited for service shutdown passed, as did a subsequent clean quit and restart with the setting retained. The safer way to switch the lens off during testing is with **Configure → Enable TiredEye** or its Program add-on shortcut. Publication, registration in kcook-lab-repo and a public forum post require explicit approval and did not happen.

## Exact candidate

- ID and version: `script.tiredeye`, `0.1.0`, private Alpha candidate.
- Package: `script.tiredeye-0.1.0.zip` (1,357,086 bytes).
- SHA-256: `5241f5e8c16351cf7519c9630059eded531ac22bcfef7eb78101a09df74909d8`.
- Package audit: one top-level add-on directory; XML and Python parsed; manifest assets present; dependencies limited to Kodi Python and its separately distributed PIL module; byte-for-byte ZIP readback. No personal media, logs, credentials, or home-lab config in the package.
- Naming: no exact name or ID conflict found in the official Omega package index or indexed Kodi/GitHub searches. An unrelated cosmetic treatment uses TiredEye™; this check is not trademark clearance. Confirm the branding decision before public publication.
- Focus Lens remains separate; no in-place migration, replacement or deletion. TiredEye runs without Kodi Lab after installation.

## Test results

| Area | Disposition | Evidence or limit |
|---|---|---|
| Clean install and startup | PASS | Exact candidate installed from Kodi’s ZIP browser on disposable Linux Omega 21.3. Installed bytes matched; service started enabled with default settings. |
| Estuary (Kodi 21.3) | PASS | Movie list and Info, TV episode details, music label fallback, waiting icon, navigation, corner and timeout. |
| Aura 2.2.2 (Kodi 21.3) | PASS | Native list, Info, bottom-right corner and Back to same item; tested with identical runtime code before screenshots were added to the package. |
| Navigation and timing | PASS for exercised cases | Real input collapsed the overlay; inactivity expanded it; timeout remained collapsed until navigation and pause. No navigation or selection remapping. All four corners validated in the layout test; bottom left and bottom right also verified visually. Expanded transition animates; collapse intentionally returns immediately to the badge. |
| Context and missing labels | PASS for exercised cases | Movie title/year, TV synopsis with show and episode labels, music-file title fallback; title-only and partial metadata handled. Tagged artist/album combinations, every PVR view and custom widgets not exhaustively tested. |
| Settings, clean restart and toggle | PASS | Native settings opened. Saved Off survived a full Kodi quit/restart; subsequent toggle reactivated the service. In-add-on toggle removed the card and temporary frames. |
| Kodi disable and re-enable | PARTIAL | A settled disable/re-enable passed, including Kodi responsiveness; an immediate re-enable stalled one disposable session. Do not generalize the settled result to rapid toggling, update or uninstall. |
| Playback, dialogs, screensaver | PARTIAL | Movie Info, settings and Back verified. Playback/screen-saver suppression exists, but a complete start/pause/stop/screensaver matrix has not been run. |
| Resources | PARTIAL | 60.0 s in the headless software-rendered Kodi fixture; the entire Kodi process averaged 56.63% of one CPU core, RSS 313,200 → 330,764 KiB, two retained frame files. This is not TiredEye-only overhead or low-power-device guidance; no off baseline or long soak was measured. |
| Upgrade and uninstall | NOT TESTED | Separate ID has no Focus Lens migration. Same-ID update/uninstall lifecycle remains to qualify. |
| Shield / Android | NOT TESTED for TiredEye | Owner reported the earlier Focus Lens build worked in Aura; that does not establish TiredEye service behavior on Shield. |
| Tessera, other skins, Kodi 22 Piers | NOT TESTED | No compatibility claim. Generic behavior remains experimental outside the verified views. |

The walkthrough and screenshots use disposable Kodi installations and synthetic media. The original Focus Lens test packages remain intact. **Next gate:** reproduce or rule out the rapid toggle stall, verify same-ID update/uninstall and playback/screensaver transitions, then get the Shield smoke test and decision on public publication.
