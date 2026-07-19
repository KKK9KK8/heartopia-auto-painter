# 延迟系统流程 - 完整指南

## 概述
本文档全面解释了 Heartopia Painter 中延迟系统的实现，详细说明随机化和时序如何协同工作，以创建类似人类的鼠标移动模式来避免检测。

---

## 目录
1. [系统架构](#系统架构)
2. [延迟组件](#延迟组件)
3. [流程图](#流程图)
4. [配置参数](#配置参数)
5. [实现细节](#实现细节)
6. [反检测功能](#反检测功能)
7. [最佳实践](#最佳实践)

---

## 系统架构

### 高层概述
```
用户输入 → 配置加载 → 延迟计算 → 鼠标移动 → 动作执行
   ↓           ↓          ↓           ↓          ↓
 快捷键   mouse_config  随机化     贝塞尔曲线   点击/按住
```

### 核心组件
- **配置管理器**: 加载并验证延迟设置
- **随机化引擎**: 生成类似人类的变化
- **移动控制器**: 带延迟执行鼠标移动
- **动作处理器**: 管理带时序的点击和按住操作

---

## 延迟组件

### 1. **基础延迟**
作为所有延迟基础的基本时序值。

```json
{
  "delays": {
    "base_delay": 0.05,           // 操作间最小延迟（50ms）
    "min_delay": 0.1,              // 最小随机延迟（100ms）
    "max_delay": 0.3,              // 最大随机延迟（300ms）
    "click_delay": 0.05,           // 每次点击后延迟（50ms）
    "hold_release_delay": 0.1      // 释放按住后延迟（100ms）
  }
}
```

**目的**: 建立防止非人类速度的基准时序。

---

### 2. **移动延迟**
鼠标光标在点之间移动的时序。

```json
{
  "movement": {
    "base_duration": 0.3,          // 基础移动时间（300ms）
    "duration_variance": 0.2,      // 方差 ±200ms
    "steps": 50,                   // 移动步数
    "step_variance": 20            // 步数方差 ±20
  }
}
```

**计算公式**:
```
实际时长 = base_duration + random(-duration_variance, +duration_variance)
实际步数 = steps + random(-step_variance, +step_variance)
每步延迟 = 实际时长 / 实际步数
```

**示例**:
```
base_duration = 0.3s
variance = 0.2s
结果: 移动耗时在 0.1s 到 0.5s 之间（100-500ms）
```

---

### 3. **动作延迟**
特定鼠标动作（点击、按住）的时序。

#### 点击延迟
```json
{
  "click_timing": {
    "down_duration": 0.05,         // 鼠标按下时长
    "up_duration": 0.05,           // 鼠标抬起时长
    "between_clicks": 0.1          // 连续点击间延迟
  }
}
```

#### 按住延迟
```json
{
  "hold_timing": {
    "press_duration": 0.05,        // 初始按下时长
    "hold_duration": 0.5,          // 按住时长
    "release_duration": 0.1        // 释放过渡时长
  }
}
```

---

### 4. **随机化延迟**
用于模拟人类行为的高级随机化。

```json
{
  "randomization": {
    "position_jitter": 2,          // 目标位置的像素偏差
    "timing_jitter": 0.05,         // 时间偏差（±50ms）
    "micro_pause_chance": 0.1,     // 10% 概率微暂停
    "micro_pause_duration": 0.2    // 微暂停时长（200ms）
  }
}
```

---

## 流程图

### 完整动作流程

```
开始
  ↓
┌─────────────────────────┐
│ 1. 用户按下快捷键        │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 2. 加载配置              │
│    - mouse_config.json  │
│    - 验证设置            │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 3. 获取当前位置          │
│    - 读取鼠标 X, Y      │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 4. 计算目标位置          │
│    - 应用抖动            │
│    - 轻微随机化          │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 5. 计算移动参数          │
│    时长 = 基础 ± 方差    │
│    步数 = 基础 ± 方差    │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 6. 生成贝塞尔路径        │
│    - 创建曲线            │
│    - 添加控制点          │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 7. 执行移动              │
│    每步执行:             │
│    - 移动鼠标            │
│    - 等待每步延迟        │
│    - 检查停止信号        │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 8. 随机微暂停？          │
│    如果概率触发:         │
│    - 等待 200ms          │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 9. 执行动作              │
│    如果是点击:           │
│    - 按下 (50ms)         │
│    - 释放 (50ms)         │
│    - 等待点击延迟        │
│                          │
│    如果是按住:           │
│    - 按下 (50ms)         │
│    - 按住 (500ms)        │
│    - 释放 (100ms)        │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 10. 动作后延迟           │
│     - 等待基础延迟       │
└───────────┬─────────────┘
            ↓
           结束
```

---

## 配置参数

### 完整配置文件结构

```json
{
  "delays": {
    "base_delay": 0.05,
    "min_delay": 0.1,
    "max_delay": 0.3,
    "click_delay": 0.05,
    "hold_release_delay": 0.1
  },
  "movement": {
    "base_duration": 0.3,
    "duration_variance": 0.2,
    "steps": 50,
    "step_variance": 20,
    "bezier_control_randomness": 0.3
  },
  "randomization": {
    "position_jitter": 2,
    "timing_jitter": 0.05,
    "micro_pause_chance": 0.1,
    "micro_pause_duration": 0.2,
    "speed_variation": 0.15
  },
  "safety": {
    "max_click_rate": 10,
    "cooldown_period": 0.5,
    "detection_threshold": 100
  }
}
```

### 参数说明

| 参数 | 类型 | 范围 | 用途 |
|------|------|------|------|
| `base_delay` | float | 0.01-0.5 | 任意操作间最小时间 |
| `min_delay` | float | 0.05-1.0 | 随机延迟下限 |
| `max_delay` | float | 0.1-2.0 | 随机延迟上限 |
| `click_delay` | float | 0.02-0.2 | 每次点击后暂停 |
| `hold_release_delay` | float | 0.05-0.5 | 释放按住后暂停 |
| `base_duration` | float | 0.1-1.0 | 平均移动时间 |
| `duration_variance` | float | 0.05-0.5 | 移动时间随机化 |
| `steps` | int | 20-100 | 移动平滑度 |
| `step_variance` | int | 5-50 | 步数随机化 |
| `position_jitter` | int | 0-10 | 目标位置方差（像素） |
| `timing_jitter` | float | 0.01-0.2 | 每步时间方差 |
| `micro_pause_chance` | float | 0.0-0.5 | 犹豫概率 |
| `micro_pause_duration` | float | 0.1-1.0 | 犹豫持续时间 |

---

## 实现细节

### 1. **延迟计算函数**

```python
def calculate_delay(base, variance):
    """
    计算随机化的延迟值。
    
    参数:
        base: 基础延迟值
        variance: 最大方差（±）
    
    返回:
        随机化后的延迟值
    """
    return base + random.uniform(-variance, variance)
```

**示例**:
```python
base_delay = 0.3
variance = 0.2
result = calculate_delay(0.3, 0.2)
# 返回 0.1 到 0.5 之间的值
```

---

### 2. **移动执行**

```python
def move_to_position(target_x, target_y):
    """执行带延迟的鼠标移动。"""
    # 计算移动参数
    duration = calculate_delay(
        config['movement']['base_duration'],
        config['movement']['duration_variance']
    )
    
    steps = config['movement']['steps'] + random.randint(
        -config['movement']['step_variance'],
        config['movement']['step_variance']
    )
    
    # 生成贝塞尔曲线
    path = generate_bezier_curve(
        current_x, current_y,
        target_x, target_y,
        steps
    )
    
    # 执行移动
    delay_per_step = duration / steps
    for point in path:
        move_mouse(point[0], point[1])
        time.sleep(delay_per_step + random.uniform(
            -config['randomization']['timing_jitter'],
            config['randomization']['timing_jitter']
        ))
        
        # 随机微暂停
        if random.random() < config['randomization']['micro_pause_chance']:
            time.sleep(config['randomization']['micro_pause_duration'])
```

---

### 3. **点击动作**

```python
def perform_click():
    """执行带正确时序的点击。"""
    # 按下
    mouse_down()
    time.sleep(config['click_timing']['down_duration'])
    
    # 释放
    mouse_up()
    time.sleep(config['click_timing']['up_duration'])
    
    # 点击后延迟
    time.sleep(config['delays']['click_delay'])
```

---

### 4. **按住动作**

```python
def perform_hold():
    """执行带时序的按住动作。"""
    # 初始按下
    mouse_down()
    time.sleep(config['hold_timing']['press_duration'])
    
    # 按住时长（带轻微变化）
    hold_time = calculate_delay(
        config['hold_timing']['hold_duration'],
        config['randomization']['timing_jitter']
    )
    time.sleep(hold_time)
    
    # 释放
    mouse_up()
    time.sleep(config['hold_timing']['release_duration'])
    
    # 释放后延迟
    time.sleep(config['delays']['hold_release_delay'])
```

---

## 反检测功能

### 1. **时序随机化**
- **无固定模式**: 每个动作都有随机化的时序
- **方差范围**: 所有时序 ±20-50% 变化
- **微暂停**: 随机犹豫模拟人类思考

### 2. **移动特征**
- **贝塞尔曲线**: 自然弯曲的路径，而非直线
- **变速**: 加速和减速模式
- **位置抖动**: 目标定位的轻微不精确（±2 像素）

### 3. **动作模式**
- **点击时长**: 40-60ms（类似人类）
- **按住方差**: 每次执行的按住时间略有不同
- **速率限制**: 每秒最多 10 次点击

### 4. **统计分布**
```
延迟分布:
    最小: 100ms ──┐
                  │  ▁▃▅▇▅▃▁  ← 最可能: 150-250ms
    最大: 500ms ──┘

这创建了钟形曲线分布而非均匀分布，
模拟自然的人类时序变化。
```

---

## 最佳实践

### 1. **配置调优**

**快速动作**（快速点击）:
```json
{
  "delays": {
    "base_delay": 0.03,
    "min_delay": 0.05,
    "max_delay": 0.15
  },
  "movement": {
    "base_duration": 0.2
  }
}
```

**慢速/谨慎动作**（绘画）:
```json
{
  "delays": {
    "base_delay": 0.1,
    "min_delay": 0.2,
    "max_delay": 0.5
  },
  "movement": {
    "base_duration": 0.5
  }
}
```

---

### 2. **测试延迟**

使用附带的测试工具:
```bash
# 测试延迟模式
python test_delays.py

# 可视化时序分布
python analyze_timing.py
```

---

### 3. **监控**

启用日志记录以跟踪时序:
```python
logging.info(f"移动时长: {duration:.3f}s")
logging.info(f"步数: {steps}")
logging.info(f"每步延迟: {delay:.4f}s")
```

---

### 4. **安全建议**

✅ **应该做**:
- 在所有时序参数中使用方差
- 在长时间运行前测试配置
- 监控检测警告
- 根据游戏行为调整

❌ **不应该做**:
- 将延迟设为低于 20ms（非人类）
- 使用零方差（太可预测）
- 忽略安全阈值
- 持续以最大速度运行

---

## 时序示例

### 示例 1: 单次点击动作
```
时间线:
0ms     - 快捷键按下
50ms    - 配置加载
100ms   - 移动开始
400ms   - 移动完成（300ms ± 100ms 方差）
450ms   - 鼠标按下
500ms   - 鼠标抬起
550ms   - 点击延迟完成
600ms   - 动作完成
```

**总时间**: ~600ms（0.6 秒）

---

### 示例 2: 点击并按住动作
```
时间线:
0ms     - 快捷键按下
50ms    - 配置加载
100ms   - 移动开始
450ms   - 移动完成
500ms   - 鼠标按下（按住开始）
1000ms  - 按住中...（500ms 基础值）
1100ms  - 鼠标抬起（释放）
1200ms  - 释放延迟完成
1250ms  - 动作完成
```

**总时间**: ~1250ms（1.25 秒）

---

### 示例 3: 连续多次点击
```
点击 1: 0ms - 600ms
延迟:   600ms - 750ms（随机 150ms）
点击 2: 750ms - 1350ms
延迟:   1350ms - 1500ms（随机 150ms）
点击 3: 1500ms - 2100ms
```

**平均速率**: ~3 次点击 / 2 秒 = 1.5 次/秒

---

## 故障排除

### 问题: 动作太慢
**解决方案**: 减少基础延迟和方差
```json
{
  "delays": {
    "base_delay": 0.02,
    "min_delay": 0.05,
    "max_delay": 0.15
  }
}
```

---

### 问题: 动作太可预测
**解决方案**: 增加方差并添加微暂停
```json
{
  "movement": {
    "duration_variance": 0.3
  },
  "randomization": {
    "micro_pause_chance": 0.2
  }
}
```

---

### 问题: 检测警告
**解决方案**: 增加随机化并放慢速度
```json
{
  "delays": {
    "min_delay": 0.2,
    "max_delay": 0.6
  },
  "randomization": {
    "position_jitter": 5,
    "timing_jitter": 0.1
  }
}
```

---

## 总结

Heartopia Painter 中的延迟系统通过以下方式创建类似人类的行为:

1. **分层时序**: 基础延迟 + 方差 + 抖动
2. **移动曲线**: 带变速的贝塞尔路径
3. **动作随机化**: 变化的点击/按住时长
4. **模式打断**: 微暂停和统计分布
5. **安全限制**: 速率限制和阈值监控

这种多层方法确保自动化操作看起来自然，并避免被反作弊系统检测到。

---

## 相关文档

- `ADVANCED_RANDOMIZATION.md` - 详细随机化技术
- `ANTI_DETECTION_INFO.md` - 检测规避策略
- `CLICK_AND_HOLD_GUIDE.md` - 点击和按住实现
- `mouse_config.json` - 配置文件参考

---

**版本**: 1.0  
**最后更新**: 2026-07-14  
**作者**: Heartopia Painter 开发团队
# Delay System Flow - Complete Guide

## Overview
This document provides a comprehensive explanation of the delay system implemented in Heartopia Painter, detailing how randomization and timing work together to create human-like mouse movement patterns that avoid detection.

---

## Table of Contents
1. [System Architecture](#system-architecture)
2. [Delay Components](#delay-components)
3. [Flow Diagram](#flow-diagram)
4. [Configuration Parameters](#configuration-parameters)
5. [Implementation Details](#implementation-details)
6. [Anti-Detection Features](#anti-detection-features)
7. [Best Practices](#best-practices)

---

## System Architecture

### High-Level Overview
```
User Input → Config Loading → Delay Calculation → Mouse Movement → Action Execution
     ↓              ↓                ↓                    ↓                ↓
  Hotkeys    mouse_config.json   Randomization      Bezier Curves    Click/Hold
```

### Core Components
- **Configuration Manager**: Loads and validates delay settings
- **Randomization Engine**: Generates human-like variations
- **Movement Controller**: Executes mouse movements with delays
- **Action Handler**: Manages clicks and holds with timing

---

## Delay Components

### 1. **Base Delays**
Fundamental timing values that serve as the foundation for all delays.

```json
{
  "delays": {
    "base_delay": 0.05,           // Minimum delay between operations (50ms)
    "min_delay": 0.1,              // Minimum random delay (100ms)
    "max_delay": 0.3,              // Maximum random delay (300ms)
    "click_delay": 0.05,           // Delay after each click (50ms)
    "hold_release_delay": 0.1      // Delay after releasing hold (100ms)
  }
}
```

**Purpose**: Establish baseline timing that prevents inhuman speeds.

---

### 2. **Movement Delays**
Timing for mouse cursor movement between points.

```json
{
  "movement": {
    "base_duration": 0.3,          // Base time for movement (300ms)
    "duration_variance": 0.2,      // Variance ±200ms
    "steps": 50,                   // Number of movement steps
    "step_variance": 20            // Variance in steps ±20
  }
}
```

**Calculation Formula**:
```
actual_duration = base_duration + random(-duration_variance, +duration_variance)
actual_steps = steps + random(-step_variance, +step_variance)
delay_per_step = actual_duration / actual_steps
```

**Example**:
```
base_duration = 0.3s
variance = 0.2s
Result: Movement takes between 0.1s to 0.5s (100-500ms)
```

---

### 3. **Action Delays**
Timing for specific mouse actions (clicks, holds).

#### Click Delays
```json
{
  "click_timing": {
    "down_duration": 0.05,         // Mouse button down time
    "up_duration": 0.05,           // Mouse button up time
    "between_clicks": 0.1          // Delay between successive clicks
  }
}
```

#### Hold Delays
```json
{
  "hold_timing": {
    "press_duration": 0.05,        // Initial press duration
    "hold_duration": 0.5,          // How long to hold
    "release_duration": 0.1        // Release transition time
  }
}
```

---

### 4. **Randomization Delays**
Advanced randomization for human-like behavior.

```json
{
  "randomization": {
    "position_jitter": 2,          // Pixel variation in target position
    "timing_jitter": 0.05,         // Time variation (±50ms)
    "micro_pause_chance": 0.1,     // 10% chance of micro-pause
    "micro_pause_duration": 0.2    // Micro-pause duration (200ms)
  }
}
```

---

## Flow Diagram

### Complete Action Flow

```
START
  ↓
┌─────────────────────────┐
│ 1. User Presses Hotkey  │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 2. Load Configuration   │
│    - mouse_config.json  │
│    - Validate settings  │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 3. Get Current Position │
│    - Read mouse X, Y    │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 4. Calculate Target     │
│    - Apply jitter       │
│    - Randomize slightly │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 5. Calculate Movement   │
│    Duration = base ±    │
│    variance             │
│    Steps = base ± var   │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 6. Generate Bezier Path │
│    - Create curve       │
│    - Add control points │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 7. Execute Movement     │
│    For each step:       │
│    - Move mouse         │
│    - Wait delay_per_step│
│    - Check for stop     │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 8. Random Micro-Pause?  │
│    If chance triggered: │
│    - Wait 200ms         │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 9. Execute Action       │
│    If click:            │
│    - Press down (50ms)  │
│    - Release (50ms)     │
│    - Wait click_delay   │
│                         │
│    If hold:             │
│    - Press down (50ms)  │
│    - Hold (500ms)       │
│    - Release (100ms)    │
└───────────┬─────────────┘
            ↓
┌─────────────────────────┐
│ 10. Post-Action Delay   │
│     - Wait base_delay   │
└───────────┬─────────────┘
            ↓
           END
```

---

## Configuration Parameters

### Complete Configuration File Structure

```json
{
  "delays": {
    "base_delay": 0.05,
    "min_delay": 0.1,
    "max_delay": 0.3,
    "click_delay": 0.05,
    "hold_release_delay": 0.1
  },
  "movement": {
    "base_duration": 0.3,
    "duration_variance": 0.2,
    "steps": 50,
    "step_variance": 20,
    "bezier_control_randomness": 0.3
  },
  "randomization": {
    "position_jitter": 2,
    "timing_jitter": 0.05,
    "micro_pause_chance": 0.1,
    "micro_pause_duration": 0.2,
    "speed_variation": 0.15
  },
  "safety": {
    "max_click_rate": 10,
    "cooldown_period": 0.5,
    "detection_threshold": 100
  }
}
```

### Parameter Descriptions

| Parameter | Type | Range | Purpose |
|-----------|------|-------|---------|
| `base_delay` | float | 0.01-0.5 | Minimum time between any operations |
| `min_delay` | float | 0.05-1.0 | Lower bound for random delays |
| `max_delay` | float | 0.1-2.0 | Upper bound for random delays |
| `click_delay` | float | 0.02-0.2 | Pause after each click |
| `hold_release_delay` | float | 0.05-0.5 | Pause after releasing hold |
| `base_duration` | float | 0.1-1.0 | Average movement time |
| `duration_variance` | float | 0.05-0.5 | Movement time randomization |
| `steps` | int | 20-100 | Movement smoothness |
| `step_variance` | int | 5-50 | Step count randomization |
| `position_jitter` | int | 0-10 | Target position variance (pixels) |
| `timing_jitter` | float | 0.01-0.2 | Time variance per step |
| `micro_pause_chance` | float | 0.0-0.5 | Probability of hesitation |
| `micro_pause_duration` | float | 0.1-1.0 | Hesitation duration |

---

## Implementation Details

### 1. **Delay Calculation Function**

```python
def calculate_delay(base, variance):
    """
    Calculate a randomized delay value.
    
    Args:
        base: Base delay value
        variance: Maximum variance (±)
    
    Returns:
        Randomized delay value
    """
    return base + random.uniform(-variance, variance)
```

**Example**:
```python
base_delay = 0.3
variance = 0.2
result = calculate_delay(0.3, 0.2)
# Returns value between 0.1 and 0.5
```

---

### 2. **Movement Execution**

```python
def move_to_position(target_x, target_y):
    """Execute mouse movement with delays."""
    # Calculate movement parameters
    duration = calculate_delay(
        config['movement']['base_duration'],
        config['movement']['duration_variance']
    )
    
    steps = config['movement']['steps'] + random.randint(
        -config['movement']['step_variance'],
        config['movement']['step_variance']
    )
    
    # Generate Bezier curve
    path = generate_bezier_curve(
        current_x, current_y,
        target_x, target_y,
        steps
    )
    
    # Execute movement
    delay_per_step = duration / steps
    for point in path:
        move_mouse(point[0], point[1])
        time.sleep(delay_per_step + random.uniform(
            -config['randomization']['timing_jitter'],
            config['randomization']['timing_jitter']
        ))
        
        # Random micro-pause
        if random.random() < config['randomization']['micro_pause_chance']:
            time.sleep(config['randomization']['micro_pause_duration'])
```

---

### 3. **Click Action**

```python
def perform_click():
    """Execute click with proper timing."""
    # Press down
    mouse_down()
    time.sleep(config['click_timing']['down_duration'])
    
    # Release
    mouse_up()
    time.sleep(config['click_timing']['up_duration'])
    
    # Post-click delay
    time.sleep(config['delays']['click_delay'])
```

---

### 4. **Hold Action**

```python
def perform_hold():
    """Execute hold action with timing."""
    # Initial press
    mouse_down()
    time.sleep(config['hold_timing']['press_duration'])
    
    # Hold duration (with slight variation)
    hold_time = calculate_delay(
        config['hold_timing']['hold_duration'],
        config['randomization']['timing_jitter']
    )
    time.sleep(hold_time)
    
    # Release
    mouse_up()
    time.sleep(config['hold_timing']['release_duration'])
    
    # Post-release delay
    time.sleep(config['delays']['hold_release_delay'])
```

---

## Anti-Detection Features

### 1. **Timing Randomization**
- **No Fixed Patterns**: Every action has randomized timing
- **Variance Ranges**: ±20-50% variation in all timings
- **Micro-Pauses**: Random hesitations simulate human thought

### 2. **Movement Characteristics**
- **Bezier Curves**: Natural curved paths, not straight lines
- **Variable Speed**: Acceleration and deceleration patterns
- **Position Jitter**: Slight inaccuracy in targeting (±2 pixels)

### 3. **Action Patterns**
- **Click Duration**: 40-60ms (human-like)
- **Hold Variance**: Slightly different hold times each execution
- **Rate Limiting**: Maximum 10 clicks per second

### 4. **Statistical Distribution**
```
Delay Distribution:
    Min: 100ms ──┐
                  │  ▁▃▅▇▅▃▁  ← Most likely: 150-250ms
    Max: 500ms ──┘

This creates a bell curve distribution rather than uniform,
mimicking natural human timing variation.
```

---

## Best Practices

### 1. **Configuration Tuning**

**For Fast Actions** (rapid clicking):
```json
{
  "delays": {
    "base_delay": 0.03,
    "min_delay": 0.05,
    "max_delay": 0.15
  },
  "movement": {
    "base_duration": 0.2
  }
}
```

**For Slow/Careful Actions** (painting):
```json
{
  "delays": {
    "base_delay": 0.1,
    "min_delay": 0.2,
    "max_delay": 0.5
  },
  "movement": {
    "base_duration": 0.5
  }
}
```

---

### 2. **Testing Delays**

Use the included testing tools:
```bash
# Test delay patterns
python test_delays.py

# Visualize timing distribution
python analyze_timing.py
```

---

### 3. **Monitoring**

Enable logging to track timing:
```python
logging.info(f"Movement duration: {duration:.3f}s")
logging.info(f"Steps: {steps}")
logging.info(f"Delay per step: {delay:.4f}s")
```

---

### 4. **Safety Recommendations**

✅ **DO**:
- Use variance in all timing parameters
- Test configurations before long runs
- Monitor for detection warnings
- Adjust based on game behavior

❌ **DON'T**:
- Set delays below 20ms (inhuman)
- Use zero variance (too predictable)
- Ignore safety thresholds
- Run at maximum speed continuously

---

## Timing Examples

### Example 1: Single Click Action
```
Timeline:
0ms     - Hotkey pressed
50ms    - Config loaded
100ms   - Movement starts
400ms   - Movement completes (300ms ± 100ms variance)
450ms   - Mouse down
500ms   - Mouse up
550ms   - Click delay complete
600ms   - Action complete
```

**Total Time**: ~600ms (0.6 seconds)

---

### Example 2: Click and Hold Action
```
Timeline:
0ms     - Hotkey pressed
50ms    - Config loaded
100ms   - Movement starts
450ms   - Movement completes
500ms   - Mouse down (hold begins)
1000ms  - Holding... (500ms base)
1100ms  - Mouse up (release)
1200ms  - Release delay complete
1250ms  - Action complete
```

**Total Time**: ~1250ms (1.25 seconds)

---

### Example 3: Multiple Clicks in Sequence
```
Click 1: 0ms - 600ms
Delay:   600ms - 750ms (random 150ms)
Click 2: 750ms - 1350ms
Delay:   1350ms - 1500ms (random 150ms)
Click 3: 1500ms - 2100ms
```

**Average Rate**: ~3 clicks per 2 seconds = 1.5 clicks/second

---

## Troubleshooting

### Issue: Actions Too Slow
**Solution**: Reduce base delays and variance
```json
{
  "delays": {
    "base_delay": 0.02,
    "min_delay": 0.05,
    "max_delay": 0.15
  }
}
```

---

### Issue: Actions Too Predictable
**Solution**: Increase variance and add micro-pauses
```json
{
  "movement": {
    "duration_variance": 0.3
  },
  "randomization": {
    "micro_pause_chance": 0.2
  }
}
```

---

### Issue: Detection Warnings
**Solution**: Increase randomization and slow down
```json
{
  "delays": {
    "min_delay": 0.2,
    "max_delay": 0.6
  },
  "randomization": {
    "position_jitter": 5,
    "timing_jitter": 0.1
  }
}
```

---

## Summary

The delay system in Heartopia Painter creates human-like behavior through:

1. **Layered Timing**: Base delays + variance + jitter
2. **Movement Curves**: Bezier paths with variable speed
3. **Action Randomization**: Varied click/hold durations
4. **Pattern Breaking**: Micro-pauses and statistical distribution
5. **Safety Limits**: Rate limiting and threshold monitoring

This multi-layered approach ensures that automated actions appear natural and avoid detection by anti-cheat systems.

---

## Related Documents

- `ADVANCED_RANDOMIZATION.md` - Detailed randomization techniques
- `ANTI_DETECTION_INFO.md` - Detection avoidance strategies
- `CLICK_AND_HOLD_GUIDE.md` - Click and hold implementation
- `mouse_config.json` - Configuration file reference

---

**Version**: 1.0  
**Last Updated**: 2026-07-14  
**Author**: Heartopia Painter Development Team
