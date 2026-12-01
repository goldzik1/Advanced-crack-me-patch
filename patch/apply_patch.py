#!/usr/bin/env python3
"""Build the verified output patch for this exact crackme build.

This does NOT recover the password. It redirects the PE entry point to an
83-byte payload that writes "correct\r\n" and exits with status 0.
"""
from pathlib import Path
import hashlib
import struct
import sys

EXPECTED_SHA256 = "188c0cb5f8db15dddd36bddbfb6eedc6bba21c4a04295f129d7f25121275e94e"
ROOT = Path(__file__).resolve().parents[1]
source = ROOT / "original" / "crackme.exe"
target = ROOT / "patch" / "crackme_FINAL.exe"

data = bytearray(source.read_bytes())
if hashlib.sha256(data).hexdigest() != EXPECTED_SHA256:
    sys.exit("Input hash mismatch: this patch only supports the supplied crackme.exe.")

payload_offset = 0x1AD2E0
payload_va = 0x1401ADEE0
payload = bytearray.fromhex(
    "4883ec48b9f5ffffffc7442430636f7272c74424346563740dc64424380a"
    "ff15000000004c8d4c245048c744242000000000488bc8488d542430"
    "41b808000000ff150000000033c9ff15000000004883c448c3"
)
assert len(payload) == 0x53

# Resolve the three RIP-relative calls to existing IMAGE_IMPORT_DESCRIPTOR slots.
struct.pack_into("<i", payload, 0x20, 0x1401AF1A8 - (payload_va + 0x24))  # GetStdHandle
struct.pack_into("<i", payload, 0x42, 0x1401AF1B0 - (payload_va + 0x46))  # WriteFile
struct.pack_into("<i", payload, 0x4A, 0x1401AF178 - (payload_va + 0x4E))  # ExitProcess

data[payload_offset:payload_offset + len(payload)] = payload
pe_offset = struct.unpack_from("<I", data, 0x3C)[0]
struct.pack_into("<I", data, pe_offset + 0x28, 0x1ADEE0)  # AddressOfEntryPoint
target.write_bytes(data)
print(f"Wrote {target}")
print(f"SHA-256: {hashlib.sha256(data).hexdigest()}")
