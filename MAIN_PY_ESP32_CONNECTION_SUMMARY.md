# `main.py` 与 ESP 硬件点击连接说明

本文档总结了程序在使用**软件移动光标 + ESP/Arduino 点击**模式时的调用路径，不改变 Logitech 鼠标或 USB 检测的原有逻辑。

## 简要总结

`main.py` 是一个启动器，不会自己打开 COM 端口。真正连接 ESP 的位置是 `src/heartopia_painter/hardware_mouse.py` 中的 `HardwareMouse`。

```text
main.py
  -> app.run(...)
  -> MainWindow 创建 PainterOptions
  -> paint_grid()
  -> _create_mouse_controller()
  -> HardwareMouse.connect()
  -> ESP 接收 D/U 用于点击
```

Logitech 是 Windows 已使用的 HID 鼠标，程序通过 PyAutoGUI/pynput 移动光标，而 ESP 仅接收鼠标按下和释放命令。

## 如何启用

```powershell
python main.py --hardware-click --port COM6 --baudrate 115200
```

`main.py` 中的选项:

| 参数 | 功能 |
|------|------|
| `--hardware-click` | 启用 ESP 点击模式 |
| `--port COM6` | 指定 ESP 的 COM 端口（仅当前会话） |
| `--baudrate 115200` | 串口速度; 默认值为 `115200` |

如果未指定 `--port`，系统按以下顺序使用:

1. 命令行的端口
2. `config.json` 中的 `hardware_mouse_port`
3. `mouse_config.json` 中的 `arduino_port`

## `main.py` 中的步骤

当没有 `--arduino-example` 时，`main()` 会调用 `_run_gui()` 并传递参数给 `app.run()`:

```python
_run_gui(
    hardware_click=args.hardware_click,
    port=args.port,
    baudrate=args.baudrate,
)
```

然后 `app.py` 将值传入 `PainterOptions`:

```python
hardware_click_only=True
hardware_mouse_port="COM6"
hardware_mouse_baudrate=115200
```

这些值仅覆盖当前会话，不会覆盖原有配置。

## 真正连接 ESP 的位置

在 `paint.py` 中，当 `hardware_click_only=True` 时，系统创建 `HardwareMouseConfig` 然后调用:

```python
hardware_click.connect()
```

`HardwareMouse.connect()` 的工作流程:

1. 使用指定的端口、波特率和超时时间打开串口
2. 等待设备在打开 COM 后重置
3. 读取并清除启动消息，如 `READY` 和 `VERSION`
4. 发送 `V` 命令读取固件版本（如果有）
5. 设置状态 `connected=True`
6. 为支持 ping 的固件启动健康监控

在 `app.py` 的启动预检中，如果配置中 `use_hardware_mouse` 已开启，系统会在显示 GUI 之前调用 `connect()`、`ping()` 和 `get_status()` 进行检查。

> 注意: 当仅使用 `--hardware-click` 时，真正的连接发生在通过 `_create_mouse_controller()` 开始绘画/擦除时。如果原配置未开启 `use_hardware_mouse`，启动预检可能显示硬件鼠标已禁用，但绘画时仍会使用 CLI 传递的端口进行连接。

## 点击步骤

当光标被程序移动到目标位置后:

```text
MouseController.press()
  -> HardwareMouse.press()
  -> 发送 D\n
MouseController.release()
  -> HardwareMouse.release()
  -> 发送 U\n
```

ESP 需要在每个命令后回复 `OK`。如果在按下期间发生异常，系统使用 `finally` 尝试发送 `U` 以防止按钮卡住。

在此模式下:

- 不向 ESP 发送 `M` 或 `MS` 命令
- 不使用 ESP 移动光标
- 关闭点击位置随机性以保持坐标精确
- 在发送 `D` 前检查硬件点击设备是否仍然 `connected`
- 如果 ESP 断开或不响应，系统抛出错误并停止绘画
- 没有回退到软件点击的机制

## 命令行检查

检查串口端口列表:

```powershell
python main.py --arduino-example 1
```

测试连接和 `P -> PONG` 而不打开 GUI:

```powershell
python main.py --arduino-example 3 --port COM6
```

测试真实的 `HardwareMouse` 并读取状态:

```powershell
python main.py --arduino-example 5 --port COM6
```

## Logitech 与 ESP 的分工

| 设备 | 在 `--hardware-click` 模式中的职责 |
|------|------|
| Logitech/Windows HID | 接收来自 PyAutoGUI/pynput 的光标移动 |
| ESP/Arduino 串口 HID | 接收 `D` 和 `U` 进行按下/释放点击 |
| `main.py` | 接收参数并将运行时选项传递给应用 |

因此 `main.py` 不会通过 COM 连接 Logitech，也不在此模式下修改 Logitech 检测逻辑。

## 固件限制

`esp32/Arduino_Mouse/Arduino_Mouse.ino` 当前使用 `Mouse.h`，主要针对 Arduino Leonardo/Pro Micro（ATmega32U4）。如果使用 ESP32，需要是支持原生 USB HID 的型号和 Arduino core。

## 主要参考文件

- [`main.py`](main.py)
- [`app.py`](src/heartopia_painter/app.py)
- [`paint.py`](src/heartopia_painter/paint.py)
- [`enhanced_paint.py`](src/heartopia_painter/enhanced_paint.py)
- [`hardware_mouse.py`](src/heartopia_painter/hardware_mouse.py)
- [`Arduino_Mouse.ino`](esp32/Arduino_Mouse/Arduino_Mouse.ino)
# `main.py` และการเชื่อมต่อ ESP สำหรับ Hardware Click

เอกสารนี้สรุป call path ปัจจุบันของโปรแกรมเมื่อใช้โหมด **โปรแกรมขยับ cursor + ESP/Arduino คลิก** โดยไม่เปลี่ยน logic ของเมาส์ Logitech หรือ USB detection เดิม

## สรุปสั้น

`main.py` เป็น launcher ไม่ได้เปิด COM port เอง จุดที่เชื่อมต่อ ESP จริงคือ `HardwareMouse` ใน `src/heartopia_painter/hardware_mouse.py`

```text
main.py
  -> app.run(...)
  -> MainWindow สร้าง PainterOptions
  -> paint_grid()
  -> _create_mouse_controller()
  -> HardwareMouse.connect()
  -> ESP รับ D/U สำหรับคลิก
```

Logitech เป็นเมาส์ HID ที่ Windows ใช้งานอยู่แล้ว โปรแกรมจึงขยับ cursor ผ่าน PyAutoGUI/pynput ส่วน ESP รับเฉพาะคำสั่งกดและปล่อยปุ่มเมาส์

## วิธีเปิดใช้งาน

```powershell
python main.py --hardware-click --port COM6 --baudrate 115200
```

ตัวเลือกใน `main.py`:

| Argument | หน้าที่ |
|---|---|
| `--hardware-click` | เปิดโหมดให้ ESP เป็นผู้คลิก |
| `--port COM6` | ระบุ COM port ของ ESP แบบ session-only |
| `--baudrate 115200` | ความเร็ว serial; ค่าเริ่มต้นคือ `115200` |

ถ้าไม่ระบุ `--port` ระบบจะใช้ค่าตามลำดับนี้:

1. port จาก command line
2. `config.json` ที่ `hardware_mouse_port`
3. `mouse_config.json` ที่ `arduino_port`

## ขั้นตอนใน `main.py`

เมื่อไม่มี `--arduino-example`, `main()` จะเรียก `_run_gui()` และส่งค่าไปยัง `app.run()`:

```python
_run_gui(
    hardware_click=args.hardware_click,
    port=args.port,
    baudrate=args.baudrate,
)
```

จากนั้น `app.py` ส่งค่าเข้า `PainterOptions` เป็น:

```python
hardware_click_only=True
hardware_mouse_port="COM6"
hardware_mouse_baudrate=115200
```

ค่าเหล่านี้เป็น override เฉพาะ session และไม่เขียนทับ config เดิม

## จุดที่เชื่อมต่อ ESP จริง

ใน `paint.py` เมื่อ `hardware_click_only=True` ระบบจะสร้าง `HardwareMouseConfig` แล้วเรียก:

```python
hardware_click.connect()
```

`HardwareMouse.connect()` ทำงานดังนี้:

1. เปิด serial ด้วย port, baudrate และ timeout ที่กำหนด
2. รออุปกรณ์ reset หลังเปิด COM
3. อ่านและล้าง startup messages เช่น `READY` และ `VERSION`
4. ส่งคำสั่ง `V` เพื่ออ่าน firmware version ถ้ามี
5. ตั้งสถานะ `connected=True`
6. เริ่ม health monitor สำหรับ firmware ที่รองรับ ping

ใน startup preflight ของ `app.py` ถ้า `use_hardware_mouse` ใน config เปิดอยู่ ระบบจะเรียก `connect()`, `ping()` และ `get_status()` เพื่อตรวจสอบก่อนแสดง GUI ด้วย

> หมายเหตุ: เมื่อใช้ `--hardware-click` อย่างเดียว การเชื่อมต่อที่จำเป็นจริงจะเกิดตอนเริ่ม paint/erase ผ่าน `_create_mouse_controller()` หาก config เดิมไม่ได้เปิด `use_hardware_mouse` startup preflight อาจแสดงว่า Hardware Mouse disabled แต่การวาดจะยัง connect ด้วย port ที่ส่งผ่าน CLI ได้

## ขั้นตอนคลิก

เมื่อ cursor ถูกโปรแกรมขยับไปยังตำแหน่งเป้าหมายแล้ว:

```text
MouseController.press()
  -> HardwareMouse.press()
  -> ส่ง D\\n
MouseController.release()
  -> HardwareMouse.release()
  -> ส่ง U\\n
```

ESP ต้องตอบ `OK` หลังแต่ละคำสั่ง ถ้าเกิด exception ระหว่างช่วงกด ระบบใช้ `finally` เพื่อพยายามส่ง `U` ป้องกันปุ่มค้าง

ในโหมดนี้:

- ไม่ส่งคำสั่ง `M` หรือ `MS` ไปยัง ESP
- ไม่ใช้ ESP ขยับ cursor
- ปิด click-position randomness เพื่อรักษาพิกัดเดิม
- ตรวจว่า hardware click device ยัง `connected` ก่อนส่ง `D`
- ถ้า ESP หลุดหรือไม่ตอบ ระบบ raise error และหยุดการวาด
- ไม่มี fallback ไปคลิกด้วย software

## การตรวจสอบแบบ command line

ตรวจรายการ serial port:

```powershell
python main.py --arduino-example 1
```

ทดสอบการเชื่อมต่อและ `P -> PONG` โดยไม่เปิด GUI:

```powershell
python main.py --arduino-example 3 --port COM6
```

ทดสอบ `HardwareMouse` จริงและอ่าน status:

```powershell
python main.py --arduino-example 5 --port COM6
```

## Logitech กับ ESP แยกหน้าที่กันอย่างไร

| อุปกรณ์ | หน้าที่ในโหมด `--hardware-click` |
|---|---|
| Logitech/Windows HID | รับการเคลื่อน cursor จาก PyAutoGUI/pynput |
| ESP/Arduino serial HID | รับ `D` และ `U` เพื่อกด/ปล่อยคลิก |
| `main.py` | รับ arguments และส่ง runtime options ต่อไปยัง app |

ดังนั้น `main.py` ไม่ได้เปิด connection กับ Logitech ผ่าน COM และไม่มีการแก้ logic Logitech detection ในโหมดนี้

## ข้อจำกัดของ firmware

ไฟล์ `esp32/Arduino_Mouse/Arduino_Mouse.ino` ปัจจุบันใช้ `Mouse.h` และระบุ board หลักเป็น Arduino Leonardo/Pro Micro (ATmega32U4) หากใช้ ESP32 จริง ต้องเป็นรุ่นและ Arduino core ที่รองรับ native USB HID ตาม firmware ที่ติดตั้งอยู่

## ไฟล์อ้างอิงหลัก

- [`main.py`](main.py)
- [`app.py`](src/heartopia_painter/app.py)
- [`paint.py`](src/heartopia_painter/paint.py)
- [`enhanced_paint.py`](src/heartopia_painter/enhanced_paint.py)
- [`hardware_mouse.py`](src/heartopia_painter/hardware_mouse.py)
- [`Arduino_Mouse.ino`](esp32/Arduino_Mouse/Arduino_Mouse.ino)
