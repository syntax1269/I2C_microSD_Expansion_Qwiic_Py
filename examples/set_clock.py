#!/usr/bin/env python
# SPDX-FileCopyrightText: 2026 I2C microSD Expansion contributors
# SPDX-License-Identifier: MIT
#-------------------------------------------------------------------------------
# set_clock.py
#
# Set the module's software RTC date/time at startup so new files get a
# realistic FAT timestamp, then read it back and print a full health report.
# The clock keeps advancing once set; set it once per boot (e.g. from your RTC or NTP).
#-------------------------------------------------------------------------------
import sys

import qwiic_sd_expansion_py


def run_example():
    microSDexp = qwiic_sd_expansion_py.QwiicSDExpansion()  # default address 0x6E
    if not microSDexp.begin():
        print("Module did not answer. Check the wiring and the I2C address.")
        return

    # year, month, day, hour, minute, second -- edit to your local time.
    if not microSDexp.set_clock(2026, 11, 22, 14, 30, 0):
        print("set_clock failed (error %d)" % microSDexp.last_error)
        return

    now = microSDexp.read_clock()
    if now is None:
        print("read_clock failed (error %d)" % microSDexp.last_error)
        return
    print("Current Date/Time: %04d-%02d-%02d %02d:%02d:%02d" % now)

    print(microSDexp.diagnostics())


if __name__ == "__main__":
    try:
        run_example()
    except (KeyboardInterrupt, SystemExit) as exErr:
        print("\nEnding set_clock")
        sys.exit(0)
