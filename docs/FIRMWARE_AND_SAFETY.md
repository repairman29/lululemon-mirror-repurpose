# Firmware identification and safety

This page collects, in one place, what an owner needs to know **before the
first device write**: how to tell whether a Mirror is the supported hardware
and firmware, what the project will and will not do about ADB authorization,
the actions that can leave a unit unrecoverable, and answers to common
problems. It summarises and links the authoritative pages; when they differ,
[Getting started](getting-started.md), [Recovery](recovery.md) and
[Supported devices](supported-devices.md) win.

Everything below is drawn from this repository's documentation and tooling.
Where the repository has no evidence for a claim, this page says so rather
than guessing.

## 1. Identify the hardware before connecting ADB

Only one hardware and firmware combination is supported, the
[`ifc6309-mirror-329`](supported-devices.md#ifc6309-mirror-329) profile:

| Property (`getprop`) | Required value |
|---|---|
| `ro.product.name` | `mirror` |
| `ro.product.device` | `msm8916_64` |
| `ro.board.platform` | `msm8916` |
| `ro.build.version.release` | `6.0.1` (API 23) |
| `ro.build.id` | `IFC-6309-2.0-MIR` |
| `ro.build.fingerprint` | `mirror/mirror/msm8916_64:6.0.1/IFC-6309-2.0-MIR/329:user/release-keys` |

These are exactly the six fields `tools/mirrorctl.py status` compares against
[`tools/device-profiles/ifc6309-mirror-329.json`](../tools/device-profiles/ifc6309-mirror-329.json).
The SoC is the Qualcomm APQ8016/MSM8916 with 1 GB RAM and 8 GB eMMC.

What you can and cannot learn **without** authorized ADB:

- **Generation.** The supported unit is the original Qualcomm-based MIRROR.
  Later revisions built on NXP i.MX8 use a different SoC, bootloader, Android
  release and trust chain, and are **not supported** in any form.
- **A chassis label, USB VID/PID, or a stock network service is not proof of
  compatibility.** The repository says this explicitly in
  [Provisioning](provisioning.md#initial-adb-authorization-without-a-touchscreen)
  and [Supported devices](supported-devices.md). Nothing visible from the
  outside substitutes for the fingerprint check.
- **Whether ADB is exposed at all.** With a data-capable cable and only the
  Mirror attached, `adb devices -l` lists the unit as `device`,
  `unauthorized` or `offline`, or not at all. Listing devices does not write
  anything to the Mirror.

So the first identification step that can actually confirm support is a
read-only property query **after** authorization:

```powershell
adb devices -l
adb shell getprop ro.build.fingerprint
.\tools\mirror.ps1 status
```

On Linux or macOS, `tools/mirror.sh status` runs the same Python CLI.
`status` refuses a mismatch. If any field differs, **stop**: no other profile
exists, and editing the profile to make a device pass defeats the check that
protects the unit (see [Never do this](#3-never-do-this)).

## 2. ADB authorization and stock software versions

What the repository establishes:

- The project **only works on a unit that already exposes an ADB USB
  interface**. It does not enable USB debugging on a stock device that does not
  expose it, does not install ADB keys, and does not bypass Android's RSA
  authorization prompt ([Getting started, stage 2](getting-started.md#2-authorize-usb-without-bypassing-the-prompt)).
- If the unit shows `unauthorized` and has no usable touchscreen, the
  supported way to answer the on-glass RSA dialog is scrcpy's USB OTG keyboard
  mode (`scrcpy --otg --keyboard=aoa --mouse=disabled`), driven while watching
  the physical display. The full procedure, including the warning that
  `adb kill-server` drops every ADB session on the computer, is in
  [Provisioning](provisioning.md#initial-adb-authorization-without-a-touchscreen).
- Support is decided by the **Android build fingerprint** above, not by the
  version of any stock Mirror application.

### The "≤ 1.16.0 versus 1.20.0+" claim

You may see a claim that units running stock Mirror software at or below
version 1.16.0 still accept ADB authorization, while 1.20.0 and later do
not. **Nothing in this repository records, tests, or relies on that
boundary.** No document, profile, or tool here reads a stock application
version or treats one as a gate, and the project's own device was qualified
only by the build fingerprint and factory APK hashes. Treat the claim as
unverified:

- Do not update, downgrade, or reset a unit's stock software in the hope of
  landing on the "right" side of it. Neither direction is documented here as
  safe or as recoverable.
- What matters for this project is observable directly: whether
  `adb devices -l` lists the unit, whether the on-glass RSA dialog appears and
  can be approved, and whether `status` then passes. If ADB is not exposed or
  cannot be authorized by the documented path, the unit is out of scope for
  this project.

If you have reproducible evidence for a version boundary (stock version,
fingerprint, and `adb devices -l` state, with serials removed), it belongs in
an issue so the documentation can be corrected; do not commit device output
containing identifiers.

## 3. Never do this

Every item below is a rule stated in this repository's documentation or
enforced by its tooling. Each links to its source.

**Authorization and identification**

- [ ] Never factory-reset the unit, copy ADB keys, enable wireless ADB, or
  enter EDL/fastboot to get around ADB authorization.
  ([Getting started](getting-started.md#2-authorize-usb-without-bypassing-the-prompt),
  [Provisioning](provisioning.md#initial-adb-authorization-without-a-touchscreen))
- [ ] Never send a fixed key sequence blindly through scrcpy OTG, and never
  type approval keys while the RSA dialog is not visible.
  ([Provisioning](provisioning.md#initial-adb-authorization-without-a-touchscreen))
- [ ] Never edit the device profile, or weaken the fingerprint/hash checks, to
  make an unknown or mismatched device pass.
  ([Getting started](getting-started.md#3-verify-firmware-and-back-up-factory-apks),
  [Supported devices](supported-devices.md))
- [ ] Never assume a later NXP i.MX8 MIRROR is compatible.
  ([Supported devices](supported-devices.md))

**Factory software**

- [ ] Never write to the device before `backup` has succeeded and you have
  privately copied the three hash-verified factory APKs off the computer.
  These are APK backups, **not** firmware, partition, or user-data backups.
  ([Getting started](getting-started.md#3-verify-firmware-and-back-up-factory-apks))
- [ ] Never remove or disable `com.mirror.launcher`, the stock launcher. It is
  the recovery path when Mirror Home fails.
  ([Recovery](recovery.md#stock-launcher))
- [ ] Never clear Mirror Home's data as a substitute for resetting the
  preferred HOME activity. ([Recovery](recovery.md#stock-launcher))

**The optional System Helper**

- [ ] **Never reboot while the helper update is installed.** Before any
  reboot, `adb shell pm path co.mirror.datacap` must print exactly
  `package:/system/app/co.mirror.datacap/co.mirror.datacap.apk`. A path under
  `/data/app`, or no path, means do not reboot.
  ([Recovery](recovery.md#helper-restoration-before-reboot))
- [ ] Never treat an APK restored under `/data/app` as factory restoration,
  and never blindly reinstall or reboot when removal leaves the package
  unavailable. ([Recovery](recovery.md#helper-restoration-before-reboot))
- [ ] Never use the helper off the verified profile, without the stage 3
  backups, or without continuous USB and power access.
  ([Getting started](getting-started.md#optional-transient-helper))

The project observed what a premature reboot does: boot-time `dex2oat`
repeatedly failed on the helper's compatibility wrapper. ADB came back in that
case, but the recovery guide warns not to assume it always will.

**Signing and updates**

- [ ] Never uninstall Mirror Home, clear its data, generate a replacement key,
  or force a downgrade to get around a signing-certificate mismatch. That
  removes pairings, settings, and media.
  ([Getting started](getting-started.md#published-apks-and-signing-compatibility))
- [ ] Never switch a deployed installation between debug and release keys, and
  never overwrite an existing release key or `keystore.properties`.
  ([Getting started](getting-started.md#4-sign-and-install-mirror-home))
- [ ] Never retry an install whose state the tool reported as unknown on the
  assumption that rollback succeeded; inspect the device first.
  ([Recovery](recovery.md#mirror-home-update-rollback))
- [ ] Never remove accounts or users, reset the device, or alter setup flags to
  force OTA device-owner enrollment.
  ([Getting started](getting-started.md#8-optional-lan-ota-enrollment))

**Bootloader and low-level modes**

- [ ] Never flash generic MSM8916 images. The IFC6309 LK bootloader is secure
  and locked (`Device unlocked: false`, `get_unlock_ability: 0`).
  ([Recovery](recovery.md#fastboot))
- [ ] Never use Qualcomm EDL (USB `05c6:9008`) or the force-USB switch as an
  installation method. No matching public Firehose programmer is known for this
  unit's OEM key, and EDL stays active until main power is removed.
  ([Recovery](recovery.md#edlqfil))
- [ ] Never write to any eMMC partition. Even the
  [OS replacement](os-replacement.md#phase-0-preserve-recovery) research plan
  requires every partition to be read and hashed through a read-only path, and
  a restore rehearsed, before its first write. The project's own lk2nd test
  used only the non-writing `fastboot boot`, which the bootloader rejected as
  not signed.

**Network exposure**

- [ ] Never expose ADB over the network, and never router-forward ports
  `8787`, `8791`, or ADB. ([Getting started](getting-started.md#7-verify-the-appliance-across-reboot),
  [Provisioning](provisioning.md#lan-and-discovery))
- [ ] Never commit serials, unredacted command output, credentials, backups,
  pairing codes, or the credential-bearing Wi-Fi handoff URL.
  ([Getting started](getting-started.md#completion-and-ongoing-use),
  [Provisioning](provisioning.md#browser-wi-fi-configuration))

## 4. Troubleshooting FAQ

**`adb devices -l` shows nothing, or `offline`.**
Check the cable carries data, that only the intended device is attached, and
the USB driver. Resolve this before going further; the project has no
workaround for a unit that does not expose ADB.
See [Provisioning](provisioning.md#initial-adb-authorization-without-a-touchscreen).

**It says `unauthorized` and I cannot touch the screen.**
Use scrcpy OTG keyboard mode to answer the dialog you can see on the glass.
If scrcpy cannot open the device on Windows, an ADB daemon may be holding it:
finish other ADB work, then `adb kill-server`. If the dialog disappears when
ADB stops, close OTG and re-establish the prompt.
See [Getting started, stage 2](getting-started.md#2-authorize-usb-without-bypassing-the-prompt).

**`status` reports a mismatch.**
The unit is not the supported firmware. Stop. Do not edit the profile.
Report the mismatched field names (not the serial) if you believe the profile
is wrong.

**`backup` fails a hash check.**
Stop: the factory APKs differ from the qualified device's. Do not continue to
installation. See [Getting started, stage 3](getting-started.md#3-verify-firmware-and-back-up-factory-apks).

**Install fails with a signing-certificate mismatch.**
Build with the key the installed copy was signed with. Do not uninstall to
evade the mismatch. See
[signing compatibility](getting-started.md#published-apks-and-signing-compatibility).

**Mirror Home installed but stock HOME still appears after reboot.**
Installing and launching do not set the preferred HOME. Use stage 6 of
[Getting started](getting-started.md#6-select-persistent-home), and never
disable the stock launcher to force it.

**Mirror Home crashes or shows a blank screen.**
Force-stop it and open the stock launcher explicitly:
`adb shell am force-stop dev.mirror.repurpose`, then
`adb shell am start -n com.mirror.launcher/.SplashActivity`. Roll back with
`.\tools\mirror.ps1 rollback-home`. See [Recovery](recovery.md#stock-launcher).

**The helper is installed and something failed.**
Do not reboot. Run `.\tools\mirror.ps1 restore-helper` and check the
factory package path. If the tool cannot finish, use the manual
`pm uninstall -k co.mirror.datacap` fallback in
[Recovery](recovery.md#helper-restoration-before-reboot).

**The Mirror lost Wi-Fi.**
Pairings and settings are intact. Give it about fifteen minutes to rejoin,
save the journal before power-cycling, then reach the installed Home over a
USB forward. See [Recovery](recovery.md#wi-fi-and-pairing-recovery).

**An OTA update went wrong.**
An unhealthy candidate rolls back automatically after the 60-second health
deadline; `.\tools\ota.ps1 status` and `.\tools\ota.ps1 rollback` work without
ADB. See [Recovery](recovery.md#ota-recovery).

**The unit reached EDL (`05c6:9008`).**
Remove main power to leave EDL. It is an observation and emergency path, not a
way to install anything. See [Recovery](recovery.md#edlqfil).

**Can I get Android 7 or Linux on it?**
Not today. Both bootloader entry points enforce the OEM trust chain, and the
official BSP is not publicly available. The research plan is in
[OS replacement](os-replacement.md).
