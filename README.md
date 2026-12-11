# TiredEye for Kodi

**Give your eyes a break.** TiredEye makes browsing Kodi more comfortable by showing a large-print card for the highlighted item. It gets out of the way while you navigate and returns when you pause, so you can read titles, plots and other details from across the room.

This is an **Alpha** accessibility utility, not a screen magnifier. It enlarges the text Kodi provides, not the whole interface. It doesn’t replace your skin, change library data, remap remote buttons, or require Kodi Lab or AI.

## Walkthrough

[![Watch the TiredEye Kodi walkthrough on YouTube](https://i.ytimg.com/vi/KZKr2Bhctug/hqdefault.jpg)](https://youtu.be/KZKr2Bhctug)

The walkthrough shows the lens expanding when you pause, the icon while you navigate, and examples in Estuary and Aura. The video opens on YouTube.

## Screenshots

Captured from Kodi with a synthetic library.

[![Estuary movie browsing](script.tiredeye/resources/screenshots/estuary-movies.jpg)](script.tiredeye/resources/screenshots/estuary-movies.jpg)

[![TV episode details](script.tiredeye/resources/screenshots/tv-episode.jpg)](script.tiredeye/resources/screenshots/tv-episode.jpg)

[![Music title fallback](script.tiredeye/resources/screenshots/music-title.jpg)](script.tiredeye/resources/screenshots/music-title.jpg)

[![Small magnifier while moving](script.tiredeye/resources/screenshots/navigation-badge.jpg)](script.tiredeye/resources/screenshots/navigation-badge.jpg)

[![Aura with the card placed at lower right](script.tiredeye/resources/screenshots/aura-movies.jpg)](script.tiredeye/resources/screenshots/aura-movies.jpg)

[![TiredEye settings](script.tiredeye/resources/screenshots/settings.jpg)](script.tiredeye/resources/screenshots/settings.jpg)

## Install

**Alpha status:** TiredEye’s source is public, but the public release ZIP and the Omega catalog listing are not live yet. If you already have the private Alpha test ZIP, use the manual steps below.

### Recommended: kcook-lab-repo (Kodi 21 Omega)

Once TiredEye is listed, install it through [kcook-lab-repo](https://kcook98765.github.io/kcook-lab-repo/) so Kodi can find future updates.

1. If you don’t already have the repository, open **Settings → File manager → Add source** in Kodi. Enter `https://kcook98765.github.io/kcook-lab-repo/` and name the source **kcook-lab-repo**.
2. Go to **Add-ons → Install from zip file → kcook-lab-repo** and select the repository installer ZIP listed on the source page. If prompted, review Kodi’s **Unknown sources** warning before enabling it.
3. Open **Add-ons → Install from repository → kcook-lab-repo → Program add-ons → TiredEye**, then choose **Install**.

### Optional: GitHub release ZIP

1. Once available, download `script.tiredeye-0.1.0.zip` from the **Assets** section of [TiredEye’s GitHub Releases](https://github.com/kcook98765/script.tiredeye/releases). Don’t use the auto-generated **Source code (zip)**. Private testers can use their supplied copy of the installable ZIP instead.
2. Leave the ZIP compressed. In Kodi, open **Add-ons → Install from zip file** and select it. Keep the official Kodi Add-on repository enabled so Kodi can resolve the image library if needed.
3. When using only the GitHub ZIP, download and install new release ZIPs manually.

## Use TiredEye

Open Movies, TV shows, or Music. Move to an item and pause. The magnifier expands after two seconds by default. No extra remote buttons are needed.

To switch the lens off or back on, run **Program add-ons → TiredEye** or use **Configure → Enable TiredEye**. If you still have **Focus Lens (Test)** running, turn that prototype off to avoid two overlays. TiredEye has a separate add-on ID and does not replace or import the prototype.

## Configure

From Kodi’s add-on information screen, choose **Configure**:

- **Expand after inactivity** sets the pause before opening (1–5 seconds).
- **Minimize the lens while navigating** makes the icon replace the card when you move. Turn it off if you prefer the card to stay expanded as selections change.
- **Auto-minimize after reading** is off by default. Choose 5–30 seconds if you want the card to close and stay closed until your next input and pause.
- **Overlay corner** keeps both the card and icon in your preferred corner. **Default (by view)** does not automatically avoid other on-screen content.
- **Finish scrolling before auto-minimize** is off by default. Turn it on to let overflowing text scroll once and keep the final lines visible for 3 seconds by default (**Pause after scrolling**: 1–10 seconds). The card then minimizes once the selected time has also passed. It still gets out of the way when you navigate. Short text, scrolling set to Off, and a disabled auto-minimize timer are unaffected.
- **Text size** and the separate list and information scrolling speeds help you find a comfortable reading pace. Diagnostic event logging is optional and never logs media titles, plots or paths.

## What it can show

Movies and TV shows can show title, year and plot when Kodi supplies them. An episode can also show its series name and a number such as **S01E03**. Music can show title, artist and album, and other native lists can use a description or enlarge the selected label. Missing data is omitted rather than inferred.

## Compatibility and troubleshooting

The initial test target is Kodi **21.3 Omega**. See the [compatibility and test notes](docs/alpha-readiness.md) for specific skin and platform results. Third-party widgets and some skin-specific dialogs may not expose the text or focus information TiredEye needs. In those views the card may be absent. It hides during video playback and screensavers. It does not guarantee it can avoid covering every part of every skin. Try a different fixed corner if the overlay covers what you need.

No card? Check **Configure → Enable TiredEye**, browse to a movie in Kodi’s own library rather than a custom widget, then pause. If the icon never expands, check the inactivity and timeout settings and move to a different item. For an install dependency error, make sure **Kodi Add-on repository** is enabled so Kodi can resolve `script.module.pil`. Disable or uninstall only TiredEye to stop its service; no library changes need to be undone.

## Privacy, feedback, and license

TiredEye works locally, with no telemetry or external service. Kodi may fetch the separately packaged imaging dependency during installation. Please [report issues](https://github.com/kcook98765/script.tiredeye/issues) with the Kodi version, device type, skin/version, affected view and steps. Use sample titles in screenshots and redact private file paths. Alpha testers should expect some custom views to be unsupported.

TiredEye code and original art are [MIT-licensed](LICENSE). The separately licensed bundled DejaVu font retains its [license and notices](script.tiredeye/resources/fonts/LICENSE.txt).
