"""Shared connection and Intel HEX helpers for the ZB Bridge PRO radio."""

import os
from pathlib import Path

import serialx
from aioesphomeapi import APIClient


SIZE = 0x58000
BL_CONFIG = 0x57FD8
PROJECT = "SONOFF.ZBBridge-P"


def connection(host, timeout=1):
    key = os.environ.get("ESPHOME_NOISE_PSK") or None
    address = f"[{host}]" if ":" in host else host
    client = APIClient(host, 6053, noise_psk=key)
    port = serialx.Serial.from_url(
        f"esphome://{address}:6053/?port_name=CC2652P&baudrate=115200",
        baudrate=115200,
        timeout=timeout,
        write_timeout=5,
        noise_psk=key,
    )
    return client, port


async def radio_buttons(client):
    info, entities, _ = await client.device_info_and_list_entities()
    if info.project_name != PROJECT:
        raise RuntimeError(f"Unexpected ESPHome project: {info.project_name!r}")
    keys = {entity.name: entity.key for entity in entities}
    print(f"Bridge: {info.name} ({info.mac_address}), ESPHome {info.esphome_version}")
    return keys["Zigbee Reset"], keys["Zigbee Bootloader"]


def parse_hex(path: Path) -> bytes:
    """Validate checksums and map sparse extended segment or linear addresses."""
    image = bytearray(b"\xff" * SIZE)
    written = bytearray(SIZE)
    base = 0
    for line_number, line in enumerate(path.read_text(encoding="ascii").splitlines(), 1):
        if not (line := line.strip()):
            continue
        if not line.startswith(":"):
            raise ValueError(f"Missing Intel HEX start code at line {line_number}")
        record = bytes.fromhex(line[1:])
        if len(record) < 5 or len(record) != record[0] + 5 or sum(record) & 0xFF:
            raise ValueError(f"Invalid Intel HEX record at line {line_number}")
        offset = int.from_bytes(record[1:3], "big")
        kind = record[3]
        payload = record[4:-1]
        if kind == 0:
            start = base + offset
            end = start + len(payload)
            if end > SIZE or any(written[start:end]):
                raise ValueError(f"Overlapping or out-of-range data at line {line_number}")
            image[start:end] = payload
            written[start:end] = b"\x01" * len(payload)
        elif kind == 1 and not payload and offset == 0:
            return bytes(image)
        elif kind in (2, 4) and len(payload) == 2 and offset == 0:
            base = int.from_bytes(payload, "big") << (4 if kind == 2 else 16)
        else:
            raise ValueError(f"Unsupported or malformed record at line {line_number}")
    raise ValueError("Missing Intel HEX end-of-file record")
