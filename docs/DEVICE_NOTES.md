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

MTK torch uses `flashlight.ko` + `tran_flashlight.ko` from stock `odm_dlkm`.

**Current design (same idea as touch):**

- Modules live under **`recovery/root/lib/modules/torch/`** (recovery ramdisk overlay only).
- They are **not** copied into `prebuilt/modules/` and **not** listed in `modules.load` or `modules.load.recovery` (avoids first-stage autoload bootloops).
- Stock `flashlight.ko` **`depends:`** `mtk_pbm`, `tc_misc_intf`. The `tc_*` stack is first-stage from `prebuilt/modules` (`modules.load.recovery`); **`mtk_mdpm.ko`**, **`mtk_dynamic_loading_throttling.ko`**, and **`mtk_pbm.ko`** are copied from stock **`vendor_dlkm`** into `prebuilt/modules` and listed in **`modules.load.recovery`** (not the torch `.ko` files).
- `init.recovery.mt6789.rc` runs `insmod` (`flashlight` → `tran_flashlight`) on **`on boot`**, after first-stage modules are up (`sys.boot_completed` is not reliable in recovery).
- **`OF_FL_PATH1`** is `/system/etc/flashlight` (OrangeFox writes `brightness` + reads `max_brightness`). After `insmod`, init symlinks `torch_level` → `/system/etc/flashlight/brightness` (symlinks under sysfs often fail).

Early builds that autoloaded **torch** via `modules.load.recovery` bricked recovery boot before the UI. **Keep `flashlight.ko` / `tran_flashlight.ko` out of vendor ramdisk load lists.**

Verified on hardware: modules load (`lsmod`), sysfs `torch_level`, ADB `echo`, and OrangeFox toolbar toggle.

## Vendor partition backup

Stock mounts persist at **`/mnt/vendor/persist`** (TEE / calibration). OrangeFox `twrp.flags` previously used ext4 **`/persist`**, which cannot remount a busy block device — backup UI showed **0 MB**. Persist is now listed as **`/persist_image`** (`emmc` raw dump of `by-name/persist`), same idea as the X6850 tree.

`nvcfg`, `nvdata`, `protect_f`, and `protect_s` are small ext4 volumes. The backup UI reports **used** space (often well under 1 MB except nvdata), not GPT capacity. Typical used sizes on this device: nvcfg ~0.09 MB, nvdata ~6 MB, protect_f/s ~0.15 MB.

## Patches

OrangeFox sources are patched at `lunch` time via `vendorsetup.sh`. See `docs/PATCHES.md`.

## CI

`.github/workflows/build.yml` is a memory-tuned alternative to `Nightly Build.yml` (lower `-j`, swap). Trigger manually or adjust branch filters for your fork.

## Flashing

Output target: **`vendorbootimage`**. Flash the built **`vendor_boot`** image to the active slot (or both slots for safety). Keep a **stock `vendor_boot` backup** before experimental builds.