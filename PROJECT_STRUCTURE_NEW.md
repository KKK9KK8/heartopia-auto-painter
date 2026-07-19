# HeartopiaAutoPainter - 项目结构（改进版）

## 📁 主要结构

```
HeartopiaAutoPainter/
├── 📂 src/                    # 核心源代码
│   └── heartopia_painter/
│
├── 📂 configs/                # 配置文件
│   ├── config.json           # 主要设置
│   └── mouse_config.json     # 鼠标设置
│
├── 📂 tests/                  # 所有测试文件
│   ├── test_*.py             # Python 测试文件（11 个）
│   ├── test_*.bat            # 批处理测试文件
│   └── timing_report.txt     # 时序分析报告
│
├── 📂 scripts/                # 辅助脚本
│   ├── build_*.bat           # 构建脚本
│   ├── build_stealth.py      # 主构建脚本
│   ├── setup_build.bat       # 设置脚本
│   ├── analyze_timing.py     # 时序分析
│   ├── check_*.py/bat        # 端口和连接检查
│   ├── find_missing_mouse_ctrl.py
│   ├── profile_paint_enhanced.py
│   └── simple_test_com6.py
│
├── 📂 build_specs/            # PyInstaller spec 文件
│   ├── HeartopiaAutoPainter_stealth.spec
│   ├── painter_stealth.spec
│   ├── painter_stealth_fixed.spec
│   └── simple_build.spec
│
├── 📂 esp32/                  # ESP32 硬件集成
│   ├── Arduino_Mouse/        # Arduino 固件
│   ├── *.bat                 # 设置和上传脚本
│   └── README_SETUP.txt
│
├── 📂 docs/                   # 英文文档
│   ├── development/          # 开发报告
│   ├── technical/            # 技术文档
│   └── user-guides/          # 用户手册
│
├── 📂 docs_th/                # 泰语文档
│   ├── ตั้งค่า/              # 设置文件夹
│   ├── สรุป_Auto-Connect.txt
│   ├── สรุป_ESP32.txt
│   └── โปรดอ่าน.txt
│
├── 📂 build/                  # 构建输出
├── 📂 dist/                   # 分发文件
│
├── 📄 main.py                 # 主入口点
├── 📄 main.py.backup          # 备份
├── 📄 requirements.txt        # Python 依赖项
│
└── 📄 文档文件（根目录）
    ├── README.md
    ├── BUILD_INSTRUCTIONS.md
    ├── CHANGELOG_v1.2.0.md
    ├── QUICKSTART_ESP32.md
    ├── PROJECT_STRUCTURE.md
    ├── ADVANCED_RANDOMNESS_FEATURES.md
    ├── AUTO_CONNECT_FEATURE.md
    ├── RANDOMNESS_UPGRADE_GUIDE.md
    ├── ESP32_*.md（3 个文件）
    └── FIX_*.md（2 个文件）
```

## 📊 文件分组总结

### ✅ 已完成整理

| 文件夹 | 文件数 | 说明 |
|--------|--------|------|
| **configs/** | 2 | config.json, mouse_config.json |
| **tests/** | 12 | Python 和批处理测试文件 + 时序报告 |
| **scripts/** | 12 | 构建脚本、分析、检查工具 |
| **build_specs/** | 4 | PyInstaller .spec 文件 |
| **docs_th/** | 3 文件 + 1 文件夹 | 所有泰语文档 |

### 📌 仍留在根目录的文件（应该在这里）

- `main.py` - 程序入口点（必须在根目录）
- `main.py.backup` - 备份文件
- `requirements.txt` - Python 依赖项（必须在根目录）
- `.gitignore` - Git 配置
- 各种 Markdown 文档（README、CHANGELOG 等）

### 🎯 重新整理的好处

1. **分类清晰** - 每种文件都在专属文件夹中
2. **方便查找** - 无需在大量根目录文件中搜索
3. **更好管理** - 配置、测试、脚本各自分离
4. **构建更便捷** - 构建规范文件集中存放
5. **文档有序** - 中英文和类型分离

## 🔧 整理后的使用方法

### 运行程序
```bash
python main.py
```

### 构建
```bash
scripts\build_stealth.bat
```

### 运行测试
```bash
python tests\test_paint_integration.py
```

### 配置文件
- 主要设置在 `configs\config.json`
- 鼠标设置在 `configs\mouse_config.json`

## 📝 说明

- 原结构仍在 `PROJECT_STRUCTURE.md` 中
- 所有文件仅移动，未删除或修改
- 如需回退很容易
# HeartopiaAutoPainter - โครงสร้างโปรเจค (ปรับปรุงแล้ว)

## 📁 โครงสร้างหลัก

```
HeartopiaAutoPainter/
├── 📂 src/                    # ซอร์สโค้ดหลัก
│   └── heartopia_painter/
│
├── 📂 configs/                # ไฟล์ Configuration
│   ├── config.json           # การตั้งค่าหลัก
│   └── mouse_config.json     # การตั้งค่าเมาส์
│
├── 📂 tests/                  # ไฟล์ทดสอบทั้งหมด
│   ├── test_*.py             # Python test files (11 files)
│   ├── test_*.bat            # Batch test files
│   └── timing_report.txt     # รายงานผลการวิเคราะห์เวลา
│
├── 📂 scripts/                # สคริปต์ช่วยเหลือต่างๆ
│   ├── build_*.bat           # Build scripts
│   ├── build_stealth.py      # Build script หลัก
│   ├── setup_build.bat       # Setup script
│   ├── analyze_timing.py     # วิเคราะห์เวลา
│   ├── check_*.py/bat        # เช็คพอร์ตและการเชื่อมต่อ
│   ├── find_missing_mouse_ctrl.py
│   ├── profile_paint_enhanced.py
│   └── simple_test_com6.py
│
├── 📂 build_specs/            # PyInstaller spec files
│   ├── HeartopiaAutoPainter_stealth.spec
│   ├── painter_stealth.spec
│   ├── painter_stealth_fixed.spec
│   └── simple_build.spec
│
├── 📂 esp32/                  # ESP32 Hardware Integration
│   ├── Arduino_Mouse/        # Arduino firmware
│   ├── *.bat                 # Setup & upload scripts
│   └── README_SETUP.txt
│
├── 📂 docs/                   # เอกสารภาษาอังกฤษ
│   ├── development/          # รายงานการพัฒนา
│   ├── technical/            # เอกสารเทคนิค
│   └── user-guides/          # คู่มือผู้ใช้
│
├── 📂 docs_th/                # เอกสารภาษาไทย
│   ├── ตั้งค่า/              # โฟลเดอร์การตั้งค่า
│   ├── สรุป_Auto-Connect.txt
│   ├── สรุป_ESP32.txt
│   └── โปรดอ่าน.txt
│
├── 📂 build/                  # Build output
├── 📂 dist/                   # Distribution files
│
├── 📄 main.py                 # Entry point หลัก
├── 📄 main.py.backup          # Backup
├── 📄 requirements.txt        # Python dependencies
│
└── 📄 Documentation Files (Root)
    ├── README.md
    ├── BUILD_INSTRUCTIONS.md
    ├── CHANGELOG_v1.2.0.md
    ├── QUICKSTART_ESP32.md
    ├── PROJECT_STRUCTURE.md
    ├── ADVANCED_RANDOMNESS_FEATURES.md
    ├── AUTO_CONNECT_FEATURE.md
    ├── RANDOMNESS_UPGRADE_GUIDE.md
    ├── ESP32_*.md (3 files)
    └── FIX_*.md (2 files)
```

## 📊 สรุปการจัดกลุ่มไฟล์

### ✅ ย้ายเรียบร้อยแล้ว

| โฟลเดอร์ | จำนวนไฟล์ | รายละเอียด |
|---------|----------|-----------|
| **configs/** | 2 | config.json, mouse_config.json |
| **tests/** | 12 | ไฟล์ทดสอบ Python และ Batch + timing report |
| **scripts/** | 12 | Build scripts, analysis, check utilities |
| **build_specs/** | 4 | PyInstaller .spec files |
| **docs_th/** | 3 files + 1 folder | เอกสารภาษาไทยทั้งหมด |

### 📌 ไฟล์ที่ยังอยู่ Root (ควรอยู่ที่นี่)

- `main.py` - Entry point ของโปรแกรม (ต้องอยู่ root)
- `main.py.backup` - Backup file
- `requirements.txt` - Python dependencies (ต้องอยู่ root)
- `.gitignore` - Git configuration
- เอกสาร Markdown ต่างๆ (README, CHANGELOG, etc.)

### 🎯 ประโยชน์ของการจัดระเบียบใหม่

1. **แยกประเภทชัดเจน** - ไฟล์แต่ละประเภทอยู่ในโฟลเดอร์เฉพาะ
2. **หาไฟล์ง่าย** - ไม่ต้องค้นหาในไฟล์เยอะๆ ที่ root
3. **จัดการได้ดีขึ้น** - Config, tests, scripts แยกกันชัดเจน
4. **Build ง่ายขึ้น** - Build specs อยู่ในที่เดียว
5. **เอกสารเป็นระเบียบ** - แยกภาษาไทย/อังกฤษ และประเภทเอกสาร

## 🔧 การใช้งานหลังจากจัดระเบียบ

### เรียกใช้โปรแกรม
```bash
python main.py
```

### Build
```bash
scripts\build_stealth.bat
```

### Run Tests
```bash
python tests\test_paint_integration.py
```

### Config Files
- หาการตั้งค่าได้ที่ `configs\config.json`
- การตั้งค่าเมาส์ที่ `configs\mouse_config.json`

## 📝 หมายเหตุ

- โครงสร้างเดิมยังคงอยู่ใน `PROJECT_STRUCTURE.md`
- ไฟล์ทั้งหมดถูกย้ายโดยไม่มีการลบหรือแก้ไข
- สามารถย้อนกลับได้ง่ายหากต้องการ
