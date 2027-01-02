# OrangeFox device tree — Infinix Note 50 4G (X6858)

Custom recovery device tree for **OrangeFox Recovery 14.1** on the Infinix Note 50 4G (**X6858**, MediaTek MT6789, Android 16, **vendor_boot** header v4, metadata + **FBE**).

<p align="left">
<img width="50%" src="https://fdn2.gsmarena.com/vv/pics/infinix/infinix-note50-1.jpg" alt="Infinix Note 50">
</p>

## Specifications

| | |
|--|--|
| SoC | MediaTek Helio G100 Ultimate (MT6789) |
| RAM / storage | 8 GB / 256 GB UFS |
| Display | 6.78″ 1080×2436 |
| Firmware | 16 `16.2.0.135SP15(OP008PF001AZ)` |
| Fingerprint | `Infinix/X6858-OP/Infinix-X6858:16/BP2A.250605.031.A3/301550011:user/release-keys` |
| Kernel | 6.12.38 |
| Recovery image | `vendor_boot` (64 MiB), ramdisk fragment + prebuilt kernel / DTB |

## Features

Summary of what is verified on hardware vs not tested: **[docs/FEATURES.md](docs/FEATURES.md)**.

Maintainer notes (FBE, Trustonic, flashlight, flashing): **[docs/DEVICE_NOTES.md](docs/DEVICE_NOTES.md)**.

| Feature | Status |
|---------|--------|
| ADB, display, touch, MTP, USB OTG | Working |
| FBE decrypt (pattern) | Working |
| Partition backup / file manager (light test) | Working |
| Flashlight | Working ([details](docs/DEVICE_NOTES.md#flashlight)) |
| FastbootD, ZIP flash, sideload, slot switch | Not tested |
| microSD | N/A (no slot) |

## Build

1. Sync **OrangeFox 14.1** (see [OrangeFox sync](https://gitlab.com/OrangeFox/sync)).

2. Clone this tree:

```bash
git clone https://github.com/RR-pixel/fox_device_infinix_X6858.git -b fox_14.1 ./device/infinix/X6858
```

3. Build (patches apply via `vendorsetup.sh` on `lunch`):

```bash
export ALLOW_MISSING_DEPENDENCIES=true
source build/envsetup.sh
lunch fox_X6858-ap2a-eng
mka adbd vendorbootimage
```

Patchee list: **[docs/PATCHES.md](docs/PATCHES.md)**.

## Flash

Flash `out/target/product/X6858/vendor_boot.img` to **`vendor_boot`** (or `vendor_boot_a` / `vendor_boot_b` on your slot layout). Keep a **stock vendor_boot backup** before testing custom builds.

## Tools

Optional maintainers’ scripts (touch module patch, Trustonic HAL audit, vendor_boot repack): **[tools/README.md](tools/README.md)**.

## License

This device tree is licensed under the **GNU Affero General Public License v3.0** (see [LICENSE](LICENSE)), consistent with the OrangeFox Recovery Project.
