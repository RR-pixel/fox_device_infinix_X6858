# Feature status (X6858)

OrangeFox 14.1 for **Infinix Note 50 4G (X6858)** — MT6789, Android 16, **vendor_boot v4**, metadata encryption + **FBE**.

Status meanings:

| Status | Meaning |
|--------|---------|
| **Working** | Verified on hardware (light testing unless noted) |
| **Limited** | Works with known UX caveats |
| **Not supported** | Disabled in this tree or not applicable |
| **Not tested** | No reported test yet (may include higher-risk flows) |

## Core

| Feature | Status | Notes |
|---------|--------|-------|
| Recovery boot | **Working** | Vendor ramdisk bootstrap, ZSTD |
| Display / touch | **Working** | Stock-derived panel modules + patched `adaptive-ts` (see `tools/README.md`) |
| FBE decrypt (pattern) | **Working** | Trustonic keymint/gatekeeper prebuilts; see `docs/DEVICE_NOTES.md` |
| ADB | **Working** | |
| MTP | **Working** | |
| USB OTG | **Working** | External USB storage readable |
| Partition backup (UI) | **Working** | Light test only |
| File manager / internal storage | **Working** | Filenames normal after CE decrypt |
| Brightness | **Working** | |
| Screen timeout | **Working** | Up to 300 s |
| Time zone | **Working** | e.g. Asia/Jakarta (WIB) via **Settings → Regional** |
| Battery indicator | **Working** | |
| Vibration | **Working** | Subjective strength; no custom vibration patch in this tree |
| UI languages | **Working** | **Settings → Regional** (scroll down) → **Language** |
| Lock screen temperature | **Working** | Reads `thermal_zone0` (often ~35 °C when warm; not a debug stub) |
| Dynamic partitions (mount RO) | **Working** | System/vendor via Fox mount; `build.prop` may live under `system_ext`/`product` on Android 16 |
| Reboot to system | **Working** | |
| Flashlight | **Working** | Overlay `flashlight`/`tran_flashlight` + `mtk_pbm`; UI via `/system/etc/flashlight`. See `docs/DEVICE_NOTES.md#flashlight`. |

## Known limitations (non-blocking)

| Topic | Notes |
|-------|--------|
| **Updating partition details…** | After decrypt, OrangeFox walks **Data** (`/data`) to estimate backup size. Can take ~1 minute on full userdata; not a decrypt failure. Internal Storage is **not** a separate backup target (it duplicated that walk). |
| **Lock screen after timeout** | Shows clock / battery / temperature without re-prompting pattern; swipe-up may need several attempts. |
| **Recovery reboot** | Full reboot clears CE keys in RAM — pattern entry is expected again. |
| **Persist backup size** | Persist is mounted at `/mnt/vendor/persist` for TEE. Listing it as ext4 `/persist` showed **0 MB**. The tree backs it up as raw `persist_image`; needs a new `vendor_boot` flash. Used size of **nvcfg / nvdata / protect1 / protect2** is normal. |

## Not tested / not applicable

| Feature | Status |
|---------|--------|
| FastbootD | Not tested |
| ROM / ZIP flash / OTA | Not tested |
| A/B slot switch (`bootctl`) | Not tested |
| Large restore | Not tested |
| Format data | Not tested |
| Sideload | Not tested |
| MicroSD | **Not applicable** (no slot) |