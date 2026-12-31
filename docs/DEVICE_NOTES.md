# Device notes (maintainers)

## Firmware reference

This tree is aligned with **stock X6858** firmware layout (vendor_boot v4, dynamic partitions, Transsion partitions in `recovery.fstab`). When importing blobs, modules, or Trustonic registry files, prefer your **device dump**, not another Infinix MT6789 tree.

## FBE and Trustonic

- **Metadata encryption** + **FBE** with pattern unlock in recovery.
- Recovery uses **prebuilt** Trustonic gatekeeper/keymint HALs and an `mcRegistry` overlay from stock.
- `init.tee.rc` preloads match stock mobicore policy; keymint/gatekeeper trustlets are staged under `/data/vendor/mcRegistry` on `on fs`.
- HAL services run in **`u:r:recovery:s0`** with `LD_LIBRARY_PATH` for vendor libs (recovery-local layout). Stock ROM uses dedicated HAL SELinux domains.
- `keystore2` is overridden for recovery paths (`/tmp/misc/keystore`).

Sepolicy: recovery policy is **permissive** with a small private overlay (`sepolicy/private/`). `vold_prepare_subdirs` is **`permissive`** so CE relabeling works without the full enforcing stack (patches `05`/`08` remain disabled).

`PLATFORM_SECURITY_PATCH` / version props in `BoardConfig.mk` are set high so Android 16 KeyMint accepts this recovery environment.

## Flashlight

Camera torch is **intentionally disabled** (`OF_FLASHLIGHT_ENABLE := 0`).

MTK torch requires `flashlight.ko` + `tran_flashlight.ko` from `odm_dlkm`. Loading them via **`modules.load.recovery`** caused an early-boot failure on device (no UI, no fastboot). Bundling without autoload still risks **first-stage `modules.load`** on normal boot paths on some setups.

This device family is a poor fit for a one-line OrangeFox torch enable: sysfs uses `torch_level`, Fox expects `brightness`, and charger-class dependencies must be loaded in order. Related Note 40 Pro trees have reported the same limitation.

**Do not** re-add torch `.ko` files to `modules.load` or `modules.load.recovery` without a tested lazy-load design.

## Patches

OrangeFox sources are patched at `lunch` time via `vendorsetup.sh`. See `docs/PATCHES.md`.

## CI

`.github/workflows/build.yml` is a memory-tuned alternative to `Nightly Build.yml` (lower `-j`, swap). Trigger manually or adjust branch filters for your fork.

## Flashing

Output target: **`vendorbootimage`**. Flash the built **`vendor_boot`** image to the active slot (or both slots for safety). Keep a **stock `vendor_boot` backup** before experimental builds.