
"""
Server_vcgencmds.py
Runs on Raspberry Pi. Queries vcgencmd for several values, packages results
as JSON and sends to a connecting client.

Functions added (4): get_temp(), get_volts_core(), get_clock_arm(), get_throttled()
Each returns a parsed value (float/int/string) suitable for JSON.

Author: Faizan Patel
Student id: 100998579
Date: 29/11/25
"""

import socket
import subprocess
import json
import time
import signal
import sys

HOST = "10.102.13.60"          # listen on all interfaces
PORT = 5000


def run_vcgencmd(cmd_args):
    """Run vcgencmd with given args (list) and return stripped output string.
       Example: cmd_args = ['measure_temp'] -> returns "temp=48.0'C"
    """
    try:
        out = subprocess.check_output(["vcgencmd"] + cmd_args, universal_newlines=True)
        return out.strip()
    except Exception as e:
        return f"ERROR: {e}"

def get_temp():
    """Return CPU temperature in degrees Celsius as float (rounded 1 dp)."""
    s = run_vcgencmd(['measure_temp'])
    # expected "temp=48.0'C"
    try:
        if s.startswith("temp="):
            val = s.split('=')[1].split("'")[0]
            return round(float(val), 1)
    except:
        pass
    return None

def get_volts_core():
    """Return core voltage in volts as float (rounded 1 dp)."""
    s = run_vcgencmd(['measure_volts', 'core'])
    # expected "volt=1.2000V"
    try:
        if "volt=" in s:
            val = s.split('=')[1].replace('V','')
            return round(float(val), 1)
    except:
        pass
    return None

def get_clock_arm():
    """Return ARM clock (CPU) frequency in MHz as float (rounded 1 dp)."""
    s = run_vcgencmd(['measure_clock', 'arm'])
    # expected "frequency(45)=1500000000"
    try:
        if '=' in s:
            val = int(s.split('=')[1])
            # convert to MHz and round 1 decimal
            return round(val / 1_000_000.0, 1)
    except:
        pass
    return None

def get_throttled():
    """Return throttled hex string (e.g. '0x0') and an interpreted status dict."""
    s = run_vcgencmd(['get_throttled'])
    # expected "throttled=0x0" or "throttled=0x50000"
    try:
        if '=' in s:
            hexstr = s.split('=')[1].strip()
            return hexstr
    except:
        pass
    return None

# Server socket

svc_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
svc_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
svc_socket.bind((HOST, PORT))
svc_socket.listen(3)

print(f"vcgencmd server listening on port {PORT}. Press Ctrl+C to stop.")

def shutdown(signum=None, frame=None):
    """Close server cleanly."""
    print("\nShutting down server...")
    try:
        svc_socket.close()
    except:
        pass
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)

# accept a single request, send JSON then close connection
try:
    while True:
        conn, addr = svc_socket.accept()
        print("Got connection from", addr)

        # Query values
        temp_c = get_temp()
        volts_core = get_volts_core()
        cpu_mhz = get_clock_arm()
        throttled = get_throttled()

        # Build JSON object (clear keys and numeric types)
        payload = {
            "temperature_C": temp_c,
            "volts_core_V": volts_core,
            "cpu_MHz": cpu_mhz,
            "throttled": throttled,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }

        # send JSON text
        json_text = json.dumps(payload)
        conn.sendall(json_text.encode('utf-8'))
        conn.close()
        print("Sent JSON:", json_text)

except KeyboardInterrupt:
    shutdown()
except Exception as e:
    print("Server error:", e)
    shutdown()
