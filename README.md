# Andromeda for Droidian

Android apps on a [Droidian](https://droidian.org) phone, each in a window of its own on phosh. This is a fork of [FuriLabs' Andromeda](https://github.com/FuriLabs/andromeda) (their fork of Waydroid) for Droidian and Halium 14 vendors, with Waydroid's Android 16 images (LineageOS 23.2, no Google apps) built to go with it.

It was brought up on the Xiaomi Redmi Note 12 5G (stone, Qualcomm SM6375, Halium 14). The image is generic; what a device lends Android comes from a small package of its own (`andromeda-config-<device>`).

The `stone` branch is this fork's work; `main` follows FuriLabs.

## What works (on stone)

- Apps in their own windows, with their icons in the overview; a per-app switch in Settings → Android shows or hides them in the app grid.
- Notifications, clipboard both ways, sound and microphone through PulseAudio.
- Location through geoclue (phosh asks once for "Andromeda").
- The phone's camera, hardware video decoding (Qualcomm's Codec2 from the host's vendor), the vibrator, the IR emitter, rotation and the compass.
- Standby: Android running adds about 3 mA with the screen off.

## Install

From [the releases](https://github.com/alpha-liu-01/andromeda/releases), on a Droidian phone with a Halium 14 vendor:

```sh
sudo apt install ./python3-gbinder_*.deb ./andromedafs_*.deb ./andromeda-images_*.deb ./andromeda_*_all.deb
# then your device's package, if there is one:
sudo apt install ./andromeda-config-stone_*.deb
```

Droidian pins its own archive above 1000, which lets apt replace a newer local package with the archive's older one. Keep this fork's builds with a pin, for example `/etc/apt/preferences.d/50-andromeda`:

```
Package: python3-gbinder andromeda andromedafs andromeda-images andromeda-config-*
Pin: version *+stone*
Pin-Priority: 1003
```

Then start Android from Settings → Android (or `systemctl --user start andromeda-session`). The first start takes a few minutes.

What the packages are:

| Package | What it is |
|---|---|
| `andromeda` | this fork's tools: container, session, Android apps on phosh, the GNSS bridge |
| `andromedafs` | FuriLabs' shared folder, with hidden files kept from Android (`~/.ssh`, `~/.config`) |
| `python3-gbinder` | 1.3.1 with fixes; Droidian's 1.1.2 lacks what the GNSS bridge needs |
| `andromeda-images` | Android 16 `system.img` and `vendor.img` (about 1 GB) |
| `andromeda-config-stone` | stone's part: its host HALs, Qualcomm's Codec2 service, two properties |

## Also needed on the Droidian side

- **mobile-power-saver** freezes services with the screen off, and a frozen Andromeda service hangs Android's boot. Keep `andromeda-container.service`, `andromeda-notification-server.service` and `andromeda-statechange-server.service` on `suspend-system-services-blacklist`, and `andromeda-session.service` and `andromeda-gnss.service` on `suspend-user-services-blacklist` (`org.adishatz.Mps`).
- **geoclue:** Droidian's geoclue never switches the GPS off once an app has asked for a precise location, which keeps the phone out of deep sleep (on stone: 21 mA became 64-71 mA). The fix is one line in its hybris source (`gclue_hybris_source_stop()` calls the base class's `start()` instead of `stop()`).

## Another device

[docs/porting.md](docs/porting.md) explains how to find what a device's vendor offers and write its `andromeda-config-<device>` package.

## Limits

- Only Halium 14 is tested. Lower Halium versions may work (Andromeda reads the vendor's VNDK level, and the image looks up HIDL services on the host); a report is welcome.
- The images are `userdebug` builds signed with the public test keys, like most unofficial LineageOS builds.
- Starting or stopping Android with the screen off takes minutes, because of mobile-power-saver's kernel settings while the screen is off.

## Sources

- This repository (branch `stone`): `andromeda`.
- [alpha-liu-01/andromedafs](https://github.com/alpha-liu-01/andromedafs) and [alpha-liu-01/gbinder-python](https://github.com/alpha-liu-01/gbinder-python) (branch `stone`).
- The images and device packages: `andromeda-images-source-*.tar.gz` in each release, with the build script, the patches and the exact revisions of the LineageOS and Waydroid trees.

Licence: GPL-3.0, as FuriLabs' Andromeda and Waydroid.
