# 修复: Painter_Stealth.exe 缺少 pyserial 模块

## 问题
打开 `Painter_Stealth.exe` 时显示错误:
```
未找到 pyserial 模块
建议: pip install pyserial
```

## 原因
PyInstaller 未将 `pyserial` 及其所有子模块包含进可执行文件，导致调用 `import serial` 或 `serial.tools.list_ports` 的代码无法工作。

## 修复方案

### 1. 在 venv 中安装 pyserial（如果尚未安装）
```bash
.\.venv\Scripts\python.exe -m pip install pyserial
```

结果:
```
Successfully installed pyserial-3.5
```

### 2. 将 pyserial 模块添加到 hiddenimports

**修改的文件:**
- `HeartopiaAutoPainter_stealth.spec`
- `build_stealth.py`

**原来:**
```python
hiddenimports=[
    ...
    'serial',
    'serial.tools',
    'serial.tools.list_ports',
],
```

**修改后（添加 Windows 特定模块）:**
```python
hiddenimports=[
    ...
    # pyserial 模块（COM 端口通信）
    'serial',
    'serial.tools',
    'serial.tools.list_ports',
    'serial.serialutil',
    'serial.win32',
    'serial.serialwin32',
    'serial.tools.list_ports_windows',
],
```

### 3. 重新构建
```bash
.\\.venv\Scripts\python.exe build_stealth.py
```

或

```bash
build_stealth.bat
```

## 需要包含的 pyserial 模块

| 模块 | 用途 |
|------|------|
| `serial` | pyserial 核心模块 |
| `serial.tools` | 串口工具包 |
| `serial.tools.list_ports` | 列出可用 COM 端口 |
| `serial.serialutil` | 串口工具和基类 |
| `serial.win32` | Windows 特定串口函数 |
| `serial.serialwin32` | Windows 串口实现 |
| `serial.tools.list_ports_windows` | Windows COM 端口枚举 |

## 测试

### 测试 pyserial 已安装:
```bash
.\\.venv\Scripts\python.exe -c "import serial; print('pyserial version:', serial.__version__)"
```

预期结果:
```
pyserial version: 3.5
```

### 构建后测试:
1. 使用 `build_stealth.bat` 或 `build_stealth.py` 构建程序
2. 打开 `dist\Painter_Stealth.exe`
3. 进入"节奏 / 可靠性"标签页
4. 按 🔄（刷新端口）按钮
5. 确认没有关于 pyserial 的错误弹窗

## 相关问题

### 如果构建仍显示 pyserial 错误:
1. 确认 venv 使用正确的 Python
2. 删除 `build/` 和 `dist/` 后重新构建:
   ```bash
   rmdir /s /q build
   rmdir /s /q dist
   build_stealth.bat
   ```

### 如果 COM 端口不显示:
- 确认 Arduino/ESP32 已连接
- 在设备管理器中检查有哪些 COM 端口
- 再次刷新端口

## 与其他修复的关联

此修复与以下内容配合使用:
- ✅ 从 `mouse_config.json` 加载配置（已在 `FIX_ENHANCED_TIMING_CONFIG_LOAD.md` 中修复）
- ✅ 保存 Arduino 端口到 `mouse_config.json`
- ✅ 自动检测 Arduino 端口（🔄 按钮）

---
**注意:** pyserial 用于:
- 扫描 COM 端口
- 连接 Arduino/ESP32
- 通过串口发送鼠标移动命令
# แก้ไข: Painter_Stealth.exe ขาด pyserial Module

## ปัญหา
เมื่อเปิด `Painter_Stealth.exe` จะแสดง error:
```
ไม่พบโมดูล pyserial
คำแนะนำ: pip install pyserial
```

## สาเหตุ
PyInstaller ไม่ได้ include `pyserial` และ sub-modules ทั้งหมดเข้าไปใน executable ทำให้โค้ดที่เรียกใช้ `import serial` หรือ `serial.tools.list_ports` ทำงานไม่ได้

## การแก้ไข

### 1. ติดตั้ง pyserial ใน venv (ถ้ายังไม่ได้ติดตั้ง)
```bash
.\.venv\Scripts\python.exe -m pip install pyserial
```

ผลลัพธ์:
```
Successfully installed pyserial-3.5
```

### 2. เพิ่ม pyserial modules ลง hiddenimports

**ไฟล์ที่แก้ไข:**
- `HeartopiaAutoPainter_stealth.spec`
- `build_stealth.py`

**เดิม:**
```python
hiddenimports=[
    ...
    'serial',
    'serial.tools',
    'serial.tools.list_ports',
],
```

**ใหม่ (เพิ่ม Windows-specific modules):**
```python
hiddenimports=[
    ...
    # pyserial modules (COM port communication)
    'serial',
    'serial.tools',
    'serial.tools.list_ports',
    'serial.serialutil',
    'serial.win32',
    'serial.serialwin32',
    'serial.tools.list_ports_windows',
],
```

### 3. Build ใหม่
```bash
.\\.venv\Scripts\python.exe build_stealth.py
```

หรือ

```bash
build_stealth.bat
```

## pyserial Modules ที่ต้อง Include

| Module | วัตถุประสงค์ |
|--------|--------------|
| `serial` | Core pyserial module |
| `serial.tools` | Serial port tools package |
| `serial.tools.list_ports` | List available COM ports |
| `serial.serialutil` | Serial utilities and base classes |
| `serial.win32` | Windows-specific serial functions |
| `serial.serialwin32` | Windows serial port implementation |
| `serial.tools.list_ports_windows` | Windows COM port enumeration |

## การทดสอบ

### ทดสอบว่า pyserial ถูกติดตั้ง:
```bash
.\\.venv\Scripts\python.exe -c "import serial; print('pyserial version:', serial.__version__)"
```

ผลลัพธ์ที่คาดหวัง:
```
pyserial version: 3.5
```

### ทดสอบหลัง build:
1. Build โปรแกรมด้วย `build_stealth.bat` หรือ `build_stealth.py`
2. เปิด `dist\Painter_Stealth.exe`
3. ไปที่ tab "จังหวะ / ความน่าเชื่อถือ"
4. กดปุ่ม 🔄 (Refresh ports)
5. ตรวจสอบว่าไม่มี error popup เกี่ยวกับ pyserial

## ปัญหาที่เกี่ยวข้อง

### ถ้า build ยังแสดง error pyserial:
1. ตรวจสอบว่า venv ใช้ Python ที่ถูกต้อง
2. ลบ `build/` และ `dist/` แล้ว build ใหม่:
   ```bash
   rmdir /s /q build
   rmdir /s /q dist
   build_stealth.bat
   ```

### ถ้า COM ports ไม่แสดง:
- ตรวจสอบว่า Arduino/ESP32 เชื่อมต่ออยู่
- ตรวจสอบใน Device Manager ว่ามี COM port ไหนแสดงอยู่
- ลอง refresh ports อีกครั้ง

## ความสัมพันธ์กับการแก้ไขอื่น

การแก้ไขนี้ทำงานร่วมกับ:
- ✅ การโหลด config จาก `mouse_config.json` (แก้ไขแล้วใน `FIX_ENHANCED_TIMING_CONFIG_LOAD.md`)
- ✅ การบันทึก Arduino port ลง `mouse_config.json`
- ✅ Auto-detect Arduino ports (🔄 button)

---
**หมายเหตุ:** pyserial จำเป็นสำหรับ:
- การสแกนหา COM ports
- การเชื่อมต่อกับ Arduino/ESP32
- การส่งคำสั่ง mouse movement ผ่าน serial port
