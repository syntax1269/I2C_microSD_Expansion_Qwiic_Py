#!/usr/bin/env python
"""QuickStart — write a file, read it back. Nothing else.

The Qwiic driver finds its own I2C bus and discovers the module.
"""

import qwiic_sd_expansion_py

microSDexp = qwiic_sd_expansion_py.QwiicSDExpansion()

if not microSDexp.begin():
    raise SystemExit("module not found")

with microSDexp.open("HELLO.TXT", "w") as f:
    f.write(b"Hello from I2C microSD Expansion!\n")

with microSDexp.open("HELLO.TXT", "r") as f:
    print(f.read(64).decode().strip())
