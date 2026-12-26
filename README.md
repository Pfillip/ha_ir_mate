<p align="center"><img src="custom_components/ir_mate/brand/icon.png" width="128" alt="IR Mate"></p>

# IR Mate for Home Assistant

Learn IR commands with a Seeed XIAO IR Mate running ESPHome and use them as lights, switches, fans, covers and media players.

## Requirements

- Home Assistant 2025.4 or newer
- The IR Mate in the ESPHome integration, with this in its firmware:

```yaml
api:
  actions:
    - action: send_raw
      variables:
        code: int[]
      then:
        - remote_transmitter.transmit_raw:
            code: !lambda 'return code;'
            carrier_frequency: 38kHz

remote_receiver:
  pin:
    number: GPIO4
    inverted: true
  dump: raw
  on_raw:
    then:
      - homeassistant.event:
          event: esphome.ir_received
          data:
            raw: !lambda |-
              std::string s = "";
              for (auto v : x) s += std::to_string(v) + ",";
              return s;
```

## Installation

### HACS

[![Open your Home Assistant instance and add this repository to HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Pfillip&repository=ha_ir_mate&category=integration)

1. In HACS open the menu, **Custom repositories**, add `https://github.com/Pfillip/ha_ir_mate` with type **Integration**.
2. Download **IR Mate** and restart Home Assistant.
3. Add **IR Mate** under Settings, Devices & services.

### Manual

Copy `custom_components/ir_mate` into the `custom_components` folder of your configuration and restart.

## Use

1. **Learn command**: press the key on the remote, test the signal, give it a name. The raw data can be edited before saving, or later through the command's settings. Every command gets a button entity.
2. **Add light / switch / fan / cover / media player**: choose which command does what.

A device with a toggle key has a **Correct state** button on its device page. It turns the shown state around without sending anything.

Using the original remote updates the entities too. IR has no feedback, so states are assumed unless you pick a sensor for the real state.

## Automations

- **Trigger:** by target, pick the device **IR Mate**, then "Event received" and the command. A device trigger "*command* pressed" exists too.
- **Action:** **Send IR command** with the command's button as target, optionally several times:

```yaml
action: ir_mate.send_command
target:
  entity_id: button.tv_volume_up
data:
  count: 5
```

Sending this way does not change the state of lights or switches; use their own actions for that.

Every recognised command also fires the event `ir_mate_command_received` with `command`, `command_id` and `config_entry_id`, for use in automations.

## Limits

- The firmware above sends with a 38 kHz carrier.
- Signals made of several frames (many air conditioners) may be cut after the first one. Setting `idle: 25ms` under `remote_receiver` helps.
- Protocols that alternate between two codes for one key (RC5, RC6) only match every other press.
- There is no climate entity.
