# 🚀 ESP32 快速入门手册 - 中文版

## ⚡ 3 步开始（15 分钟）

---

## 📦 需要准备的东西

### 设备（选 1 种）:
- ✅ **Arduino Leonardo**（~300 元）- 简单，容易找到
- ✅ **ESP32-S3**（~150 元）- **推荐！** 更便宜，更好
- ✅ **SparkFun Pro Micro**（~400 元）- 体积小

### 购买渠道:
- 🛒 **淘宝/京东**: 搜索"Arduino Leonardo"或"ESP32-S3"
- 🛒 **速卖通**: 100-200 元（2-4 周配送）
- 🛒 **当地电子商店**

---

## ⚙️ 步骤 1: 安装 Arduino

### 1.1 下载 Arduino IDE

前往: https://www.arduino.cc/en/software

- 点击 **Windows** → 下载
- 按常规安装（一直点 Next）

### 1.2 将 Arduino 插入电脑

- 使用 USB 线（必须是**数据线**而非仅充电线）
- Windows 会自动安装驱动

### 1.3 查找 COM 端口号

**方法 1: 使用设备管理器**
1. 按 Windows + X
2. 选择 **"设备管理器"**
3. 展开 **"端口（COM 和 LPT）"**
4. 找到 **"Arduino Leonardo"** 或 **"USB Serial Device"**
5. 记下编号，如 **COM3**、**COM4**

**方法 2: 使用命令**
```cmd
python -m serial.tools.list_ports
```

---

## 📤 步骤 2: 上传代码

### 2.1 打开 Arduino IDE

### 2.2 设置开发板
- **Tools** → **Board** → 选择:
  - Arduino Leonardo（如果使用 Leonardo）
  - ESP32S3 Dev Module（如果使用 ESP32-S3）

### 2.3 选择端口
- **Tools** → **Port** → 选择 **COM3**（或你找到的端口）

### 2.4 打开文件
- **File** → **Open**
- 前往: `esp32\Arduino_Mouse\Arduino_Mouse.ino`

### 2.5 上传
- 点击左上角的 **→**（上传）按钮
- 等待 10-30 秒
- 应看到: **"Done uploading"**

**如果上传失败:**
- 快速按 Arduino 上的 **Reset** 按钮 2 次（进入 Bootloader 模式）
- 尝试更换 USB 端口
- 关闭 Arduino IDE 串口监视器

---

## ✅ 步骤 3: 测试工作

### 3.1 运行测试命令

打开命令提示符:
```cmd
python -m heartopia_painter.hardware_mouse
```

### 3.2 预期结果:

```
Hardware Mouse Controller - Test
==================================================

Available serial ports:
  1. COM3
     Description: Arduino Leonardo
     Manufacturer: Arduino LLC

Auto-detecting Arduino...
Found Arduino at: COM3

Connecting...
Connected: <HardwareMouse connected=COM3 version=1.1.0>

✓ All tests passed!
```

**如果看到此消息 = 成功了！** 🎉

---

## 🎨 步骤 4: 在程序中启用

### 4.1 打开 Painter 应用

```cmd
python main.py
```

或双击: `dist\Painter_Stealth.exe`

### 4.2 进入"节奏 / 可靠性"标签页

### 4.3 启用功能:

#### 第 1 部分: 增强时序
- ☑ **开启增强时序**
- 配置: **默认**（推荐）

#### 第 2 部分: 硬件鼠标
- ☑ **使用硬件鼠标（ESP32/Arduino）**
- 端口: **COM3**（输入你找到的端口）

#### 第 3 部分: 真实感功能（建议全部开启）
- ☑ **位置抖动**（位置随机性 ±25px）
- ☑ **微暂停**（偶尔短暂停顿）
- ☑ **疲劳模拟**（随时间变慢）
- ☑ **随机休息**（随机暂停 2-8 秒）
- ⬜ **失误模拟**（偶尔点错 - 不推荐如果需要速度）

### 4.4 点击"立即绘画"按钮

---

## 🎯 推荐配置

### 🏃 快速（高风险）
```
- 基础延迟: 0.03s
- 点击时长: 0.03s
- 移动: 0.2s
- 适用于: 测试、快速绘画
- 安全级别: ⚠️ 中等
```

### ✅ 默认（标准 - 推荐！）
```
- 基础延迟: 0.05s
- 点击时长: 0.05s
- 移动: 0.3s
- 适用于: 正常使用
- 安全级别: ✅ 高
```

### 🛡️ 谨慎（最安全）
```
- 基础延迟: 0.10s
- 点击时长: 0.08s
- 移动: 0.5s
- 适用于: 非常严格的游戏
- 安全级别: ✅✅ 最高
```

---

## 🔧 常见问题解决

### ❌ 找不到 Arduino

**解决方法:**
1. 检查 USB 线（必须是数据线）
2. 尝试其他 USB 端口
3. 拔掉再重新插入
4. 重启电脑
5. 从 arduino.cc 安装 Arduino Leonardo 驱动

**检查命令:**
```cmd
python -m serial.tools.list_ports
```

---

### ❌ 上传失败

**错误信息:**
```
avrdude: ser_open(): can't open device
```

**解决方法:**
1. 关闭 Arduino IDE 串口监视器
2. 关闭使用 COM 端口的程序
3. 快速按 Arduino 上的 **Reset** 按钮 2 次
4. 立即重新上传（8 秒内）

---

### ❌ 鼠标不移动

**检查:**
1. Arduino 上的 LED 灯是否亮？
2. 设备管理器中是否看到"Arduino Leonardo"？
3. 上传是否成功？

**解决方法:**
```cmd
# 测试移动
python -c "from heartopia_painter.hardware_mouse import HardwareMouse; import time; m = HardwareMouse(); m.connect(); m.move(100, 0); time.sleep(1); m.move(-100, 0)"
```

---

### ❌ "Permission Denied" 或 "Access Denied"

**原因:** 有其他程序正在使用 COM 端口

**解决方法:**
1. 关闭 Arduino IDE
2. 关闭所有串口监视器
3. 关闭其他 Python 程序
4. 重试

---

## 📊 安全性对比

| 模式 | 速度 | 安全性 | 适用于 |
|------|------|--------|--------|
| **仅 PyAutoGUI** | ⚡⚡⚡ 100% | ⚠️ 低 | 仅测试 |
| **+ 延迟系统** | ⚡⚡ 80% | ⚠️ 中等 | 一般游戏 |
| **+ 硬件鼠标** | ⚡⚡ 85% | ✅ 高 | 安全游戏 |
| **+ 所有功能** | ⚡ 70% | ✅✅ 最高 | **推荐！** |

---

## ⚙️ 高级设置（mouse_config.json）

高级用户可修改文件:
```
mouse_config.json
```

### 配置示例:

```json
{
  "arduino_port": "COM3",
  "click_randomness_px": 25,
  
  "enable_fatigue": true,
  "fatigue_slowdown_per_100_actions": 0.02,
  
  "enable_breaks": true,
  "break_probability_per_100_actions": 0.15,
  "break_min_actions": 50,
  "break_max_actions": 200,
  "break_duration_seconds_min": 2.0,
  "break_duration_seconds_max": 8.0,
  
  "enable_mistakes": false,
  "mistake_probability": 0.01,
  
  "session_time_limit_hours": 3.0,
  "dpi_calibration": 1.0
}
```

### 各项含义:

| 参数 | 推荐值 | 说明 |
|------|--------|------|
| `arduino_port` | "COM3" | Arduino 端口 |
| `click_randomness_px` | 25 | 点击随机性 ±25 像素 |
| `enable_fatigue` | true | 随时间疲劳 |
| `fatigue_slowdown_per_100_actions` | 0.02 | 每 100 次点击慢 2% |
| `enable_breaks` | true | 随机休息 |
| `break_probability_per_100_actions` | 0.15 | 每 100 次点击 15% 几率休息 |
| `break_duration_seconds_min` | 2.0 | 最短休息 2 秒 |
| `break_duration_seconds_max` | 8.0 | 最长休息 8 秒 |
| `enable_mistakes` | false | 模拟点击错误 |
| `session_time_limit_hours` | 3.0 | 限制 3 小时 |

---

## 🎮 使用技巧

### ✅ 应该做:
1. 使用"默认"或"谨慎"配置
2. 开启所有功能（除了失误）
3. 设置 2-3 小时时间限制
4. 每 3 小时休息（或系统停止时）
5. 每次使用前检查 Arduino

### ❌ 不应该做:
1. 长时间使用"快速"配置
2. 关闭真实感功能
3. 连续绘画超过 4 小时
4. 整夜放任不管
5. 在同一台电脑上同时使用多个账号

---

## 📞 需要帮助？

### 更多文档:
- `ESP32_INTEGRATION_GUIDE.md` - 完整指南（英文）
- `DELAY_SYSTEM_README.md` - 延迟系统详解
- `esp32/README_SETUP.txt` - ESP32 设置

### 实用命令:

**测试 Arduino:**
```cmd
python -m heartopia_painter.hardware_mouse
```

**查看所有端口:**
```cmd
python -m serial.tools.list_ports
```

**运行程序:**
```cmd
python main.py
```

**构建 EXE:**
```cmd
build_stealth.bat
```

---

## ✅ 就绪检查清单

开始绘画前，确认:

- [ ] 已购买 Arduino Leonardo / ESP32
- [ ] 已安装 Arduino IDE
- [ ] 代码上传成功（看到"Done uploading"）
- [ ] 测试通过（`python -m heartopia_painter.hardware_mouse`）
- [ ] 已确认 COM 端口（如 COM3）
- [ ] 已在应用中启用增强时序
- [ ] 已启用硬件鼠标
- [ ] 已输入端口
- [ ] 已选择默认配置
- [ ] 已勾选所有功能（位置抖动、微暂停、疲劳、休息）
- [ ] 测试绘画成功

**如果全部勾选 = 已可使用！** 🚀

---

## 🎉 恭喜！

您已准备好使用 **硬件鼠标**！

### 获得的优势:
- ✅ 几乎无法被检测
- ✅ 移动像真人一样自然
- ✅ 节奏像真正的人类
- ✅ 不被反作弊系统封禁

### 开始绘画吧！🎨

---

**版本**: 1.0  
**最后更新**: 2026年7月15日  
**开发者**: Beer-Studio  
**状态**: ✅ 可用

**有问题？** 查看: `docs/technical/ESP32_INTEGRATION_GUIDE.md`
# 🚀 คู่มือเริ่มต้นใช้งาน ESP32 - ฉบับภาษาไทย

## ⚡ เริ่มต้นใน 3 ขั้นตอน (15 นาที)

---

## 📦 สิ่งที่ต้องเตรียม

### อุปกรณ์ (เลือก 1 อย่าง):
- ✅ **Arduino Leonardo** (~300 บาท) - ง่าย, หาง่าย
- ✅ **ESP32-S3** (~150 บาท) - **แนะนำ!** ถูกกว่า, ดีกว่า
- ✅ **SparkFun Pro Micro** (~400 บาท) - ขนาดเล็ก

### ซื้อได้ที่:
- 🛒 **Lazada/Shopee**: ค้นหา "Arduino Leonardo" หรือ "ESP32-S3"
- 🛒 **AliExpress**: ราคา 100-200 บาท (ส่ง 2-4 สัปดาห์)
- 🛒 **ร้านอิเล็กทรอนิกส์ใกล้บ้าน**

---

## ⚙️ ขั้นตอนที่ 1: ติดตั้ง Arduino

### 1.1 ดาวน์โหลด Arduino IDE

ไปที่: https://www.arduino.cc/en/software

- กด **Windows** → ดาวน์โหลด
- ติดตั้งตามปกติ (กด Next ไปเรื่อยๆ)

### 1.2 เสียบ Arduino เข้าคอมพิวเตอร์

- ใช้สาย USB (ต้องเป็นสาย **ข้อมูล** ไม่ใช่สายชาร์จอย่างเดียว)
- Windows จะติดตั้ง Driver อัตโนมัติ

### 1.3 หาหมายเลขพอร์ต COM

**วิธีที่ 1: ใช้ Device Manager**
1. กดปุ่ม Windows + X
2. เลือก **"Device Manager"**
3. เปิด **"Ports (COM & LPT)"**
4. หา **"Arduino Leonardo"** หรือ **"USB Serial Device"**
5. จดหมายเลข เช่น **COM3**, **COM4**

**วิธีที่ 2: ใช้คำสั่ง**
```cmd
cd C:\Users\gamwi\Desktop\Code_Dev\HeartopiaAutoPainter
python -m serial.tools.list_ports
```

---

## 📤 ขั้นตอนที่ 2: อัพโหลดโค้ด

### 2.1 เปิด Arduino IDE

### 2.2 ตั้งค่า Board
- **Tools** → **Board** → เลือก:
  - Arduino Leonardo (ถ้าใช้ Leonardo)
  - ESP32S3 Dev Module (ถ้าใช้ ESP32-S3)

### 2.3 เลือกพอร์ต
- **Tools** → **Port** → เลือก **COM3** (หรือพอร์ทที่คุณหาเจอ)

### 2.4 เปิดไฟล์
- **File** → **Open**
- ไปที่: `C:\Users\gamwi\Desktop\Code_Dev\HeartopiaAutoPainter\esp32\Arduino_Mouse\Arduino_Mouse.ino`

### 2.5 อัพโหลด
- กดปุ่ม **→** (Upload) มุมซ้ายบน
- รอ 10-30 วินาที
- ควรเห็น: **"Done uploading"**

**ถ้าอัพโหลดไม่ได้:**
- กดปุ่ม **Reset** บน Arduino 2 ครั้งเร็วๆ (เข้าโหมด Bootloader)
- ลองเปลี่ยนพอร์ต USB
- ปิด Arduino IDE Serial Monitor

---

## ✅ ขั้นตอนที่ 3: ทดสอบการทำงาน

### 3.1 รันคำสั่งทดสอบ

เปิด Command Prompt:
```cmd
cd C:\Users\gamwi\Desktop\Code_Dev\HeartopiaAutoPainter
python -m heartopia_painter.hardware_mouse
```

### 3.2 ผลลัพธ์ที่ต้องเห็น:

```
Hardware Mouse Controller - Test
==================================================

Available serial ports:
  1. COM3
     Description: Arduino Leonardo
     Manufacturer: Arduino LLC

Auto-detecting Arduino...
Found Arduino at: COM3

Connecting...
Connected: <HardwareMouse connected=COM3 version=1.1.0>

✓ All tests passed!
```

**ถ้าเห็นข้อความนี้ = สำเร็จแล้ว!** 🎉

---

## 🎨 ขั้นตอนที่ 4: เปิดใช้ในโปรแกรม

### 4.1 เปิดแอป Painter

```cmd
cd C:\Users\gamwi\Desktop\Code_Dev\HeartopiaAutoPainter
python main.py
```

หรือดับเบิลคลิก: `dist\Painter_Stealth.exe`

### 4.2 ไปที่แท็บ "จังหวะ / ความน่าเชื่อถือ"

### 4.3 เปิดใช้ฟีเจอร์:

#### ส่วนที่ 1: Enhanced Timing
- ☑ **เปิดใช้ Enhanced Timing**
- โปรไฟล์: **Default** (แนะนำ)

#### ส่วนที่ 2: Hardware Mouse
- ☑ **ใช้ Hardware Mouse (ESP32/Arduino)**
- พอร์ต: **COM3** (ใส่พอร์ทที่คุณหาเจอ)

#### ส่วนที่ 3: ฟีเจอร์ความสมจริง (แนะนำเปิดทั้งหมด)
- ☑ **Position Jitter** (ความสุ่มตำแหน่ง ±25px)
- ☑ **Micro Pauses** (หยุดสั้นๆ บางครั้ง)
- ☑ **Fatigue Simulation** (เหนื่อยตามเวลา)
- ☑ **Random Breaks** (พักสุ่ม 2-8 วินาที)
- ⬜ **Mistake Simulation** (คลิกพลาดบางครั้ง - ไม่แนะนำถ้าต้องการความเร็ว)

### 4.4 กดปุ่ม "วาดตอนนี้"

---

## 🎯 โปรไฟล์แนะนำ

### 🏃 Fast (เร็ว - เสี่ยงปานกลาง)
```
- Base Delay: 0.03s
- Click Duration: 0.03s
- Movement: 0.2s
- เหมาะสำหรับ: ทดสอบ, วาดรวดเร็ว
- ระดับความปลอดภัย: ⚠️ ปานกลาง
```

### ✅ Default (มาตรฐาน - แนะนำ!)
```
- Base Delay: 0.05s
- Click Duration: 0.05s
- Movement: 0.3s
- เหมาะสำหรับ: ใช้งานปกติ
- ระดับความปลอดภัย: ✅ สูง
```

### 🛡️ Careful (ระมัดระวัง - ปลอดภัยสุด)
```
- Base Delay: 0.10s
- Click Duration: 0.08s
- Movement: 0.5s
- เหมาะสำหรับ: เกมที่เข้มงวดมาก
- ระดับความปลอดภัย: ✅✅ สูงสุด
```

---

## 🔧 แก้ปัญหาที่พบบ่อย

### ❌ หา Arduino ไม่เจอ

**วิธีแก้:**
1. เช็คสาย USB (ต้องเป็นสายข้อมูล)
2. ลองพอร์ต USB อื่น
3. ถอดแล้วเสียบใหม่
4. รีบูตคอมพิวเตอร์
5. ติดตั้ง Arduino Leonardo Driver จาก arduino.cc

**คำสั่งตรวจสอบ:**
```cmd
python -m serial.tools.list_ports
```

---

### ❌ อัพโหลดล้มเหลว

**ข้อผิดพลาด:**
```
avrdude: ser_open(): can't open device
```

**วิธีแก้:**
1. ปิด Arduino IDE Serial Monitor
2. ปิดโปรแกรมที่ใช้พอร์ต COM
3. กดปุ่ม **Reset** บน Arduino 2 ครั้งเร็วๆ
4. ลอง Upload ใหม่ทันที (ภายใน 8 วินาที)

---

### ❌ เมาส์ไม่เคลื่อนที่

**ตรวจสอบ:**
1. ไฟ LED บน Arduino ติดหรือไม่?
2. Device Manager เห็น "Arduino Leonardo" หรือไม่?
3. Upload สำเร็จหรือไม่?

**วิธีแก้:**
```cmd
# ทดสอบการเคลื่อนที่
python -c "from heartopia_painter.hardware_mouse import HardwareMouse; import time; m = HardwareMouse(); m.connect(); m.move(100, 0); time.sleep(1); m.move(-100, 0)"
```

---

### ❌ "Permission Denied" หรือ "Access Denied"

**สาเหตุ:** มีโปรแกรมอื่นใช้พอร์ต COM อยู่

**วิธีแก้:**
1. ปิด Arduino IDE
2. ปิด Serial Monitor ทั้งหมด
3. ปิดโปรแกรม Python อื่นๆ
4. ลองใหม่

---

## 📊 เปรียบเทียบความปลอดภัย

| โหมด | ความเร็ว | ความปลอดภัย | เหมาะกับ |
|------|---------|------------|---------|
| **PyAutoGUI อย่างเดียว** | ⚡⚡⚡ 100% | ⚠️ ต่ำ | ทดสอบเท่านั้น |
| **+ Delay System** | ⚡⚡ 80% | ⚠️ ปานกลาง | เกมทั่วไป |
| **+ Hardware Mouse** | ⚡⚡ 85% | ✅ สูง | เกมปลอดภัย |
| **+ ทุกฟีเจอร์** | ⚡ 70% | ✅✅ สูงสุด | **แนะนำ!** |

---

## ⚙️ ตั้งค่าขั้นสูง (mouse_config.json)

สำหรับผู้ใช้ขั้นสูง สามารถแก้ไขไฟล์:
```
C:\Users\gamwi\Desktop\Code_Dev\HeartopiaAutoPainter\mouse_config.json
```

### ตัวอย่างการตั้งค่า:

```json
{
  "arduino_port": "COM3",
  "click_randomness_px": 25,
  
  "enable_fatigue": true,
  "fatigue_slowdown_per_100_actions": 0.02,
  
  "enable_breaks": true,
  "break_probability_per_100_actions": 0.15,
  "break_min_actions": 50,
  "break_max_actions": 200,
  "break_duration_seconds_min": 2.0,
  "break_duration_seconds_max": 8.0,
  
  "enable_mistakes": false,
  "mistake_probability": 0.01,
  
  "session_time_limit_hours": 3.0,
  "dpi_calibration": 1.0
}
```

### ความหมายแต่ละค่า:

| ตัวแปร | ค่าแนะนำ | คำอธิบาย |
|--------|---------|---------|
| `arduino_port` | "COM3" | พอร์ต Arduino |
| `click_randomness_px` | 25 | ความสุ่มคลิก ±25 พิกเซล |
| `enable_fatigue` | true | เหนื่อยตามเวลา |
| `fatigue_slowdown_per_100_actions` | 0.02 | ช้าลง 2% ทุก 100 คลิก |
| `enable_breaks` | true | พักสุ่ม |
| `break_probability_per_100_actions` | 0.15 | โอกาสพัก 15% ทุก 100 คลิก |
| `break_duration_seconds_min` | 2.0 | พักอย่างน้อย 2 วินาที |
| `break_duration_seconds_max` | 8.0 | พักไม่เกิน 8 วินาที |
| `enable_mistakes` | false | จำลองการคลิกผิด |
| `session_time_limit_hours` | 3.0 | จำกัดเวลา 3 ชั่วโมง |

---

## 🎮 เคล็ดลับการใช้งาน

### ✅ ควรทำ:
1. ใช้โปรไฟล์ "Default" หรือ "Careful"
2. เปิดทุกฟีเจอร์ (ยกเว้น Mistakes)
3. ตั้งเวลาจำกัด 2-3 ชั่วโมง
4. พักทุก 3 ชั่วโมง (หรือเมื่อระบบสั่งหยุด)
5. ตรวจสอบ Arduino ก่อนใช้งานทุกครั้ง

### ❌ ไม่ควรทำ:
1. ใช้โปรไฟล์ "Fast" นานๆ
2. ปิดฟีเจอร์ความสมจริง
3. วาดนานเกิน 4 ชั่วโมงติดต่อกัน
4. ปล่อยทิ้งไว้ตลอดคืน
5. ใช้หลายบัญชีพร้อมกันบนเครื่องเดียว

---

## 📞 ต้องการความช่วยเหลือ?

### เอกสารเพิ่มเติม:
- `ESP32_INTEGRATION_GUIDE.md` - คู่มือครบถ้วน (ภาษาอังกฤษ)
- `DELAY_SYSTEM_README.md` - ระบบ Delay ละเอียด
- `esp32/README_SETUP.txt` - การติดตั้ง ESP32

### คำสั่งที่มีประโยชน์:

**ทดสอบ Arduino:**
```cmd
python -m heartopia_painter.hardware_mouse
```

**ดูพอร์ตทั้งหมด:**
```cmd
python -m serial.tools.list_ports
```

**รันโปรแกรม:**
```cmd
python main.py
```

**Build EXE:**
```cmd
build_stealth.bat
```

---

## ✅ เช็คลิสต์ความพร้อม

ก่อนเริ่มวาด ให้แน่ใจว่า:

- [ ] ซื้อ Arduino Leonardo / ESP32 แล้ว
- [ ] ติดตั้ง Arduino IDE แล้ว
- [ ] อัพโหลดโค้ดสำเร็จ (เห็น "Done uploading")
- [ ] ทดสอบผ่าน (`python -m heartopia_painter.hardware_mouse`)
- [ ] หาพอร์ต COM แล้ว (เช่น COM3)
- [ ] เปิดใช้ Enhanced Timing ในแอป
- [ ] เปิดใช้ Hardware Mouse
- [ ] ใส่พอร์ตในช่อง "พอร์ต:"
- [ ] เลือกโปรไฟล์ Default
- [ ] ติ๊กถูกฟีเจอร์ทั้งหมด (Position Jitter, Micro Pauses, Fatigue, Breaks)
- [ ] ทดสอบวาดสำเร็จแล้ว

**ถ้าติ๊กถูกทุกข้อ = พร้อมใช้งานแล้ว!** 🚀

---

## 🎉 ยินดีด้วย!

คุณพร้อมใช้งาน **Hardware Mouse** แล้ว!

### ข้อดีที่ได้รับ:
- ✅ ตรวจจับไม่ได้เกือบแน่นอน
- ✅ เคลื่อนที่เป็นธรรมชาติเหมือนคน
- ✅ จังหวะเหมือนมนุษย์จริงๆ
- ✅ ปลอดภัยจากระบบ Anti-cheat

### เริ่มวาดได้เลย! 🎨

---

**เวอร์ชัน**: 1.0  
**อัปเดตล่าสุด**: 15 กรกฎาคม 2026  
**ผู้พัฒนา**: Beer-Studio  
**สถานะ**: ✅ พร้อมใช้งาน

**มีปัญหา?** ดูที่: `docs/technical/ESP32_INTEGRATION_GUIDE.md`
