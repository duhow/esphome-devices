#!/usr/bin/env python3
"""Back up, flash, and verify a Sonoff ZB Bridge PRO radio."""
import argparse
import asyncio
import hashlib
import os
import time
import zlib
from pathlib import Path

from cc2538_bsl import cc2538_bsl as bsl

from flash_radio import BL_CONFIG, SIZE, connection, parse_hex, radio_buttons

EXPECTED_SHA256 = "323a024435d5c56eb24f197c0b175265a1211ee717ed6b28692b6c69f399815d"


def read_flash(cmd, device, backup):
    output = bytearray()
    for addr in range(0, SIZE, 128):
        body = b"\x2a" + addr.to_bytes(4, "big") + b"\x01\x20"
        cmd._write(bytes((len(body) + 2, sum(body) & 0xFF)) + body)
        if not cmd._wait_for_ack("Memory read"):
            raise RuntimeError(f"Memory read rejected at {addr:#x}")
        chunk = cmd.receivePacket()
        if len(chunk) != 128:
            raise RuntimeError(f"Short backup read at {addr:#x}")
        output.extend(chunk)
        if (addr + 128) % 65536 == 0:
            print(f"Backed up {addr + 128} bytes")
    crc = zlib.crc32(output)
    if crc != device.crc(0, SIZE):
        raise RuntimeError("Backup CRC mismatch; refusing to erase")
    if backup.exists():
        if backup.read_bytes() != output:
            raise RuntimeError("Existing backup differs; refusing to overwrite it")
    else:
        fd = os.open(backup, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as target:
            target.write(output)
            target.flush()
            os.fsync(target.fileno())
    print(f"Backup verified: {backup}, CRC32 {crc:08x}, BL_CONFIG {output[BL_CONFIG:BL_CONFIG+4].hex()}")


def identify(port):
    cmd = bsl.CommandInterface()
    cmd.sp = port
    cmd._read = lambda size: bytearray(
        port.read(size) if size == 1 else port.readexactly(size)
    )
    cmd._write(b"\x55" * 4)
    if not cmd._wait_for_ack("Autobaud"):
        raise RuntimeError("No BSL ACK; nothing erased")
    chip_id = cmd.cmdGetChipId()
    device = bsl.CC26xx(cmd)
    if device.size != SIZE or device.bootloader_address != BL_CONFIG:
        raise RuntimeError(f"Unexpected radio flash layout; chip ID {chip_id:#x}")
    print(f"Radio chip ID {chip_id:#06x}; flash layout confirmed")
    return cmd, device


def read_version(port):
    port.write(bytes.fromhex("fe00210223"))
    data = bytearray()
    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        data.extend(port.read(128))
    for i in range(len(data) - 4):
        if data[i] != 0xFE or data[i+2:i+4] != b"\x61\x02":
            continue
        frame = data[i:i+data[i+1]+5]
        if len(frame) != data[i+1]+5:
            continue
        checksum = 0
        for byte in frame[1:]:
            checksum ^= byte
        payload = frame[4:-1]
        if not checksum and len(payload) >= 9:
            return int.from_bytes(payload[5:9], "little")
    raise RuntimeError(f"No valid ZNP SYS_VERSION response: {data.hex()}")


async def main(host, firmware, backup):
    image = parse_hex(firmware)
    if hashlib.sha256(image).hexdigest() != EXPECTED_SHA256:
        raise RuntimeError("Expected the board-specific SonoffZBPro_coord_20220219.hex")
    bsl.QUIET = 0
    client, port = connection(host)
    await client.connect(login=False)
    try:
        reset, bootloader = await radio_buttons(client)
        await asyncio.to_thread(port.open)
        safe_to_reset = True
        try:
            client.button_command(bootloader)
            await asyncio.sleep(0.5)
            await asyncio.to_thread(port.read, 64)
            cmd, device = await asyncio.to_thread(identify, port)
            if device.image_disables_bootloader(image, 0):
                raise RuntimeError("Image would disable the bootloader")
            await asyncio.to_thread(read_flash, cmd, device, backup)
            safe_to_reset = False
            print("Erasing radio flash")
            if not await asyncio.to_thread(device.erase):
                raise RuntimeError("Mass erase failed")
            print("Writing coordinator image")
            if not await asyncio.to_thread(cmd.writeMemory, 0, image):
                raise RuntimeError("Flash write failed")
            crc = zlib.crc32(image)
            if crc != await asyncio.to_thread(device.crc, 0, SIZE):
                raise RuntimeError("Written image CRC mismatch; leaving radio in BSL")
            safe_to_reset = True
            print(f"Flash verified: CRC32 {crc:08x}")
        finally:
            try:
                if safe_to_reset:
                    client.button_command(reset)
                    await asyncio.sleep(1)
            finally:
                await asyncio.to_thread(port.close)
        await asyncio.to_thread(port.open)
        try:
            revision = await asyncio.to_thread(read_version, port)
            print(f"ZNP SYS_VERSION firmware revision: {revision}")
            if revision != 20220219:
                raise RuntimeError(f"Unexpected ZNP firmware revision: {revision}")
        finally:
            await asyncio.to_thread(port.close)
    finally:
        await client.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="ESPHome hostname or IP address")
    parser.add_argument("firmware", type=Path, help="SonoffZBPro_coord_20220219.hex")
    parser.add_argument("--backup", required=True, type=Path, help="Private output path for the full flash backup")
    parser.add_argument("--flash", action="store_true", help="Confirm that the radio firmware may be erased")
    args = parser.parse_args()
    if not args.flash:
        parser.error("--flash is required to confirm the erase and write")
    asyncio.run(main(args.host, args.firmware, args.backup))
