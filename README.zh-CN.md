[Русский](README.md) · [English](README.en.md) · **简体中文**

# 在 Home Assistant 中查看 DB-06 双室烘干机

一张卡片即可查看两个烘干室的温度、湿度和烘干时间。**Space Pi Connect** 集成通过局域网与 ESP32-C3 通信，自带仪表盘卡片，无需 MQTT 或云端账号。默认为只读模式。

据设备持有人反馈，RX1 已在其烘干机上运行。**尚未进行全面的安全测试。**

> [!WARNING]
> **RX1 是供离线研究的实验项目。** 仅在一台设备上验证了状态查询，以及手动启动 J14 后的一次远程停止。请勿使用远程启动或自动加热功能。
>
> **当心触电，危及生命 · 220 伏交流电。** 烘干机内部有市电电路。操作不当可能导致触电、烧伤或火灾。请勿自行拆机、改动接线或绕过原有保护装置。检修应交由专业人员处理。如不具备相应资质，请勿尝试改装硬件。
>
> 学习时请保留只读模式。如果不清楚控制命令和自动化对加热器的影响，请勿启用。
>
> **连接实机时，启动命令会开启加热器。** 远程启动和安全保护功能尚未在实机上验证。连接中断后，加热可能继续。“停止”命令无法切断市电。烘干机运行时请勿离开现场。

[通过 HACS 安装](https://my.home-assistant.io/redirect/hacs_repository/?owner=zlo2k&repository=ha-space-pi&category=integration) · [下载发布包](https://github.com/zlo2k/ha-space-pi/releases/latest)

![显示两个烘干室示例数据的仪表盘卡片](preview.png)

## 使用条件

获取实机数据需要 [ESP32-C3 面板](https://github.com/zlo2k/space-pi-firmware/blob/main/README.zh-CN.md) 和兼容的烘干机控制器。集成无法直接连接运行原厂固件的控制器。软件包不含设备固件、GD32 存储器转储或补丁。

烘干机控制器使用 TX1 时，无论面板版本如何，都只能查看数据。控制功能要求两块板均支持 RX1，且在集成中授予权限。参见[补丁差异及测试范围](https://github.com/zlo2k/space-pi-patches/blob/main/README.zh-CN.md)。

| ESP32 版本 | 功能 |
| --- | --- |
| 0.6.x-rx1 | 查看数据、分别启动和停止两个烘干室、从面板复制地址和密钥 |
| 0.5.x-rx1 | 查看数据和控制设备。0.5.0 版发送命令需要密钥 |
| 0.4.x-tx1 | 仅查看数据 |
| 0.2.x 和 0.3.x | 虚拟烘干室，卡片上标有“模拟 · 不加热” |

## 设置

1. 通过 [HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=zlo2k&repository=ha-space-pi&category=integration) 安装 **Space Pi Connect**，或将 `https://github.com/zlo2k/ha-space-pi` 添加为“集成”类型的自定义存储库。如果系统提供 Marketplace，可选择通过链接添加。手动安装时，请将压缩包中的 `custom_components/space_pi` 文件夹复制到与 `configuration.yaml` 同级的 `custom_components` 目录中。
2. 重启 Home Assistant，打开 **设置 → 设备与服务 → 添加集成 → Space Pi Connect**。
3. 等待 ESP32 面板显示实时数据。面板使用俄语。在 **Настройки → Home Assistant** 下点击 **Копировать адрес**（复制地址）。将地址粘贴到 Home Assistant，或输入 `spacepi.local`。
4. 如果已启用保护，请在已授权的标签页中打开 **Настройки → Home Assistant → Ключ панели → Скопировать ключ**，复制面板密钥并按提示粘贴。未启用保护的 0.6.x 面板只需填写地址。
5. 刷新 Home Assistant 页面，在仪表盘编辑器中选择 **添加卡片 → Space Pi Connect**。卡片会自动配对两个烘干室。有多台设备时请核对选择是否正确。

## 加热控制权限

**Home Assistant 默认为只读模式。** 在 RX1 上，“重新配置”中的“允许启动和停止烘干”（Allow starting and stopping drying cycles）会同时授权卡片和自动化控制加热。在实机验证远程启动和安全保护功能之前，请勿勾选。

获得授权后，加热按钮会按所选温度和时长启动对应的烘干室。材料配置在烘干机上设置。开启自动湿度模式后，无法从卡片启动。如果未收到确认，请在烘干机上检查状态。系统不会自动重发命令。

ESP32 面板使用 HTTP。请保持密钥保护开启，仅在可信局域网中使用，切勿将面板暴露在公网上。关闭保护后，即使 Home Assistant 处于只读模式，任何能访问 ESP32 的人也能直接控制加热。

### 面板密钥

在 0.6.x 上打开 **Настройки → Защита панели → Требовать ключ панели**（设置 → 面板保护 → 要求面板密钥）。确认前请保存生成的密钥。密钥授予面板的全部权限，可在已授权的标签页中复制。新设备登录时需要该密钥。重新开启保护将生成新密钥。

Home Assistant 将密钥保存在集成配置中，不会将其传给卡片或写入实体属性。如果已关闭保护，请选择“重新配置”并确认地址，以删除旧密钥。

## 从 0.3.x 升级

更新集成，重启 Home Assistant 并刷新页面。无需重新添加设备或卡片。默认名称会自动更新，例如 **Space Pi CAFE**。自定义名称及实体 ID 均会保留，包括含 `_demo_` 的旧 ID。

原有的虚拟控制权限无法启动实机加热。`start_demo` 和 `stop_demo` 仅用于模拟。控制实机需要单独授权。

如果以前单独安装过 **Space Pi Card**，请移除旧资源 `/local/space-pi-card.js` 或 `/hacsfiles/space-pi-card/space-pi-card.js`，然后刷新页面。请保留仪表盘上的卡片。

## 实体与自动化

**0.6.2** 在实体设备的“诊断”中显示 ESP32 和 GD32 的运行时间，以及 ESP32 上次复位的原因。旧版固件若不提供 `reset_reason`，则复位原因传感器不可用。仅 GD32 通信中断时仍能查看 ESP32 的诊断信息。

“活动”会分别记录两块板的重启，时间为 Home Assistant 检测到重启的轮询时间。系统需要比较两次有效读数，首次加载或仅连接中断不会产生重启记录。`brownout` 表示检测到电压过低。`power_on` 无法说明断电的原因。集成不会自动恢复烘干任务。

从 0.6.0 升级时，请安装新版集成并重启 Home Assistant，无需重新添加设备或卡片。若固件支持精简响应，ESP32 在轮询时会省略图表的历史数据。

每个烘干室有六个实体，分别显示温度、湿度、目标温度、材料、剩余时间和运行状态。每五秒轮询一次。停止时剩余时间为零，断开连接后数据变为不可用。

| 动作 | 参数 |
| --- | --- |
| `space_pi.start_drying` | `target` 为 45 至 75 °C，`minutes` 为 30 至 2880 分钟，步长为 30 分钟 |
| `space_pi.stop_drying` | 无必填参数 |

目标实体为相应烘干室的运行状态传感器（`binary_sensor`）。启动后会立即加热。集成在发送指令前检查控制器状态，并通过遥测数据核实结果。

<details>
<summary>通过 YAML 配置卡片</summary>

请使用同一台烘干机的两个运行状态传感器 ID 替换示例。

```yaml
type: custom:space-pi-card
left: binary_sensor.space_pi_cafe_left_running
right: binary_sensor.space_pi_cafe_right_running
```

</details>

在 Home Assistant Core 2026.12.3 中，0.6.0 版使用真实 ESP32-C3 验证了两个烘干室共 12 个实体的读数和更新。0.6.2 版使用模拟控制器验证了全部 15 个实体、原有实体 ID 的保留、两块板分别和同时重启、通信中断及控制指令。

## 反馈

如需[报告问题或反馈材料权属问题](https://github.com/zlo2k/ha-space-pi/issues)，请注明版本和文件名。请勿公开设备存储器转储、密钥、密码、家庭网络信息或个人证件。

## 免责声明与法律信息

这是一个独立的学习和研究项目。默认仅监测。启用 RX1 控制后，Home Assistant 命令可启动实机加热。

- **安全。** 烘干机是家用加热电器。[欧洲版](https://www.creality.com/uk/products/creality-spacepi-x4l)使用 **220–240 伏交流电**。改装可能导致触电、烧伤或火灾。是否改装设备由您自行决定，相关风险由您承担。
- **保修。** 因改装引起的故障[可能无法享受厂家保修](https://www.consultant.ru/document/cons_doc_LAW_305/76ae101b731ecc22467fd9f1f14cb9e2b8799026/)。
- **品牌。** 作者与 Creality 无隶属关系。Creality 和 Space Pi 名称仅用于说明兼容性。
- **软件权利。** 本仓库不包含烘干机的原厂或修改版固件镜像、Creality 的其他专有软件、内部电路图或品牌标志。为实现互操作性而研究合法持有的副本时，须遵守[《俄罗斯联邦民法典》第 1280 条](https://www.consultant.ru/document/cons_doc_LAW_64629/3cbc9e0590122df6ade6baf1d39f9ee34411c24a/)规定的条件。本项目不授予分发厂商固件的权利。
- **许可。** 作者的代码和文档采用 [MIT 开放许可证](LICENSE)。有关开放许可，请参阅[《俄罗斯联邦民法典》第 1286.1 条](https://www.consultant.ru/document/cons_doc_LAW_64629/e0c0d28fc67b7998751c3a7f98f6be9dfb789911/)。软件按原样（AS IS）提供，不作任何担保。第三方组件仍适用各自的许可证。

在法律允许的范围内，作者对使用代码或按照说明操作所造成的设备损坏、数据丢失、火灾或其他损害不承担责任。
