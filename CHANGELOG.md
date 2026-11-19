# Changelog

All notable changes to the SparkFun Qwiic (Qwiic_Py) driver for the I²C microSD
Expansion. Follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.7] - 2026-11-19

### Added

- **Checked query variants**: `exists_checked`, `file_size_checked` and
  `is_directory_checked` return `(ok, value)` so "not found" is distinct from
  a failed I²C transaction. Added `last_ok` shorthand. Original methods
  unchanged.

## [1.0.6] - 2026-11-19

### Added

- **Non-blocking submit/poll API**: `begin_open_write`, `begin_open_read`,
  `begin_close`, `begin_format`, `begin_query`, `poll_op`, `write_now`,
  `read_now`, `committed_bytes`, plus the `AsyncOp` token and `ASYNC_*` result
  constants. No sleeps; one STATUS read per poll; only one pending operation.
  No feature flag needed; the blocking API is unchanged.
- Example `ex5_nonblocking_write.py` and updated README/RTD documentation.

## [1.0.5] - 2026-11-19

### Changed

- Documented blocking behavior and worst-case timeouts for every high-level
  method in README and RTD docs. The Python ports remain synchronous; use a
  worker thread/task if your application cannot block.

## [1.0.4] - 2026-11-19

### Added

- **`diagnostics()`** returns a one-page health report (module, firmware and
  protocol version, card/filesystem, capacity and free space, I²C address,
  communication verdict) for customer troubleshooting. Safe before `begin()`
  (`n/a` for unreadable fields) and leaves `last_error` unchanged. Uses the
  module's real `free_clusters` value.
- `examples/ex4_diagnostics.py` and an API entry for the new method.

## [1.0.3] - 2026-11-19

### Added

- **Sticky error API.** `sticky_error` reports the first failure since
  `clear_error()`; `last_error` keeps its per-call semantics. Internal calls can
  no longer hide a real fault from a caller that checks the sticky value.
- **Version parse signal.** `version()` now sets `INVALID` when no dotted token
  can be parsed from the answered banner.

## [1.0.2] - 2026-11-18

### Fixed

- **Consistent sensor error sentinel.** `temperature_k()` and `adc_pa5()` now
  both return `0xFFFF` on any failure (bus error or short read), matching the
  Arduino and CircuitPython ports. `temperature_k()` previously returned `0`.

## [1.0.1] - 2026-11-18

Hardware-verified against an ESP32-S3 (CircuitPython 11) and the module running
firmware 18.8.22 on a 7.8 GB FAT32 card.

### Fixed

- **`version()` against firmware >= 18.8.0.** CMD 0x0F now answers with a
  112-byte banner whose first line is the measured clock, so the old 17-byte
  read returned `"Clock: 20000000 H"` instead of the version. The driver reads
  the whole banner and returns the version token, and the new
  `firmware_banner()` / `firmware_clock_hz()` expose the full text.
  The legacy short answer (<= v18.7.x) is still accepted.
- **`__version__` exposed** (`"1.0.1"`) to match `setup.py` and the other ports.
- **`format()` timing.** A real FAT rebuild takes tens of seconds (51.75 s
  measured on a 7.8 GB card) but the driver used the 15 s operation timeout, so
  `format()` reported a timeout while the format was still running. It now
  waits on its own 300 s budget.
- **False op completion after a module reset.** `wait_for_op_complete()` treated
  any change of the 8-bit `opDone` sequence number as completion, so a module
  that reset mid-operation (opDone -> 0) looked "done" and `format()` could
  return `True` on an untouched card. Completion now also requires a completion
  state (`TX_READY`, `COMPLETE` or `ERROR`).
- **`bitbang_buffer()` workspace bounds.** Requests that crossed the end of the
  256-byte workspace were passed to the module, whose NAK was not reliably
  detected (`bitbang_buffer(256, 1)` returned `True`). `offset + count <= 256`
  is now enforced locally; out-of-range requests return `False` with
  `MicroSDExpError.INVALID`.

### Changed

- **CircuitPython starts at the full 128-byte WRITE chunk.** The firmware
  publishes one 128 B RX block per WRITE transaction, but the driver always
  pushed 32 B. With a 2 ms `flow_poll_ms` wait whenever both RX blocks were
  busy, that capped a 1 MHz link near 10 KiB/s (measured: 524288 B in 49.2 s)
  against ~33 KB/s for the ESP32 console harness. The default is now selected
  per interpreter: 128 on CircuitPython (`busio.I2C` has no SMBus ceiling), 32
  on the SMBus-limited backends.
- **ACK-paced writes.** A STATUS turnaround costs ~1.3 ms at 1 MHz, about the
  wire time of a 128-byte RX block, so polling before every push throttled
  writes. The driver now pushes until the module NACKs (each transaction owns
  one RX block, so a fresh push always fits), then reads STATUS to separate
  "both blocks busy" from a card error and waits `flow_poll_ms` before
  retrying. `set_flow_poll_ms()` / `flow_poll_ms()` expose that pause.
- **Read chunk = 256 bytes.** The firmware stages up to 256 bytes across both
  TX buffers, and one 256-byte drain reaches ~32 KiB/s at 1 MHz versus ~25 for
  128-byte drains. Smaller ports fall back to 32 bytes automatically.
- **Allocation-free streaming on CircuitPython (via the raw `busio.I2C` bus).**
  The qwiic_i2c CircuitPython backend exposes the underlying
  `busio.I2C` object as `_i2cbus`; its `writeBlock()` / `writeReadBlock()` rebuild
  boxed Python lists on every call, which measured ~1 ms of CPU per 128 B WRITE
  push and ~6.6 ms of STATUS overhead per 256 B READ drain. The driver now detects
  that object and streams WRITE pushes and repeated-START reads through reusable
  buffers, falling back to the portable calls elsewhere. Hardware (ESP32-S3,
  firmware 18.8.22, 1 MHz, clean module): writes rise from **33.0 to 44.0 KiB/s**
  (+33%) and reads from **32.5 to 38.0 KiB/s** (+17%) on files up to 3 MiB.
- `card_info().fat_type` is documented and tested as SdFat's `FatType`
  (0/12/16/32/64, e.g. `32` for FAT32) rather than an ordinal 1-3. The
  `MICROSDEXP_FAT_*` constants are exported.
- The desktop mock now mirrors the firmware: the banner answer, `ST_COMPLETE`
  after a completed op, a NAK for an overflowing workspace write, and a reboot
  that clears `opDone`. It also exposes a `raw=True` fake `busio.I2C` so the raw
  fast path is covered by the desktop suite.

## [1.0.0] - 2026-11-17

### Added

- **`qwiic_sd_expansion_py` driver package for Qwiic_Py.** `QwiicSDExpansion` implements
  the Qwiic driver contract — `device_name` (`"I2C microSD Expansion"`),
  `available_addresses` (`0x6E` default plus the runtime range `0x6A`-`0x6F`),
  `is_connected()` / `connected`, `begin()` — so `qwiic.list_devices()`,
  `qwiic.list_available_drivers()` and `qwiic.create_device()` discover and
  construct it like any other Qwiic board. `QwiicSdExpansionPy` is exported as the
  alias that Qwiic_Py's name derivation looks for.
- Full API parity with the Arduino host library (`v0.1.29`) and the
  CircuitPython port: async file core (`open_read`/`open_write`/`open_append`,
  `write`, `read`, `sync`, `close`, `open`), directory and query operations
  (`mkdir`, `rmdir`, `remove`, `exists`, `file_size`, `is_directory`,
  `list_dir`), `card_info`, `version`, `temperature_k`, `adc_pa5`, the
  expansion-pin API (`set_pin_mode`, `write_pin`, `save_pin_mode`) and the
  bit-bang engine (`bitbang_set_mode`, `bitbang_buffer`, `bitbang_execute`,
  `bitbang_clear`, `show_neopixels`), plus `set_clock_time`, `reboot` and
  `format`.
- Qwiic discovery extras: `set_address()` re-binds the object without bus
  traffic, `change_address()` re-addresses the module (CMD `0x16`).
- Transport tuned for the `qwiic_i2c` backends: 32-byte default WRITE chunk
  (the SMBus I2C-block ceiling), 128-byte READ drains with an automatic 32-byte
  fall-back, both adjustable at runtime.
- `tests/` desktop suite (15 tests) with an in-memory `qwiic_i2c`-shaped driver
  and module emulation — no hardware and no `qwiic_i2c` install required.
- Examples for files, directories/card info and pins/NeoPixel.
