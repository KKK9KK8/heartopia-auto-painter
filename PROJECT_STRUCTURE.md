# 📁 项目结构

**Heartopia Auto Painter - 增强功能**  
项目结构详细说明

---

## 🗂️ 根目录

```
HeartopiaAutoPainter/
├── 📄 README.md                        → 主手册（从这里开始！）
├── 📄 โปรดอ่าน.txt                      → 泰语手册
├── 📄 requirements.txt                 → Python 依赖项
├── 📄 main.py                          → 入口点（启动程序）
│
├── 📂 src/                             → 源代码
├── 📂 docs/                            → 📚 文档（14 个文件）
├── 📂 esp32/                           → Arduino/ESP32 固件
├── 📂 ตั้งค่า/                          → 推荐设置示例
│
├── 🧪 test_delays.py                   → 单元测试（延迟系统）
├── 🧪 test_paint_integration.py        → 集成测试
├── 📊 profile_paint_enhanced.py        → 性能分析
├── 📊 analyze_timing.py                → 时序分析
│
└── 🔧 build_*.bat/py                   → 构建脚本
```

---

## 📂 src/ - 源代码

```
src/heartopia_painter/
├── __init__.py                         → 包初始化
│
├── 🎨 app.py                           → GUI 应用（主 UI）
├── 🎨 paint.py                         → 核心绘画逻辑（主要）
├── 🎨 enhanced_paint.py                → 增强绘画（MouseController）
│
├── ⏱️  delays.py                        → 延迟系统（钟形曲线）
├── 🖱️  hardware_mouse.py                → 硬件鼠标（Arduino/ESP32）
│
├── 📷 capture.py                       → 屏幕捕获
├── 🖼️  image_processing.py             → 图像处理
├── 🎯 screen.py                        → 屏幕检测
├── 🎭 overlay.py                       → 叠加显示
│
├── ⚙️  config.py                        → 配置管理
└── 🖥️  hidpi.py                         → HiDPI 支持
```

### 📝 文件说明

#### 核心文件
- **app.py**（800+ 行）- 主 GUI、事件处理器、控件
- **paint.py**（1,500+ 行）- 绘画，集成增强功能
- **enhanced_paint.py**（800+ 行）- MouseController、贝塞尔曲线、增强笔触

#### 增强功能（新系统）
- **delays.py**（1,000+ 行）- DelaySystem、钟形曲线、时序配置
- **hardware_mouse.py**（600+ 行）- HardwareMouse、Arduino 通信

#### 工具函数
- **capture.py** - 捕获屏幕截图
- **image_processing.py** - 图像转换、缩放、颜色量化
- **screen.py** - 检测显示器、分辨率
- **overlay.py** - 显示预览叠加
- **config.py** - 保存/加载配置
- **hidpi.py** - 支持 HiDPI/Retina 显示器

---

## 📚 docs/ - 文档（已整理！）

```
docs/
├── 📄 README.md                        → 文档索引（从这里开始！）
│
├── 📂 user-guides/                     → 👤 用户手册
│   ├── QUICKSTART_ENHANCED.md          → ⭐ 3 分钟快速入门
│   └── DELAY_QUICKSTART.md             → 5 分钟延迟系统
│
├── 📂 technical/                       → 🔧 技术文档
│   ├── DELAY_SYSTEM_README.md          → 延迟系统完整版
│   ├── DELAY_SYSTEM_FLOW_COMPLETE.md   → 流程图
│   ├── ESP32_INTEGRATION_GUIDE.md      → Arduino/ESP32 设置
│   ├── TECHNICAL_DOCS.md               → 通用技术文档
│   └── สรุป_ระบบ_Delay_และ_ESP32.md    → 泰语总结
│
└── 📂 development/                     → 💻 开发者文档
    ├── FINAL_INTEGRATION_REPORT.md     → ✅ 最终总结报告
    ├── INTEGRATION_PLAN.md             → 集成计划（95%）
    ├── INTEGRATION_ROADMAP.md          → 路线图
    ├── IMPLEMENTATION_SUMMARY.md       → 实现总结
    ├── COMPLETE_IMPLEMENTATION_REPORT.md → 8,500+ 行报告
    └── FINAL_CHECKLIST.md              → 检查清单
```

### 📖 文档指南

**入门:**
1. 阅读 [docs/README.md](docs/README.md) - 文档索引
2. 阅读 [docs/user-guides/QUICKSTART_ENHANCED.md](docs/user-guides/QUICKSTART_ENHANCED.md) - 快速入门

**使用硬件鼠标:**
- [docs/technical/ESP32_INTEGRATION_GUIDE.md](docs/technical/ESP32_INTEGRATION_GUIDE.md)

**理解技术:**
- [docs/technical/DELAY_SYSTEM_README.md](docs/technical/DELAY_SYSTEM_README.md)
- [docs/technical/DELAY_SYSTEM_FLOW_COMPLETE.md](docs/technical/DELAY_SYSTEM_FLOW_COMPLETE.md)

**开发者:**
- [docs/development/FINAL_INTEGRATION_REPORT.md](docs/development/FINAL_INTEGRATION_REPORT.md)
- [docs/development/INTEGRATION_PLAN.md](docs/development/INTEGRATION_PLAN.md)

---

## 🔌 esp32/ - 硬件支持

```
esp32/
├── 📂 Arduino_Mouse/                   → Arduino 程序
│   └── Arduino_Mouse.ino               → 固件（Leonardo/ESP32）
│
├── 📄 README_SETUP.txt                 → 设置说明
├── 🔧 install_esp32.bat                → 安装 ESP32 开发板
├── 🔧 upload.bat                       → 上传固件
├── 🔧 spoof_usb_leonardo.bat           → 欺骗 USB VID/PID
├── 🔧 restore_usb_leonardo.bat         → 恢复原始设置
└── 🔧 check_boards.bat                 → 检查已安装的开发板
```

### 🖱️ 硬件鼠标支持

**支持:**
- Arduino Leonardo
- Arduino Micro
- Pro Micro（SparkFun）
- ESP32（实验性）

**特性:**
- USB HID 鼠标（硬件级别）
- 自动检测（COM1-COM20）
- 微秒精度
- 协议版本 1.1.0

---

## 🧪 测试与分析

```
测试与分析:
├── test_delays.py                      → 单元测试（延迟系统）
│   └── 10,000 个样本                    → 钟形曲线验证
│
├── test_paint_integration.py           → 集成测试
│   └── 15+ 测试用例                     → paint.py 集成
│
├── profile_paint_enhanced.py           → 性能分析
│   └── 5 项基准测试                     → CPU、内存、时序
│
├── analyze_timing.py                   → 时序分析
│   └── 分布统计                         → 均值、标准差等
│
└── timing_report.txt                   → 时序报告（输出）
```

### 🧪 运行测试

```bash
# 测试延迟系统
python test_delays.py

# 测试 paint.py 集成
python test_paint_integration.py

# 测试硬件鼠标（如果 Arduino 已连接）
python -m heartopia_painter.hardware_mouse

# 分析性能
python profile_paint_enhanced.py

# 分析时序分布
python analyze_timing.py
```

---

## 🎨 ตั้งค่า/ - 配置示例

```
ตั้งค่า/
├── image-size.jpg                      → 图片尺寸示例
├── ค่าที่เหมาะสมที่สุดตอนนี้.png        → 推荐设置
├── ค่าวาดแม่นยำ วาดนาน เพี้ยนน้อยมาก.png → 谨慎模式
└── ค่าวาดไว-สีอาจเพี้ยน ถ้ารูปยาก.png   → 快速模式
```

---

## 🔧 构建脚本

```
构建工具:
├── build_painter_tester.bat            → 测试构建
├── build_stealth.bat                   → 隐蔽构建
└── build_stealth.py                    → 构建脚本（Python）
```

---

## 📊 项目统计

### 代码行数
```
源代码:                8,000+ 行
  - paint.py              1,500 行
  - delays.py             1,000 行
  - enhanced_paint.py     800 行
  - hardware_mouse.py     600 行
  - app.py                800 行
  - 其他                  3,300 行

测试:                  2,000+ 行
  - test_delays.py        400 行
  - test_paint_integration.py  800 行
  - profile_paint_enhanced.py  800 行

文档:                  15,000+ 行
  - 用户手册             2,000 行
  - 技术文档             8,000 行
  - 开发者文档           5,000 行

总计:                  25,000+ 行！
```

### 文件数量
```
总文件数:              50+ 个
  - Python 文件:        20 个
  - 文档:               14 个
  - Arduino/ESP32:      7 个
  - 配置/构建:          9 个
```

---

## 🎯 按文件分类的关键功能

### 增强时序（反检测）
- **delays.py** - 钟形曲线随机化
- **enhanced_paint.py** - 贝塞尔曲线、抖动、暂停
- **paint.py** - 集成所有功能

### 硬件鼠标
- **hardware_mouse.py** - Arduino 通信
- **esp32/Arduino_Mouse.ino** - Arduino 固件
- **paint.py** - 硬件鼠标集成

### GUI 与配置
- **app.py** - 增强功能控制
- **config.py** - 保存/加载设置
- **paint.py** - 将设置应用于绘画

---

## 🚀 开发工作流

### 1. 设置环境
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. 运行应用
```bash
python main.py
```

### 3. 运行测试
```bash
python test_delays.py
python test_paint_integration.py
```

### 4. 分析性能
```bash
python profile_paint_enhanced.py
```

### 5. 构建（可选）
```bash
build_painter_tester.bat
```

---

## 📝 配置文件

```
配置:
├── config.json                         → 用户设置（自动生成）
└── requirements.txt                    → Python 依赖项

依赖:
  - pyautogui
  - pynput
  - pillow
  - customtkinter
  - pyserial（硬件鼠标用）
  - numpy（贝塞尔曲线用）
```

---

## 🎓 学习路径

### 👤 用户
1. 阅读 [README.md](README.md)
2. 阅读 [docs/user-guides/QUICKSTART_ENHANCED.md](docs/user-guides/QUICKSTART_ENHANCED.md)
3. 运行 `python main.py`
4. 在 GUI 中启用"增强时序"
5. 绘画！

### 🔧 硬件设置
1. 阅读 [docs/technical/ESP32_INTEGRATION_GUIDE.md](docs/technical/ESP32_INTEGRATION_GUIDE.md)
2. 购买 Arduino Leonardo
3. 上传固件: `esp32/Arduino_Mouse.ino`
4. 测试: `python -m heartopia_painter.hardware_mouse`
5. 在 GUI 中使用！

### 💻 开发者
1. 阅读 [docs/development/FINAL_INTEGRATION_REPORT.md](docs/development/FINAL_INTEGRATION_REPORT.md)
2. 阅读 [docs/technical/DELAY_SYSTEM_README.md](docs/technical/DELAY_SYSTEM_README.md)
3. 阅读 [docs/development/INTEGRATION_PLAN.md](docs/development/INTEGRATION_PLAN.md)
4. 研究 `src/heartopia_painter/` 中的源代码
5. 运行测试: `python test_paint_integration.py`
6. 贡献代码！

---

## 🔒 安全与反检测

### 实现文件
- **delays.py** - 类人时序模式
- **enhanced_paint.py** - 自然移动（贝塞尔、抖动）
- **hardware_mouse.py** - 硬件级别认证

### 测试文件
- **test_delays.py** - 验证钟形曲线
- **profile_paint_enhanced.py** - 性能验证
- **analyze_timing.py** - 分布分析

---

## 📞 支持与资源

### 文档
- **主文档:** [README.md](README.md)
- **泰语:** [โปรดอ่าน.txt](โปรดอ่าน.txt)
- **索引:** [docs/README.md](docs/README.md)

### 社区
- GitHub Issues - 报告 Bug
- Pull Requests - 贡献代码
- Discussions - 提问

---

**版本:** 2.0  
**最后更新:** 2026年7月14日  
**状态:** ✅ 完整且已整理

**编码愉快！** 💻✨
# 📁 Project Structure

**Heartopia Auto Painter - Enhanced Features**  
โครงสร้างโปรเจกต์อย่างละเอียด

---

## 🗂️ Root Directory

```
HeartopiaAutoPainter/
├── 📄 README.md                        → คู่มือหลัก (Start Here!)
├── 📄 โปรดอ่าน.txt                      → คู่มือภาษาไทย
├── 📄 requirements.txt                 → Python dependencies
├── 📄 main.py                          → Entry point (เริ่มโปรแกรม)
│
├── 📂 src/                             → Source code
├── 📂 docs/                            → 📚 Documentation (14 ไฟล์)
├── 📂 esp32/                           → Arduino/ESP32 firmware
├── 📂 ตั้งค่า/                          → ตัวอย่างค่าแนะนำ
│
├── 🧪 test_delays.py                   → Unit tests (Delay System)
├── 🧪 test_paint_integration.py        → Integration tests
├── 📊 profile_paint_enhanced.py        → Performance profiling
├── 📊 analyze_timing.py                → Timing analysis
│
└── 🔧 build_*.bat/py                   → Build scripts
```

---

## 📂 src/ - Source Code

```
src/heartopia_painter/
├── __init__.py                         → Package init
│
├── 🎨 app.py                           → GUI Application (Main UI)
├── 🎨 paint.py                         → Core painting logic (MAIN)
├── 🎨 enhanced_paint.py                → Enhanced painting (MouseController)
│
├── ⏱️  delays.py                        → Delay System (Bell Curve)
├── 🖱️  hardware_mouse.py                → Hardware Mouse (Arduino/ESP32)
│
├── 📷 capture.py                       → Screen capture
├── 🖼️  image_processing.py             → Image processing
├── 🎯 screen.py                        → Screen detection
├── 🎭 overlay.py                       → Overlay display
│
├── ⚙️  config.py                        → Configuration management
└── 🖥️  hidpi.py                         → HiDPI support
```

### 📝 File Descriptions

#### Core Files (หัวใจของโปรแกรม)
- **app.py** (800+ lines) - GUI หลัก, event handlers, controls
- **paint.py** (1,500+ lines) - วาดภาพ, พร้อม Enhanced Features integration
- **enhanced_paint.py** (800+ lines) - MouseController, Bezier curves, enhanced strokes

#### Enhanced Features (ระบบใหม่)
- **delays.py** (1,000+ lines) - DelaySystem, Bell Curve, timing profiles
- **hardware_mouse.py** (600+ lines) - HardwareMouse, Arduino communication

#### Utilities (ฟังก์ชันช่วย)
- **capture.py** - จับภาพหน้าจอ
- **image_processing.py** - แปลงรูป, resize, quantize colors
- **screen.py** - ตรวจจับ monitor, resolution
- **overlay.py** - แสดง preview overlay
- **config.py** - บันทึก/โหลด configuration
- **hidpi.py** - รองรับ HiDPI/Retina displays

---

## 📚 docs/ - Documentation (จัดระเบียบแล้ว!)

```
docs/
├── 📄 README.md                        → Documentation Index (Start here!)
│
├── 📂 user-guides/                     → 👤 คู่มือผู้ใช้
│   ├── QUICKSTART_ENHANCED.md          → ⭐ เริ่มต้นใช้งาน 3 นาที
│   └── DELAY_QUICKSTART.md             → Delay System 5 นาที
│
├── 📂 technical/                       → 🔧 เอกสารเทคนิค
│   ├── DELAY_SYSTEM_README.md          → Delay System ฉบับเต็ม
│   ├── DELAY_SYSTEM_FLOW_COMPLETE.md   → Flow Diagrams
│   ├── ESP32_INTEGRATION_GUIDE.md      → Setup Arduino/ESP32
│   ├── TECHNICAL_DOCS.md               → เอกสารเทคนิคทั่วไป
│   └── สรุป_ระบบ_Delay_และ_ESP32.md    → สรุปภาษาไทย
│
└── 📂 development/                     → 💻 Developer Docs
    ├── FINAL_INTEGRATION_REPORT.md     → ✅ รายงานสรุปสุดท้าย
    ├── INTEGRATION_PLAN.md             → แผนการ integrate (95%)
    ├── INTEGRATION_ROADMAP.md          → Roadmap
    ├── IMPLEMENTATION_SUMMARY.md       → สรุปการ implement
    ├── COMPLETE_IMPLEMENTATION_REPORT.md → รายงาน 8,500+ บรรทัด
    └── FINAL_CHECKLIST.md              → Checklist
```

### 📖 Documentation Guide

**เริ่มต้น:**
1. อ่าน [docs/README.md](docs/README.md) - Documentation Index
2. อ่าน [docs/user-guides/QUICKSTART_ENHANCED.md](docs/user-guides/QUICKSTART_ENHANCED.md) - Quick Start

**ใช้ Hardware Mouse:**
- [docs/technical/ESP32_INTEGRATION_GUIDE.md](docs/technical/ESP32_INTEGRATION_GUIDE.md)

**เข้าใจเทคนิค:**
- [docs/technical/DELAY_SYSTEM_README.md](docs/technical/DELAY_SYSTEM_README.md)
- [docs/technical/DELAY_SYSTEM_FLOW_COMPLETE.md](docs/technical/DELAY_SYSTEM_FLOW_COMPLETE.md)

**Developer:**
- [docs/development/FINAL_INTEGRATION_REPORT.md](docs/development/FINAL_INTEGRATION_REPORT.md)
- [docs/development/INTEGRATION_PLAN.md](docs/development/INTEGRATION_PLAN.md)

---

## 🔌 esp32/ - Hardware Support

```
esp32/
├── 📂 Arduino_Mouse/                   → Arduino Sketch
│   └── Arduino_Mouse.ino               → Firmware (Leonardo/ESP32)
│
├── 📄 README_SETUP.txt                 → Setup instructions
├── 🔧 install_esp32.bat                → Install ESP32 boards
├── 🔧 upload.bat                       → Upload firmware
├── 🔧 spoof_usb_leonardo.bat           → Spoof USB VID/PID
├── 🔧 restore_usb_leonardo.bat         → Restore original
└── 🔧 check_boards.bat                 → Check installed boards
```

### 🖱️ Hardware Mouse Support

**รองรับ:**
- Arduino Leonardo
- Arduino Micro
- Pro Micro (SparkFun)
- ESP32 (experimental)

**คุณสมบัติ:**
- USB HID Mouse (hardware-level)
- Auto-detection (COM1-COM20)
- Microsecond precision
- Protocol version 1.1.0

---

## 🧪 Tests & Profiling

```
Tests & Analysis:
├── test_delays.py                      → Unit tests (Delay System)
│   └── 10,000 samples                  → Bell Curve verification
│
├── test_paint_integration.py           → Integration tests
│   └── 15+ test cases                  → paint.py integration
│
├── profile_paint_enhanced.py           → Performance profiling
│   └── 5 benchmarks                    → CPU, Memory, Timing
│
├── analyze_timing.py                   → Timing analysis
│   └── Distribution stats              → Mean, Std Dev, etc.
│
└── timing_report.txt                   → Timing report (output)
```

### 🧪 Running Tests

```bash
# Test Delay System
python test_delays.py

# Test paint.py Integration
python test_paint_integration.py

# Test Hardware Mouse (if Arduino connected)
python -m heartopia_painter.hardware_mouse

# Profile Performance
python profile_paint_enhanced.py

# Analyze Timing Distribution
python analyze_timing.py
```

---

## 🎨 ตั้งค่า/ - Configuration Examples

```
ตั้งค่า/
├── image-size.jpg                      → ตัวอย่างขนาดรูป
├── ค่าที่เหมาะสมที่สุดตอนนี้.png        → Recommended settings
├── ค่าวาดแม่นยำ วาดนาน เพี้ยนน้อยมาก.png → Careful mode
└── ค่าวาดไว-สีอาจเพี้ยน ถ้ารูปยาก.png   → Fast mode
```

---

## 🔧 Build Scripts

```
Build Tools:
├── build_painter_tester.bat            → Build tester
├── build_stealth.bat                   → Build with stealth
└── build_stealth.py                    → Build script (Python)
```

---

## 📊 Project Statistics

### Lines of Code
```
Source Code:              8,000+ lines
  - paint.py              1,500 lines
  - delays.py             1,000 lines
  - enhanced_paint.py     800 lines
  - hardware_mouse.py     600 lines
  - app.py                800 lines
  - Others                3,300 lines

Tests:                    2,000+ lines
  - test_delays.py        400 lines
  - test_paint_integration.py  800 lines
  - profile_paint_enhanced.py  800 lines

Documentation:            15,000+ lines
  - User guides           2,000 lines
  - Technical docs        8,000 lines
  - Developer docs        5,000 lines

TOTAL:                    25,000+ lines!
```

### File Count
```
Total Files:              50+ files
  - Python files:         20 files
  - Documentation:        14 files
  - Arduino/ESP32:        7 files
  - Config/Build:         9 files
```

---

## 🎯 Key Features by File

### Enhanced Timing (Anti-Detection)
- **delays.py** - Bell Curve randomization
- **enhanced_paint.py** - Bezier curves, jitter, pauses
- **paint.py** - Integration with all features

### Hardware Mouse
- **hardware_mouse.py** - Arduino communication
- **esp32/Arduino_Mouse.ino** - Arduino firmware
- **paint.py** - Hardware mouse integration

### GUI & Configuration
- **app.py** - Enhanced Features controls
- **config.py** - Save/load settings
- **paint.py** - Apply settings to painting

---

## 🚀 Development Workflow

### 1. Setup Environment
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run Application
```bash
python main.py
```

### 3. Run Tests
```bash
python test_delays.py
python test_paint_integration.py
```

### 4. Profile Performance
```bash
python profile_paint_enhanced.py
```

### 5. Build (Optional)
```bash
build_painter_tester.bat
```

---

## 📝 Configuration Files

```
Configuration:
├── config.json                         → User settings (auto-generated)
└── requirements.txt                    → Python dependencies

Dependencies:
  - pyautogui
  - pynput
  - pillow
  - customtkinter
  - pyserial (for hardware mouse)
  - numpy (for Bezier curves)
```

---

## 🎓 Learning Path

### 👤 For Users
1. Read [README.md](README.md)
2. Read [docs/user-guides/QUICKSTART_ENHANCED.md](docs/user-guides/QUICKSTART_ENHANCED.md)
3. Run `python main.py`
4. Enable "Enhanced Timing" in GUI
5. Paint!

### 🔧 For Hardware Setup
1. Read [docs/technical/ESP32_INTEGRATION_GUIDE.md](docs/technical/ESP32_INTEGRATION_GUIDE.md)
2. Buy Arduino Leonardo
3. Upload firmware: `esp32/Arduino_Mouse.ino`
4. Test: `python -m heartopia_painter.hardware_mouse`
5. Use in GUI!

### 💻 For Developers
1. Read [docs/development/FINAL_INTEGRATION_REPORT.md](docs/development/FINAL_INTEGRATION_REPORT.md)
2. Read [docs/technical/DELAY_SYSTEM_README.md](docs/technical/DELAY_SYSTEM_README.md)
3. Read [docs/development/INTEGRATION_PLAN.md](docs/development/INTEGRATION_PLAN.md)
4. Study source code in `src/heartopia_painter/`
5. Run tests: `python test_paint_integration.py`
6. Contribute!

---

## 🔒 Security & Anti-Detection

### Implementation Files
- **delays.py** - Human-like timing patterns
- **enhanced_paint.py** - Natural movement (Bezier, jitter)
- **hardware_mouse.py** - Hardware-level authentication

### Testing Files
- **test_delays.py** - Verify bell curve
- **profile_paint_enhanced.py** - Performance verification
- **analyze_timing.py** - Distribution analysis

---

## 📞 Support & Resources

### Documentation
- **Main:** [README.md](README.md)
- **Thai:** [โปรดอ่าน.txt](โปรดอ่าน.txt)
- **Index:** [docs/README.md](docs/README.md)

### Community
- GitHub Issues - Report bugs
- Pull Requests - Contribute
- Discussions - Ask questions

---

**Version:** 2.0  
**Last Updated:** 14 กรกฎาคม 2026  
**Status:** ✅ Complete & Organized

**Happy Coding!** 💻✨
