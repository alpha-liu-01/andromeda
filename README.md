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
# and, on Droidian's next wlroots 0.17.4, the fixed wlroots (then restart the session):
sudo apt install ./libwlroots12a_*.deb
```

Droidian pins its own archive above 1000, which lets apt replace a newer local package with the archive's older one. Keep this fork's builds with a pin, for example `/etc/apt/preferences.d/50-andromeda`:

```
Package: python3-gbinder andromeda andromedafs andromeda-images andromeda-config-* libwlroots12a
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
| `andromeda-config-stone` | stone's part: its host HALs, Qualcomm's Codec2 service, two properties, and the host's free-memory reserve |
| `libwlroots12a` (optional) | Droidian's wlroots (`next`, 0.17.4) with fixes for Android windows: Android buffers kept alive while phoc still shows them (a crash in Adreno's driver took the session down), video and camera colours, screenshots, 120 Hz. Built from `bbe45e2`; install it only if your phone runs that wlroots |

## Also needed on the Droidian side

- **mobile-power-saver** freezes services with the screen off, and a frozen Andromeda service hangs Android's boot. Keep `andromeda-container.service`, `andromeda-notification-server.service` and `andromeda-statechange-server.service` on `suspend-system-services-blacklist`, and `andromeda-session.service` and `andromeda-gnss.service` on `suspend-user-services-blacklist` (`org.adishatz.Mps`).
- **geoclue:** Droidian's geoclue never switches the GPS off once an app has asked for a precise location, which keeps the phone out of deep sleep (on stone: 21 mA became 64-71 mA). The fix is one line in its hybris source: [droidian/geoclue#4](https://github.com/droidian/geoclue/pull/4).
- **Qualcomm's free-memory reserve:** Qualcomm's post-boot script shrinks the kernel's reserve (`vm.watermark_scale_factor=1`) because stock Android sets `vm.extra_free_kbytes`; under Halium nothing does, and large downloads then starve the compositor of memory. Set the value stock Android uses for your display (stone's package does: 28590 kB).

## Another device

[docs/porting.md](docs/porting.md) explains how to find what a device's vendor offers and write its `andromeda-config-<device>` package.

## Limits

- Only Halium 14 is tested. Lower Halium versions may work (Andromeda reads the vendor's VNDK level, and the image looks up HIDL services on the host); a report is welcome.
- The images are `userdebug` builds signed with the public test keys, like most unofficial LineageOS builds.
- Starting or stopping Android with the screen off takes minutes, because of mobile-power-saver's kernel settings while the screen is off.
- A rare crash of phoc inside Adreno's driver (`libgsl.so`, while destroying an Android buffer's image) is still open: it took the whole session down once after the fixes in 2026.12.17.1, and not again with the same actions.

## Sources

- This repository (branch `stone`): `andromeda`.
- [alpha-liu-01/andromedafs](https://github.com/alpha-liu-01/andromedafs) and [alpha-liu-01/gbinder-python](https://github.com/alpha-liu-01/gbinder-python) (branch `stone`).
- The images and device packages: `andromeda-images-source-*.tar.gz` in each release, with the build script, the patches and the exact revisions of the LineageOS and Waydroid trees.

Licence: GPL-3.0, as FuriLabs' Andromeda and Waydroid.
