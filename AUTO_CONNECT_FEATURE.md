# 🔌 自动连接硬件鼠标功能

## 📋 概述

**自动连接**功能会在程序启动时**自动检测并连接硬件鼠标**

---

## ✨ 工作流程

### 1. 程序启动时 (`python main.py`)

程序按以下顺序执行：

1. 加载 config.json
2. 检查 `use_hardware_mouse` 是否开启
3. 如果开启 → **自动检测 Arduino/ESP32**
4. 尝试连接
5. 在控制台显示结果
6. **在 UI 中显示弹窗通知**

---

## 🎨 弹窗通知

### ✅ 连接成功

```
╔════════════════════════════════════════╗
║      🎮 硬件鼠标                       ║
╠════════════════════════════════════════╣
║ ✅ 硬件鼠标连接成功!                    ║
║                                        ║
║ 端口: COM3                             ║
║ 版本: 1.1.0 (2026-07-14)               ║
║ 状态: commands=0, moves=0, clicks=0    ║
║                                        ║
║ 🎨 已准备好以最高安全性绘画!           ║
╚════════════════════════════════════════╝
```

### ⚠️ 未找到 Arduino

```
╔════════════════════════════════════════╗
║      ⚠️ 硬件鼠标                       ║
╠════════════════════════════════════════╣
║ ❌ 未找到 Arduino/ESP32                ║
║                                        ║
║ 请检查:                                ║
║   1. Arduino 已通过 USB 连接           ║
║   2. 已安装驱动程序                    ║
║   3. 检查设备管理器 (Windows)          ║
║                                        ║
║ 或在 mouse_config.json 中设置端口      ║
╚════════════════════════════════════════╝
```

### ⚠️ 连接失败

```
╔════════════════════════════════════════╗
║      ⚠️ 硬件鼠标                       ║
╠════════════════════════════════════════╣
║ ⚠️ 连接 COM3 失败                      ║
║                                        ║
║ [错误详情]                             ║
║                                        ║
║ 将使用 PyAutoGUI 替代                  ║
╚════════════════════════════════════════╝
```

---

## 📝 控制台输出

### 硬件鼠标关闭时

```
[INFO] Hardware Mouse: Disabled
```

### 开启但未找到 Arduino 时

```
[INFO] Hardware Mouse: Enabled - Testing connection...
[INFO] Auto-detecting Arduino/ESP32...
[WARNING] Arduino/ESP32 not detected
[INFO] Please check:
  1. Arduino is plugged in via USB
  2. Drivers are installed
  3. Check Device Manager for COM port
[INFO] You can manually set port in mouse_config.json
```

### 连接成功时

```
[INFO] Hardware Mouse: Enabled - Testing connection...
[INFO] Connecting to COM3...
[SUCCESS] ✓ Hardware Mouse connected!
[INFO] Port: COM3
[INFO] Version: 1.1.0
[SUCCESS] ✓ Ping successful
[INFO] Device stats: {'commands': 0, 'moves': 0, 'clicks': 0, 'delay': 0}
[INFO] Connection test complete - ready to use!
```

---

## ⚙️ 配置

### config.json

```json
{
  "use_hardware_mouse": true,
  "hardware_mouse_port": null,
  "hardware_mouse_auto_detect": true
}
```

| 变量 | 值 | 说明 |
|--------|-----|---------|
| `use_hardware_mouse` | `true` / `false` | 开启/关闭硬件鼠标 |
| `hardware_mouse_port` | `"COM3"` / `null` | 指定端口，或设为 `null` 自动检测 |
| `hardware_mouse_auto_detect` | `true` / `false` | 开启/关闭自动检测 |

### mouse_config.json

```json
{
  "arduino_port": "COM3"
}
```

如果在 mouse_config.json 中设置了 `arduino_port`，将优先使用该端口

---

## 🔄 端口查找顺序

1. 检查 `config.json` → `hardware_mouse_port`
2. 如果没有 → 检查 `mouse_config.json` → `arduino_port`
3. 如果都没有 → **自动检测**（查找 Arduino/Leonardo/ESP32）

---

## 🎯 使用场景

### 场景1：使用硬件鼠标

1. 将 Arduino 插入 USB
2. 打开 `config.json`
3. 设置 `"use_hardware_mouse": true`
4. 运行 `python main.py`
5. **弹窗显示连接成功** ✅

### 场景2：没有 Arduino

1. 打开 `config.json`
2. 设置 `"use_hardware_mouse": true`
3. 运行 `python main.py`（未插入 Arduino）
4. **弹窗提示未找到 Arduino** ⚠️
5. 程序自动使用 PyAutoGUI 替代

### 场景3：关闭硬件鼠标

1. 打开 `config.json`
2. 设置 `"use_hardware_mouse": false`
3. 运行 `python main.py`
4. **无弹窗**（直接使用 PyAutoGUI）

---

## 🛠️ 故障排除

### 弹窗未显示

**原因**: `use_hardware_mouse: false`

**解决方法**:
```json
{
  "use_hardware_mouse": true
}
```

### 找不到 Arduino

**原因**: 
- Arduino 未连接
- 驱动程序未安装
- 端口错误

**解决方法**:
1. 检查设备管理器 (Windows)
2. 查找 COM 端口（如 COM3, COM4）
3. 在 `mouse_config.json` 中设置:
   ```json
   {
     "arduino_port": "COM3"
   }
   ```

### 连接失败

**原因**:
- 固件未上传
- 端口被其他程序占用
- Arduino 损坏

**解决方法**:
1. 上传固件: `cd esp32 && upload.bat`
2. 关闭占用 COM 端口的程序（Arduino IDE, 串口监视器）
3. 拔出并重新插入 Arduino

---

## 💻 技术细节

### 函数流程

```python
main.py
  └─> app.run()
       ├─> QtWidgets.QApplication([])
       ├─> _test_hardware_mouse_connection()  # ← 新函数
       │    ├─> load_config()
       │    ├─> check use_hardware_mouse
       │    ├─> find_arduino_port()
       │    ├─> HardwareMouse().connect()
       │    └─> return result dict
       ├─> MainWindow()
       ├─> w.show()
       └─> QTimer.singleShot(500, show_popup)  # ← 显示弹窗
```

### 返回结果字典

```python
{
    'success': bool,      # 连接成功则为 True
    'enabled': bool,      # 配置中硬件鼠标已开启则为 True
    'port': str | None,   # COM 端口 (例如 "COM3")
    'version': str | None, # 固件版本 (例如 "1.1.0")
    'message': str | None  # 弹窗显示的消息
}
```

---

## 🎉 结果

### ✅ 优点

1. **无需担心**: 立即知道是否连接成功
2. **节省时间**: 无需手动检查
3. **易于使用**: 插入 Arduino → 启动程序 → 完成!
4. **回退机制**: 连接失败时自动使用 PyAutoGUI 替代

### 📊 用户体验

```
插入 Arduino
    ↓
启动程序 (python main.py)
    ↓
[加载画面 0.5 秒]
    ↓
✅ 弹窗: "连接成功!"
    ↓
点击确定
    ↓
立即开始使用!
```

---

## 📚 相关文档

- `QUICKSTART_ESP32.md` - 入门指南
- `ESP32_INTEGRATION_TASKS.md` - 任务计划
- `mouse_config.json` - 配置文件
- `src/heartopia_painter/app.py` - 源代码

---

## 🔮 未来改进

- [ ] 在弹窗中添加"重新连接"按钮
- [ ] 显示所有检测到的端口列表
- [ ] 记录连接日志
- [ ] UI 中的状态指示器（绿色 = 已连接）

---

**版本**: 1.0  
**日期**: 2026年7月15日  
**开发者**: Beer-Studio  

**状态**: ✅ 生产就绪
