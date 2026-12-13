# Sonoff RF Bridge R2 V2.2

This [ESPHome configuration](sonoff-rf-bridge-r2-v2.2.yaml) targets the ESP8285 on the **R2 V2.2** board (reported markings `2021.01.19`, `YX-02`, `E526676`). It uses the stock OB38S003 RF controller for supported 433 MHz codes. Do not flash the RF controller or follow Portisch instructions for an earlier board revision.

## First flash over UART

1. Use ESPHome **2026.11.3 or later**. Add the values below to your local Device Builder secrets, or put `secrets.yaml` next to the device YAML for CLI builds. Generate a unique API key with `openssl rand -base64 32`.

   ```yaml
   wifi_ssid: "your-2.4-ghz-network"
   wifi_password: "your-wifi-password"
   sonoff_rf_bridge_r2__encryption_key: "your-generated-base64-key"
   ```

2. With the unit unplugged, identify the ESP programming header **J2** from the [R2 V2.2 pinout](https://github.com/mightymos/RF-Bridge-OB38S003/blob/main/notes/sonoff_r2v2.2_connector_pinouts_fv1.txt). Use a 3.3 V TTL adapter, common ground and crossed TX/RX. Use only one power source, with regulated 3.3 V if powering directly through the programming header. Do not use the J2 `LOG` pin as UART RX or TX.
3. If fitted, move the internal programming switch to `OFF` to isolate the RF controller. Hold the board pushbutton (`GPIO0`) while applying power, then release it. From this directory, flash the ESP:

   ```sh
   esphome run sonoff-rf-bridge-r2-v2.2.yaml --device /dev/ttyUSB0
   ```

4. Power off, remove the adapter, return the internal switch to its normal operating position, and reboot. Add the bridge to Home Assistant with the configured API key. Use ESPHome OTA for later updates.

## Verify and use

- Press **Learn RF code** and then a button on a compatible remote. Check the **Last RF frame** sensor or **RF reception** event.
- To transmit, use the device's `send_rf_code` action with the learned decimal `sync`, `low`, `high`, and `code` values. Test on a device you control.
- The optional `esphome.sonoff_rf_bridge_r2_code_received` payload event requires allowing the device to perform Home Assistant actions. The native reception event and diagnostic sensor do not need that permission.
- The OB38S003 communicates over UART0 at 19200 baud and controls the RF activity LED. This is not a raw RF proxy and does not add unsupported protocols or rolling-code replay.
