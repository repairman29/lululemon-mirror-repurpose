## Summary

<!-- What does this change and why? Link related issues: "Fixes #123". -->

## Type of change

- [ ] Bug fix
- [ ] New feature
- [ ] Documentation
- [ ] Tooling / CI
- [ ] Security hardening
- [ ] Hardware profile

## Components touched

- [ ] Mirror Home (`android/mirror-home`)
- [ ] OTA Supervisor (`android/ota-updater`)
- [ ] System Helper (`android/system-helper`)
- [ ] Shared Android code (`android/common`)
- [ ] Companion (`companion/`)
- [ ] Tooling (`tools/`)
- [ ] Docs only

## Validation

<!-- See CONTRIBUTING.md. Paste the relevant output or say why a step does not apply. -->

- [ ] `python tools/check.py` passes
- [ ] Android 6 emulator suite (`python tools/validate.py emulator`) passes, for dashboard, control API, or start-up changes
- [ ] Companion tests pass (`npm test` in `companion/`), for companion changes
- [ ] Dashboard scripts stay Chromium 44 compatible (no arrow functions, `let`, `const`, or `Object.assign`)

## Hardware evidence

<!-- Required for changes that affect a real device. Delete this section otherwise. -->

| | |
| --- | --- |
| Rear-label FCC ID | |
| Build fingerprint | |
| Mirror Home version (before / after) | |
| Pre-change state | |
| Command or UI path exercised | |
| Observed result | |
| Rollback verified (how) | |

## Security checklist

- [ ] No secrets, tokens, pairing codes, Wi-Fi credentials, ADB keys, keystores, serials, or MAC addresses in code, tests, logs, or screenshots
- [ ] No proprietary APKs, firmware, or partition dumps
- [ ] No new shell, arbitrary file, or unauthenticated network endpoint
- [ ] New or changed endpoints authenticate with revocable bearer credentials and bound their input
- [ ] Fingerprint and APK-hash guards are unchanged or strengthened
- [ ] No bootloader unlock, generic image flashing, or ADB authorization bypass
- [ ] `SECURITY.md` updated if the security model changed

## Release notes

<!-- One line for CHANGELOG.md, or "none". Mirror Home release version codes must increase for OTA. -->
