# OrangeFox source patches (X6858)

Applied from `vendorsetup.sh` when you `lunch fox_X6858-*` (workspace root = top of OrangeFox tree).

## Applied automatically

| Patch | Purpose |
|-------|---------|
| `02-patch-health-hal.patch` | Recovery health HAL |
| `04-patch-native-vendor-ramdisk.patch` | Native vendor ramdisk / vendor_boot v4 recovery fragment |
| `06-patch-fbe-auth-token.patch` | FBE auth token path (gatekeeper → keymint) |
| `07-patch-sideload-install-once.patch` | Sideload install flow |
| `09-patch-fastboot-ready.patch` | Fastboot mode readiness |
| `10-patch-fbe-prepare-format.patch` | `vold_prepare_subdirs` / format-data metadata encryption |

`03-patch-vendor-boot-postprocess.patch` is **removed** if still present (superseded by `04`).

## Present but **not** applied (permissive recovery policy)

| Patch | Reason |
|-------|--------|
| `01-patch-vibration.patch` | X6858 uses regulator vibrator sysfs; stock Fox path differs |
| `05-patch-enforcing-recovery.patch` | Enforcing recovery sepolicy — not enabled for current FBE stack |
| `08-patch-enforcing-runtime.patch` | Companion to `05` |
| `11-patch-recovery-module-delete-policy.patch` | Neverallow tweaks for enforcing builds |

## Stage1-only copies

`patches/stage1-boot/` holds variants used during early bring-up; normal builds use the top-level `patches/` list above.

## Failure

If a patch fails to apply, fix the OrangeFox branch revision or refresh the patch. Build must not continue with a half-patched tree.