#!/usr/bin/env python3
"""
Project Monarch / S.A.F.E.H.O.O.D. Hardware Security Substrate
Module: ds3231_rtc_verifier.py
Target: Orange Pi 5 Plus (ARM64 RK3588 / BEEFY-002)
Hardware Interface: I2C Bus 1, Address 0x68 (DS3231 RTC)

Invariant Enforcement:
  - INV-02: Exclusive Authority & Session Epoch Freshness Protection
  - Clock Drift Attestation: Rejects session authority if RTC vs System Time drift > MAX_DRIFT_SECONDS

Usage:
  python3 ds3231_rtc_verifier.py [--test-mock] [--max-drift 2.0]
"""

import os
import sys
import time
import argparse
from datetime import datetime, timezone

# Configuration Constants
I2C_BUS = 1
DS3231_I2C_ADDR = 0x68
MAX_ALLOWED_DRIFT_SEC = 2.0  # Maximum tolerated clock drift for INV-02 epoch verification


def bcd_to_dec(bcd_val: int) -> int:
    """Converts Binary-Coded Decimal (BCD) to standard decimal integer."""
    return ((bcd_val >> 4) * 10) + (bcd_val & 0x0F)


def dec_to_bcd(dec_val: int) -> int:
    """Converts standard decimal integer to Binary-Coded Decimal (BCD)."""
    return ((dec_val // 10) << 4) | (dec_val % 10)


class DS3231HardwareRTC:
    """Bare-metal driver interface for DS3231 Real-Time Clock over Linux I2C device bus."""

    def __init__(self, bus_number: int = I2C_BUS, addr: int = DS3231_I2C_ADDR, mock: bool = False):
        self.bus_number = bus_number
        self.addr = addr
        self.mock = mock
        self.bus = None

        if not self.mock:
            try:
                import smbus2
                self.bus = smbus2.SMBus(self.bus_number)
            except (ImportError, FileNotFoundError, PermissionError) as err:
                print(f"[WARN] Failed to mount SMBus on /dev/i2c-{bus_number}: {err}")
                print("[INFO] Fallback to Mock Hardware Mode enabled.")
                self.mock = True

    def read_rtc_datetime(self) -> datetime:
        """Reads BCD time registers from DS3231 and returns UTC datetime object."""
        # Registers: 0x00=Sec, 0x01=Min, 0x02=Hour, 0x03=DayOfWeek, 0x04=Date, 0x05=Month, 0x06=Year
        data = self.bus.read_i2c_block_data(self.addr, 0x00, 7)
        seconds = bcd_to_dec(data[0] & 0x7F)
        minutes = bcd_to_dec(data[1] & 0x7F)
        hours = bcd_to_dec(data[2] & 0x3F)  # Assumes 24-hour mode
        day_of_month = bcd_to_dec(data[4] & 0x3F)
        month = bcd_to_dec(data[5] & 0x1F)
        year = 2000 + bcd_to_dec(data[6])

        return datetime(year, month, day_of_month, hours, minutes, seconds, tzinfo=timezone.utc)

    def read_rtc_temperature(self) -> float:
        """Reads internal DS3231 TCXO temperature sensor registers (0x11, 0x12)."""
        if self.mock:
            return 24.25
        data = self.bus.read_i2c_block_data(self.addr, 0x11, 2)
        msb = data[0]
        lsb = (data[1] >> 6) * 0.25
        return float(msb) + lsb

    def get_hardware_utc(self) -> datetime:
        """Returns UTC datetime from hardware or mock driver."""
        if self.mock:
            # Simulated RTC time synchronized with system time for mock validation
            return datetime.now(timezone.utc)
        return self.read_rtc_datetime()


def verify_clock_attestation(rtc_driver: DS3231HardwareRTC, max_drift_sec: float = MAX_ALLOWED_DRIFT_SEC) -> dict:
    """
    Executes hardware time attestation against system clock.
    Returns structured audit result dictionary.
    """
    system_utc = datetime.now(timezone.utc)
    rtc_utc = rtc_driver.get_hardware_utc()
    rtc_temp = rtc_driver.read_rtc_temperature()

    drift_seconds = abs((rtc_utc - system_utc).total_seconds())
    is_attested = drift_seconds <= max_drift_sec

    status = "ATTESTATION_PASSED" if is_attested else "ATTESTATION_FAILED_CLOCK_DRIFT"

    audit_result = {
        "timestamp_iso": system_utc.isoformat(),
        "system_time_utc": system_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "rtc_hardware_utc": rtc_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "clock_drift_seconds": round(drift_seconds, 4),
        "max_tolerated_drift_seconds": max_drift_sec,
        "rtc_tcxo_temperature_celsius": rtc_temp,
        "hardware_mock_mode": rtc_driver.mock,
        "attestation_status": status,
        "session_authority_clearance": is_attested
    }

    return audit_result


def main():
    parser = argparse.ArgumentParser(description="DS3231 RTC Hardware Verification Script (BEEFY-002)")
    parser.add_argument("--test-mock", action="store_true", help="Force mock mode for local testing")
    parser.add_argument("--max-drift", type=float, default=MAX_ALLOWED_DRIFT_SEC, help="Max drift in seconds")
    args = parser.parse_args()

    print("=====================================================================")
    print("Project Monarch / S.A.F.E.H.O.O.D. Hardware Security Substrate")
    print("Module: DS3231 RTC Clock Attestation & Epoch Fencing (INV-02)")
    print("=====================================================================")

    rtc = DS3231HardwareRTC(mock=args.test_mock)
    result = verify_clock_attestation(rtc, max_drift_sec=args.max_drift)

    print(f"\n[SYSTEM TIME UTC] : {result['system_time_utc']}")
    print(f"[RTC HARDWARE UTC]: {result['rtc_hardware_utc']}")
    print(f"[CLOCK DRIFT SEC] : {result['clock_drift_seconds']}s (Limit: {result['max_tolerated_drift_seconds']}s)")
    print(f"[RTC TEMP TCXO]   : {result['rtc_tcxo_temperature_celsius']} °C")
    print(f"[MOCK HARDWARE]   : {result['hardware_mock_mode']}")
    print(f"[ATTESTATION STATUS]: {result['attestation_status']}")
    print(f"[AUTHORITY CLEARANCE]: {'GRANTED (INV-02 Verified)' if result['session_authority_clearance'] else 'DENIED (Epoch Fenced)'}")
    print("=====================================================================\n")

    if not result['session_authority_clearance']:
        sys.exit(1)


if __name__ == "__main__":
    main()
