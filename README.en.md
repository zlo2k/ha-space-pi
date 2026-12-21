[Русский](README.md) · **English** · [简体中文](README.zh-CN.md)

# Both DB-06 dryer chambers in Home Assistant

See temperature, humidity and drying time for both chambers on one dashboard card. **Space Pi Connect** communicates with an ESP32-C3 over your local network. The card is included. No MQTT or cloud account is required. Monitoring is the default.

The owner reports that RX1 works on their dryer. **Comprehensive safety testing has not been performed.**

> [!WARNING]
> **RX1 is an experiment for offline study.** On one appliance, only status queries and one stop on J14 after a manual start were verified. Do not use remote start or heating automations.
>
> **Danger of fatal electric shock · 220 V AC.** The dryer contains mains circuits. A mistake can cause electric shock, burns or fire. Do not open the dryer, alter its wiring or bypass its safeguards. Leave servicing to a qualified professional. Do not attempt hardware modifications without the necessary qualifications.
>
> Keep Home Assistant in monitoring mode while exploring. Do not enable controls or automations unless you understand how they affect the heater.
>
> **Starting a cycle on a connected dryer turns on its heater.** Remote start and safety cutoffs have not been tested on the physical dryer. Heating may continue if the connection drops. Stop does not disconnect mains power. Never leave a running dryer unattended.

[Install via HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=zlo2k&repository=ha-space-pi&category=integration) · [Download the release](https://github.com/zlo2k/ha-space-pi/releases/latest)

![Dashboard card with sample readings for both chambers](preview.png)

## Requirements

Live readings require the [ESP32-C3 panel](https://github.com/zlo2k/space-pi-firmware/blob/main/README.en.md) and a compatible dryer controller. The integration cannot connect directly to the factory controller software. No device firmware, GD32 dumps or patches are included.

With TX1 on the dryer controller, only readings are available regardless of the panel version. Control requires RX1 on both boards and permission in the integration. See the [patch comparison and test coverage](https://github.com/zlo2k/space-pi-patches/blob/main/README.en.md).

| ESP32 version | Features |
| --- | --- |
| 0.6.x-rx1 | Readings, per-chamber start and stop, address and key copying from the panel |
| 0.5.x-rx1 | Readings and control. Version 0.5.0 requires a key for commands |
| 0.4.x-tx1 | Monitoring only |
| 0.2.x and 0.3.x | Virtual chambers labelled “Simulation · no heating” |

## Setup

1. Install **Space Pi Connect** through [HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=zlo2k&repository=ha-space-pi&category=integration) or add `https://github.com/zlo2k/ha-space-pi` as a custom Integration repository. If Marketplace is available, use Add by link. For manual installation, copy `custom_components/space_pi` from the archive into the `custom_components` directory next to `configuration.yaml`.
2. Restart Home Assistant. Go to **Settings → Devices & services → Add integration → Space Pi Connect**.
3. Wait for live readings on the ESP32 panel. Its interface is in Russian. Under **Настройки → Home Assistant**, use **Копировать адрес** (Copy address). Paste the address in Home Assistant or enter `spacepi.local`.
4. For a protected panel, copy the key from an authorized tab under **Настройки → Home Assistant → Ключ панели → Скопировать ключ**. Paste it when prompted. An unprotected 0.6.x panel only requires an address.
5. Refresh Home Assistant. In the dashboard editor choose **Add card → Space Pi Connect**. The card pairs the two chambers automatically. Check the selection if you have multiple dryers.

## Heater access

**Home Assistant starts in monitoring mode.** On RX1, **Reconfigure → Allow starting and stopping drying cycles** grants heater access to both dashboard controls and automations. Leave it unchecked while remote start and safety cutoffs remain untested on the physical dryer.

With permission, the heating button starts the selected chamber at the chosen temperature and duration. The material profile is set on the dryer. Automatic humidity mode blocks starts from the card. If there is no confirmation, check the dryer itself. The command is not retried automatically.

The ESP32 panel uses HTTP. Keep key protection enabled, use a trusted LAN and keep the panel off the public internet. If protection is off, anyone who can reach the ESP32 can operate the heater directly, even when Home Assistant is read-only.

### Panel key

On 0.6.x, open **Настройки → Защита панели → Требовать ключ панели** (Settings → Panel protection → Require panel key). Save the proposed key before confirming. The key grants full panel access. You can copy it from an authorized tab and will need it on new devices. Re-enabling protection generates a new key.

Home Assistant stores the key in the integration configuration. The card and entity attributes never receive it. If protection has been disabled, use **Reconfigure** and confirm the address to remove the old key.

## Upgrading from 0.3.x

Update the integration, restart Home Assistant and refresh the browser. Keep your existing device and cards. Default names update automatically, for example to **Space Pi CAFE**. Custom names and entity IDs, including ones with `_demo_`, are preserved.

Virtual control permissions do not authorize actual heating. The `start_demo` and `stop_demo` actions apply only to simulations. Real control requires separate permission.

If you installed **Space Pi Card** separately, remove the old `/local/space-pi-card.js` or `/hacsfiles/space-pi-card/space-pi-card.js` resource and refresh the browser. Keep your dashboard cards.

## Entities and automations

In **0.6.2**, the Diagnostics section on each physical device shows ESP32 uptime, GD32 uptime and the last ESP32 reset reason. The reason is unavailable on firmware without `reset_reason`. ESP32 diagnostics remain available when only GD32 telemetry is missing.

Activity records a separate entry for each board at the time Home Assistant detects a restart. Detection requires two valid readings for the relevant board. Loading the integration or losing connectivity alone will not generate a restart entry. A `brownout` indicates detected undervoltage. A `power_on` code cannot explain why power was lost. The integration never resumes a drying cycle automatically.

To update from 0.6.0, install the new integration version and restart Home Assistant. Keep your existing device and dashboard cards. On compatible firmware the ESP32 omits graph history from polling responses.

Each chamber has six entities for temperature, humidity, target temperature, material, time remaining and running state. The integration polls every five seconds. Remaining time is zero when stopped. Readings become unavailable if the connection drops.

| Action | Parameters |
| --- | --- |
| `space_pi.start_drying` | `target` from 45 to 75 °C, `minutes` from 30 to 2880 in 30-minute steps |
| `space_pi.stop_drying` | No required parameters |

The target entity is the chamber activity sensor (`binary_sensor`). Starting a cycle activates the heater immediately. The integration checks controller state before sending a command and verifies the result using telemetry.

<details>
<summary>Card configuration in YAML</summary>

Replace the examples with activity sensor IDs from the same dryer.

```yaml
type: custom:space-pi-card
left: binary_sensor.space_pi_cafe_left_running
right: binary_sensor.space_pi_cafe_right_running
```

</details>

In Home Assistant Core 2026.12.3, the 12 chamber entities were tested with a physical ESP32-C3 on version 0.6.0. Tests for 0.6.2 used a simulated controller to verify all 15 entities, existing entity IDs, separate and simultaneous board restarts, connection loss and control commands.

## Feedback

[Report a bug or a concern about rights to material](https://github.com/zlo2k/ha-space-pi/issues). Include the version and filename. Keep device dumps, keys, passwords, home network details and personal documents out of public issues.

## Disclaimer and legal information

This is an independent project for education and research. Monitoring is the default. When RX1 control is enabled, Home Assistant commands can start real heating.

- **Safety.** The dryer is a household heating appliance. The [European model](https://www.creality.com/uk/products/creality-spacepi-x4l) runs on **220–240 V AC**. Modifications can cause electric shock, burns or fire. You decide whether to modify your device and do so at your own risk.
- **Warranty.** Faults caused by modifications [may be excluded from warranty coverage](https://www.consultant.ru/document/cons_doc_LAW_305/76ae101b731ecc22467fd9f1f14cb9e2b8799026/).
- **Brand names.** The author is unaffiliated with Creality. The names Creality and Space Pi identify compatible products only.
- **Software rights.** This repository contains no original or modified dryer firmware images, other proprietary Creality software, internal schematics or Creality logos. Work on a lawfully held copy for interoperability is subject to the [conditions of Article 1280 of the Russian Civil Code](https://www.consultant.ru/document/cons_doc_LAW_64629/3cbc9e0590122df6ade6baf1d39f9ee34411c24a/). The project grants no right to redistribute the manufacturer’s firmware.
- **License.** The author’s code and documentation are available under the open [MIT License](LICENSE). See [Article 1286.1 of the Russian Civil Code](https://www.consultant.ru/document/cons_doc_LAW_64629/e0c0d28fc67b7998751c3a7f98f6be9dfb789911/) on open licenses. The software is provided AS IS, without warranties. Third-party components retain their own licenses.

To the extent permitted by law, the author accepts no liability for equipment damage, data loss, fire or other harm resulting from using the code or following these instructions.
