# Heartopia 自动绘画 - 技术文档

## 概述

用于 Heartopia 游戏的自动化像素画系统，使用计算机视觉和鼠标自动化。

## 架构

### 核心模块

#### 1. `app.py` - 主 GUI 应用
- **框架**: PySide6 (Qt)
- **用途**: 主窗口、用户交互、会话管理
- **关键类**:
  - `MainWindow`: 主 GUI 控制器
  - `WorkerSignals`: 绘画器与 UI 之间的线程安全通信

#### 2. `image_processing.py` - 图像处理
- **功能**:
  - `load_and_resize_to_grid()`: 将图像转换为像素网格
  - `PixelGrid`: 存储下采样图像数据
- **算法**: 最近邻或面积均值采样

#### 3. `paint.py` - 绘画引擎
- **核心功能**:
  - `paint_grid()`: 主绘画协调器
  - `_paint_grid_by_color()`: 按颜色分组绘画模式
  - `_bucket_fill_canvas_with_shade()`: 大面积快速填充
  - `_verify_and_repair_row()`: 像素验证系统

#### 4. `capture.py` - UI 捕获
- 捕获鼠标点击以获取按钮/颜色位置
- 使用 `pynput` 全局鼠标钩子

#### 5. `screen.py` - 屏幕采样
- `get_screen_pixel_rgb()`: 读取屏幕像素用于验证
- 跨平台屏幕捕获（MSS 库）

#### 6. `overlay.py` - 可视化叠加
- `RectSelectOverlay`: 画布选择工具
- `MarkersOverlay`: 颜色位置显示
- `StatusOverlay`: 游戏内进度显示

#### 7. `config.py` - 配置
- 持久化 JSON 存储用户设置
- 调色板管理
- 时序参数

## 绘画算法

### 逐行模式
```
对每一行:
  对行中的每个像素:
    找到相同颜色的水平连续区域
    绘画该区域（笔触或点击）
  验证行并重绘不匹配处
```

**优点**: 可预测的顺序，适合流式处理  
**缺点**: 更多调色板切换

### 逐色模式
```
按色度将所有像素分组
对每种色度（按频率排序）:
  选择色度一次
  绘画该色度的所有像素
  验证并修复不匹配处
```

**优点**: 最少调色板切换，复杂图像更快  
**缺点**: 绘画顺序不太可预测

### 桶填充优化
1. **基础填充**: 用最常用颜色填充整个画布
2. **区域填充**: 
   - 找到连通区域（泛洪填充）
   - 绘画轮廓像素
   - 验证轮廓完整性
   - 桶填充内部
   - 溢出检测和恢复

## 验证系统

### 目的
修正因游戏延迟或 UI 问题导致的漏画/错误像素。

### 机制
```python
for pass in range(max_passes):
  for each pixel:
    sample = get_screen_pixel_rgb(pixel_position)
    if distance(sample, expected) > tolerance:
      add to mismatch list
  if no mismatches:
    return success
  repaint mismatches
return failure if max_passes exceeded
```

### 流式验证
在绘画继续时滞后验证像素（如落后 10 格），减少末尾延迟。

### 自动恢复
防止验证失败时无限循环（UI 状态不匹配、窗口移动等）。

## 时序参数

| 参数 | 用途 | 典型值 |
|------|------|--------|
| `move_duration_s` | 鼠标移动速度 | 0.015s |
| `mouse_down_s` | 点击按住时长 | 0.01s |
| `after_click_delay_s` | 点击后等待 | 0.03s |
| `panel_open_delay_s` | 调色板面板延迟 | 0.06s |
| `shade_select_delay_s` | 颜色选择延迟 | 0.03s |
| `row_delay_s` | 行间暂停 | 0.05s |
| `verify_tolerance` | RGB 距离阈值 | 35 |
| `verify_settle_s` | 渲染等待时间 | 0.05s |

## 颜色匹配

### 算法
```python
def find_best_match(target_rgb, palette):
  best = None
  min_distance = infinity
  for color in palette:
    for shade in color.shades:
      distance = sqrt((r1-r2)² + (g1-g2)² + (b1-b2)²)
      if distance < min_distance:
        min_distance = distance
        best = (color, shade)
  return best
```

使用 RGB 空间中的**欧几里得距离**。未来优化: KD 树实现 O(log n) 查找。

## 性能优化

### 当前
- 匹配结果缓存（字典查找）
- 水平笔触优化
- 大面积单色区域桶填充
- 带轮廓验证的区域填充
- 流式验证（并行验证/绘画）

### 潜在
- 多线程图像预处理
- GPU 加速颜色匹配
- 预测性验证（基于 ML 的失败检测）
- 基于成功率的自适应时序

## 配置存储

### 文件: `~/.config/heartopia-painter/config.json`

```json
{
  "main_colors": [
    {
      "name": "Red",
      "pos": [100, 200],
      "rgb": [255, 0, 0],
      "shades": [...]
    }
  ],
  "shades_panel_button_pos": [50, 50],
  "move_duration_s": 0.015,
  "verify_rows": true,
  "paint_mode": "color"
}
```

## 线程安全

### 工作线程模式
```python
def paint_worker():
  try:
    paint_grid(...)
    signals.finished.emit()
  except Exception as e:
    signals.error.emit(str(e))

# UI 线程连接信号
signals.finished.connect(on_done, Qt.QueuedConnection)
```

所有 UI 更新使用队列信号以确保线程安全。

## 错误处理

### 类别
1. **配置错误**: 缺少按钮、颜色 → 用户提示
2. **运行时错误**: 游戏窗口移动、UI 变更 → 自动恢复或暂停
3. **验证失败**: 超过最大次数 → 可配置: 跳过或中止

### 安全机制
- `pyautogui.FAILSAFE = True`: 移动鼠标到角落中止
- ESC 键全局钩子用于用户暂停

## UI 组件

### 主标签页
- 图片加载器
- 画布预设选择器（1:1, 16:9, 9:16, T恤）
- 画布区域选择器
- 绘画/继续/停止/擦除控制

### 配置标签页
- 颜色设置向导
- 按钮位置捕获
- 调色板管理

### 时序标签页
- 时序滑块
- 验证开关
- 拖拽笔触启用

## 依赖项

| 库 | 用途 |
|----|------|
| PySide6 | GUI 框架 |
| Pillow | 图像处理 |
| pyautogui | 鼠标自动化 |
| pynput | 全局输入钩子 |
| mss | 屏幕捕获 |

## 绘画会话状态

### 暂停/恢复系统
```python
_paint_session_sig = (image_path, grid_size, canvas_rect, ...)
_paint_done = set()  # 已完成的 (x,y) 坐标
_paint_paused = bool
```

恢复时验证会话签名未变，然后跳过已完成的像素。

## 画布预设

| 预设 | 尺寸 |
|------|------|
| 1:1 | 30×30, 50×50, 100×100, 150×150 |
| 16:9 | 30×18, 50×28, 100×56, 150×84 |
| 9:16 | 18×30, 28×50, 56×100, 84×150 |
| T恤 | 正面/背面: 64×80, 袖子: 64×48 |

## 已知问题与限制

1. **DPI 缩放**: 可能影响高 DPI 显示器上的坐标映射
2. **游戏更新**: UI 变更可能破坏已捕获的按钮位置
3. **性能**: 大画布（150×150）需要 15-45 分钟
4. **颜色精度**: RGB 采样可能受游戏内光照/效果影响
5. **窗口焦点**: 需要游戏窗口保持焦点

## 未来增强

- [ ] 支持渐变抖动
- [ ] 多层绘画
- [ ] 图案/印章工具
- [ ] 协作绘画（多账号）
- [ ] 基于 OCR 的 UI 检测（位置无关）
- [ ] 基于 Web 的远程控制
- [ ] 绘画预览模拟

## 代码指标

- **总行数**: ~4,500
- **主模块**: `paint.py`（~1,800 行）
- **平均函数**: 50 行
- **圈复杂度**: `paint_grid()` 中高（>20）

## 测试

目前仅手动测试。建议:
- 颜色匹配单元测试
- 绘画算法集成测试（模拟画布）
- 使用 pytest-qt 的 UI 自动化测试

## 许可与致谢

原始: [PckyDev/Heartopia-Image-Painter](https://github.com/PackyDev/Heartopia-Image-Painter)  
修改: Nozeed（[Beer-Studio](https://beer-studio.com)）

---

**最后更新**: 2026-03-04  
**版本**: 1.0
# Heartopia Auto-Painter - Technical Documentation

## Overview

Automated pixel art painting system for Heartopia game using computer vision and mouse automation.

## Architecture

### Core Modules

#### 1. `app.py` - Main GUI Application
- **Framework**: PySide6 (Qt)
- **Purpose**: Main window, user interaction, session management
- **Key Classes**:
  - `MainWindow`: Primary GUI controller
  - `WorkerSignals`: Thread-safe communication between painter and UI

#### 2. `image_processing.py` - Image Handler
- **Functions**:
  - `load_and_resize_to_grid()`: Converts images to pixel grid
  - `PixelGrid`: Stores downsampled image data
- **Algorithm**: Nearest-neighbor or area-average sampling

#### 3. `paint.py` - Painting Engine
- **Core Functions**:
  - `paint_grid()`: Main painting orchestrator
  - `_paint_grid_by_color()`: Color-grouped painting mode
  - `_bucket_fill_canvas_with_shade()`: Fast fill for large areas
  - `_verify_and_repair_row()`: Pixel verification system

#### 4. `capture.py` - UI Capture
- Captures mouse clicks for button/color positions
- Uses `pynput` for global mouse hooks

#### 5. `screen.py` - Screen Sampling
- `get_screen_pixel_rgb()`: Reads screen pixels for verification
- Cross-platform screen capture (MSS library)

#### 6. `overlay.py` - Visual Overlays
- `RectSelectOverlay`: Canvas selection tool
- `MarkersOverlay`: Color position display
- `StatusOverlay`: In-game progress display

#### 7. `config.py` - Configuration
- Persistent JSON storage for user settings
- Color palette management
- Timing parameters

## Painting Algorithms

### Paint-by-Row Mode
```
for each row:
  for each pixel in row:
    find horizontal runs of same color
    paint run (stroke or clicks)
  verify row and repaint mismatches
```

**Pros**: Predictable order, good for streaming  
**Cons**: More palette switches

### Paint-by-Color Mode
```
group all pixels by shade
for each shade (sorted by frequency):
  select shade once
  paint all pixels of that shade
  verify and repair mismatches
```

**Pros**: Minimal palette switches, faster for complex images  
**Cons**: Less predictable paint order

### Bucket Fill Optimization
1. **Base Fill**: Fill entire canvas with most-used color
2. **Region Fill**: 
   - Find connected regions (flood fill)
   - Paint outline pixels
   - Verify outline integrity
   - Bucket fill interior
   - Spill detection and recovery

## Verification System

### Purpose
Corrects missed/incorrect pixels due to game lag or UI issues.

### Mechanism
```python
for pass in range(max_passes):
  for each pixel:
    sample = get_screen_pixel_rgb(pixel_position)
    if distance(sample, expected) > tolerance:
      add to mismatch list
  if no mismatches:
    return success
  repaint mismatches
return failure if max_passes exceeded
```

### Streaming Verification
Verifies pixels with a lag (e.g., 10 cells behind) while painting continues, reducing end-of-pass delays.

### Auto-Recovery
Prevents infinite loops when verification fails (UI state mismatch, window moved, etc.).

## Timing Parameters

| Parameter | Purpose | Typical Value |
|-----------|---------|---------------|
| `move_duration_s` | Mouse move speed | 0.015s |
| `mouse_down_s` | Click hold time | 0.01s |
| `after_click_delay_s` | Post-click settle | 0.03s |
| `panel_open_delay_s` | Palette panel delay | 0.06s |
| `shade_select_delay_s` | Color select delay | 0.03s |
| `row_delay_s` | Inter-row pause | 0.05s |
| `verify_tolerance` | RGB distance threshold | 35 |
| `verify_settle_s` | Render settle time | 0.05s |

## Color Matching

### Algorithm
```python
def find_best_match(target_rgb, palette):
  best = None
  min_distance = infinity
  for color in palette:
    for shade in color.shades:
      distance = sqrt((r1-r2)² + (g1-g2)² + (b1-b2)²)
      if distance < min_distance:
        min_distance = distance
        best = (color, shade)
  return best
```

Uses **Euclidean distance** in RGB space. Future optimization: KD-tree for O(log n) lookup.

## Performance Optimizations

### Current
- Match result caching (dict lookup)
- Horizontal stroke optimization
- Bucket fill for large monochrome areas
- Region fill with outline verification
- Streaming verification (parallel verify/paint)

### Potential
- Multi-threaded image preprocessing
- GPU-accelerated color matching
- Predictive verification (ML-based failure detection)
- Adaptive timing based on success rate

## Configuration Storage

### File: `~/.config/heartopia-painter/config.json`

```json
{
  "main_colors": [
    {
      "name": "Red",
      "pos": [100, 200],
      "rgb": [255, 0, 0],
      "shades": [...]
    }
  ],
  "shades_panel_button_pos": [50, 50],
  "move_duration_s": 0.015,
  "verify_rows": true,
  "paint_mode": "color"
}
```

## Thread Safety

### Worker Thread Pattern
```python
def paint_worker():
  try:
    paint_grid(...)
    signals.finished.emit()
  except Exception as e:
    signals.error.emit(str(e))

# UI thread connects signals
signals.finished.connect(on_done, Qt.QueuedConnection)
```

All UI updates use queued signals to ensure thread safety.

## Error Handling

### Categories
1. **Configuration Errors**: Missing buttons, colors → User prompt
2. **Runtime Errors**: Game window moved, UI changed → Auto-recovery or pause
3. **Verification Failures**: Max passes exceeded → Configurable: skip or abort

### Fail-Safe
- `pyautogui.FAILSAFE = True`: Move mouse to corner to abort
- ESC key global hook for user pause

## UI Components

### Main Tab
- Image loader
- Canvas preset selector (1:1, 16:9, 9:16, T-shirt)
- Canvas region picker
- Paint/Resume/Stop/Erase controls

### Config Tab
- Color setup wizard
- Button position capture
- Palette management

### Timing Tab
- Timing sliders
- Verification toggles
- Drag stroke enable

## Dependencies

| Library | Purpose |
|---------|---------|
| PySide6 | GUI framework |
| Pillow | Image processing |
| pyautogui | Mouse automation |
| pynput | Global input hooks |
| mss | Screen capture |

## Paint Session State

### Pause/Resume System
```python
_paint_session_sig = (image_path, grid_size, canvas_rect, ...)
_paint_done = set()  # completed (x,y) coords
_paint_paused = bool
```

Resume validates session signature hasn't changed, then skips completed pixels.

## Canvas Presets

| Preset | Sizes |
|--------|-------|
| 1:1 | 30×30, 50×50, 100×100, 150×150 |
| 16:9 | 30×18, 50×28, 100×56, 150×84 |
| 9:16 | 18×30, 28×50, 56×100, 84×150 |
| T-shirt | Front/Back: 64×80, Sleeves: 64×48 |

## Known Issues & Limitations

1. **DPI Scaling**: May affect coordinate mapping on high-DPI displays
2. **Game Updates**: UI changes can break captured button positions
3. **Performance**: Large canvases (150×150) take 15-45 minutes
4. **Color Accuracy**: RGB sampling can vary with lighting/effects in game
5. **Window Focus**: Requires game window to remain focused

## Future Enhancements

- [ ] Dithering support for gradients
- [ ] Multi-layer painting
- [ ] Pattern/stamp tools
- [ ] Collaborative painting (multi-account)
- [ ] OCR-based UI detection (position-independent)
- [ ] Web-based remote control
- [ ] Paint preview simulation

## Code Metrics

- **Total Lines**: ~4,500
- **Main Module**: `paint.py` (~1,800 lines)
- **Average Function**: 50 lines
- **Cyclomatic Complexity**: High in `paint_grid()` (>20)

## Testing

Currently manual testing only. Recommended:
- Unit tests for color matching
- Integration tests for paint algorithms (mock canvas)
- UI automation tests with pytest-qt

## License & Credits

Original: [PckyDev/Heartopia-Image-Painter](https://github.com/PckyDev/Heartopia-Image-Painter)  
Modified by: Nozeed ([Beer-Studio](https://beer-studio.com))

---

**Last Updated**: 2026-03-04  
**Version**: 1.0
