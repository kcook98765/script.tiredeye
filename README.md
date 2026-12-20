# TiredEye for Kodi

**Give your eyes a break.** TiredEye makes browsing Kodi more comfortable by showing a large-print card for the highlighted item. It gets out of the way while you navigate and returns when you pause, so you can read titles, plots and other details from across the room.

This is an **Alpha** accessibility utility, not a screen magnifier. It enlarges the text Kodi provides, not the whole interface. It doesn’t replace your skin, change library data, remap remote buttons, or require Kodi Lab or AI.

## Walkthrough

[![Watch the TiredEye Kodi walkthrough on YouTube](https://i.ytimg.com/vi/KZKr2Bhctug/hqdefault.jpg)](https://youtu.be/KZKr2Bhctug)

The walkthrough shows the lens expanding when you pause, the icon while you navigate, and examples in Estuary and Aura. The video opens on YouTube.

## Screenshots

**New in 0.1.2.** These two screenshots are from the released ZIP running in Kodi 21.3 with a synthetic library.

**Choose how long to show the last lines.** With **Finish scrolling before auto-minimize** on, **Pause after scrolling** defaults to 3 seconds and can be set from 1 to 10 seconds.

[![Kodi settings with Pause after scrolling highlighted at 3 seconds](docs/screenshots/0.1.2/settings.jpg)](docs/screenshots/0.1.2/settings.jpg)

**Read to the end.** The card can stay up for a long plot even after the regular 5-second auto-minimize timer has passed. It still gets out of the way when you move to another item.

[![TiredEye holding the final lines of a long movie plot in the enlarged reading card](docs/screenshots/0.1.2/last-lines.jpg)](docs/screenshots/0.1.2/last-lines.jpg)

### Earlier examples

These screenshots show the movie, TV, music, and navigation views, including Aura:

[![Estuary movie browsing](script.tiredeye/resources/screenshots/estuary-movies.jpg)](script.tiredeye/resources/screenshots/estuary-movies.jpg)

[![TV episode details](script.tiredeye/resources/screenshots/tv-episode.jpg)](script.tiredeye/resources/screenshots/tv-episode.jpg)

[![Music title fallback](script.tiredeye/resources/screenshots/music-title.jpg)](script.tiredeye/resources/screenshots/music-title.jpg)

[![Small magnifier while moving](script.tiredeye/resources/screenshots/navigation-badge.jpg)](script.tiredeye/resources/screenshots/navigation-badge.jpg)

[![Aura with the card placed at lower right](script.tiredeye/resources/screenshots/aura-movies.jpg)](script.tiredeye/resources/screenshots/aura-movies.jpg)

## Install

**TiredEye 0.1.6 Alpha** uses one package for Kodi 19 Matrix, 20 Nexus, 21 Omega, and 22 Piers RC2. No separate Python install or OS-specific steps are needed.

### Recommended: kcook-lab-repo

1. Install [kcook-lab-repo](https://kcook98765.github.io/kcook-lab-repo/) if it is not already installed. In Kodi, add the repository site under **Settings → File manager → Add source**, then select the repository installer ZIP from **Add-ons → Install from zip file**.
2. In Kodi, open **Add-ons → Install from repository → kcook-lab-repo → Services → TiredEye**, then choose **Install**. If it isn’t listed yet, check for updates and reopen the repository.
3. Kodi can discover future versions through the repository.

### Alternative: GitHub release ZIP

1. Download `script.tiredeye-0.1.6.zip` under **Assets** on the [0.1.6 Alpha release](https://github.com/kcook98765/script.tiredeye/releases/tag/v0.1.6-alpha). Do not use GitHub's auto-generated **Source code (zip)**.
2. In Kodi, choose **Add-ons → Install from zip file**, then select the ZIP without extracting it. Review Kodi's **Unknown sources** warning if prompted. Keep the official Kodi Add-on repository enabled for the image library dependency.
3. To update a ZIP-only install manually, install the newer release ZIP.

**Kodi 20 Nexus:** TiredEye uses a single renderer for its service on Nexus. This avoids the shutdown crash seen on stock Ubuntu Kodi 20.5 without changing how the reading card works. For everyday toggling on any version, use **Configure → Enable TiredEye**.

## Use TiredEye

Open Movies, TV shows, or Music. Move to an item and pause. The magnifier expands after two seconds by default. No extra remote buttons are needed.

To switch the lens off or back on, run **Program add-ons → TiredEye** or use **Configure → Enable TiredEye**. If you still have **Focus Lens (Test)** running, turn that prototype off to avoid two overlays. TiredEye has a separate add-on ID and does not replace or import the prototype.

### Position presets and quick toggle

Open **Configure → Overlay position → Position preset** and save with **OK**. **Default (by view)** uses TiredEye's built-in placement for the view. Choose any of the four corners or **Top center**, **Left center**, **Right center** or **Bottom center** to align both the magnifier and reading card.

**Context → Toggle TiredEye** is available in Kodi's native item menus that include add-on actions, such as standard Videos and Music lists. Availability can vary across Home widgets, Favourites and skin-specific menus.

This release uses presets only. If you tried experimental manual placement, TiredEye uses your saved preset or **Default (by view)**. Earlier position records stay in your profile for rollback. Saved lens and icon preferences carry forward.

### Optional keyboard or remote shortcut

No keymap is required. The native Context menu is the normal way to toggle TiredEye. TiredEye never installs or changes a keymap for you.

For a keyboard, save the example below as `tiredeye.xml` in your active Kodi profile's `keymaps` folder (`special://profile/keymaps/`; for the default profile, this is `userdata/keymaps/`). Create the folder if needed, then restart Kodi. **F12** toggles the reading card without disabling the add-on. If your setup already uses F12, substitute an unused key. Kodi normally uses **F8** for Mute and **F9** for Volume Down, so avoid repurposing those keys unless you mean to override them.

```xml
<keymap>
  <global>
    <keyboard>
      <f12>RunScript(script.tiredeye,toggle)</f12>
    </keyboard>
  </global>
</keymap>
```

For a remote, bind the same `RunScript(script.tiredeye,toggle)` action to a spare button using the device section and button name Kodi sees for your remote. Some remotes identify as keyboards; there is no universal button name. See [Kodi's keymap guide](https://kodi.wiki/view/Keymap). If the button never reaches Kodi, use its item Context menu or add TiredEye to **Favourites** for a normal toggle. To undo the shortcut, remove the file or its TiredEye entries and restart Kodi.

Disable or uninstall TiredEye in Kodi to remove its Context entries. To return to 0.1.5, install the original release ZIP. If your Kodi build requires an uninstall before a downgrade and asks whether to remove add-on data, keep the data to retain your preferences. Remove any optional shortcut you added.

Disposable Kodi 19–22 tests passed for presets, standard list navigation, and upgrade from 0.1.5 followed by restart and uninstall. Kodi 20 crashed once during the fresh test; the exact rerun passed, and the cause remains unconfirmed. This release has not been verified with a physical remote, Aura or other skin-specific menus, or the Favourites/Home launch paths. If you installed the private Local7 prototype, disable it before upgrading, then re-enable TiredEye.

## Configure

From Kodi’s add-on information screen, choose **Configure → General**. TiredEye uses **Overlay** display mode.

- **Enable TiredEye** is the master control for the reading card.
- **Show small icon when the card is closed** defaults to on. Turn it off to hide the magnifier shown before the card opens or after it auto-minimizes. The card still opens after inactivity, and you can still toggle the lens.
- **Expand after inactivity** sets the pause before opening (1–5 seconds).
- **Minimize the lens while navigating** makes the icon replace the card when you move. Turn it off if you prefer the card to stay expanded as selections change.
- **Auto-minimize after reading** is off by default. Choose 5–30 seconds if you want the card to close and stay closed until your next input and pause.
- **Finish scrolling before auto-minimize** is off by default. Turn it on to let overflowing text scroll once and keep the final lines visible for 3 seconds by default (**Pause after scrolling**: 1–10 seconds). The card then minimizes once the selected time has also passed. It still gets out of the way when you navigate. Short text, scrolling set to Off, and a disabled auto-minimize timer are unaffected.
- **Configure → General → Lens reading size** defaults to **100%**. Choose **90% (Smaller card)** or **75% (Compact card)** to shrink the text and the whole reading card together for closer viewing. The **125%**, **150%**, and **175%** settings enlarge the text within the standard card. List and Movie Info scrolling speeds are set separately. Diagnostic event logging is optional and never logs media titles, plots or paths.

## What it can show

Movies and TV shows can show title, year and plot when Kodi supplies them. An episode can also show its series name and a number such as **S01E03**. Music can show title, artist and album, and other native lists can use a description or enlarge the selected label. Missing data is omitted rather than inferred.

## Compatibility and troubleshooting

The initial test target is Kodi **21.3 Omega**. See the [compatibility and test notes](docs/alpha-readiness.md) for specific skin and platform results. Third-party widgets and some skin-specific dialogs may not expose the text or focus information TiredEye needs. In those views the card may be absent. It hides during video playback and screensavers. It does not guarantee it can avoid covering every part of every skin. Try a different preset if the overlay covers what you need.

No card? Check **Configure → Enable TiredEye**, browse to a movie in Kodi’s own library rather than a custom widget, then pause. If the icon never expands, check the inactivity and timeout settings and move to a different item. For an install dependency error, make sure **Kodi Add-on repository** is enabled so Kodi can resolve `script.module.pil`. Disable or uninstall only TiredEye to stop its service; no library changes need to be undone.

## Privacy, feedback, and license

TiredEye works locally, with no telemetry or external service. Kodi may fetch the separately packaged imaging dependency during installation. Please [report issues](https://github.com/kcook98765/script.tiredeye/issues) with the Kodi version, device type, skin/version, affected view and steps. Use sample titles in screenshots and redact private file paths. Alpha testers should expect some custom views to be unsupported.

TiredEye code and original art are [MIT-licensed](LICENSE). The separately licensed bundled DejaVu font retains its [license and notices](script.tiredeye/resources/fonts/LICENSE.txt).
