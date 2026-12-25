# Osgood-Rupert Box

Standalone bare-metal hardware interlock and offline real-time clock verification toolkit operated by Saiph House LLC.

## Status

Early baseline containing standalone relay cutoff and RTC verification scripts alongside enclosure documentation and wiring notes.

## Structure

* `scripts/` — GPIO Pin 17 relay cutoff listener (`solenoid_splice_listener.py`) and DS3231 RTC drift verifier (`ds3231_rtc_verifier.py`).
* `docs/` — Enclosure and operating documentation.
* `wiring/` — Relay and peripheral wiring references.

## License

All Rights Reserved — Copyright (c) 2026 Saiph House LLC. See `LICENSE` for terms.
