# Sonoff SwitchMan M5 1C

This [ESPHome configuration](sonoff-m5-1c.yaml) is for the original ESP32-based **one-gang** SwitchMan M5. It exposes the relay to Home Assistant and uses the physical button to toggle it locally. Do not use it for the two- or three-gang models or the Matter variants with a `W` suffix.

## First flash

1. **Disconnect mains and verify the switch is de-energized before opening it.** If you cannot safely isolate and reassemble the switch, use a qualified electrician. Never connect mains while the UART adapter is attached.
2. Locate the ESP32 programming pads using the [board photos and pinout](https://everythingsmarthome.co.uk/flashing-sonoff-switchman-m5-with-esphome/). With the board unpowered, wire a **3.3 V TTL** adapter: GND to GND, TX to `ESP_RX`, RX to `ESP_TX`, and use a regulated 3.3 V supply on `3V3` as the only power source. Share ground if the supply is separate.
3. Hold the `GPIO0` pad low while powering the board, then release it. From this directory, flash the ESP32:

   ```sh
   esphome run sonoff-m5-1c.yaml --device /dev/ttyUSB0
   ```

4. Power down, remove the boot strap and programming leads, then reassemble before restoring mains. Provision Wi-Fi using Improv via serial during first setup if the board can boot from your regulated supply, or connect to its fallback AP and configure Wi-Fi in the captive portal. Adopt it in Home Assistant and test the button, relay and LED. Future uploads can use ESPHome OTA.

## Considerations

- Some USB-UART adapters have enough current to flash but not to boot with Wi-Fi. An apparently successful upload followed by boot failures can be a power issue.
- The button uses GPIO0. Do not hold it down while rebooting unless you intend to enter the serial bootloader.
- The fallback AP is open for first setup. Provision promptly on a trusted network; set an AP password or use local Wi-Fi secrets before building if you need to restrict access.
