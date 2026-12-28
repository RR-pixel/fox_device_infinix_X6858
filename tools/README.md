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

Do not use the X6850 reference module or its patch script; vermagic and image layout differ.