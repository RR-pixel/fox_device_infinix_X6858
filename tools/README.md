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