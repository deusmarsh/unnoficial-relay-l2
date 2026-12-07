# First launch of 4game RU

The standalone Relay now prepares the RU profile with the settings below.

## First-launch settings

- Use the project's tested Wine 11.0 build and its configured libraries, frameworks and x87 sidecar. Set the RU process locale to `ru_RU.UTF-8`. Wine recorded `ru-RU`. Standalone Relay's Wine 11.21 configuration crashed while starting the same installer. The comparison changed several variables and does not isolate the cause.
- Prepare Arial and Tahoma in the RU prefix with `prepare_game_fonts`, use the existing Gotham SSm Medium to Arial substitution and set the Avalon.Graphics value `DisableHWAcceleration` to 1 before opening the official installer.
- After setup, use the project's `run_stock_launcher.py --finish-setup` handoff for that prefix. The installer's automatic launch remained on the splash screen. The project runner prepares the updater certificates, applies the direct-window CEF switches and checks startup. Preserve its protection for active games and updates.
- Use Retina mode and 192 DPI throughout the shared RU prefix. Earlier captures below show the login layout with the tested window sizes at 192 and 96 DPI.

## Observed screens

[Installer on Wine 11.0](installer.jpg) · [Splash after installation](before-recovery.jpg) · [Clipped sign-in at 192 DPI](after-recovery.jpg) · [Sign-in at 96 DPI](login-96.jpg)

## Manual installer selection

A copy of the standalone app used a fresh RU profile and a deliberately invalid cached installer to trigger recovery. Relay displayed **Choose Installer…**. Cancelling returned to the recovery screen. Selecting the official pinned executable on the second attempt opened the publisher's installer. Wine reported `ru-RU`. The test stopped at the publisher agreement.

The signature check was exercised separately against the same official file using cached verifier dependencies. An unsigned sample was rejected. This run used the pinned installer version.

![Official 4game installer waiting for agreement after manual file selection](manual-installer.jpg)

For the downloadable build, the patched Metal module was rebuilt from the same mtld3d source and project patch with build-path remapping and debug symbols removed. The rebuilt module passed the production assertion check, export comparison and local code-signature verification. The screenshots above show the earlier build. The packaged first-run and gameplay checks for the rebuilt module are pending.
