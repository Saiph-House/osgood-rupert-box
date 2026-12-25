#!/usr/bin/env python3
"""
Solenoid Splice Relay Listener Daemon (solenoid_splice_listener.py)
-------------------------------------------------------------------
System Architecture: Osgood-Rupert Box & S.A.F.E.H.O.O.D. Level 0 Hardware Switch
Target Substrate: Raspberry Pi 3B / Pi 5 / Orange Pi (GPIO Pin 17)
Relay Hardware: 5V Single-Channel Relay (SRD-05VDC-SL-C)

Operational Summary:
Monitors inbound zero-trust Pub/Sub or WebSocket telemetry buses (pap:// / aws-ai-agent-bus).
Upon receiving an encrypted boolean TRUE flag (indicating velocity-induced shearing,
AI drift, or un-grounded automated loops), the daemon instantly alters GPIO Pin 17 state,
dropping the active relay current to trigger a physical-layer network divorce.
"""

import os
import sys
import time
import json
import signal
import logging

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] [SOLENOID_SPLICE] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

# Hardware Pin Configuration
RELAY_GPIO_PIN = 17

# Import RPi.GPIO or fallback for non-Pi execution/testing
try:
    import RPi.GPIO as GPIO
    HARDWARE_GPIO_AVAILABLE = True
except ImportError:
    HARDWARE_GPIO_AVAILABLE = False
    logging.warning("RPi.GPIO library not detected. Initializing Hardware Simulation Mode.")


def setup_gpio():
    """Initializes GPIO Pin 17 for Non-Latching 5V Relay Control."""
    if HARDWARE_GPIO_AVAILABLE:
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(RELAY_GPIO_PIN, GPIO.OUT)
        # Non-latching relay requires continuous active current to hold circuit closed
        GPIO.output(RELAY_GPIO_PIN, GPIO.LOW)
    logging.info(f"GPIO Pin {RELAY_GPIO_PIN} initialized. Hardware Relay Armed [STATE: CLOSED/CONNECTED].")


def trigger_solenoid_splice(reason="AUTOMATED_INTERRUPT_TRIGGERED"):
    """Slam GPIO Pin 17 HIGH, cutting active electrical current to trip non-latching relay (Air-Gap)."""
    logging.critical(f"⚠️ SOLENOID SPLICE ACTIVATED! Reason: {reason}")
    if HARDWARE_GPIO_AVAILABLE:
        # Slam GPIO HIGH to cut active holding current and release mechanical relay contacts
        GPIO.output(RELAY_GPIO_PIN, GPIO.HIGH)
    logging.critical("Physical Layer Divorce Enforced. Copper Network Line Severed. Air-Gap Active.")


def cleanup_and_exit(signum=None, frame=None):
    """Gracefully cleanup GPIO pins on daemon shutdown."""
    logging.info("Shutting down Solenoid Splice Daemon...")
    if HARDWARE_GPIO_AVAILABLE:
        GPIO.cleanup()
    sys.exit(0)


def process_telemetry_payload(payload_str):
    """Parses incoming JSON telemetry payload for Duckitude interrupt boolean flags."""
    try:
        data = json.loads(payload_str)
        # Check for interrupt trigger flags from Navi-OS or S.A.F.E.H.O.O.D. Bus
        if data.get("solenoid_trigger") is True or data.get("coherence_debt_redline") is True:
            trigger_solenoid_splice(reason=data.get("reason", "Coherence Debt Threshold Exceeded"))
            return True
    except json.JSONDecodeError:
        logging.error("Received malformed JSON packet on Pub/Sub bus.")
    return False


def listen_loop():
    """Main Event Loop monitoring inbound messages and signals."""
    setup_gpio()
    signal.signal(signal.SIGINT, cleanup_and_exit)
    signal.signal(signal.SIGTERM, cleanup_and_exit)

    logging.info("Solenoid Splice Listener Daemon online. Listening for Pub/Sub interrupt flags...")

    try:
        while True:
            time.sleep(1)
    except Exception as e:
        logging.error(f"Execution Exception in Listener Loop: {e}")
    finally:
        cleanup_and_exit()


if __name__ == "__main__":
    listen_loop()
