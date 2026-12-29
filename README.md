<p align="center"><img src="custom_components/ir_mate/brand/icon.png" width="128" alt="IR Mate"></p>

<h1 align="center">IR Mate for Home Assistant</h1>

<p align="center">Learn your remote controls with a Seeed Studio XIAO IR Mate and use them as real Home Assistant devices.</p>

<p align="center">
  <a href="https://hacs.xyz"><img src="https://img.shields.io/badge/HACS-Default-41BDF5.svg" alt="Available in HACS"></a>
  <a href="https://github.com/Pfillip/ha_ir_mate/releases"><img src="https://img.shields.io/github/v/release/Pfillip/ha_ir_mate" alt="Release"></a>
  <a href="https://github.com/Pfillip/ha_ir_mate/actions/workflows/validate.yml"><img src="https://github.com/Pfillip/ha_ir_mate/actions/workflows/validate.yml/badge.svg" alt="Validate"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT license"></a>
</p>

![Dashboard with a lamp, a TV and learned keys](docs/images/dashboard.png)

> [!WARNING]
> **Use at your own risk.** This project replaces the firmware of your device. Flashing can damage the device, make it unusable or void its warranty. The author accepts no liability for any damage, data loss or other consequences. See the full [disclaimer](#%EF%B8%8F-disclaimer).

## ✨ Features

- 📡 **Learn any key** in the UI, test it right away and edit the raw data if needed
- 💡 **Real devices**: lights with brightness, switches, fans, covers and media players
- 🔄 **Follows the original remote**, so states stay in step
- 🔀 **One-key devices** are handled, with a button to correct the shown state
- ⚡ **Automations**: send commands, or let a spare remote key control anything in your home
- 🔒 **Local only**, no cloud
- 🌍 English and German

## 🧰 What you need

- A [Seeed Studio XIAO IR Mate](https://wiki.seeedstudio.com/XIAO_IR_Mate_Smart_IR_Remote/)
- A USB-C **data** cable for the first flash
- Home Assistant 2025.4 or newer (tested with 2026.12)
- The [ESPHome Device Builder](https://esphome.io/guides/getting_started_hassio/) add-on, or any other way to flash ESPHome
- 2.4 GHz Wi-Fi

## 1️⃣ Set up the XIAO IR Mate

The IR Mate ships with Seeed's own firmware. This integration needs the ESPHome firmware from this repository, which **replaces** it. To go back later, see the [Seeed wiki](https://wiki.seeedstudio.com/XIAO_IR_Mate_Smart_IR_Remote/).

### The hardware

| Part | Pin | Used by the firmware for |
|---|---|---|
| IR LEDs (3x) | GPIO3 | sending |
| IR receiver | GPIO4 | learning and following your remote |
| Touch sensor | GPIO5 | event `esphome.ir_mate_touch` |
| Vibration motor | GPIO6 | feedback when sending or touching |
| Reset button | GPIO2 | hold 2 s to restart |

### Flash the firmware

> [!CAUTION]
> You flash the firmware at your own risk. It replaces the manufacturer's firmware.

1. Install **ESPHome Device Builder** (Settings → Add-ons) and open it.
2. Open **Secrets** (top right) and add:

   ```yaml
   wifi_ssid: "your network"
   wifi_password: "your Wi-Fi password"
   api_key: "32 bytes, base64"
   ota_password: "choose one"
   ap_password: "at least 8 characters"
   ```

   You can generate an `api_key` on the [ESPHome API page](https://esphome.io/components/api/).
3. Create a **new device**, name it `ir-mate`, choose **ESP32-C3**, and skip installing for now.
4. Click **Edit**, replace everything with [`esphome/ir-mate.yaml`](esphome/ir-mate.yaml) and save.
5. Connect the IR Mate to your computer with USB-C.
6. Click **Install** → **Plug into this computer** and follow the steps. This needs Chrome or Edge. If your Home Assistant is not served over HTTPS, download the firmware there and flash it with [web.esphome.io](https://web.esphome.io).

Later updates work over Wi-Fi.

> **No serial port shows up?** Try another cable, many only charge. On the XIAO board, holding **BOOT** while plugging in starts the bootloader.

### Add it to Home Assistant

1. Under **Settings → Devices & services** the IR Mate shows up as discovered. Otherwise add the **ESPHome** integration and enter its IP address.
2. Enter your `api_key` when asked.
3. **Check reception:** open **Developer tools → Events**, listen to `esphome.ir_received` and press a key on a remote. You should see something like:

   ```yaml
   event_type: esphome.ir_received
   data:
     device_id: …
     raw: 8999,-4484,585,-545,582,…
   ```

> 💡 A fixed IP address for the IR Mate in your router avoids surprises.

### Where to put it

The LEDs need a view of the devices you want to control (a reflective wall helps). To follow your original remote, the receiver has to see its signal too.

## 2️⃣ Install the integration

<!-- ha-marketplace:exclude-start -->
### Marketplace / HACS (recommended)

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Pfillip&repository=ha_ir_mate&category=integration)
[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Pfillip&repository=ha_ir_mate&category=integration)

The first button opens the Marketplace (Home Assistant 2026.11 and later), the second one HACS.

Or by hand: search for **IR Mate** in the Marketplace or in HACS, download it and restart Home Assistant.

<details>
<summary>Manual installation</summary>

1. Download the source of the [latest release](https://github.com/Pfillip/ha_ir_mate/releases/latest).
2. Copy `custom_components/ir_mate` into the `custom_components` folder of your configuration.
3. Restart Home Assistant.

</details>
<!-- ha-marketplace:exclude-end -->

### Set up

Add **IR Mate** under **Settings → Devices & services** and pick:

- the send action, `esphome.ir_mate_send_raw`
- your ESPHome device, so only its signals are used

## 3️⃣ Learn commands

Open the integration and click **Learn command**. Point the remote at the IR Mate and press the key once, briefly.

| Press the key | Test and save |
|---|---|
| ![Waiting for the key press](docs/images/learn-1.png) | ![Signal received](docs/images/learn-2.png) |

- **Test (send)** transmits the signal so you can see if the device reacts.
- **Edit raw data** lets you change the timings, or paste your own.
- **Send how many times:** raise it if a device reacts unreliably (Sony needs 3).

Every command gets its own button entity. Use the gear next to it to rename or relearn it.

![The integration page](docs/images/integration.png)

## 4️⃣ Build devices

Click **Add light**, **switch**, **fan**, **cover** or **media player** and choose which command does what.

<p align="center"><img src="docs/images/add-light.png" width="600" alt="Add light dialog"></p>

| Device | Commands |
|---|---|
| 💡 Light | On, Off or Toggle · Brighter, Darker · effects or colours |
| 🔌 Switch | On, Off or Toggle |
| 🌀 Fan | On, Off or Toggle · up to 4 speeds, or Faster/Slower · Oscillate |
| 🪟 Cover | Open, Close, Stop |
| 📺 Media player | Power · Volume, Mute · Play, Pause · Next, Previous · Sources |

### About states

IR has no feedback, so Home Assistant **assumes** the state.

- Using the original remote updates it, if the IR Mate sees the signal.
- With only one power key, the device page has a **Correct state** button. It turns the shown state around without sending anything.
- If you have a sensor that knows better, such as a power metering plug, select it as **Real state from**.

## ⚙️ Automations

**Trigger on a remote key:** Add trigger → *By target* → **IR Mate** → *Event received*, then choose the command.

**Send a command:** use the action **IR Mate: Send IR command**.

![Automation: a remote key mutes the TV](docs/images/automation.png)

```yaml
triggers:
  - trigger: event.received
    target:
      entity_id: event.ir_mate_key_press
    options:
      event_type:
        - Lamp Night
actions:
  - action: ir_mate.send_command
    target:
      entity_id: button.tv_mute
    data:
      count: 1
      delay: 0.3
```

Sending a command this way does not change the state of lights or switches, use their own actions for that. Every recognised key also fires the event `ir_mate_command_received` with `command`, `command_id` and `config_entry_id`.

## 🩺 Troubleshooting

| Problem | Try this |
|---|---|
| Nothing is received while learning | Check the event in Developer tools. Hold the remote closer. |
| Sending has no effect | Point the IR Mate at the device. Raise *Send how many times*. |
| The send action is missing | The IR Mate must be online in the ESPHome integration. |
| Long signals are cut off | Set `idle: 25ms` under `remote_receiver` and flash again. |
| On and off are swapped | Press **Correct state** on the device page. |

## ⚠️ Limits

- Sending uses a 38 kHz carrier.
- Protocols that alternate between two codes for one key (RC5, RC6) only match every other press.
- There is no climate entity.

## 🛠️ Development

```bash
python -m unittest discover tests
```

## ⚖️ Disclaimer

This is a private hobby project, provided **as is**, without warranty of any kind. You use the integration, the firmware and these instructions **entirely at your own risk**. As far as the law permits, the author is not liable for any damage or loss, including but not limited to:

- a damaged or unusable IR Mate or other hardware, or a voided warranty
- devices that are switched on, off or changed unexpectedly or not at all
- data loss or other direct or indirect damage

Do not rely on IR control for anything where a failure could harm people or property, such as heaters or other safety relevant devices. Check the firmware before you flash it.

This project is not affiliated with or endorsed by Seeed Studio, ESPHome or Home Assistant. All trademarks belong to their owners.

## 📄 License

[MIT](LICENSE)
