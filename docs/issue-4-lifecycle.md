# Rapid enable/disable investigation (0.1.3 Alpha)

The 0.1.2 shutdown trace reached `Window.removeControl()` while a TiredEye
overlay was attached and never returned before the disposable Kodi GUI timed
out. This locates the blocking call but does not establish the exact internal
Kodi lock sequence. The minimal idle service and the minimal one-control
service did not reproduce the stall. Team Kodi Version Check and official
Omega Up Next each passed twelve rapid cycles in the same environment. Up Next
was idle, not displaying a playback notice. These controls do not establish a
general upstream Kodi fault.

The candidate lets a separate renderer own the overlay. The Kodi add-on service
no longer calls GUI APIs; it updates a local heartbeat. A SQLite lease prevents
duplicate renderers and is released when the interpreter exits. Brief
disable/re-enable stays within the heartbeat grace window. After a settled
disable, the renderer removes its overlay outside the service stop path.
A first prototype using an in-process Kodi status call passed fast toggles but
failed direct application quit. The final renderer uses only the local heartbeat
for that check and avoids synchronous GUI teardown after its Kodi monitor aborts.

| Check | Final candidate |
|---|---|
| Python suite | 10 passed |
| Kodi 21.3 Linux: disable/re-enable while expanded, waiting badge, setting Off | 12/12 cycles |
| Settled disable/re-enable | Overlay removed, navigation remained responsive, renderer returned |
| Direct application quit with overlay present | Clean exit; no forced Python stop and no retained frames |
| Clean install and reading behavior | Long plot reached final lines, short timeout and navigation passed |
| 0.1.2 ZIP to 0.1.3 ZIP upgrade | Exact package, selected settings and overlay verified |
| Shield | Owner reported the test passed |
| Canonical release ZIP via isolated Omega repository | Native install and uninstall passed |
| Other platforms | Not tested |

Private test ZIP SHA-256: `ddc18ab70682f3bcf50100ab451744daf5a322ebe421760646a506bfdbbf18cd`.
The [public 0.1.3 Alpha ZIP](https://github.com/kcook98765/script.tiredeye/releases/tag/v0.1.3-alpha) uses canonical archive timestamps and identical runtime files. No Kodi core change or upstream filing.
