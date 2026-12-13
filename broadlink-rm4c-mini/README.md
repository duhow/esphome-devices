# Broadlink RM4C Mini (rm4ir v3.3)

Use this [ESPHome configuration](rm4c-mini.yaml) only for the older board marked `rm4ir v3.3` (`2018-11-12`) with a `BL3336-P` module (Realtek RTL8710BN, 2 MiB flash). It provides infrared transmit and receive plus a serial proxy; it does not expose a temperature/humidity sensor or a climate entity.

## First flash over UART

1. In ESPHome Device Builder, import the YAML and set `wifi_ssid` and `wifi_password` in your local `secrets.yaml` (2.4 GHz only). With the CLI, put `secrets.yaml` beside the device YAML. Do not commit it.
2. Select **Manual download** in Device Builder, or run `esphome compile rm4c-mini.yaml` from this directory. Use the resulting **`firmware.uf2`**, not an ESP32 binary or an individual OTA slot image.
3. Open and identify the board before wiring. Use **3.3 V TTL** only. Power it from its own USB; leave the UART adapter's power lead disconnected. Connect adapter GND to GND, TX to `RXD0` (`PA29`), and RX to `TXD0` (`PA30`).
4. With the device off, hold `TXD0` to GND and power it on, then release `TXD0`. In [ltchiptool](https://docs.libretiny.eu/docs/flashing/tools/ltchiptool/), select the serial port and Realtek AmebaZ/RTL8710B family. Read and save a full stock flash backup first, then write the UF2. Keep the backup private and outside the checkout.
5. Reboot without the strap, remove the adapter, add the ESPHome device in Home Assistant, and test both learning and sending a known IR command. Use ESPHome OTA for later updates without changing the configured board or partition layout.

## Considerations

- The pinhole button is not the download strap. If the tool cannot connect, check the board markings, crossed wires, `TXD0` strap timing, and adapter support for the [Realtek handshake](https://docs.libretiny.eu/docs/platform/realtek-ambz/#flashing).
- The hardware UART is used by the serial proxy; serial logging is disabled. Read logs through the ESPHome API. Do not leave an external UART transmitter connected unless you intend to use the proxy.
- If adding another unit, give it a unique ESPHome hostname. Use a trusted network; the configuration does not ship with an API encryption key.

Based on the board-specific work in [broadlink-rm4mini-esphome #4](https://github.com/phdindota/broadlink-rm4mini-esphome/issues/4).
