# Recovery touch utility (X6858)

`patch_adaptive_ts.py` patches the stock ODM_DLKM `adaptive-ts.ko` for recovery so
boot mode 2 (recovery) is allowed to load the touch stack.

It changes one AArch64 instruction at file offset `0x5dec`:

- `mov w9, #0x304` → `mov w9, #0x300`

The input file must match the audited dump SHA256
(`859e0f7d2ff90177952c9c3d721b1043e34e259429a821dac2fae75ebd0f925f`, size 296544).

Example:

```bash
python3 tools/patch_adaptive_ts.py \
  /path/to/stock/adaptive-ts.ko \
  recovery/root/lib/modules/touch/adaptive-ts.ko
```

Do not substitute a module from another device; vermagic and image layout must match this firmware.

## Torch modules (`recovery/root/lib/modules/torch/`)

Stock `flashlight.ko` and `tran_flashlight.ko` from `odm_dlkm` ship in the recovery overlay (same pattern as touch). They are **not** in `prebuilt/modules` load lists; `init.recovery.mt6789.rc` loads them on `on boot` after first-stage `tc_*` and **`mtk_pbm`** (from `vendor_dlkm` in `prebuilt/modules`, listed in `modules.load.recovery`).

```bash
adb shell ls /lib/modules/torch/
adb shell ls -l /system/etc/flashlight/
adb shell "echo 1 > /sys/devices/virtual/torch/torch/torch_level"
# UI path after init symlink:
adb shell "echo 1 > /system/etc/flashlight/brightness"
```

## Trustonic keymint / gatekeeper (static requirements)

`analyze_trustonic_hal.py` reads the recovery HAL binaries (same method as auditing
`adaptive-ts.ko`: facts from the artifact, not log guessing).

```bash
python3 tools/analyze_trustonic_hal.py \
  --dump-registry /path/to/stock/vendor/app/mcRegistry \
  --ref-registry /path/to/this-tree/recovery/root/vendor/app/mcRegistry
```

It prints:

- **NEEDED** shared libraries (recovery uses stock vendor linker set; compare with ROM `rkp-V1-ndk` layout)
- **Hard-coded** `vendor/app/mcRegistry/*.tlbin` paths (keymint only embeds `0706…4d`)
- **Persist keybox** paths used for attestation (optional for decrypt)
- SHA checks: overlay `0706*` `.tlbin` files must match **your stock firmware** for this model (trustlet IDs differ between SKUs)
- mobicore `-r` list from `init.tee.rc`

Keymint boot chain (MTK `TlcKM`): `mcOpenDevice` → `mcOpenTrustlet(vendor/...0706….tlbin)` →
`mcOpenSession`. Gatekeeper uses `mcOpenSession` only; trustlet `0717…` comes from
`/data/vendor/mcRegistry/` (init copy / ramdisk preseed).

## vendor_boot repack (local size test / flash without full CI)

From a **stock** or **build** `vendor_boot.img`, swap only the recovery ramdisk fragment:

```bash
# Unpack
python3 tools/unpack_vendor_boot.py vendor_boot.img /tmp/vb_out

# (optional) trim overlay under /tmp/vb_out/ramdisk_1_recovery/ …

# Repack recovery directory → ZSTD cpio
python3 tools/repack_recovery_ramdisk.py /tmp/vb_out/ramdisk_1_recovery -o /tmp/recovery.cpio.zst

# Rebuild 64 MiB vendor_boot (keeps platform fragment, DTB, AVB footer from template image)
python3 tools/make_vendor_boot.py vendor_boot.img /tmp/recovery.cpio.zst vendor_boot_new.img
```

`make_vendor_boot.py` already lived in this tree; `repack_recovery_ramdisk.py` is the missing pack step.