# Sonoff ZB Bridge PRO for Home Assistant ZHA

The [ESPHome YAML](sonoff-zb-bridge-pro.yaml) targets the **ZBBridge-P** with an ESP32 and a TI CC2652P radio. There are two separate firmware installs: ESPHome on the ESP32 and, if needed, a Zigbee coordinator image on the CC2652P. The second runs over Wi-Fi once the first is working. This is not for the non-Pro ZBBridge, ZBBridge-U, or a Sonoff USB dongle.

## 1. Install ESPHome on the ESP32

1. Use ESPHome **2026.11.3 or later**. Confirm that the board matches the [ZBBridge-P pinout](https://templates.blakadder.com/sonoff_ZBBridge-P.html). The YAML has board-specific ESP-IDF settings for a GD flash chip and ESP32 silicon revision 3.1 or later; verify the chip if your unit differs.
2. With the device unpowered, wire the ESP32 programming pads to a **3.3 V TTL** adapter: GND to GND, TX to RX, RX to TX. Power the board from one regulated 3.3 V source during programming; do not also plug in the bridge's USB power. Ground `GPIO0` at power-on to enter the ESP32 bootloader. Use the programming pads, not the radio UART.
3. Flash over UART for the first installation so the ESP32 gets the correct partition table. From this directory:

   ```sh
   esphome run sonoff-zb-bridge-pro.yaml --device /dev/ttyUSB0
   ```

4. Power down, remove the adapter and the `GPIO0` strap, then power up normally. Provision Wi-Fi with **Improv via BLE**; briefly press the physical button when prompted to authorize. The YAML ships without credentials. Use the device's ESPHome hostname or IP address for the rest of the guide. Subsequent ESP32 updates can use ESPHome OTA.

Use a trusted LAN. If you connect Home Assistant before flashing the radio, leave ZHA disconnected from **this** bridge while running the scripts. If the device requires Native API encryption, supply its ESPHome API key as `ESPHOME_NOISE_PSK` in your local shell. Do not put keys in command arguments, backups, or the repository.

## 2. Decide whether to flash the CC2652P

Leave a working coordinator alone unless you need a specific fix. The stock radio on the test unit responded to ZNP but failed network formation with `OSALNVReadExt INVALID_PARAMETER` on `NWK_ACTIVE_KEY_INFO`. The board-specific **`SonoffZBPro_coord_20220219`** coordinator image was successfully written and booted on that unit; it is the only image accepted by the supplied writer.

`SonoffZBPro_coord_20240710` is a legitimate [board-specific coordinator build](https://github.com/arendst/Tasmota/pull/22076). The [upstream changelog](https://github.com/Koenkk/Z-Stack-firmware/blob/master/coordinator/Z-Stack_3.x.0/CHANGELOG.md#20240710) lists `NWK_TABLE_FULL` and 20230507 instability fixes. Both Sonoff images set the correct `CCFG.BL_CONFIG` at `0x57FD8` (`c5 08 fe c5`); the 2024 HEX uses type-02 extended segment records, so a type-04-only converter produces an invalid image. Keep 2022 for the initial ZHA setup; revisit a newer build if you have a diagnosed mesh issue. Do not bypass the writer's image pinning.

## 3. Back up, flash, and verify the CC2652P

**This is a full radio erase.** If the radio hosts an existing network, export a coordinator backup from ZHA first, then disconnect ZHA from the target. Keep the original coordinator available if migrating. The scripts also save a private 352 KiB raw dump; that is not a substitute for an importable ZHA network backup.

Set up the Python environment. The original run used Python 3.15.2, `aioesphomeapi` 46.34.0, `serialx[esphome]` 1.15.1 and `serialx-compat` 1.15.1. Use the pinned `cc2538-bsl` source checkout, rather than installing its pyserial dependency alongside `serialx-compat`.

```sh
work="$HOME/zb-bridge-pro-flash"
mkdir -p -m 700 "$work"
python3 -m venv "$work/venv"
. "$work/venv/bin/activate"
python -m pip install 'serialx[esphome]==1.15.1' 'serialx-compat==1.15.1' 'aioesphomeapi==46.34.0'
git clone https://github.com/JelmerT/cc2538-bsl.git "$work/cc2538-bsl"
git -C "$work/cc2538-bsl" checkout --detach 70cb9f702c3c97c2978e0706556fc15c05ca2c9a
export PYTHONPATH="$work/cc2538-bsl${PYTHONPATH:+:$PYTHONPATH}"
curl -fL 'https://raw.githubusercontent.com/arendst/Tasmota/development/tools/fw_SonoffZigbeeBridgePro_cc2652/SonoffZBPro_coord_20220219.hex' \
  -o "$work/SonoffZBPro_coord_20220219.hex"
```

From this directory, set `host` to the **intended bridge**, then run the probe. It resets the radio but does not erase it. No Home Assistant button action or physical button press is required; the script calls the **Zigbee Bootloader** and **Zigbee Reset** buttons through the Native API.

```sh
host=sonoff-zb-bridge-pro.local
python bsl_probe.py "$host"
```

Look for `00cc` after `Sync 55555555` (the TI ROM bootloader ACK). **Stop if there is no ACK.** Verify the device and API key, confirm the `CC2652P` proxy is free, and check that the YAML's reset and bootloader GPIOs match your board. A silent UART does not prove bootloader entry.

```sh
python verified_radio_flash.py "$host" "$work/SonoffZBPro_coord_20220219.hex" \
  --backup "$work/radio-original.bin" --flash
```

The writer checks the downloaded image against a pinned hash, identifies the chip and its flash geometry, backs up the whole radio, and verifies the dump against the radio's CRC. It refuses to overwrite a different backup. It then erases, writes, verifies CRC32 `850c30de`, resets into normal mode, and expects `ZNP SYS_VERSION firmware revision: 20220219`. If erase or write fails, it leaves the radio in bootloader mode; diagnose the error before resetting or power cycling. A restore from the raw dump was not tested.

The backup may contain Zigbee network data. Keep it private and outside the checkout. The scripts in this directory are the [probe](bsl_probe.py), [verified writer](verified_radio_flash.py), and their [shared connection and HEX helpers](flash_radio.py). Neither downloaded firmware nor dumps are included.

## 4. Connect ZHA

In Home Assistant, add the ESPHome integration for the bridge. In ZHA setup or **Migrate Radio** for an existing network, select the bridge's `CC2652P` ESPHome serial port and the TI ZNP radio type if asked. Use a Home Assistant release that supports ESPHome serial proxies in ZHA (2026.5 or later). Choose migration or a fresh network deliberately; verify that devices respond before retiring the old coordinator. This configuration has no standalone TCP serial endpoint for Zigbee2MQTT.

The serial proxy uses GPIO15 for radio reset (RTS, active low); the local bootloader script holds GPIO22 low and pulses GPIO15 to enter the TI ROM loader. The proxy allows one serial subscriber, so release ZHA before future radio maintenance. ESP32 OTA updates and CC2652P upgrades are separate.

The green LED (GPIO21) flashes for traffic in either direction on the CC2652P serial proxy, including coordinator commands and firmware transfers. Traffic is grouped into visible pulses rather than one flash per byte. ESPHome warning and error patterns take priority. The blue LED still indicates Wi-Fi status.
