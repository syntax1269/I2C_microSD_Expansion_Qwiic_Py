# I²C microSD Expansion — SparkFun Qwiic Python Driver

**SD-card storage for any Python host over just 2 wires (I²C) — as a Qwiic driver.**

The I²C microSD Expansion module gives your host full FAT file storage on a
micro-SD card — create, append, list, and stream files — without running a FAT
stack, SPI driver, or level shifter on your board. The module owns the card;
your code speaks plain I²C.

`qwiic_sd_expansion_py` is the SparkFun **Qwiic Python (Qwiic_Py)** driver for that
module. It follows the Qwiic driver standard: it is a single importable module
named after the device, it declares its `device_name` and
`available_addresses` as class attributes, and it exposes `is_connected()` /
`connected` / `begin()` — so the `qwiic` package can discover it on the bus and
construct it for you, exactly like any other Qwiic board.

The same board also exposes three spare expansion pins (PA5, PB2, PB3) for
digital output and one ADC input, plus a module-side bit-bang engine that
drives a WS2812B strip or plays a timed token script with no host involvement
at all.

## 1. What it does

| You want… | Without the module | With the module |
|---|---|---|
| Write a file | FAT library + SPI + 4+ pins + shifter | `open("log.csv", "w") → write() → close()` |
| Read a file | Same, plus RAM for buffers | `open("data.bin", "r") → read()` |
| List a directory | FAT directory parsing | `list_dir("/")` returns entries |
| Check card info | Mount volume, read CSD | `card_info()` returns capacity + FAT type |
| Long filenames | LFN support adds code size | Works out of the box (259 char paths) |
| Drive a WS2812B strip | LED library + PWM/SPI + extra pins | `show_neopixels(pin, grb, count)` |
| Toggle or pulse a spare pin | One more GPIO + a timer | `set_pin_mode(pin, 0)` / `write_pin(pin, v)` |

One file is open at a time (by design). `close()` waits until the data is
actually committed to the card — no surprises on power-off.

## 2. Qwiic discovery (the point of this package)

Because the driver follows the Qwiic driver contract, the `qwiic` package finds
it at runtime — no hard-coded address, no manual wiring of driver objects:

```python
import qwiic

# Scan the bus and list every known Qwiic driver at each address found
for address, name, driver in qwiic.list_devices():
    print(address, name, driver)
# 110 I2C microSD Expansion QwiicSDExpansion

# Construct the driver object for the connected device
microSDexp = qwiic.create_device("I2C microSD Expansion")   # or (110,) or "QwiicSDExpansion"
microSDexp.begin()

f = microSDexp.open("HELLO.TXT", "w")
f.write(b"HELLO-WORLD")
f.close()
```

`qwiic.list_available_drivers()` (no scan) also reports it, because the class
advertises every address the module can answer at:

```python
>>> qwiic.list_available_drivers([0x6E])
[(110, 'I2C microSD Expansion', 'QwiicSDExpansion')]
```

The class is also reachable directly as `qwiic.QwiicSdExpansionPy` once the package
loader has run (Qwiic_Py derives that name from the module name by
title-casing).

### What makes it discoverable

| Qwiic_Py requirement | This driver |
|---|---|
| Module file named `qwiic_<device>.py` | `qwiic_sd_expansion_py.py` |
| Class named `Qwiic<Device>` | `QwiicSDExpansion` (alias `QwiicSdExpansionPy` for the loader's derived name) |
| `device_name` class attribute | `"I2C microSD Expansion"` |
| `available_addresses` class attribute, default first | `[0x6E, 0x6A, 0x6B, 0x6C, 0x6D, 0x6F]` |
| `__init__(address=None, i2c_driver=None)` | yes — extra args are optional |
| `is_connected()` + `connected` property | yes |
| `begin()` | yes — probes STATUS and scans 0x6A–0x6F if needed |
| Built on `qwiic_i2c` | yes — `qwiic_i2c.getI2CDriver()` |

Discovery is address-based: the module answers at `0x6E` out of the box and can
be re-addressed to `0x6A`–`0x6F`, so all six addresses are advertised and any
configured module is listed.

## 3. Quick start

```python
import qwiic_sd_expansion_py

microSDexp = qwiic_sd_expansion_py.QwiicSDExpansion()       # default address 0x6E
if not microSDexp.begin():
    raise SystemExit("microSD expansion not found")

print(microSDexp.version())                     # e.g. "18.7.6"

f = microSDexp.open("HELLO.TXT", "w")
f.write(b"HELLO-WORLD")
f.close()                                   # returns only once it is on the card

r = microSDexp.open("HELLO.TXT", "r")
print(r.read(32))                           # b'HELLO-WORLD'
r.close()
```

Use `QwiicSDExpansion(address=0x6C)` to bind a re-addressed module, and
`QwiicSDExpansion(i2c_driver=bus)` to reuse a bus driver you already created.

**Module firmware:** the file API needs v18.5.x or newer; the pin and bit-bang
API (`set_pin_mode`, `write_pin`, `bitbang_*`, `show_neopixels`) needs
**v18.5.2**, and sending only the buffered frame bytes (so a cleared workspace
really goes dark) needs **v18.8.0**. From **v18.8.0** the version command also
reports the module's measured clock, so `version()` parses the banner and
`firmware_banner()` / `firmware_clock_hz()` expose the raw lines.

## 4. Install

**With the Qwiic package** (Raspberry Pi / Jetson / Coral / MicroPython /
CircuitPython hosts):

```sh
pip install sparkfun_qwiic_i2c
pip install sparkfun_qwiic_sd_expansion_py      # once published
```

Until the package is published, install from this directory:

```sh
pip install .
```

**So `qwiic.list_devices()` can see it**, the module must be importable from the
same environment as the `qwiic` package. Either install it as above, or drop
`qwiic_sd_expansion_py.py` next to the `qwiic` package (the `qwiic/drivers/` directory
holds the driver submodules in a git checkout).

**No `qwiic` package needed** — the driver works standalone:

```python
import qwiic_sd_expansion_py
microSDexp = qwiic_sd_expansion_py.QwiicSDExpansion()
```

## 5. Wiring

Connect your host to the module with just 4 wires:

| Host | module |
|---|---|
| SDA | SDA |
| SCL | SCL |
| GND | GND |
| 3.3 V or 5 V | Power (one only, never both) |

- **No external level shifter** — the module handles 3.3 V / 5 V logic.
- **Pull-ups:** 3.3k fitted on module (disable via underside trace cut if the
  host supplies its own).
- **Power: 5 V *or* 3.3 V, pick one** — never tie both to the same bus.
- **Expansion pins:** PA5 (also the ADC input), PB2, PB3 — 3.3 V logic; a 5 V
  WS2812B strip needs a level shifter on its DIN.

## 6. API reference

### `QwiicSDExpansion(address=0x6E, i2c_driver=None, scl_hz=400000, poll_ms=10, flow_poll_ms=2)`

Create a module instance. `address` outside the module range falls back to
`0x6E`. `scl_hz` feeds timeout scaling only. `i2c_driver` is a `qwiic_i2c`
driver; when omitted, `qwiic_i2c.getI2CDriver()` is used.

### Qwiic contract

| Member | Description |
|---|---|
| `device_name` | `"I2C microSD Expansion"` |
| `available_addresses` | `[0x6E, 0x6A, 0x6B, 0x6C, 0x6D, 0x6F]` |
| `is_connected()` / `connected` | ACK probe at the bound address |
| `begin()` | Probe STATUS; scans 0x6A–0x6F once if the bound address is silent |
| `set_address(addr)` | Point this object at another module address (no bus traffic) |
| `change_address(addr)` | Re-address the module itself (CMD 0x16); persist with `save_pin_mode()` |

### Configuration / diagnostics

| Member | Description |
|---|---|
| `set_poll_interval(ms)` | STATUS poll pause while waiting (default 10 ms) |
| `set_flow_poll_ms(ms)` / `flow_poll_ms()` | STATUS re-check pause after a write NACK (default 2 ms) |
| `set_read_chunk_bytes(n)` / `read_chunk_bytes()` | Bytes per READ drain (default 256, clamp 1..256) |
| `set_write_chunk_bytes(n)` / `write_chunk_bytes()` | Payload bytes per WRITE (default 32, 128 on CircuitPython, clamp 1..128) |
| `last_error` | Result of the most recent call |
| `sticky_error` | First failure since `clear_error()` |
| `clear_error()` | Reset `last_error` and `sticky_error` to `OK` |
`last_error` is the result of the *most recent* call and may be overwritten by
internal calls (for example, a `list_dir()` drain). Use `sticky_error` for the
first failure since `clear_error()` when you need an error that internal traffic
cannot hide. `version()` returns `""` with `INVALID` when the banner cannot be
parsed in the available data.

| `file_open` | `True` while a file is open |
| `read_status()` | The raw 12-byte `StatusFrame` (rev, state, opDone, error, rxFree, txAvail, result) |
| `version()` | Module firmware string, e.g. `"18.8.22"` (parsed from the v18.8.0+ banner or the legacy short answer) |
| `firmware_banner()` | Full 0x0F answer: clock line, product line, copyright (v18.8.0+) |
| `firmware_clock_hz()` | Measured module clock from the banner, `0` on older firmware |
| `temperature_k()` | Whole kelvin (2-byte LE); `0xFFFF` on error |
| `adc_pa5()` | Raw 12-bit ADC word; `0xFFFF` on error/unavailable |
| `card_info()` | `CardInfo` (mounted, fat type, sectors, free clusters, SCK Hz) |

`card_info().fat_type` is SdFat's `FatType`, not an ordinal: `0` = unmounted,
`12` / `16` / `32` = FAT12/16/32, `64` = exFAT. The `MICROSDEXP_FAT_*` constants
are exported for comparisons.

### Files

| Member | Description |
|---|---|
| `open(path, mode)` | `"r"` / `"w"` / `"a"` → `MicroSDExpFile` (context manager), or `None` |
| `open_read(path)` / `open_write(path)` / `open_append(path)` | Explicit openers |
| `write(data)` | Flow-paced write; returns bytes accepted |
| `read(n)` | Up to `n` bytes (short at EOF) |
| `sync()` | Wait until the written bytes are committed to the card |
| `close()` | Flush + close + wait for commit |

### Directories and paths

| Member | Description |
|---|---|
| `list_dir(path, max_entries=64)` | List of `DirEntry(is_dir, name, size)` |
| `mkdir(path)` / `rmdir(path)` / `remove(path)` | Directory and file operations |
| `exists(path)` | `True` if the path exists |
| `file_size(path)` | Size in bytes, `0` if not found |
| `is_directory(path)` | `True` if the path is a directory |
| `valid_path(path)` | Length-gate a path without touching the bus |

Paths follow the module's FAT semantics: case-insensitive 8.3 comparison, `/`
separator, `DIR/FILE` vs `/DIR` equivalence, trailing `/` ⇒ directory, LFN up
to 259 characters. Overlong or empty paths are rejected before any I²C.

### Expansion pins and NeoPixel

| Member | Description |
|---|---|
| `MICROSDEXP_PIN_PA5` / `_PB2` / `_PB3` | Pin IDs (`5` / `2` / `3`) |
| `set_pin_mode(pin, mode)` | `0` = digital output; RAM only, redundant applies are no-ops |
| `write_pin(pin, value)` | Drive an output pin high/low |
| `save_pin_mode()` | Persist pin modes + I²C address to the module EEPROM (explicit only) |
| `bitbang_set_mode(pin)` | Select the bit-bang data pin |
| `bitbang_buffer(offset, data, length=None)` | Copy bytes into the 256 B workspace (auto-split; `offset + count <= 256`) |
| `bitbang_execute(profile)` | Run `MICROSDEXP_BITBANG_PROFILE_NEOPIXEL` (1) or `_SCRIPT` (2) |
| `bitbang_clear()` | Zero the workspace and its buffered-length mark |
| `show_neopixels(pin, grb, pixel_count=None)` | One-call WS2812B frame latch; ≤ 85 pixels |

### Housekeeping

| Member | Description |
|---|---|
| `set_clock_time(y, mo, d, h, mi, s)` | Set the module clock (CMD 0x0E) |
| `reboot()` | Reboot the module |
| `format(mode=0)` | **Destructive** card format; waits for the full rebuild (up to 300 s) |

## 7. Notes on the Qwiic transport

The module protocol is one command per transaction, mirrored here onto the
`qwiic_i2c` register-style API: `writeCommand()` / `writeBlock()` send the
command plus data with a STOP, and `writeReadBlock()` sends the command and
reads back with a repeated START. Two consequences worth knowing:

- **Write chunk = 32 bytes by default, 128 on CircuitPython.** The `qwiic_i2c`
  Linux backend uses SMBus I2C block writes, which carry at most 32 payload
  bytes per transaction, so 32 is the safe default everywhere else (and
  `bitbang_buffer()` splits frames into 29-byte payloads to leave room for its
  3-byte header). `busio.I2C` has no such ceiling, so on CircuitPython the
  driver starts at the firmware's full 128-byte RX block; `set_write_chunk_bytes()`
  overrides either choice.
- **Writes are ACK-paced, not poll-paced.** Each firmware WRITE transaction
  owns one 128-byte RX block and a STOP publishes it, so a fresh transaction
  always has room. The driver pushes until the module NACKs, then reads STATUS
  to tell "both blocks busy draining to the card" from a card error and waits
  `flow_poll_ms` before retrying. Polling STATUS before every block cost a
  turnaround (~1.3 ms at 1 MHz, about the wire time of a block) and throttled
  writes by roughly a third.
- **Read chunk = 256 bytes.** The firmware stages up to 256 bytes across both
  TX buffers, and one 256-byte drain reaches ~38 KiB/s at 1 MHz (128-byte
  drains reach ~25). A port that caps a single transfer lower falls back to
  32 bytes automatically.
- **Allocation-free streaming on CircuitPython.** qwiic_i2c's CircuitPython
  backend exposes the underlying `busio.I2C` as `_i2cbus`, and its
  `writeBlock()` / `writeReadBlock()` rebuild boxed Python lists per call
  (`bytes([cmd] + value)` and `list(buffer)`). The driver detects that object
  and streams WRITE pushes and repeated-START reads through reusable buffers
  instead, falling back to the portable calls on every other backend. On the
  ESP32-S3 bench this took a 256 KiB write from 33.0 to 44.0 KiB/s (+33%) and
  a read from 32.5 to 38.0 KiB/s (+17%).

Measured on an ESP32-S3 (CircuitPython 11, `busio.I2C`) against firmware
18.8.22 at 1 MHz, after a module reboot: **44.0 KiB/s write, 38.0 KiB/s read**
on files from 128 KiB to 3 MiB, byte-identical round trips (`mism=0`). The
ESP32 console harness reaches 43.1 KB/s write / 30.7 KB/s read on the same
card. The 32-byte-chunk portable fallback still reaches ~20 KiB/s.

Two bench notes: the first file written after a module reset is slow
(~18-22 KiB/s) while the card re-trains, so time the second file onward. If
throughput collapses to ~19 KiB/s in both directions, the module (not the
driver) is in a degraded runtime state; `reboot()` restores full speed, and
`format()` does not clear it.

Status polling, the `opDone`/`result` latches, the 4-second `CLOSE_FLUSH`
barrier, ACK-paced writes and the 6-attempt open retry behave exactly like the
Arduino and CircuitPython libraries; see `../I2C_microSD_Expansion_Lib/docs/protocol.md`
for the wire protocol itself.

## 8. Examples

| Example | Shows |
|---|---|
| `examples/ex1_file_write_read.py` | Qwiic discovery, write, close, read back |
| `examples/ex2_directory_and_card.py` | Directory listing, card info, version |
| `examples/ex3_pins_and_neopixel.py` | Expansion pins, EEPROM save, NeoPixel frame |

## 9. Tests

The suite runs on a desktop — no hardware and no `qwiic_i2c` install needed
(the tests register a stand-in and drive an in-memory module):

```sh
cd I2C_microSD_Expansion_Qwiic_Py
python -m unittest discover -s tests -v
```

Covered: Qwiic metadata and the loader's class-name derivation, `begin()`
address scanning, write/read round-trip, chunk limits, append, directory and
query operations, `card_info`/`version`, pin-mode de-duplication, EEPROM save,
the 85-pixel frame limit, bit-bang workspace writes, the raw `busio.I2C` fast
path (write pushes and repeated-START reads through reusable buffers), and the
no-module path. Run it with `python -m unittest discover -s tests -v`.
---

## Blocking behavior (important)

Most high-level methods are **synchronous**: they poll the module's STATUS
frame in a `delay()` loop until the operation completes or a timeout expires.
They do not sleep the whole time (the I²C bus stays responsive at the protocol
level), but your sketch/application **is blocked** for the duration. Plan for
this with watchdogs, real-time loops, cooperative schedulers and ESP32 tasks.

Timeouts scale up on slow buses (`base × 100000 / I2C_Hz`, floor `base`, 2× below
50 kHz) and are **capped at 120 s** by the host. The ESP32 gateway's `cardinfo`
shows the configured bus clock.

| Method | Typical wait | Worst case |
|---|---|---|
| `begin()` | ~1.5 s | 10 mount attempts × 150 ms + STATUS probes |
| `read_status()` | one I²C transaction | no loop |
| `wait_for_op_complete()` | 15 s | 120 s cap |
| `wait_for_committed()` | 30 s | 120 s cap |
| `open_write()` / `open_read()` | one op wait | up to 6 × (close-flush barrier + op wait + 200 ms) — potentially minutes |
| `open_append()` | none | local state only |
| `write()` | ~0.8 s per 64 B block (flow poll) | 400 attempts × 2 ms per block; append adds one op wait per chunk |
| `read()` | until bytes arrive | 30 s, up to 120 s cap |
| `sync()` | until bytes commit | 30 s, up to 120 s cap |
| `close()` | sync + one op wait | ~45 s typical, up to two capped waits |
| `format()` | destructive, long | base 300 s but capped to 120 s per wait |
| `mkdir/rmdir/remove/exists/is_directory/file_size/version/firmware_banner/card_info/list_dir` | one op wait | 15 s, up to 120 s cap |
| `bitbang_*()` / `show_neopixels()` / `save_pin_mode()` | one I²C transaction | module-side execution is not awaited |
| `diagnostics()` | a few STATUS reads | no wait loops |

Feed any hardware watchdog around `format()` and the open/write/sync/close
group. If you cannot afford to block, use the non-blocking API below (no feature flag needed).

## Checked queries (return semantics)

`exists()` / `file_size()` / `is_directory()` return a value even when the I²C
command fails, so `False` / `0` can mean either "no such file" or "communication
error". Use the checked variants when that distinction matters — they return
`(ok, value)`:

```python
ok, present = microSDexp.exists_checked("A.TXT")
ok, size = microSDexp.file_size_checked("A.TXT")
ok, isdir = microSDexp.is_directory_checked("DIR")
```

`ok` is `False` on I²C/card/path error; inspect `last_error` then. `last_ok` is
a shorthand for `last_error == MicroSDExpError.OK`. The original methods are
unchanged and remain convenient when a failed query can simply mean "no".

## Diagnostics

`diagnostics()` returns a one-page report for troubleshooting:

```python
microSDexp.begin()
print(microSDexp.diagnostics())
```

```text
I2C microSD Expansion
---------------------
Module detected:   yes
Firmware version:  18.8.23
Protocol version:  2
SD card detected:  yes
Filesystem:        FAT32
Capacity:          3810.0 MiB / 3.72 GiB
Free space:        3801.9 MiB / 3.71 GiB
I2C address:       0x6E
I2C speed:         n/a (host bus)
Communication:     OK
```

It is safe to call before `begin()`; unreadable fields show as `n/a`. The call
does not change `last_error`. Bus speed is owned by the Qwiic host driver, so
it is reported as `n/a (host bus)`.

## Non-blocking API

If your application cannot block, the submit/poll API performs no sleeps:

```python
import qwiic_sd_expansion_py
from qwiic_sd_expansion_py import AsyncOp, ASYNC_BUSY, ASYNC_OK

microSDexp = qwiic_sd_expansion_py.QwiicSDExpansion()
microSDexp.begin()

op = AsyncOp()
microSDexp.begin_open_write("ASYNC.TXT", op)
while microSDexp.poll_op(op) == ASYNC_BUSY:
    pass                      # do other work here

sent = 0
while sent < len(data):
    sent += microSDexp.write_now(data[sent:])  # 0 = try again next pass

target = microSDexp.committed_bytes()
while microSDexp.committed_bytes() < target:
    pass

op = AsyncOp()
microSDexp.begin_close(op)
while microSDexp.poll_op(op) == ASYNC_BUSY:
    pass
```

`begin_open_write`, `begin_open_read`, `begin_close`, `begin_format` and
`begin_query` submit a command and return immediately. `poll_op()` performs one
STATUS read (`ASYNC_BUSY`, `ASYNC_OK`, or a module error code). `write_now()`
and `read_now()` move only what fits right now — zero/empty means "try again",
not failure. `committed_bytes()` reports the commit counter. Only one async
operation may be pending at a time.

No compile-time flag is needed (unlike the Arduino port); the blocking methods
remain available and unchanged. See `ex5_nonblocking_write.py`.

## 10. Documentation

Full API documentation is published at https://i2c-microsd-expansion-qwiic-py.readthedocs.io/ and can be built locally with Sphinx from docs/.
