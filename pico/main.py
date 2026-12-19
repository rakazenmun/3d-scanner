# MicroPython firmware for Raspberry Pi Pico 2W + A4988 stepper driver.
# Copy this file to the Pico as main.py (e.g., via Thonny or mpremote).
# Default wiring:
#   STEP -> GP15
#   DIR  -> GP14
#   EN   -> GP13 (active LOW)
import sys
import time
from machine import Pin

STEP_PIN = Pin(15, Pin.OUT)
DIR_PIN = Pin(14, Pin.OUT)
EN_PIN = Pin(13, Pin.OUT)

EN_PIN.value(0)
DIR_PIN.value(1)

def do_steps(count, delay_us=1500):
    if count < 0:
        DIR_PIN.value(0)
        count = -count
    else:
        DIR_PIN.value(1)

    for _ in range(count):
        STEP_PIN.value(1)
        time.sleep_us(delay_us)
        STEP_PIN.value(0)
        time.sleep_us(delay_us)

for line in sys.stdin:
    cmd = line.strip().split()
    if not cmd:
        continue
    if cmd[0] == "STEP" and len(cmd) == 2:
        try:
            n = int(cmd[1])
            do_steps(n)
            print("OK")
        except Exception as e:
            print(f"ERR {e}")
    elif cmd[0] == "PING":
        print("OK")
    else:
        print("ERR unknown command")
