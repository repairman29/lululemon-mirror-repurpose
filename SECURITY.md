# Security policy

This project is for hardware you own or are explicitly authorized to modify.
It runs on a discontinued Android 6.0.1 device that no longer receives vendor
security updates, so its security rests on the boundaries described here: a
trusted LAN, per-client revocable credentials, and narrow, allowlisted
capabilities.

## Supported versions

Security fixes land on the default branch and in the next tagged release.
Only the latest release of each component is supported:

| Component | Supported |
| --- | --- |
| Mirror Home (latest release) | Yes |
| OTA Supervisor (latest release) | Yes |
| System Helper (latest release) | Yes |
| Companion (`companion/`, default branch) | Yes |
| Older releases | No: update first, then re-test |

Only the exact hardware profile in [Supported devices](docs/supported-devices.md)
is in scope. Reports about the stock lululemon/MIRROR firmware itself, its
cloud services, or later NXP i.MX8 units are out of scope for this project.

## Reporting a vulnerability

**Do not open a public issue, discussion, or pull request for a
vulnerability.**

1. Use GitHub private vulnerability reporting: open the repository's
   **Security** tab and choose **Report a vulnerability**.
2. If that button is not offered, open a public issue titled
   `Security contact request` that contains **no technical details**, and a
   maintainer will arrange a private channel.

Please include:

- the affected component and version (Mirror Home `appVersion` and
  `versionCode` from `GET /api/v1/health` or **Settings**, the companion
  commit, or the OTA Supervisor release),
- the device build fingerprint (`adb shell getprop ro.build.fingerprint`),
- the network position an attacker needs (same LAN, Wi-Fi Direct setup
  network, USB/ADB, physical access),
- reproduction steps or a proof of concept, and
- the impact you observed.

**Redact before sending:** pairing codes, bearer tokens, OTA and
background-video bootstrap capabilities, the companion `secret` and `mcp.key`,
Wi-Fi passphrases, ADB private keys, device serial numbers, and MAC
addresses. A truncated value (first four characters) is enough to correlate
logs.

What to expect:

- acknowledgement within 7 days,
- an initial assessment within 14 days, and
- coordinated disclosure: a fix or mitigation is published before details,
  normally within 90 days of the report. We credit reporters who want credit.

This is a volunteer project; these are goals, not contractual commitments.

### Safe harbor

Good-faith research on hardware you own, following this policy, is welcome.
Do not test against devices, networks, or companion servers you do not own or
have permission to test, do not access other people's data, and do not
degrade other people's service.

## Threat model and LAN security model

Mirror Home is designed for a **trusted home LAN**. It assumes that the
network is not hostile, that the person with physical access to the glass is
its owner, and that the owner's computers holding credentials are not
compromised. Within that model:

- **Pairing is owner-confirmed.** LAN control is denied until a client
  completes pairing with a code shown on the glass. Pairing is closed unless a
  code is on display, and wrong codes lock it for a period that doubles with
  each lockout, so a six-digit code cannot be found by guessing over the
  network.
- **Every client has its own credential.** The Mirror issues an independent
  random token for every named browser or client. Only SHA-256 token hashes
  are persisted, and clients can be revoked independently from the controls.
- **Tokens stay out of URLs.** Bearer tokens never appear in query strings;
  first-run origin handoff uses a URL fragment, which is not transmitted to
  the server and is removed immediately.
- **No cross-origin access.** The device API does not enable CORS; browsers
  load the controls from the Mirror itself.
- **Bounded input.** Request bodies are bounded before parsing, NanoHTTPD
  temporary storage is redirected into the app's private cache, and the
  server does not use NanoHTTPD's general-purpose file handler. Media
  filenames never become filesystem paths: stored objects use validated
  lowercase SHA-256 identifiers.

### Local transport limitations

The stock Android 6 image cannot provide a browser-trusted local TLS identity
without installing a private CA or using an external HTTPS reverse proxy.
Mirror Home therefore serves its direct controls over **authenticated HTTP**
on the trusted LAN. Anyone who can observe that traffic can read a token in
transit.

Do not expose ports `8787`, `8791`, or `46899` on the Mirror, or the
companion's port (`8790` by default), to the public Internet or an untrusted
wireless network. Do not port-forward them; use a VPN to the home network for
remote access. Put the Mirror on a network segment you trust, or a dedicated
IoT VLAN that your control devices can reach. FCast v3 is plaintext and has no
standard sender authentication. The owner-controlled OS plan moves controls
and FCast v4 to TLS-capable current components.

## Companion bearer token hygiene

The optional [companion](companion/README.md) holds three different
credentials. Keep them distinct and private:

| Credential | Where it lives | What it lets a holder do |
| --- | --- | --- |
| `mirror.token` | companion `config.json` | Act as a paired client of the Mirror |
| `secret` | companion `config.json`; entered in the Mirror's controls | Speak to the companion as the Mirror |
| `mcp.key` | companion `config.json`; given to MCP clients | Use the Mirror's tools through MCP |

Model-provider sign-ins live beside the config in `auth.json`.

- **File permissions.** `init` and `pair` write `config.json` with mode `0600`
  inside a `0700` directory, and the companion warns when other accounts can
  read it. Keep it that way; do not copy the file into shared folders, cloud
  sync, containers images, or a repository.
- **Separate keys.** `mcp.key` must differ from `secret`, and the companion
  refuses to start otherwise: a program that only uses the tools must not be
  able to impersonate the Mirror. Give each MCP client deployment only
  `mcp.key`.
- **Rotate after exposure.** If a token may have leaked (pasted in an issue,
  committed, logged, or left on a retired machine):
  - revoke the companion's client in the Mirror's controls and pair again with
    `node src/cli.js pair`;
  - write a new MCP key with `node src/cli.js mcp-key --new` and update its
    clients;
  - regenerate the `secret` (re-run `init` into a fresh config, or replace
    the value) and enter the new one in the Mirror's assistant settings.
- **Never in URLs or logs.** Send credentials only in the `Authorization:
  Bearer` header. Do not paste config files, `auth.json`, or request headers
  into issues, chats, or screenshots.
- **Limit the listener.** The companion listens on `0.0.0.0:8790` by default
  so the Mirror can reach it. On a multi-homed machine, set `listen.host` to
  the LAN address the Mirror uses and firewall the port to the Mirror and your
  MCP clients.
- **Provider keys are yours.** API keys for model providers belong in
  environment variables or `login`, never in `config.json` committed anywhere.

## ADB keys and bootloader safety boundaries

ADB on this device is effectively root-adjacent access to an unpatched
Android 6 system. The project draws hard lines here:

- **ADB private keys are host secrets.** `~/.android/adbkey` authorizes your
  computer to the Mirror. Never commit, share, or copy it between machines,
  and never include it in a bug report. Revoke authorizations you no longer
  use from the device's developer settings where reachable.
- **No authorization bypass.** If the device stays `unauthorized`, do not
  copy ADB keys, enable wireless ADB, factory-reset the unit, or use
  EDL/fastboot as a shortcut. Follow the
  [authorization reference](docs/provisioning.md#initial-adb-authorization-without-a-touchscreen).
- **No wireless ADB in normal operation.** Leave `adb tcpip` disabled. A
  network-reachable ADB daemon on this device is a full compromise for anyone
  on the LAN.
- **The bootloader stays locked.** The IFC6309 LK bootloader is secure and
  locked (`Device unlocked: false`, `get_unlock_ability: 0`). This project does
  not unlock it, does not flash generic MSM8916 images, and does not accept
  contributions that do. See [Recovery](docs/recovery.md#fastboot).
- **EDL is recovery, not installation.** Qualcomm EDL (`05c6:9008`) and the
  force-USB switch are emergency observation and recovery paths. No matching
  public Firehose programmer is known for this device.
- **Fingerprint gates are mandatory.** Tooling refuses privileged artifacts
  when the build fingerprint or source APK hash does not match the configured
  profile. Contributions must not weaken or bypass these guards.

## Privileged helper

The optional helper is intentionally capability-based:

- no general shell endpoint
- no arbitrary file read/write endpoint
- no unauthenticated network listener
- explicit command allowlist
- device fingerprint and source-APK hash guards
- local backup and verified rollback before installation
- transient installation only; restore the factory APK before reboot

## OTA supervisor

The device-owner OTA supervisor exposes no shell and accepts only the exact
Mirror Home package signed by its own release certificate. Upload requests are
HMAC-SHA256 authenticated over method, path, content hash, monotonic counter,
and nonce. Replayed and unauthenticated requests are rejected before request
bodies are parsed.

From 1.3.0 the supervisor has one component that another app can reach: a
service that Mirror Home binds to so that Android does not end the
supervisor when memory runs short. It is guarded by a permission of
protection level `signature`, so only an app signed with the supervisor's
own key can bind, and the connection answers one read-only question, the
supervisor's process and its kernel ranking. It carries no command.

Initial token issuance requires an independent random bootstrap capability whose
SHA-256 hash is injected at build time. Recovery token rotation additionally
requires an ADB-forwarded loopback request. The supervisor preserves a private,
re-validated known-good APK and does not overwrite it while recovering from an
unhealthy installed candidate.

## Background videos

Background-video uploads require a normal revocable bearer credential, are
bounded before parsing, and remain inside app-private storage. A deployment may
inject only the SHA-256 of a random one-time bootstrap capability; the secret
stays in `.secrets`, provisions one revocable client, and is consumed only after
that client authenticates a confirmation. Retries before confirmation return
the same pending credential rather than creating clients or stranding access.
Consumed hashes are retained independently so rolling back an APK cannot reopen
an older bootstrap.

## Secrets

Never commit:

- Wi-Fi SSIDs or passphrases
- ADB private keys
- pairing tokens
- companion `config.json`, `auth.json`, `secret`, or `mcp.key`
- OTA active and bootstrap tokens
- background-video client and bootstrap tokens
- Android release keystores and their passwords
- device certificates or private keys
- device serial numbers or MAC addresses
- proprietary APKs, firmware, or partition dumps

Local configuration belongs in ignored `.env`, `local.properties`,
`keystore.properties`, or `.secrets/` paths. If a secret is committed, treat it
as compromised: rotate it first, then remove it from history.
