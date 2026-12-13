"""Probe only the target bridge; do not erase or write its radio flash."""
import argparse
import asyncio
import time

from flash_radio import connection, radio_buttons


def sync_reply(port):
    reply = bytearray()
    deadline = time.monotonic() + 1
    while time.monotonic() < deadline:
        reply.extend(port.read(64))
        if b"\x00\xcc" in reply:
            break
    return bytes(reply)


async def main(host):
    client, port = connection(host, timeout=0.5)
    await client.connect(login=False)
    try:
        reset, bootloader = await radio_buttons(client)
        await asyncio.to_thread(port.open)
        try:
            for label, key in [("Normal reset", reset), ("Bootloader reset", bootloader)]:
                client.button_command(key)
                data = await asyncio.to_thread(port.read, 64)
                print(f"{label}: {data.hex() or 'no bytes'}")
            for sync in (b"\x55" * 4, b"\x55" * 2):
                await asyncio.to_thread(port.write, sync)
                data = await asyncio.to_thread(sync_reply, port)
                print(f"Sync {sync.hex()}: {data.hex() or 'no bytes'}")
                if b"\x00\xcc" in data:
                    break
            else:
                raise RuntimeError("No bootloader ACK; do not erase or write the radio")
        finally:
            try:
                client.button_command(reset)
                await asyncio.sleep(0.25)
            finally:
                await asyncio.to_thread(port.close)
    finally:
        await client.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", help="ESPHome hostname or IP address")
    asyncio.run(main(parser.parse_args().host))
