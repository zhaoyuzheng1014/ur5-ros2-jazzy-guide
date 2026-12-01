# ROS 2 Jazzy 連接 UR5 CB3 實機教程

本教程記錄 Ubuntu 電腦透過網路線連接 UR5 CB3 的完整流程：固定 IP、External Control URCap、手臂校正、ROS 驅動、關節資料與第一次小幅動作驗證。

**2026-12-01 已在實機驗證**：讀取六軸狀態、建立 External Control 反向連線、第六軸緩慢 +1° 後返回起點。兩段軌跡均成功，測試後運動控制器已停用。[英文測試紀錄](docs/VALIDATION.md) · [測試原始數據](docs/wrist_check_result.json)

這份紀錄適用於本次 UR5 CB3，不代表 UR5e、PolyScope X 或任意套件版本均可直接照搬。

**另一台電腦的 Codex 請先讀 [AGENTS.md](AGENTS.md) 與 [跨電腦接手文件](docs/CODEX_HANDOFF.md)**，其中附有可直接貼上的接手提示詞。原始主機的[套件清單](docs/host-packages.tsv)與[固定版本來源清單](ur5_real_overlay.repos)可用於環境比對。

## 1 實驗環境

| 項目 | 本次使用值 |
|---|---|
| 電腦 | Ubuntu 24.04.4，x86_64 |
| ROS | ROS 2 Jazzy |
| 手臂 | UR5，CB3 控制器 |
| PolyScope | 示教器顯示 3.15.8.106339，驅動回報 3.15.8.0 |
| External Control URCap | **1.0.5** |
| UR 驅動 | 3.8.0，於獨立工作區重新編譯 |
| RTDE 頻率 | 125 Hz |
| 電腦有線 IP | `192.168.10.100/24` |
| 手臂 IP | `192.168.10.101/24` |
| ROS_DOMAIN_ID | `61`，限本次專用環境 |

UR5 CB3 的啟動參數是 `ur_type:=ur5`；UR5e 才是 `ur_type:=ur5e`。

## 2 接線與固定 IP

```text
Ubuntu 有線網卡 ── Ethernet 網路線 ── UR5 控制箱網路孔
192.168.10.100                       192.168.10.101
```

兩台設備必須使用不同 IP。在遮罩 `255.255.255.0` 下，這兩個 IP 同屬 `192.168.10.0/24` 網段。

### 示教器

進入 **Setup Robot → Network**，選靜態位址：

```text
IP address:  192.168.10.101
Subnet mask: 255.255.255.0
Gateway:     直連不需要，留空；介面要求時填 0.0.0.0
DNS:         直連不需要，留空；介面要求時填 0.0.0.0
```

套用設定。畫面顯示 network connected 只代表連線狀態，仍需從電腦測試 IP。

### Ubuntu

先找出接著手臂的網卡：

```bash
ip -br link
ip -br -4 address
nmcli device status
```

本次使用 USB 網卡 `enx00e04cce80cb`。其他電腦請換成實際介面名稱。可使用 Ubuntu「設定 → 網路 → 有線 → IPv4 → 手動」填入 `192.168.10.100`、遮罩 `255.255.255.0`，Gateway 與 DNS 留空。

也可以在確認沒有同名連線後建立專用設定：

```bash
sudo nmcli connection add \
  type ethernet \
  ifname enx00e04cce80cb \
  con-name ur5-direct \
  ipv4.method manual \
  ipv4.addresses 192.168.10.100/24 \
  ipv4.never-default yes

sudo nmcli connection up ur5-direct
ping -c 4 192.168.10.101
ip route get 192.168.10.101
```

已有 `ur5-direct` 時不要重複新增。直連手臂的路由應走有線介面，來源為 `192.168.10.100`，而不是走 Wi-Fi gateway。本次 ping 四個封包全部收到回覆。

## 3 安裝 External Control URCap

從 [UR 官方發布頁](https://github.com/UniversalRobots/Universal_Robots_ExternalControl_URCap/releases/tag/v1.0.5)下載 **`externalcontrol-1.0.5.urcap`**，放到 FAT32 USB 根目錄。安全退出 USB 後插到示教器。

1. **Setup Robot → URCaps → ＋**。
2. 進入 USB／`usbdisk` 目錄，選取 `.urcap` 檔。
3. 依提示安裝並重新啟動控制器。
4. **Program Robot → Installation → External Control**。
5. Host IP 填 `192.168.10.100`，Custom port 保留 `50002`。
6. 儲存 Installation。
7. 建立只含 **External Control** 節點的測試程式，儲存程式。

**Host IP 是電腦位址**；Network 頁面的 IP address 則是手臂自己的位址。

### 本次 1.0.6 載入失敗的原因

1.0.6 官方安裝檔在這台 CB3 開機時顯示 `unsupported major.minor version 52.0`。檢查下載檔的 class 版本為 `52`（Java 8），超過此控制器執行環境可載入的版本。改用 class 版本 `50`（Java 6）的 1.0.5 後成功載入。

| 官方安裝檔 | 本次下載檔 SHA-256 |
|---|---|
| 1.0.5 | `21ee6c9b4d8a64cf47ce2446233627deec0d2999a0440f4261155d79223b4901` |
| 1.0.6 | `93304c46a8c5470a3805123d04a804e7bf979b989760f73759f5bb74e1f893ef` |

這是本次下載資產與控制器的實測結果；未來發布檔若更換，應重新確認。

### EtherNet/IP Adapter 為何不能取代它

EtherNet/IP Adapter 是供 PLC/scanner 交換 I/O 與暫存器的工業通訊功能，與使用網路線連接是兩個概念。官方 ROS 驅動使用 RTDE、URScript 及反向控制連線。若沒有 PLC 使用需求，保留 Adapter 停用；其占用的輸入資源可能與 RTDE 衝突。[官方衝突說明](https://github.com/UniversalRobots/Universal_Robots_ROS_Driver/issues/204)

## 4 ROS 套件與獨立工作區

本次電腦已裝好 Jazzy、`ur_robot_driver`、`ur_calibration`、`ur_controllers`，所以沒有重新安裝整套 ROS。新電腦應先依官方文件安裝相符版本；常見套件入口是 `ros-jazzy-ur`。

先檢查來源與版本，尤其電腦若同時設定 NVIDIA／Isaac 套件來源，可能存在相同套件名稱、不同版本優先序：

```bash
dpkg-query -W 'ros-jazzy-ur*' 'ros-jazzy-hardware-interface' \
  'ros-jazzy-controller-manager' 'ros-jazzy-joint-state-broadcaster'
apt-cache policy ros-jazzy-ur-robot-driver ros-jazzy-ur-client-library
```

### 本次初始化錯誤及修復

原本的二進位驅動初始化時發生：

```text
basic_string::_M_create
free(): invalid pointer
```

乾淨 shell 中仍可重現。Dashboard 已連上，但硬體外掛未初始化，所以後續 spawner 等不到 controller manager。

本次將官方驅動與相關控制器放在 `~/ur5_real_ws`，針對現有系統函式庫重新編譯。重建後硬體初始化與校正檢查成功；再採用第 6 節的隔離 DDS 設定，控制器載入與狀態讀取也通過。結果支持二進位相容性是原始初始化問題的原因，但未逐一定位到特定 C++ 類別或相依庫。

官方來源及固定版本：

| 原始碼 | 版本或 commit |
|---|---|
| Universal_Robots_ROS2_Driver | 3.8.0，`409548c71b126652e4012a5f9bcfb0f914758bcc` |
| ros2_controllers | 4.36.0，`259c49ef0a514e7e99a2d9a7a9ebab58a082fea4` |
| ros2_control_cmake | `bebc51e0a410859fe01e9173cfdf5dc1e336c7a0` |

本次亦曾下載 ros2_control 4.42.2 原始碼供調查，但**沒有重建或載入它**；實際仍使用系統安裝的 controller manager、hardware interface 與 controller interface。

若要重現，僅在全新、尚不存在的工作區執行以下 clone 指令；已有本次工作區的電腦可直接使用第 6 節：

```bash
mkdir -p ~/ur5_real_ws/src
cd ~/ur5_real_ws/src

git clone --depth 1 --branch 3.8.0 \
  https://github.com/UniversalRobots/Universal_Robots_ROS2_Driver.git
git clone --depth 1 --branch 4.36.0 \
  https://github.com/ros-controls/ros2_controllers.git
git clone https://github.com/ros-controls/ros2_control_cmake.git
git -C ros2_control_cmake checkout bebc51e0a410859fe01e9173cfdf5dc1e336c7a0

cd ~/ur5_real_ws
source /opt/ros/jazzy/setup.bash
export CMAKE_BUILD_PARALLEL_LEVEL=2
export MAKEFLAGS=-j2

colcon build --executor sequential \
  --packages-select ros2_control_cmake \
  joint_state_broadcaster joint_trajectory_controller \
  forward_command_controller position_controllers velocity_controllers \
  effort_controllers force_torque_sensor_broadcaster pose_broadcaster \
  ur_controllers ur_robot_driver \
  --cmake-args -DCMAKE_BUILD_TYPE=RelWithDebInfo -DBUILD_TESTING=OFF
```

這些指令假設系統相依套件已存在。缺少相依時，先檢查 `rosdep check` 與套件來源，不要在共享電腦上盲目執行全面升級。不要把其他電腦的 `build/`、`install/`、`log/` 複製過來。

## 5 擷取實機校正資料

控制箱與手臂上電後執行；這一步不命令手臂移動：

```bash
source /opt/ros/jazzy/setup.bash
mkdir -p ~/ur_robot_config

ros2 launch ur_calibration calibration_correction.launch.py \
  robot_ip:=192.168.10.101 \
  target_filename:="$HOME/ur_robot_config/lab_ur_calibration.yaml"
```

看到 `Wrote output`、`Calibration correction done` 且程序正常結束，代表儲存成功。校正檔必須屬於目前這支手臂，不能借用另一支手臂的檔案。

## 6 啟動實機驅動與 ROS 環境

本 repo 的環境腳本預設載入 `~/ur5_real_ws`，與既有模擬工作區分開：

```bash
source scripts/real_robot_env.bash
bash scripts/start_ur5_readonly.bash
```

`start_ur5_readonly.bash` 使用真實硬體，但不啟用手臂運動控制器。此名稱表示啟動流程只用於狀態驗證，並非權限層級的唯讀保護；其他 ROS 節點仍可能呼叫寫入服務，因此此 ROS domain 只供可信任節點使用。

等同於以下啟動設定：

```bash
source /opt/ros/jazzy/setup.bash
source ~/ur5_real_ws/install/local_setup.bash
export ROS_DOMAIN_ID=61
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export FASTDDS_BUILTIN_TRANSPORTS=UDPv4

ros2 launch ur_robot_driver ur_control.launch.py \
  ur_type:=ur5 \
  robot_ip:=192.168.10.101 \
  reverse_ip:=192.168.10.100 \
  kinematics_params_file:="$HOME/ur_robot_config/lab_ur_calibration.yaml" \
  headless_mode:=false \
  activate_joint_controller:=false \
  launch_rviz:=false
```

每個操作終端機都必須載入相同環境。`LOCALHOST` 只限制 ROS 自動發現；驅動仍會透過有線網路連到 UR5。`UDPv4` 用於避開本機測試時出現的 DDS 停滯，尚未進一步拆分是哪一個 DDS 設定解決卡點。Domain 61 不是所有實驗室通用值，使用前需確認沒有其他人的控制系統共用。

## 7 在示教器建立控制連線

由現場操作人員確認底座、工具與負載、安全設定、工作範圍及急停，再完成正常上電與鬆煞車。載入**只有 External Control 節點**的程式，按 Play。

電腦應顯示：

```text
Calibration checked successfully.
Robot connected to reverse interface. Ready to receive control commands.
```

本流程使用 `headless_mode:=false`。不需要為了它切換成 headless 或尋找 e-Series 的 Remote Control 設定。

## 8 驗證狀態與控制通道

另一個終端機：

```bash
source scripts/real_robot_env.bash
ros2 topic echo /joint_states sensor_msgs/msg/JointState --once
ros2 control list_controllers
ros2 topic echo /io_and_status_controller/robot_program_running \
  std_msgs/msg/Bool --once
```

預期六個關節有真實位置、`joint_state_broadcaster` 為 `active`、`robot_program_running` 為 `true`，運動控制器為 `inactive`。JointState 中的 position 單位是 rad，velocity 是 rad/s；不要把 CB3 回報的 effort 直接當作已校正的關節力矩。

若只出現一次 `A message was lost`，它代表 ROS 訂閱端偵測漏收；不能單憑此訊息判定手臂斷線。若持續發生或資料停滯，先處理通訊穩定性，再做動作。

自寫節點訂閱 `robot_program_running`、`robot_mode`、`safety_mode` 時，本次 publisher 使用 **TRANSIENT_LOCAL**。要取得既存狀態，訂閱 QoS 也需配合，否則可能等不到只在變更時發布的值。

## 9 第一次小幅動作驗證

**有關節資料只證明讀取成功，反向連線只證明控制通道建立；實際移動還需要獨立驗證。**

本次經現場使用者確認周圍淨空、工具與負載設定、急停可及後，才執行第六軸 `wrist_3_joint` +1°，再返回測試開始位置。程式不具碰撞模型，1° 也可能使長工具掃過障礙物；每次實機動作都必須重新判斷現場。

提供的測試腳本預設**只做預檢**：

```bash
source scripts/real_robot_env.bash
python3 scripts/wrist_one_degree.py
```

只有現場操作人員重新確認安全、External Control 已按 Play，並明確同意這次動作後，才使用 `--execute`。腳本會暫時啟用 `scaled_joint_trajectory_controller`，讀取當下姿態，分兩段軌跡執行，確認結果後停用控制器。它不處理 MoveIt 規劃、夾爪或自動抓取。

本次結果：

| 項目 | 量測 |
|---|---:|
| 第六軸起點 | 0.07057548 rad |
| 第六軸 +1° 目標 | 0.08802877 rad |
| 第六軸到位量測 | 0.08810540 rad |
| 外移端點最大六軸誤差 | 0.00007663 rad |
| 返回後第六軸位置 | 0.07062341 rad |
| 返回第六軸誤差 | 約 0.00275° |
| 兩段 action 結果 | SUCCEEDED，error_code 0 |
| 結束後運動控制器 | inactive |

這證明此環境完成一次小幅實機關節控制，不代表 MoveIt、碰撞模型、抓取或 Cartesian 精度已驗收。

## 10 停止與下次恢復

1. 示教器按 Stop，停止 External Control 程式。
2. 驅動終端機按 Ctrl+C。
3. 依實驗室及 UR 操作流程關閉手臂與控制箱。
4. 下次先確認 IP、開機與安全狀態，載入本 repo 的環境，啟動驅動後再按 Play。

不要拔電源代替正常關機，不要自動清除 protective stop；應先找出原因。共享電腦只停止自己的精確程序，不使用 `killall` 或廣泛 `pkill`。

## 11 常見問題

| 現象 | 先查什麼 |
|---|---|
| ping 100% loss | 有線網卡是否有 `192.168.10.100/24`；route 是否誤走 Wi-Fi |
| URCap 開機無法啟動、52.0 | 此 CB3 改用已驗證的 External Control 1.0.5 |
| Play 後無法開始 External Control | 電腦驅動、Host IP、port、回連防火牆及 ROS 日誌 |
| `basic_string::_M_create` | 分離的二進位套件相容性問題；先用乾淨環境，再考慮隔離重建 |
| spawner 等不到服務 | 往前找 hardware init 是否已失敗；延長 timeout 不會修復崩潰 |
| init 成功但控制器載入卡住 | 本次以相同環境搭配 LOCALHOST、domain 61、UDPv4 通過 |
| script 顯示 program=False | 示教器 External Control 尚未執行或已停止，重新確認程式再按 Play |
| script 狀態是 None | 檢查 publisher QoS；不要把未知狀態當成安全 |
| FIFO RT scheduling 警告 | 本次不是初始化失敗主因；連續可靠控制仍需另行評估即時性 |

## 官方參考

- [Jazzy 驅動安裝](https://docs.universal-robots.com/Universal_Robots_ROS2_Documentation/jazzy/doc/ur_robot_driver/ur_robot_driver/doc/installation/installation.html)
- [CB3 與 URCap 設定](https://docs.universal-robots.com/Universal_Robots_ROS_Documentation/jazzy/doc/ur_client_library/doc/setup/robot_setup.html)
- [校正資料擷取](https://docs.universal-robots.com/Universal_Robots_ROS2_Documentation/jazzy/doc/ur_robot_driver/ur_robot_driver/doc/installation/robot_setup.html)
- [驅動啟動及中斷恢復](https://docs.universal-robots.com/Universal_Robots_ROS2_Documentation/jazzy/doc/ur_robot_driver/ur_robot_driver/doc/usage/startup.html)
- [External Control 官方原始碼](https://github.com/UniversalRobots/Universal_Robots_ExternalControl_URCap)
