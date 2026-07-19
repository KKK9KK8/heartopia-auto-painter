# 修复: 增强时序标签页从 mouse_config.json 加载配置

## 问题
"增强时序硬件鼠标（高级）"标签页在程序启动时不从 `mouse_config.json` 加载设置值。

## 原因
1. `_refresh_ui_from_config()` 函数未从 `mouse_config.json` 加载所有值
2. `_on_enhanced_timing_changed()` 函数尚未创建，尽管已有信号连接
3. `config.json` 和 `mouse_config.json` 之间的配置加载不完整

## 修复内容

### 1. 改进 `_refresh_ui_from_config()`（约第 984-1013 行）
**原来:** 仅从 `mouse_config.json` 加载 Fatigue、Breaks、Mistakes

**修改后:** 从 `mouse_config.json` 加载所有值:
- ✅ **位置抖动** ← 从 `click_randomness_px` 读取（如果 > 0 = 开启）
- ✅ **微暂停** ← 从 `enable_micro_pause` 读取
- ✅ **疲劳模拟** ← 从 `enable_fatigue` 读取
- ✅ **随机休息** ← 从 `enable_breaks` 读取
- ✅ **失误模拟** ← 从 `enable_mistakes` 读取
- ✅ **Arduino 端口** ← 从 `arduino_port` 读取

### 2. 添加 `_on_enhanced_timing_changed()` 函数（约第 1090 行之后）
创建新函数用于在更改时保存设置:

```python
def _on_enhanced_timing_changed(self) -> None:
    """Save enhanced timing settings to both config.json and mouse_config.json."""
    # 保存到 config.json
    self._cfg.use_advanced_delays = bool(self.chk_enhanced_timing.isChecked())
    self._cfg.delay_profile = str(self.cbo_delay_profile.currentText()).lower()
    self._cfg.use_hardware_mouse = bool(self.chk_hardware_mouse.isChecked())
    self._cfg.enable_position_jitter = bool(self.chk_position_jitter.isChecked())
    self._cfg.enable_micro_pauses = bool(self.chk_micro_pauses.isChecked())
    self._save_cfg()
    
    # 保存到 mouse_config.json
    mouse_config = load_mouse_config()
    mouse_config.click_randomness_px = 3 if self.chk_position_jitter.isChecked() else 0
    mouse_config.enable_micro_pause = bool(self.chk_micro_pauses.isChecked())
    save_mouse_config(mouse_config)
```

## 结果
✅ 程序启动时: 增强时序标签页中的所有复选框都从 `mouse_config.json` 正确加载值
✅ 修改复选框时: 立即保存到 `mouse_config.json`
✅ Arduino 端口在程序启动时从 `mouse_config.json` 加载

## 测试
运行测试脚本:
```bash
.\.venv\Scripts\python.exe test_ui_config_load.py
```

结果:
```
✅ All tests passed!
   - arduino_port: COM6
   - enable_micro_pause: True
   - enable_fatigue: True
   - enable_breaks: True
   - enable_mistakes: True
   - Position Jitter: True (from click_randomness_px = 3)
```

## 修改的文件
1. `src/heartopia_painter/app.py` - 添加配置加载和保存
2. `test_ui_config_load.py` - 测试脚本（新建）

## 使用方法
1. 重新构建程序:
   ```bash
   build_stealth.bat
   ```

2. 打开 `dist\Painter_Stealth.exe`

3. 进入"节奏 / 可靠性"标签页

4. 确认"增强时序和硬件鼠标（高级）"部分的复选框从 `mouse_config.json` 正确加载值

---
**注意:** 此修复使 UI 与 `mouse_config.json` 完美双向同步（加载和保存）
# แก้ไข: Enhanced Timing Tab โหลด Config จาก mouse_config.json

## ปัญหา
Tab "Enhanced Timing Hardware Mouse (ขั้นสูง)" ไม่ยอมโหลดค่าจาก `mouse_config.json` เมื่อเปิดโปรแกรม

## สาเหตุ
1. ฟังก์ชัน `_refresh_ui_from_config()` ไม่มีการโหลดค่าทั้งหมดจาก `mouse_config.json`
2. ฟังก์ชัน `_on_enhanced_timing_changed()` ยังไม่ถูกสร้าง แม้จะมี signal connections แล้ว
3. การโหลด config แยกกันระหว่าง `config.json` และ `mouse_config.json` ไม่สมบูรณ์

## การแก้ไข

### 1. ปรับปรุง `_refresh_ui_from_config()` (บรรทัด ~984-1013)
**เดิม:** โหลดเฉพาะ Fatigue, Breaks, Mistakes จาก `mouse_config.json`

**ใหม่:** โหลดค่าทั้งหมดจาก `mouse_config.json`:
- ✅ **Position Jitter** ← อ่านจาก `click_randomness_px` (ถ้า > 0 = เปิด)
- ✅ **Micro Pauses** ← อ่านจาก `enable_micro_pause`
- ✅ **Fatigue Simulation** ← อ่านจาก `enable_fatigue`
- ✅ **Random Breaks** ← อ่านจาก `enable_breaks`
- ✅ **Mistake Simulation** ← อ่านจาก `enable_mistakes`
- ✅ **Arduino Port** ← อ่านจาก `arduino_port`

### 2. เพิ่มฟังก์ชัน `_on_enhanced_timing_changed()` (หลังบรรทัด ~1090)
สร้างฟังก์ชันใหม่สำหรับบันทึกค่าเมื่อมีการเปลี่ยนแปลง:

```python
def _on_enhanced_timing_changed(self) -> None:
    """Save enhanced timing settings to both config.json and mouse_config.json."""
    # บันทึกลง config.json
    self._cfg.use_advanced_delays = bool(self.chk_enhanced_timing.isChecked())
    self._cfg.delay_profile = str(self.cbo_delay_profile.currentText()).lower()
    self._cfg.use_hardware_mouse = bool(self.chk_hardware_mouse.isChecked())
    self._cfg.enable_position_jitter = bool(self.chk_position_jitter.isChecked())
    self._cfg.enable_micro_pauses = bool(self.chk_micro_pauses.isChecked())
    self._save_cfg()
    
    # บันทึกลง mouse_config.json
    mouse_config = load_mouse_config()
    mouse_config.click_randomness_px = 3 if self.chk_position_jitter.isChecked() else 0
    mouse_config.enable_micro_pause = bool(self.chk_micro_pauses.isChecked())
    save_mouse_config(mouse_config)
```

## ผลลัพธ์
✅ เมื่อเปิดโปรแกรม: checkboxes ทั้งหมดใน Enhanced Timing tab จะโหลดค่าจาก `mouse_config.json` ถูกต้อง
✅ เมื่อแก้ไข checkboxes: จะบันทึกลง `mouse_config.json` ทันที
✅ Arduino port จะโหลดจาก `mouse_config.json` เมื่อเปิดโปรแกรม

## การทดสอบ
รัน test script:
```bash
.\.venv\Scripts\python.exe test_ui_config_load.py
```

ผลลัพธ์:
```
✅ All tests passed!
   - arduino_port: COM6
   - enable_micro_pause: True
   - enable_fatigue: True
   - enable_breaks: True
   - enable_mistakes: True
   - Position Jitter: True (from click_randomness_px = 3)
```

## ไฟล์ที่แก้ไข
1. `src/heartopia_painter/app.py` - เพิ่มการโหลดและบันทึก config
2. `test_ui_config_load.py` - สคริปต์ทดสอบ (ใหม่)

## วิธีใช้งาน
1. Build โปรแกรมใหม่:
   ```bash
   build_stealth.bat
   ```

2. เปิด `dist\Painter_Stealth.exe`

3. ไปที่ tab "จังหวะ / ความน่าเชื่อถือ"

4. ตรวจสอบว่า checkboxes ใน section "Enhanced Timing & Hardware Mouse (ขั้นสูง)" โหลดค่าถูกต้องจาก `mouse_config.json`

---
**หมายเหตุ:** การแก้ไขนี้ทำให้ UI synchronize กับ `mouse_config.json` อย่างสมบูรณ์ทั้ง 2 ทิศทาง (โหลดและบันทึก)
