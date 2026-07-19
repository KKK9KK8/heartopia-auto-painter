from __future__ import annotations

import os
import threading
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple

from PySide6 import QtCore, QtGui, QtWidgets

from .screen import get_screen_pixel_rgb
from .config import AppConfig, MainColor, ShadeButton, default_config_path, load_config, save_config
from .image_processing import PixelGrid, load_and_resize_to_grid
from .overlay import Marker, MarkersOverlay, PointResult, PointSelectOverlay, RectResult, RectSelectOverlay, StatusOverlay
from .paint import PainterOptions, erase_canvas, paint_grid


ONE_TO_ONE_PRESET_NAME = "1:1"
SIXTEEN_NINE_PRESET_NAME = "16:9"
NINE_SIXTEEN_PRESET_NAME = "9:16"
TSHIRT_PRESET_NAME = "T恤"

ONE_TO_ONE_PRECISIONS: dict[str, Tuple[int, int]] = {
    "小": (30, 30),
    "中": (50, 50),
    "大": (100, 100),
    "特大": (150, 150),
}

SIXTEEN_NINE_PRECISIONS: dict[str, Tuple[int, int]] = {
    "小": (30, 18),
    "中": (50, 28),
    "大": (100, 56),
    "特大": (150, 84),
}

# Portrait presets (9:16) — widths x heights provided by user
NINE_SIXTEEN_PRECISIONS: dict[str, Tuple[int, int]] = {
    "小": (18, 30),
    "中": (28, 50),
    "大": (56, 100),
    "特大": (84, 150),
}

TSHIRT_PARTS: dict[str, Tuple[int, int]] = {
    "正面": (64, 80),
    "背面": (64, 80),
    "左袖": (64, 48),
    "右袖": (64, 48),
}


def selection_key(preset: str, variant: Optional[str]) -> str:
    if preset in {ONE_TO_ONE_PRESET_NAME, SIXTEEN_NINE_PRESET_NAME, NINE_SIXTEEN_PRESET_NAME}:
        precision = variant or "小"
        return f"{preset}::{precision}"
    if preset == TSHIRT_PRESET_NAME:
        return f"{preset}::{variant or '正面'}"
    return preset


@dataclass
class LoadedImage:
    path: str
    grid: PixelGrid


@dataclass
class ClickCaptureResult:
    pos: Tuple[int, int]
    rgb: Tuple[int, int, int]


class WorkerSignals(QtCore.QObject):
    progress = QtCore.Signal(int, int)
    status = QtCore.Signal(str)
    verify_cell = QtCore.Signal(int, int)
    bucket_base = QtCore.Signal(str, int, int, int, int, int)
    finished = QtCore.Signal()
    error = QtCore.Signal(str)
    paused = QtCore.Signal(str)
    stopped = QtCore.Signal(str)


class MainWindow(QtWidgets.QMainWindow):
    def __init__(
        self,
        hardware_click_override: bool = False,
        hardware_port_override: Optional[str] = None,
        hardware_baudrate_override: int = 115200,
    ):
        super().__init__()
        self.setWindowTitle("Beer-Studio | Painter For Heartopia")

        self.statusBar().showMessage("就绪")

        self._config_path = default_config_path()
        self._cfg = load_config(self._config_path)
        self._hardware_click_override = bool(hardware_click_override)
        self._hardware_port_override = hardware_port_override
        self._hardware_baudrate_override = int(hardware_baudrate_override)
        if self._hardware_click_override:
            # Session-only override: movement stays software-controlled.
            self._cfg.use_hardware_mouse = False
        # Mouse configuration is the runtime source for click/verification timing.
        from .config import load_mouse_config
        mouse_cfg = load_mouse_config()
        self._cfg.verify_max_passes = mouse_cfg.verify_max_passes
        self._cfg.verify_settle_s = mouse_cfg.verify_settle_s
        self._cfg.verify_streaming_enabled = mouse_cfg.verify_streaming_enabled
        self._cfg.verify_streaming_lag = mouse_cfg.verify_streaming_lag

        self._loaded: Optional[LoadedImage] = None
        self._canvas_rect: Optional[Tuple[int, int, int, int]] = None

        self._overlay: Optional[RectSelectOverlay] = None

        self._markers_overlay: Optional[MarkersOverlay] = None

        self._status_overlay: Optional[StatusOverlay] = None
        self._game_window_rect: Optional[Tuple[int, int, int, int]] = None

        self._esc_listener = None

        self._stop_flag = False
        self._stop_reason: Optional[str] = None  # "pause" | "stop" | None
        # Paint session state (used for pause/resume)
        self._paint_total: int = 0
        self._paint_done: set[tuple[int, int]] = set()
        self._paint_paused: bool = False
        self._paint_session_sig: Optional[tuple] = None
        self._paint_base_bucket_key: Optional[tuple[str, tuple[int, int]]] = None
        self._paint_base_bucket_rgb: Optional[tuple[int, int, int]] = None

        self._build_ui()
        self._apply_persisted_state()
        self._refresh_config_view()

    def _ensure_status_overlay(self) -> StatusOverlay:
        if self._status_overlay is None:
            self._status_overlay = StatusOverlay(title="Beer-Studio | Painter")
        return self._status_overlay

    def _capture_foreground_window_rect(self) -> Optional[Tuple[int, int, int, int]]:
        # Best-effort on Windows; used to anchor the in-game overlays.
        if os.name != "nt":
            return None
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            hwnd = user32.GetForegroundWindow()
            if not hwnd:
                return None
            rect = wintypes.RECT()
            if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return None
            return (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))
        except Exception:
            return None

    def _hide_status_overlay(self) -> None:
        try:
            if self._status_overlay is not None:
                self._status_overlay.stop()
        except Exception:
            pass
        # Status overlay contains replica canvas + cursors; nothing else to stop.

    def _on_worker_status(self, msg: str) -> None:
        if not bool(getattr(self._cfg, "status_overlay_enabled", True)):
            return
        ov = self._ensure_status_overlay()
        if self._game_window_rect is not None:
            ov.set_anchor_rect(self._game_window_rect)
        if not ov.isVisible():
            ov.start()
        ov.set_status(msg)

    def _on_worker_verify_cell(self, x: int, y: int) -> None:
        if not bool(getattr(self._cfg, "status_overlay_enabled", True)):
            return
        ov = self._ensure_status_overlay()
        if self._game_window_rect is not None:
            ov.set_anchor_rect(self._game_window_rect)
        if not ov.isVisible():
            ov.start()
        ov.set_verify_cursor(int(x), int(y))

    def _on_worker_progress(self, x: int, y: int) -> None:
        # IMPORTANT: connect worker signals to QObject methods (not lambdas)
        # so Qt can safely queue delivery onto the UI thread.
        total = int(self._paint_total) if int(self._paint_total) > 0 else 1
        self._on_progress(int(x), int(y), total)

    def _on_worker_bucket_base(self, main_name: str, sx: int, sy: int, r: int, g: int, b: int) -> None:
        # Remember the base bucket-fill shade so Resume can keep using region-fill.
        self._paint_base_bucket_key = (str(main_name), (int(sx), int(sy)))
        self._paint_base_bucket_rgb = (int(r), int(g), int(b))

    def _start_esc_listener(self) -> None:
        # Global hotkey so it works even when the game window is focused.
        try:
            from pynput import keyboard  # type: ignore
        except Exception:
            self.statusBar().showMessage("ESC 停止按钮不可用 (pynput 导入失败)", 5000)
            return

        # Stop any previous listener.
        self._stop_esc_listener()

        # Grace period: ignore ESC events for 2 seconds after starting.
        # This prevents the game window from triggering a false pause
        # when it sends ESC-like events upon gaining focus.
        import time as _time
        _esc_start_time = _time.monotonic()
        _ESC_GRACE_SECONDS = 2.0

        def on_press(key):
            try:
                if key == keyboard.Key.esc:
                    # Ignore ESC during the grace period (game focus events).
                    if (_time.monotonic() - _esc_start_time) < _ESC_GRACE_SECONDS:
                        return None
                    # Pause painting immediately (worker thread checks should_stop).
                    self._stop_reason = "pause"
                    self._stop_flag = True

                    # Stop listening so we don't re-trigger.
                    try:
                        self._run_on_ui_thread(lambda: self.statusBar().showMessage("正在暂停…", 1500))
                    except Exception:
                        pass
                    return False  # stop listener
            except Exception:
                return None
            return None

        # Use suppress=False to avoid interfering with game keyboard input.
        try:
            self._esc_listener = keyboard.Listener(on_press=on_press, suppress=False)
            self._esc_listener.daemon = True
            self._esc_listener.start()
            self.statusBar().showMessage("ESC 键已就绪", 2500)
        except Exception:
            self._esc_listener = None
            self.statusBar().showMessage("ESC 停止按钮不可用 (监听器启动失败)", 5000)

    def _stop_esc_listener(self) -> None:
        try:
            if self._esc_listener is not None:
                self._esc_listener.stop()
        except Exception:
            pass
        finally:
            self._esc_listener = None

    def _build_ui(self):
        root = QtWidgets.QWidget()
        self.setCentralWidget(root)
        layout = QtWidgets.QVBoxLayout(root)

        tabs = QtWidgets.QTabWidget()
        layout.addWidget(tabs)

        tab_main = QtWidgets.QWidget()
        tab_main_layout = QtWidgets.QVBoxLayout(tab_main)

        tab_cfg = QtWidgets.QWidget()
        tab_cfg_layout = QtWidgets.QVBoxLayout(tab_cfg)

        tab_timing = QtWidgets.QWidget()
        tab_timing_layout = QtWidgets.QVBoxLayout(tab_timing)

        tabs.addTab(tab_main, "主页")
        tabs.addTab(tab_cfg, "按钮和颜色设置")
        tabs.addTab(tab_timing, "节奏 / 可靠性")

        # Image load
        row1 = QtWidgets.QHBoxLayout()
        self.btn_load = QtWidgets.QPushButton("导入图片…")
        self.lbl_image = QtWidgets.QLabel("未加载图片")
        self.lbl_image.setTextInteractionFlags(QtCore.Qt.TextInteractionFlag.TextSelectableByMouse)
        row1.addWidget(self.btn_load)
        row1.addWidget(self.lbl_image, 1)
        tab_main_layout.addLayout(row1)

        # Preset / Precision / Part
        row2 = QtWidgets.QHBoxLayout()
        row2.addWidget(QtWidgets.QLabel("画布预设:"))
        self.cbo_preset = QtWidgets.QComboBox()
        self.cbo_preset.addItems([ONE_TO_ONE_PRESET_NAME, SIXTEEN_NINE_PRESET_NAME, NINE_SIXTEEN_PRESET_NAME, TSHIRT_PRESET_NAME])
        row2.addWidget(self.cbo_preset, 1)

        self.lbl_precision = QtWidgets.QLabel("精度:")
        self.cbo_precision = QtWidgets.QComboBox()
        self.cbo_precision.addItems(list(ONE_TO_ONE_PRECISIONS.keys()))
        row2.addWidget(self.lbl_precision)
        row2.addWidget(self.cbo_precision)

        self.lbl_part = QtWidgets.QLabel("部位:")
        self.cbo_part = QtWidgets.QComboBox()
        self.cbo_part.addItems(list(TSHIRT_PARTS.keys()))
        row2.addWidget(self.lbl_part)
        row2.addWidget(self.cbo_part)

        self.btn_select_canvas = QtWidgets.QPushButton("选择画布区域…")
        row2.addWidget(self.btn_select_canvas)

        self.btn_select_canvas_fixed = QtWidgets.QPushButton("自定义宽高")
        self.btn_select_canvas_fixed.setToolTip("自定义框架大小，然后拖动对齐画布")
        row2.addWidget(self.btn_select_canvas_fixed)
        tab_main_layout.addLayout(row2)

        self.lbl_canvas = QtWidgets.QLabel("画布: 未选择")
        tab_main_layout.addWidget(self.lbl_canvas)

        self.lbl_global_buttons = QtWidgets.QLabel("调色板按钮: 未设置")
        self.lbl_global_buttons.setWordWrap(True)
        tab_main_layout.addWidget(self.lbl_global_buttons)

        # Config
        cfg_group = QtWidgets.QGroupBox("颜色设置")
        cfg_layout = QtWidgets.QVBoxLayout(cfg_group)

        row_cfg1 = QtWidgets.QHBoxLayout()
        self.btn_set_shades_button = QtWidgets.QPushButton("设置色板按钮")
        self.btn_set_back_button = QtWidgets.QPushButton("设置返回按钮")
        self.btn_show_main_overlay = QtWidgets.QPushButton("显示主色")
        row_cfg1.addWidget(self.btn_set_shades_button)
        row_cfg1.addWidget(self.btn_set_back_button)
        row_cfg1.addWidget(self.btn_show_main_overlay)
        cfg_layout.addLayout(row_cfg1)

        row_cfg_tools = QtWidgets.QHBoxLayout()
        self.btn_set_paint_tool = QtWidgets.QPushButton("设置画笔按钮")
        self.btn_set_bucket_tool = QtWidgets.QPushButton("设置油漆桶按钮")
        row_cfg_tools.addWidget(self.btn_set_paint_tool)
        row_cfg_tools.addWidget(self.btn_set_bucket_tool)
        cfg_layout.addLayout(row_cfg_tools)

        row_cfg_tools2 = QtWidgets.QHBoxLayout()
        self.btn_set_eraser_tool = QtWidgets.QPushButton("设置橡皮擦按钮")
        self.btn_set_eraser_thick_up = QtWidgets.QPushButton("设置橡皮擦加粗按钮")
        row_cfg_tools2.addWidget(self.btn_set_eraser_tool)
        row_cfg_tools2.addWidget(self.btn_set_eraser_thick_up)
        cfg_layout.addLayout(row_cfg_tools2)

        row_cfg2 = QtWidgets.QHBoxLayout()
        self.btn_add_color = QtWidgets.QPushButton("添加新颜色…")
        self.btn_remove_color = QtWidgets.QPushButton("删除选中")
        self.btn_fix_swap_rb = QtWidgets.QPushButton("修复颜色: 交换R/B")
        row_cfg2.addWidget(self.btn_add_color)
        row_cfg2.addWidget(self.btn_remove_color)
        row_cfg2.addWidget(self.btn_fix_swap_rb)
        cfg_layout.addLayout(row_cfg2)

        self.lst_colors = QtWidgets.QListWidget()
        cfg_layout.addWidget(self.lst_colors)

        self.lbl_cfg_hint = QtWidgets.QLabel(
            "提示: 将 Windows 模式设置为屏幕居中，分辨率 1920x1080 或 1600x900"
        )
        self.lbl_cfg_hint.setWordWrap(True)
        cfg_layout.addWidget(self.lbl_cfg_hint)

        tab_cfg_layout.addWidget(cfg_group)

        tab_cfg_layout.addStretch(1)

        # Timing / reliability (tab)
        timing = QtWidgets.QGroupBox("节奏 / 可靠性")
        tlay = QtWidgets.QGridLayout(timing)

        def ms_spin(min_ms: int, max_ms: int, step_ms: int):
            s = QtWidgets.QSpinBox()
            s.setRange(min_ms, max_ms)
            s.setSingleStep(step_ms)
            s.setSuffix(" ms")
            return s

        self.spin_move = ms_spin(0, 500, 5)
        self.spin_down = ms_spin(0, 500, 5)
        self.spin_after = ms_spin(0, 2000, 10)
        self.spin_panel = ms_spin(0, 3000, 10)
        self.spin_shade = ms_spin(0, 2000, 10)
        self.spin_row = ms_spin(0, 5000, 10)

        self.chk_drag = QtWidgets.QCheckBox("相邻节奏 (快速点击)")
        self.spin_drag_step = ms_spin(0, 200, 1)
        self.spin_after_drag = ms_spin(0, 2000, 10)

        self.chk_verify = QtWidgets.QCheckBox("验证 (修复遗漏)")
        self.spin_verify_tol = QtWidgets.QSpinBox()
        self.spin_verify_tol.setRange(0, 255)
        self.spin_verify_tol.setSingleStep(1)
        self.spin_verify_tol.setSuffix(" tol")
        self.spin_verify_passes = QtWidgets.QSpinBox()
        self.spin_verify_passes.setRange(1, 50)
        self.spin_verify_passes.setSingleStep(1)
        self.spin_verify_passes.setSuffix(" passes")

        self.chk_verify_streaming = QtWidgets.QCheckBox("绘画时验证 (延迟)")
        self.spin_verify_lag = QtWidgets.QSpinBox()
        self.spin_verify_lag.setRange(0, 500)
        self.spin_verify_lag.setSingleStep(1)
        self.spin_verify_lag.setSuffix(" cells")

        self.chk_verify_auto_recover = QtWidgets.QCheckBox("自动恢复 (跳过卡住的验证)")

        self.chk_status_overlay = QtWidgets.QCheckBox("游戏内显示状态")

        tlay.addWidget(QtWidgets.QLabel("鼠标移动时长:"), 0, 0)
        tlay.addWidget(self.spin_move, 0, 1)
        tlay.addWidget(QtWidgets.QLabel("鼠标按住时长:"), 1, 0)
        tlay.addWidget(self.spin_down, 1, 1)
        tlay.addWidget(QtWidgets.QLabel("点击后延迟:"), 2, 0)
        tlay.addWidget(self.spin_after, 2, 1)
        tlay.addWidget(QtWidgets.QLabel("色板打开后:"), 0, 2)
        tlay.addWidget(self.spin_panel, 0, 3)
        tlay.addWidget(QtWidgets.QLabel("选色后:"), 1, 2)
        tlay.addWidget(self.spin_shade, 1, 3)
        tlay.addWidget(QtWidgets.QLabel("行间延迟:"), 2, 2)
        tlay.addWidget(self.spin_row, 2, 3)

        tlay.addWidget(self.chk_drag, 3, 0, 1, 2)
        tlay.addWidget(QtWidgets.QLabel("节奏间隔:"), 3, 2)
        tlay.addWidget(self.spin_drag_step, 3, 3)
        tlay.addWidget(QtWidgets.QLabel("节奏后延迟:"), 4, 2)
        tlay.addWidget(self.spin_after_drag, 4, 3)

        tlay.addWidget(self.chk_verify, 4, 0, 1, 2)
        tlay.addWidget(QtWidgets.QLabel("容差值:"), 5, 2)
        tlay.addWidget(self.spin_verify_tol, 5, 3)
        tlay.addWidget(QtWidgets.QLabel("最大次数:"), 6, 2)
        tlay.addWidget(self.spin_verify_passes, 6, 3)

        tlay.addWidget(self.chk_verify_streaming, 5, 0, 1, 2)
        tlay.addWidget(QtWidgets.QLabel("验证延迟:"), 6, 0)
        tlay.addWidget(self.spin_verify_lag, 6, 1)

        tlay.addWidget(self.chk_verify_auto_recover, 7, 2, 1, 2)

        tlay.addWidget(self.chk_status_overlay, 8, 0, 1, 2)

        tab_timing_layout.addWidget(timing)

        # Enhanced timing section
        enhanced_group = QtWidgets.QGroupBox("增强时序和硬件鼠标 (高级)")
        elay = QtWidgets.QVBoxLayout(enhanced_group)  # Changed to VBoxLayout for better organization

        # Row 1: Enhanced Timing + Profile
        row_timing = QtWidgets.QHBoxLayout()
        self.chk_enhanced_timing = QtWidgets.QCheckBox("启用增强时序")
        self.chk_enhanced_timing.setToolTip("启用类人延迟系统 + 随机化")
        row_timing.addWidget(self.chk_enhanced_timing)
        row_timing.addWidget(QtWidgets.QLabel("配置文件:"))
        self.cbo_delay_profile = QtWidgets.QComboBox()
        self.cbo_delay_profile.addItems(["Fast", "Default", "Careful"])
        self.cbo_delay_profile.setToolTip("速度配置: Fast=最快, Default=默认, Careful=慢但安全")
        row_timing.addWidget(self.cbo_delay_profile)
        row_timing.addStretch(1)
        elay.addLayout(row_timing)

        # Row 2: Hardware Mouse + Port + Refresh
        row_hardware = QtWidgets.QHBoxLayout()
        self.chk_hardware_mouse = QtWidgets.QCheckBox("使用硬件鼠标 (ESP32/Arduino)")
        self.chk_hardware_mouse.setToolTip("使用 Arduino/ESP32 作为真实鼠标 (需先连接并上传代码)")
        row_hardware.addWidget(self.chk_hardware_mouse)
        
        row_hardware.addWidget(QtWidgets.QLabel("端口:"))
        
        # Port selection (ComboBox instead of LineEdit)
        self.cbo_mouse_port = QtWidgets.QComboBox()
        self.cbo_mouse_port.setEditable(True)
        self.cbo_mouse_port.setToolTip("选择 Arduino/ESP32 的 COM 端口")
        self.cbo_mouse_port.lineEdit().setPlaceholderText("选择端口...")
        self.cbo_mouse_port.setMinimumWidth(200)
        row_hardware.addWidget(self.cbo_mouse_port)
        
        # Refresh button
        self.btn_refresh_ports = QtWidgets.QPushButton("🔄")
        self.btn_refresh_ports.setToolTip("刷新端口列表 (扫描已连接的 Arduino/ESP32)")
        self.btn_refresh_ports.setMaximumWidth(40)
        row_hardware.addWidget(self.btn_refresh_ports)
        
        row_hardware.addStretch(1)
        elay.addLayout(row_hardware)
        
        # Row 3: Checkboxes (Position Jitter, Micro Pauses, etc.)
        row_options1 = QtWidgets.QHBoxLayout()
        self.chk_position_jitter = QtWidgets.QCheckBox("Position Jitter")
        self.chk_position_jitter.setToolTip("添加微小的位置随机性 (±2px)")
        row_options1.addWidget(self.chk_position_jitter)
        
        self.chk_micro_pauses = QtWidgets.QCheckBox("Micro Pauses")
        self.chk_micro_pauses.setToolTip("偶尔短暂停顿 (模拟真人行为)")
        row_options1.addWidget(self.chk_micro_pauses)
        row_options1.addStretch(1)
        elay.addLayout(row_options1)
        
        # Row 4: Advanced human-like behavior
        row_options2 = QtWidgets.QHBoxLayout()
        self.chk_fatigue = QtWidgets.QCheckBox("Fatigue Simulation")
        self.chk_fatigue.setToolTip("模拟疲劳: 操作越久速度越慢")
        row_options2.addWidget(self.chk_fatigue)
        
        self.chk_breaks = QtWidgets.QCheckBox("Random Breaks")
        self.chk_breaks.setToolTip("随机短暂休息 (模拟真人行为)")
        row_options2.addWidget(self.chk_breaks)
        
        self.chk_mistakes = QtWidgets.QCheckBox("Mistake Simulation")
        self.chk_mistakes.setToolTip("模拟失误: 偶尔点错然后重新点击")
        row_options2.addWidget(self.chk_mistakes)
        row_options2.addStretch(1)
        elay.addLayout(row_options2)
        
        # Separator line
        separator = QtWidgets.QFrame()
        separator.setFrameShape(QtWidgets.QFrame.Shape.HLine)
        separator.setFrameShadow(QtWidgets.QFrame.Shadow.Sunken)
        elay.addWidget(separator)
        
        # Row 5: Save button (at the bottom)
        row_save = QtWidgets.QHBoxLayout()
        row_save.addStretch(1)
        self.btn_save_port = QtWidgets.QPushButton("💾 保存设置")
        self.btn_save_port.setToolTip("保存所选端口到配置文件")
        self.btn_save_port.setMinimumWidth(150)
        row_save.addWidget(self.btn_save_port)
        row_save.addStretch(1)
        elay.addLayout(row_save)

        tab_timing_layout.addWidget(enhanced_group)

        tab_timing_layout.addStretch(1)

        # Paint (main tab)
        paint_group = QtWidgets.QGroupBox("绘画")
        paint_layout = QtWidgets.QVBoxLayout(paint_group)

        rowm = QtWidgets.QHBoxLayout()
        rowm.addWidget(QtWidgets.QLabel("方式:"))
        self.cbo_paint_mode = QtWidgets.QComboBox()
        self.cbo_paint_mode.addItems(["按行绘画", "按色绘画"])
        rowm.addWidget(self.cbo_paint_mode)
        rowm.addStretch(1)
        paint_layout.addLayout(rowm)

        row_bucket = QtWidgets.QHBoxLayout()
        self.chk_bucket_fill = QtWidgets.QCheckBox("优先填充最大区域的油漆桶")
        self.spin_bucket_min = QtWidgets.QSpinBox()
        self.spin_bucket_min.setRange(0, 100000)
        self.spin_bucket_min.setSingleStep(10)
        self.spin_bucket_min.setSuffix(" 最小格数")
        row_bucket.addWidget(self.chk_bucket_fill)
        row_bucket.addStretch(1)
        row_bucket.addWidget(QtWidgets.QLabel("最小值:"))
        row_bucket.addWidget(self.spin_bucket_min)
        paint_layout.addLayout(row_bucket)

        row_bucket2 = QtWidgets.QHBoxLayout()
        self.chk_bucket_regions = QtWidgets.QCheckBox("填充大区域 (先画边界)")
        self.spin_bucket_regions_min = QtWidgets.QSpinBox()
        self.spin_bucket_regions_min.setRange(0, 100000)
        self.spin_bucket_regions_min.setSingleStep(25)
        self.spin_bucket_regions_min.setSuffix(" 最小格数")
        row_bucket2.addWidget(self.chk_bucket_regions)
        row_bucket2.addStretch(1)
        row_bucket2.addWidget(QtWidgets.QLabel("最小值:"))
        row_bucket2.addWidget(self.spin_bucket_regions_min)
        paint_layout.addLayout(row_bucket2)

        rowp = QtWidgets.QHBoxLayout()
        self.btn_paint = QtWidgets.QPushButton("开始绘画")
        self.btn_resume = QtWidgets.QPushButton("继续")
        self.btn_resume.setEnabled(False)
        self.btn_erase = QtWidgets.QPushButton("清除画布")
        self.btn_stop = QtWidgets.QPushButton("停止")
        self.btn_stop.setEnabled(False)
        rowp.addWidget(self.btn_paint)
        rowp.addWidget(self.btn_resume)
        rowp.addWidget(self.btn_erase)
        rowp.addWidget(self.btn_stop)
        paint_layout.addLayout(rowp)

        self.progress = QtWidgets.QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        paint_layout.addWidget(self.progress)

        tab_main_layout.addWidget(paint_group)

        # Add link label at the bottom
        link_label = QtWidgets.QLabel()
        link_label.setTextFormat(QtCore.Qt.TextFormat.RichText)
        link_label.setText('<a href="https://beer-studio.com" style="color: #C71585; text-decoration: underline; font-weight: bold;">翻译者: Beer-Studio</a>')
        link_label.setOpenExternalLinks(False)  # We'll handle this manually
        link_label.linkActivated.connect(lambda: webbrowser.open("https://beer-studio.com"))
        link_label.setAlignment(QtCore.Qt.AlignmentFlag.AlignCenter)
        tab_main_layout.addWidget(link_label)

        tab_main_layout.addStretch(1)

        # Wiring
        self.btn_load.clicked.connect(self._on_load)
        self.btn_select_canvas.clicked.connect(self._on_select_canvas)
        self.btn_select_canvas_fixed.clicked.connect(self._on_select_canvas_fixed_size)
        self.btn_set_shades_button.clicked.connect(lambda: self._capture_global_button("shades"))
        self.btn_set_back_button.clicked.connect(lambda: self._capture_global_button("back"))
        self.btn_show_main_overlay.clicked.connect(self._on_toggle_main_color_overlay)
        self.btn_set_paint_tool.clicked.connect(lambda: self._capture_global_button("paint_tool"))
        self.btn_set_bucket_tool.clicked.connect(lambda: self._capture_global_button("bucket_tool"))
        self.btn_set_eraser_tool.clicked.connect(lambda: self._capture_global_button("eraser_tool"))
        self.btn_set_eraser_thick_up.clicked.connect(lambda: self._capture_global_button("eraser_thick_up"))
        self.btn_add_color.clicked.connect(self._on_setup_new_color)
        self.btn_remove_color.clicked.connect(self._on_remove_selected_color)
        self.btn_fix_swap_rb.clicked.connect(self._on_fix_swap_rb)
        self.btn_paint.clicked.connect(self._on_paint)
        self.btn_resume.clicked.connect(self._on_resume)
        self.btn_erase.clicked.connect(self._on_erase)
        self.btn_stop.clicked.connect(self._on_stop)

        self.cbo_preset.currentTextChanged.connect(self._on_preset_changed)
        self.cbo_precision.currentTextChanged.connect(self._on_precision_changed)
        self.cbo_part.currentTextChanged.connect(self._on_part_changed)

        self.cbo_paint_mode.currentTextChanged.connect(self._on_paint_mode_changed)

        self.chk_bucket_fill.stateChanged.connect(lambda _v: self._on_bucket_fill_changed())
        self.spin_bucket_min.valueChanged.connect(lambda _v: self._on_bucket_fill_changed())
        self.chk_bucket_regions.stateChanged.connect(lambda _v: self._on_bucket_fill_changed())
        self.spin_bucket_regions_min.valueChanged.connect(lambda _v: self._on_bucket_fill_changed())

        self.spin_move.valueChanged.connect(self._on_timing_changed)
        self.spin_down.valueChanged.connect(self._on_timing_changed)
        self.spin_after.valueChanged.connect(self._on_timing_changed)
        self.spin_panel.valueChanged.connect(self._on_timing_changed)
        self.spin_shade.valueChanged.connect(self._on_timing_changed)
        self.spin_row.valueChanged.connect(self._on_timing_changed)
        self.chk_drag.stateChanged.connect(lambda _v: self._on_timing_changed(0))
        self.spin_drag_step.valueChanged.connect(self._on_timing_changed)
        self.spin_after_drag.valueChanged.connect(self._on_timing_changed)

        self.chk_verify.stateChanged.connect(lambda _v: self._on_verify_changed())
        self.spin_verify_tol.valueChanged.connect(lambda _v: self._on_verify_changed())
        self.spin_verify_passes.valueChanged.connect(lambda _v: self._on_verify_changed())
        self.chk_verify_streaming.stateChanged.connect(lambda _v: self._on_verify_changed())
        self.spin_verify_lag.valueChanged.connect(lambda _v: self._on_verify_changed())
        self.chk_verify_auto_recover.stateChanged.connect(lambda _v: self._on_verify_changed())

        self.chk_status_overlay.stateChanged.connect(lambda _v: self._on_status_overlay_changed())

        # Enhanced timing connections - Save immediately when changed
        self.chk_enhanced_timing.stateChanged.connect(lambda _v: self._on_enhanced_timing_changed())
        self.cbo_delay_profile.currentTextChanged.connect(lambda _v: self._on_enhanced_timing_changed())
        self.chk_hardware_mouse.stateChanged.connect(lambda _v: self._on_enhanced_timing_changed())
        self.cbo_mouse_port.currentTextChanged.connect(lambda _v: self._on_mouse_port_changed())
        self.btn_refresh_ports.clicked.connect(self._on_refresh_ports)
        self.btn_save_port.clicked.connect(self._on_save_port)
        self.chk_position_jitter.stateChanged.connect(lambda _v: self._on_enhanced_timing_changed())
        self.chk_micro_pauses.stateChanged.connect(lambda _v: self._on_enhanced_timing_changed())
        self.chk_fatigue.stateChanged.connect(lambda _v: self._on_human_behavior_changed())
        self.chk_breaks.stateChanged.connect(lambda _v: self._on_human_behavior_changed())
        self.chk_mistakes.stateChanged.connect(lambda _v: self._on_human_behavior_changed())

    def _on_status_overlay_changed(self) -> None:
        self._cfg.status_overlay_enabled = bool(self.chk_status_overlay.isChecked())
        self._save_cfg()
        if not self._cfg.status_overlay_enabled:
            self._hide_status_overlay()

    def _on_refresh_ports(self) -> None:
        """Refresh COM port list in dropdown (manual action only, not called on startup)."""
        try:
            import serial.tools.list_ports
            
            # Save current selection
            current = self.cbo_mouse_port.currentText()
            
            # Clear and repopulate
            self.cbo_mouse_port.clear()
            
            ports = list(serial.tools.list_ports.comports())
            
            if not ports:
                self.cbo_mouse_port.addItem("(未找到端口)")
                self.statusBar().showMessage("未找到 COM 端口", 3000)
                return
            
            # Add ports to dropdown
            arduino_found = False
            saved_port = getattr(self._cfg, "hardware_mouse_port", None)
            
            for port in ports:
                desc = port.description or "Unknown"
                
                # Check if it's Arduino
                is_arduino = any(keyword in desc.lower() for keyword in 
                               ['arduino', 'leonardo', 'pro micro', 'atmega32u4', 'usb serial', 'ch340'])
                
                # Check if it's the saved port
                is_saved = saved_port and port.device == saved_port
                
                if is_saved and is_arduino:
                    # Saved port + Arduino
                    self.cbo_mouse_port.addItem(f"{port.device} - {desc} ⭐💾")
                    arduino_found = True
                elif is_saved:
                    # Saved port (not Arduino)
                    self.cbo_mouse_port.addItem(f"{port.device} - {desc} 💾")
                elif is_arduino:
                    # Arduino (not saved)
                    self.cbo_mouse_port.addItem(f"{port.device} - {desc} ⭐")
                    arduino_found = True
                else:
                    # Regular port
                    self.cbo_mouse_port.addItem(f"{port.device} - {desc}")
            
            # Restore previous selection if exists
            if current:
                index = self.cbo_mouse_port.findText(current, QtCore.Qt.MatchFlag.MatchContains)
                if index >= 0:
                    self.cbo_mouse_port.setCurrentIndex(index)
            elif saved_port:
                # Auto-select saved port
                index = self.cbo_mouse_port.findText(saved_port, QtCore.Qt.MatchFlag.MatchContains)
                if index >= 0:
                    self.cbo_mouse_port.setCurrentIndex(index)
            
            if arduino_found:
                self.statusBar().showMessage(f"发现 {len(ports)} 个端口 (发现 Arduino ⭐)", 3000)
            else:
                self.statusBar().showMessage(f"发现 {len(ports)} 个端口", 3000)
                
        except ImportError:
            QtWidgets.QMessageBox.warning(
                self,
                "错误",
                "无法加载 pyserial\n\n安装: pip install pyserial"
            )
        except Exception as e:
            QtWidgets.QMessageBox.warning(
                self,
                "错误",
                f"搜索端口时出错:\n\n{e}"
            )
    
    def _on_save_port(self) -> None:
        """Save selected COM port only (checkboxes auto-save already)."""
        port_text = self.cbo_mouse_port.currentText().strip()
        
        # Allow saving even without port (to save other settings)
        port = None
        if port_text and port_text != "(未找到端口)":
            port = port_text.split(" - ")[0].split(" ")[0].strip()
        
        if not port:
            QtWidgets.QMessageBox.warning(
                self,
                "无端口",
                "请先选择端口再保存\n\n"
                "注意: 复选框设置会自动立即保存"
            )
            return
        
        # Save port to config.json
        self._cfg.hardware_mouse_port = port
        self._save_cfg()
        
        # Also save to mouse_config.json
        try:
            from .config import load_mouse_config, save_mouse_config
            mouse_config = load_mouse_config()
            mouse_config.arduino_port = port
            save_mouse_config(mouse_config)
            
            QtWidgets.QMessageBox.information(
                self,
                "💾 端口保存成功",
                f"已保存端口 {port}\n\n"
                f"📌 注意:\n"
                f"• 复选框设置会自动立即保存\n"
                f"• 此按钮仅用于保存端口"
            )
            self.statusBar().showMessage(f"已保存端口 {port}", 5000)
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            QtWidgets.QMessageBox.warning(
                self,
                "⚠️ 部分保存失败",
                f"config.json 保存成功\n"
                f"但 mouse_config.json 保存失败:\n\n{e}"
            )
    
    def _on_mouse_port_changed(self) -> None:
        """Called when port selection changes (but don't save automatically)."""
        # Just update the config in memory, don't save to file
        # User must click Save button to persist
        port_text = self.cbo_mouse_port.currentText().strip()
        if port_text and port_text != "(未找到端口)":
            # Extract just the COM port
            port = port_text.split(" - ")[0].split(" ")[0].strip()
            # Update in-memory config (for current session)
            self._cfg.hardware_mouse_port = port

    def _on_enhanced_timing_changed(self) -> None:
        """Save enhanced timing settings immediately (NO sync back to UI)."""
        # Block signals temporarily to prevent recursive calls
        self.chk_enhanced_timing.blockSignals(True)
        self.cbo_delay_profile.blockSignals(True)
        self.chk_hardware_mouse.blockSignals(True)
        self.chk_position_jitter.blockSignals(True)
        self.chk_micro_pauses.blockSignals(True)
        
        try:
            # Save to config.json
            self._cfg.use_advanced_delays = bool(self.chk_enhanced_timing.isChecked())
            
            profile_text = self.cbo_delay_profile.currentText().lower()
            if "fast" in profile_text:
                self._cfg.delay_profile = "fast"
            elif "careful" in profile_text:
                self._cfg.delay_profile = "careful"
            else:
                self._cfg.delay_profile = "default"
            
            self._cfg.use_hardware_mouse = bool(self.chk_hardware_mouse.isChecked())
            self._cfg.enable_position_jitter = bool(self.chk_position_jitter.isChecked())
            self._cfg.enable_micro_pauses = bool(self.chk_micro_pauses.isChecked())
            
            self._save_cfg()
            
            # Also save to mouse_config.json
            try:
                from .config import load_mouse_config, save_mouse_config
                mouse_config = load_mouse_config()
                
                # Position Jitter -> click_randomness_px
                if self.chk_position_jitter.isChecked():
                    mouse_config.click_randomness_px = 3
                else:
                    mouse_config.click_randomness_px = 0
                
                # Micro Pauses
                mouse_config.enable_micro_pause = bool(self.chk_micro_pauses.isChecked())
                
                save_mouse_config(mouse_config)
            except Exception as e:
                print(f"[WARNING] Failed to save to mouse_config.json: {e}")
        finally:
            # Unblock signals
            self.chk_enhanced_timing.blockSignals(False)
            self.cbo_delay_profile.blockSignals(False)
            self.chk_hardware_mouse.blockSignals(False)
            self.chk_position_jitter.blockSignals(False)
            self.chk_micro_pauses.blockSignals(False)

    def _on_human_behavior_changed(self) -> None:
        """Save human behavior settings immediately (NO sync back to UI)."""
        # Block signals temporarily
        self.chk_fatigue.blockSignals(True)
        self.chk_breaks.blockSignals(True)
        self.chk_mistakes.blockSignals(True)
        
        try:
            from .config import load_mouse_config, save_mouse_config
            mouse_config = load_mouse_config()
            
            mouse_config.enable_fatigue = bool(self.chk_fatigue.isChecked())
            mouse_config.enable_breaks = bool(self.chk_breaks.isChecked())
            mouse_config.enable_mistakes = bool(self.chk_mistakes.isChecked())
            
            save_mouse_config(mouse_config)
        except Exception as e:
            print(f"[WARNING] Failed to save human behavior settings: {e}")
        finally:
            # Unblock signals
            self.chk_fatigue.blockSignals(False)
            self.chk_breaks.blockSignals(False)
            self.chk_mistakes.blockSignals(False)

    def _on_toggle_main_color_overlay(self) -> None:
        # Toggle if already visible.
        try:
            if self._markers_overlay is not None and self._markers_overlay.isVisible():
                self._markers_overlay.hide()
                return
        except Exception:
            pass

        markers: list[Marker] = []
        for mc in getattr(self._cfg, "main_colors", []) or []:
            pos = getattr(mc, "pos", None)
            if not pos or tuple(pos) == (0, 0):
                continue
            rgb = getattr(mc, "rgb", (0, 200, 255))
            markers.append(Marker(label=str(getattr(mc, "name", "Color")), pos=(int(pos[0]), int(pos[1])), color=rgb))

        if not markers:
            QtWidgets.QMessageBox.information(
                self,
                "没有主色",
                "还没有保存的主色按钮位置\n\n请先使用'添加新颜色…'",
            )
            return

        self._markers_overlay = MarkersOverlay(
            markers=markers,
            title="主色按钮位置",
            duration_ms=15000,
        )
        self._markers_overlay.start()

    def _apply_persisted_state(self):
        # Restore preset
        if self._cfg.canvas_preset and self.cbo_preset.findText(self._cfg.canvas_preset) >= 0:
            self.cbo_preset.setCurrentText(self._cfg.canvas_preset)

        # Restore precision
        if self._cfg.canvas_preset == ONE_TO_ONE_PRESET_NAME:
            prec = getattr(self._cfg, "one_to_one_precision", None)
            if prec and self.cbo_precision.findText(prec) >= 0:
                self.cbo_precision.setCurrentText(prec)
        elif self._cfg.canvas_preset == SIXTEEN_NINE_PRESET_NAME:
            prec = getattr(self._cfg, "sixteen_nine_precision", None)
            if prec and self.cbo_precision.findText(prec) >= 0:
                self.cbo_precision.setCurrentText(prec)
        elif self._cfg.canvas_preset == NINE_SIXTEEN_PRESET_NAME:
            prec = getattr(self._cfg, "nine_sixteen_precision", None)
            if prec and self.cbo_precision.findText(prec) >= 0:
                self.cbo_precision.setCurrentText(prec)

        # Restore T-Shirt part
        if self._cfg.tshirt_part and self.cbo_part.findText(self._cfg.tshirt_part) >= 0:
            self.cbo_part.setCurrentText(self._cfg.tshirt_part)

        self._update_variant_ui_visibility()

        # Restore per-selection state (image + canvas)
        self._restore_selection_state()

        # Restore timing controls
        self._sync_timing_ui_from_cfg()

        # Restore paint mode
        self._sync_paint_mode_ui_from_cfg()

    def _sync_paint_mode_ui_from_cfg(self) -> None:
        # Block signals so we don't save during startup.
        self.cbo_paint_mode.blockSignals(True)
        try:
            pm = (getattr(self._cfg, "paint_mode", "row") or "row").strip().lower()
            if pm == "color":
                self.cbo_paint_mode.setCurrentText("按色绘画")
            else:
                self.cbo_paint_mode.setCurrentText("按行绘画")
        finally:
            self.cbo_paint_mode.blockSignals(False)

    def _on_paint_mode_changed(self, _text: str) -> None:
        self._cfg.paint_mode = "color" if self.cbo_paint_mode.currentIndex() == 1 else "row"
        self._save_cfg()

    def _sync_timing_ui_from_cfg(self):
        def to_ms(v: float) -> int:
            return int(round(max(0.0, float(v)) * 1000.0))

        # Block signals to avoid saving on startup repeatedly
        widgets = [
            self.spin_move,
            self.spin_down,
            self.spin_after,
            self.spin_panel,
            self.spin_shade,
            self.spin_row,
            self.spin_drag_step,
            self.spin_after_drag,
        ]
        
        signal_widgets = widgets + [
            self.chk_drag,
            self.chk_verify,
            self.spin_verify_tol,
            self.spin_verify_passes,
            self.chk_verify_streaming,
            self.spin_verify_lag,
            self.chk_verify_auto_recover,
            self.chk_bucket_fill,
            self.spin_bucket_min,
            self.chk_bucket_regions,
            self.spin_bucket_regions_min,
            self.chk_status_overlay,
            self.chk_enhanced_timing,
            self.cbo_delay_profile,
            self.chk_hardware_mouse,
            self.cbo_mouse_port,
            self.chk_position_jitter,
            self.chk_micro_pauses,
            self.chk_fatigue,
            self.chk_breaks,
            self.chk_mistakes,
        ]

        # Safety check: ensure widgets are still valid
        try:
            for w in signal_widgets:
                if w is None:
                    return
                w.blockSignals(True)
        except RuntimeError:
            # Widget already deleted
            return

        try:
            self.spin_move.setValue(to_ms(self._cfg.move_duration_s))
            self.spin_down.setValue(to_ms(self._cfg.mouse_down_s))
            self.spin_after.setValue(to_ms(self._cfg.after_click_delay_s))
            self.spin_panel.setValue(to_ms(self._cfg.panel_open_delay_s))
            self.spin_shade.setValue(to_ms(self._cfg.shade_select_delay_s))
            self.spin_row.setValue(to_ms(self._cfg.row_delay_s))

            self.chk_drag.setChecked(bool(getattr(self._cfg, "enable_drag_strokes", False)))
            self.spin_drag_step.setValue(to_ms(getattr(self._cfg, "drag_step_duration_s", 0.01)))
            self.spin_after_drag.setValue(to_ms(getattr(self._cfg, "after_drag_delay_s", 0.02)))

            self.chk_verify.setChecked(bool(getattr(self._cfg, "verify_rows", True)))
            self.spin_verify_tol.setValue(int(getattr(self._cfg, "verify_tolerance", 35)))
            self.spin_verify_passes.setValue(int(getattr(self._cfg, "verify_max_passes", 10)))

            self.chk_verify_streaming.setChecked(bool(getattr(self._cfg, "verify_streaming_enabled", False)))
            self.spin_verify_lag.setValue(int(getattr(self._cfg, "verify_streaming_lag", 10)))
            self.chk_verify_auto_recover.setChecked(bool(getattr(self._cfg, "verify_auto_recover_loops", False)))

            self.chk_bucket_fill.setChecked(bool(getattr(self._cfg, "bucket_fill_enabled", False)))
            self.spin_bucket_min.setValue(int(getattr(self._cfg, "bucket_fill_min_cells", 50)))

            self.chk_bucket_regions.setChecked(bool(getattr(self._cfg, "bucket_fill_regions_enabled", False)))
            self.spin_bucket_regions_min.setValue(int(getattr(self._cfg, "bucket_fill_regions_min_cells", 200)))

            self.chk_status_overlay.setChecked(bool(getattr(self._cfg, "status_overlay_enabled", True)))

            # Enhanced timing
            use_advanced = bool(getattr(self._cfg, "use_advanced_delays", False))
            use_hardware = bool(getattr(self._cfg, "use_hardware_mouse", False))
            profile = str(getattr(self._cfg, "delay_profile", "default")).lower()
            enable_pos_jitter = bool(getattr(self._cfg, "enable_position_jitter", True))
            enable_micro = bool(getattr(self._cfg, "enable_micro_pauses", True))
            
            self.chk_enhanced_timing.setChecked(use_advanced)
            if profile == "fast":
                self.cbo_delay_profile.setCurrentText("Fast")
            elif profile == "careful":
                self.cbo_delay_profile.setCurrentText("Careful")
            else:
                self.cbo_delay_profile.setCurrentText("Default")
            self.chk_hardware_mouse.setChecked(use_hardware)
            
            # Load saved port from BOTH config.json AND mouse_config.json (prefer config.json)
            port = getattr(self._cfg, "hardware_mouse_port", None)
            
            # Load ALL Enhanced Timing settings from mouse_config.json FIRST
            try:
                from .config import load_mouse_config
                mouse_config = load_mouse_config()
                
                print(f"[DEBUG] Loading mouse_config.json...")
                
                # Position Jitter - check BOTH config.json AND mouse_config.json
                # config.json: enable_position_jitter (boolean)
                # mouse_config.json: click_randomness_px (int > 0 means enabled)
                config_pos_jitter = bool(getattr(self._cfg, 'enable_position_jitter', True))
                mouse_pos_jitter = getattr(mouse_config, 'click_randomness_px', 3) > 0
                # Use config.json value if set, otherwise use mouse_config.json
                enable_position_jitter = config_pos_jitter if hasattr(self._cfg, 'enable_position_jitter') else mouse_pos_jitter
                self.chk_position_jitter.setChecked(bool(enable_position_jitter))
                
                # Micro Pauses - check BOTH config.json AND mouse_config.json
                config_micro = bool(getattr(self._cfg, 'enable_micro_pauses', True))
                mouse_micro = getattr(mouse_config, 'enable_micro_pause', True)
                enable_micro_pause = config_micro if hasattr(self._cfg, 'enable_micro_pauses') else mouse_micro
                self.chk_micro_pauses.setChecked(bool(enable_micro_pause))
                
                # Fatigue Simulation (only in mouse_config.json)
                enable_fatigue = getattr(mouse_config, 'enable_fatigue', True)
                self.chk_fatigue.setChecked(bool(enable_fatigue))
                
                # Random Breaks (only in mouse_config.json)
                enable_breaks = getattr(mouse_config, 'enable_breaks', True)
                self.chk_breaks.setChecked(bool(enable_breaks))
                
                # Mistake Simulation (only in mouse_config.json)
                enable_mistakes = getattr(mouse_config, 'enable_mistakes', True)
                self.chk_mistakes.setChecked(bool(enable_mistakes))
                
                # Hardware Mouse Port (fallback if not in config.json)
                if not port:
                    port = getattr(mouse_config, 'arduino_port', None)
                
            except Exception as e:
                print(f"[WARNING] Failed to load mouse_config.json: {e}")
                import traceback
                traceback.print_exc()
                # Use sensible defaults
                self.chk_position_jitter.setChecked(True)
                self.chk_micro_pauses.setChecked(True)
                self.chk_fatigue.setChecked(True)
                self.chk_breaks.setChecked(True)
                self.chk_mistakes.setChecked(True)
            
            # Now set the port in the ComboBox
            if port:
                # Add the port to combobox if not already there
                if self.cbo_mouse_port.findText(str(port), QtCore.Qt.MatchFlag.MatchContains) < 0:
                    self.cbo_mouse_port.addItem(f"{port} 💾")
                self.cbo_mouse_port.setEditText(str(port))
            else:
                # No saved port - show placeholder
                self.cbo_mouse_port.setEditText("")
        except RuntimeError:
            # Widget already deleted during initialization
            return
        finally:
            for w in signal_widgets:
                try:
                    w.blockSignals(False)
                except RuntimeError:
                    pass

    def _on_timing_changed(self, _value: int):
        # Persist timing settings immediately
        def to_s(ms: int) -> float:
            return max(0.0, float(ms) / 1000.0)

        self._cfg.move_duration_s = to_s(self.spin_move.value())
        self._cfg.mouse_down_s = to_s(self.spin_down.value())
        self._cfg.after_click_delay_s = to_s(self.spin_after.value())
        self._cfg.panel_open_delay_s = to_s(self.spin_panel.value())
        self._cfg.shade_select_delay_s = to_s(self.spin_shade.value())
        self._cfg.row_delay_s = to_s(self.spin_row.value())

        self._cfg.enable_drag_strokes = bool(self.chk_drag.isChecked())
        self._cfg.drag_step_duration_s = to_s(self.spin_drag_step.value())
        self._cfg.after_drag_delay_s = to_s(self.spin_after_drag.value())
        self._save_cfg()

    def _on_verify_changed(self) -> None:
        self._cfg.verify_rows = bool(self.chk_verify.isChecked())
        self._cfg.verify_tolerance = int(self.spin_verify_tol.value())
        self._cfg.verify_max_passes = int(self.spin_verify_passes.value())
        self._cfg.verify_streaming_enabled = bool(self.chk_verify_streaming.isChecked())
        self._cfg.verify_streaming_lag = int(self.spin_verify_lag.value())
        self._cfg.verify_auto_recover_loops = bool(self.chk_verify_auto_recover.isChecked())
        try:
            from .config import load_mouse_config, save_mouse_config
            mouse_cfg = load_mouse_config()
            mouse_cfg.verify_max_passes = self._cfg.verify_max_passes
            mouse_cfg.verify_settle_s = self._cfg.verify_settle_s
            mouse_cfg.verify_streaming_enabled = self._cfg.verify_streaming_enabled
            mouse_cfg.verify_streaming_lag = self._cfg.verify_streaming_lag
            save_mouse_config(mouse_cfg)
        except Exception as exc:
            print(f"[WARNING] Failed to save verification settings to mouse_config.json: {exc}")
        self._save_cfg()

    def _on_bucket_fill_changed(self) -> None:
        self._cfg.bucket_fill_enabled = bool(self.chk_bucket_fill.isChecked())
        self._cfg.bucket_fill_min_cells = int(self.spin_bucket_min.value())
        self._cfg.bucket_fill_regions_enabled = bool(self.chk_bucket_regions.isChecked())
        self._cfg.bucket_fill_regions_min_cells = int(self.spin_bucket_regions_min.value())
        self._save_cfg()

    def _refresh_config_view(self):
        self.lst_colors.clear()
        for mc in self._cfg.main_colors:
            self.lst_colors.addItem(f"{mc.name}  ({len(mc.shades)} shades)")

        preset = self.cbo_preset.currentText()
        part_txt = ""
        if preset == ONE_TO_ONE_PRESET_NAME:
            part_txt = f" — {self.cbo_precision.currentText()}"
        elif preset == SIXTEEN_NINE_PRESET_NAME:
            part_txt = f" — {self.cbo_precision.currentText()}"
        elif preset == NINE_SIXTEEN_PRESET_NAME:
            part_txt = f" — {self.cbo_precision.currentText()}"
        elif preset == TSHIRT_PRESET_NAME:
            part_txt = f" — {self.cbo_part.currentText()}"

        if self._canvas_rect is None:
            self.lbl_canvas.setText(f"画布{part_txt}: 未选择")
        else:
            x, y, w, h = self._canvas_rect
            self.lbl_canvas.setText(f"Canvas{part_txt}: x={x}, y={y}, w={w}, h={h}")

        sp = self._cfg.shades_panel_button_pos
        bp = self._cfg.back_button_pos
        pp = getattr(self._cfg, "paint_tool_button_pos", None)
        bk = getattr(self._cfg, "bucket_tool_button_pos", None)
        er = getattr(self._cfg, "eraser_tool_button_pos", None)
        eu = getattr(self._cfg, "eraser_thickness_up_button_pos", None)
        sp_txt = f"{sp}" if sp is not None else "(未设置)"
        bp_txt = f"{bp}" if bp is not None else "(未设置)"
        pp_txt = f"{pp}" if pp is not None else "(未设置)"
        bk_txt = f"{bk}" if bk is not None else "(未设置)"
        er_txt = f"{er}" if er is not None else "(未设置)"
        eu_txt = f"{eu}" if eu is not None else "(未设置)"
        self.lbl_global_buttons.setText(
            f"调色板 — 色板: {sp_txt} | 返回: {bp_txt} | 画笔: {pp_txt} | 油漆桶: {bk_txt} | 橡皮擦: {er_txt} | 橡皮擦+: {eu_txt}"
        )

    def _save_cfg(self):
        save_config(self._config_path, self._cfg)

    def _run_on_ui_thread(self, fn) -> None:
        # QTimer.singleShot reliably queues work onto the Qt event loop.
        QtCore.QTimer.singleShot(0, fn)

    def _confirm_capture(self, label: str, res: ClickCaptureResult):
        self.statusBar().showMessage(f"已捕获 {label} 位置 {res.pos} rgb={res.rgb}", 5000)
        QtWidgets.QMessageBox.information(
            self,
            "已捕获",
            f"已捕获 {label}\n\n位置: {res.pos}\nRGB: {res.rgb}",
        )

    def _capture_click_async(self, title: str, message: str, apply_capture):
        """Shows a prompt, then uses a fullscreen overlay to pick a point + sample RGB."""
        QtWidgets.QMessageBox.information(self, title, message)

        ov = PointSelectOverlay(instruction="点击屏幕上的位置 (ESC/右键取消)")
        self._point_overlay = ov  # keep alive

        def on_sel(p: PointResult):
            rgb = get_screen_pixel_rgb(int(p.x), int(p.y))
            res = ClickCaptureResult(pos=(int(p.x), int(p.y)), rgb=rgb)
            self._run_on_ui_thread(lambda: apply_capture(res))

        ov.pointSelected.connect(on_sel)
        ov.cancelled.connect(lambda: None)
        ov.start()

    def _selected_preset_wh(self) -> Tuple[int, int]:
        preset = self.cbo_preset.currentText()
        if preset == ONE_TO_ONE_PRESET_NAME:
            precision = self.cbo_precision.currentText() or self._cfg.one_to_one_precision or "小"
            return ONE_TO_ONE_PRECISIONS.get(precision, ONE_TO_ONE_PRECISIONS["小"])
        if preset == SIXTEEN_NINE_PRESET_NAME:
            precision = self.cbo_precision.currentText() or getattr(self._cfg, "sixteen_nine_precision", "小") or "小"
            return SIXTEEN_NINE_PRECISIONS.get(precision, SIXTEEN_NINE_PRECISIONS["小"])
        if preset == NINE_SIXTEEN_PRESET_NAME:
            precision = self.cbo_precision.currentText() or getattr(self._cfg, "nine_sixteen_precision", "小") or "小"
            return NINE_SIXTEEN_PRECISIONS.get(precision, NINE_SIXTEEN_PRECISIONS["小"])
        if preset == TSHIRT_PRESET_NAME:
            part = self.cbo_part.currentText() or self._cfg.tshirt_part or "正面"
            return TSHIRT_PARTS.get(part, TSHIRT_PARTS["正面"])
        return (30, 30)

    def _current_selection_key(self) -> str:
        preset = self.cbo_preset.currentText()
        if preset == ONE_TO_ONE_PRESET_NAME:
            precision = self.cbo_precision.currentText() or self._cfg.one_to_one_precision or "小"
            return selection_key(preset, precision)
        if preset == SIXTEEN_NINE_PRESET_NAME:
            precision = self.cbo_precision.currentText() or getattr(self._cfg, "sixteen_nine_precision", "小") or "小"
            return selection_key(preset, precision)
        if preset == NINE_SIXTEEN_PRESET_NAME:
            precision = self.cbo_precision.currentText() or getattr(self._cfg, "nine_sixteen_precision", "小") or "小"
            return selection_key(preset, precision)
        if preset == TSHIRT_PRESET_NAME:
            part = self.cbo_part.currentText() if preset == TSHIRT_PRESET_NAME else None
            return selection_key(preset, part)
        return selection_key(preset, None)

    def _update_variant_ui_visibility(self) -> None:
        preset = self.cbo_preset.currentText()
        is_precision = preset in {ONE_TO_ONE_PRESET_NAME, SIXTEEN_NINE_PRESET_NAME, NINE_SIXTEEN_PRESET_NAME}
        is_tshirt = preset == TSHIRT_PRESET_NAME

        self.lbl_precision.setVisible(is_precision)
        self.cbo_precision.setVisible(is_precision)
        self.lbl_part.setVisible(is_tshirt)
        self.cbo_part.setVisible(is_tshirt)

    def _restore_selection_state(self) -> None:
        sel_key = self._current_selection_key()

        rect = self._cfg.last_canvas_rect_by_key.get(sel_key)
        if rect is None and self._cfg.last_canvas_rect is not None:
            rect = tuple(self._cfg.last_canvas_rect)
        self._canvas_rect = tuple(rect) if rect is not None else None

        img_path = self._cfg.last_image_path_by_key.get(sel_key)
        if not img_path and self._cfg.last_image_path:
            img_path = self._cfg.last_image_path

        self._loaded = None
        if img_path:
            p = Path(img_path)
            if p.exists():
                try:
                    w, h = self._selected_preset_wh()
                    grid = load_and_resize_to_grid(str(p), w=w, h=h)
                    self._loaded = LoadedImage(path=str(p), grid=grid)
                    self.lbl_image.setText(f"已加载: {p} ({w}x{h})")
                except Exception:
                    # If the image can't be loaded anymore, just ignore it.
                    self._loaded = None
                    self.lbl_image.setText("未加载图片")
            else:
                self.lbl_image.setText("未加载图片")
        else:
            self.lbl_image.setText("未加载图片")

        self._refresh_config_view()

    def _on_load(self):
        w, h = self._selected_preset_wh()
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self,
            "选择图片",
            str(Path.home()),
            "Images (*.png *.jpg *.jpeg *.bmp *.webp);;All Files (*.*)",
        )
        if not path:
            return
        try:
            grid = load_and_resize_to_grid(path, w=w, h=h)
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "导入失败", str(e))
            return

        self._loaded = LoadedImage(path=path, grid=grid)
        self.lbl_image.setText(f"已加载: {path} ({w}x{h})")

        sel_key = self._current_selection_key()
        self._cfg.last_image_path_by_key[sel_key] = path
        self._cfg.last_image_path = path
        self._cfg.canvas_preset = self.cbo_preset.currentText()
        if self.cbo_preset.currentText() == ONE_TO_ONE_PRESET_NAME:
            self._cfg.one_to_one_precision = self.cbo_precision.currentText() or self._cfg.one_to_one_precision
        if self.cbo_preset.currentText() == TSHIRT_PRESET_NAME:
            self._cfg.tshirt_part = self.cbo_part.currentText() or self._cfg.tshirt_part
        self._save_cfg()

    def _on_select_canvas(self):
        if self._loaded is None:
            QtWidgets.QMessageBox.information(self, "选择图片", "请先导入图片")
            return

        self._start_canvas_overlay()

    def _on_select_canvas_fixed_size(self):
        if self._loaded is None:
            QtWidgets.QMessageBox.information(self, "选择图片", "请先导入图片")
            return

        if self._canvas_rect is not None:
            default_size = f"{self._canvas_rect[2]}x{self._canvas_rect[3]}"
        else:
            default_size = "600x600"

        value, accepted = QtWidgets.QInputDialog.getText(
            self,
            "自定义画布大小",
            "输入宽度和高度 (格式: 宽x高 例如 661x659):",
            text=default_size,
        )
        if not accepted:
            return

        size = self._parse_canvas_size(value)
        if size is None:
            QtWidgets.QMessageBox.warning(
                self,
                "尺寸无效",
                "请输入 宽x高 格式，例如 661x659\n数值必须在 6 到 10000 像素之间",
            )
            return

        # Rebuild the image grid immediately so the overlay preview and the
        # eventual paint plan use the same W x H dimensions.
        try:
            grid = load_and_resize_to_grid(self._loaded.path, w=size[0], h=size[1])
        except Exception as exc:
            QtWidgets.QMessageBox.critical(
                self,
                "图片缩放失败",
                str(exc),
            )
            return

        self._loaded = LoadedImage(path=self._loaded.path, grid=grid)
        self.lbl_image.setText(
            f"已加载: {self._loaded.path} ({size[0]}x{size[1]})"
        )
        initial_native_rect = None
        if self._canvas_rect is not None:
            # Reuse the current canvas origin; the user can fine-tune it with
            # arrow keys and press Enter without dragging a new rectangle.
            initial_native_rect = (
                self._canvas_rect[0],
                self._canvas_rect[1],
                self._canvas_rect[0] + self._canvas_rect[2],
                self._canvas_rect[1] + self._canvas_rect[3],
            )
        self._start_canvas_overlay(fixed_size=size, initial_native_rect=initial_native_rect)

    @staticmethod
    def _parse_canvas_size(value: str) -> Optional[Tuple[int, int]]:
        normalized = value.strip().lower().replace("×", "x").replace(" ", "")
        parts = normalized.split("x")
        if len(parts) != 2:
            return None
        try:
            width, height = int(parts[0]), int(parts[1])
        except ValueError:
            return None
        if not (6 <= width <= 10000 and 6 <= height <= 10000):
            return None
        return width, height

    def _start_canvas_overlay(
        self,
        fixed_size: Optional[Tuple[int, int]] = None,
        initial_native_rect: Optional[Tuple[int, int, int, int]] = None,
    ):
        if self._loaded is None:
            return

        # Build preview pixmap from the resized grid (matches the preset exactly)
        grid = self._loaded.grid
        qimg = QtGui.QImage(grid.w, grid.h, QtGui.QImage.Format.Format_RGB888)
        for y in range(grid.h):
            for x in range(grid.w):
                r, g, b = grid.get(x, y)
                qimg.setPixel(x, y, QtGui.qRgb(r, g, b))
        pix = QtGui.QPixmap.fromImage(qimg)

        self._overlay = RectSelectOverlay(
            preview_pixmap=pix,
            fixed_size=fixed_size,
            initial_native_rect=initial_native_rect,
        )
        self._overlay.rectSelected.connect(self._on_canvas_rect_selected)
        self._overlay.cancelled.connect(lambda: None)
        self._overlay.start()

    def _on_canvas_rect_selected(self, r: RectResult):
        # Use selection as canvas rect (we'll refine snapping later)
        self._canvas_rect = (r.x, r.y, r.w, r.h)

        sel_key = self._current_selection_key()
        self._cfg.last_canvas_rect_by_key[sel_key] = self._canvas_rect
        self._cfg.last_canvas_rect = self._canvas_rect
        self._save_cfg()
        self._refresh_config_view()

        QtWidgets.QMessageBox.information(self, "画布已选择",
                f"已保存画布区域\n\n位置: ({r.x}, {r.y})\n大小: {r.w}x{r.h}",
            )

    def _capture_global_button(self, which: str):
        self._capture_click_async(
            "捕获",
            "关闭此对话框后，点击游戏中按钮的位置 (点击不会触发按钮)",
            lambda res: self._apply_global_button_capture(which, res),
        )

    def _apply_global_button_capture(self, which: str, res: ClickCaptureResult):
        if which == "shades":
            self._cfg.shades_panel_button_pos = res.pos
            self._confirm_capture("shades-panel button", res)
        elif which == "back":
            self._cfg.back_button_pos = res.pos
            self._confirm_capture("back button", res)
        elif which == "paint_tool":
            self._cfg.paint_tool_button_pos = res.pos
            self._confirm_capture("paint tool button", res)
        elif which == "bucket_tool":
            self._cfg.bucket_tool_button_pos = res.pos
            self._confirm_capture("bucket tool button", res)
        elif which == "eraser_tool":
            self._cfg.eraser_tool_button_pos = res.pos
            self._confirm_capture("eraser tool button", res)
        elif which == "eraser_thick_up":
            self._cfg.eraser_thickness_up_button_pos = res.pos
            self._confirm_capture("eraser thickness + button", res)
        self._save_cfg()
        self._refresh_config_view()

    def _on_preset_changed(self, _text: str):
        self._cfg.canvas_preset = self.cbo_preset.currentText()
        self._update_variant_ui_visibility()
        if self.cbo_preset.currentText() == ONE_TO_ONE_PRESET_NAME:
            self._cfg.one_to_one_precision = self.cbo_precision.currentText() or self._cfg.one_to_one_precision
        if self.cbo_preset.currentText() == SIXTEEN_NINE_PRESET_NAME:
            self._cfg.sixteen_nine_precision = self.cbo_precision.currentText() or getattr(
                self._cfg, "sixteen_nine_precision", "小"
            )
        if self.cbo_preset.currentText() == NINE_SIXTEEN_PRESET_NAME:
            self._cfg.nine_sixteen_precision = self.cbo_precision.currentText() or getattr(
                self._cfg, "nine_sixteen_precision", "小"
            )
        if self.cbo_preset.currentText() == TSHIRT_PRESET_NAME:
            self._cfg.tshirt_part = self.cbo_part.currentText() or self._cfg.tshirt_part
        self._save_cfg()
        self._restore_selection_state()

    def _on_precision_changed(self, _text: str):
        preset = self.cbo_preset.currentText()
        if preset == ONE_TO_ONE_PRESET_NAME:
            self._cfg.one_to_one_precision = self.cbo_precision.currentText() or self._cfg.one_to_one_precision
        elif preset == SIXTEEN_NINE_PRESET_NAME:
            self._cfg.sixteen_nine_precision = self.cbo_precision.currentText() or getattr(
                self._cfg, "sixteen_nine_precision", "小"
            )
        elif preset == NINE_SIXTEEN_PRESET_NAME:
            self._cfg.nine_sixteen_precision = self.cbo_precision.currentText() or getattr(
                self._cfg, "nine_sixteen_precision", "小"
            )
        else:
            return
        self._save_cfg()
        self._restore_selection_state()

    def _on_part_changed(self, _text: str):
        if self.cbo_preset.currentText() != TSHIRT_PRESET_NAME:
            return
        self._cfg.tshirt_part = self.cbo_part.currentText() or self._cfg.tshirt_part
        self._save_cfg()
        self._restore_selection_state()

    def _on_setup_new_color(self):
        name, ok = QtWidgets.QInputDialog.getText(self, "新颜色", "颜色名称:")
        if not ok or not name.strip():
            return
        name = name.strip()

        # Ensure global buttons exist (shades panel + back). Capture them as part of the wizard.
        self._wizard_ensure_globals_then_continue(name)

    def _wizard_ensure_globals_then_continue(self, color_name: str):
        if self._cfg.shades_panel_button_pos is None:
            self._capture_click_async(
                "添加新颜色",
                "添加颜色前，需要色板按钮的位置\n\n"
                "关闭此对话框后，点击打开色板的按钮",
                lambda res: self._wizard_set_global_then_continue(color_name, "shades", res),
            )
            return
        if self._cfg.back_button_pos is None:
            self._capture_click_async(
                "添加新颜色",
                "添加颜色前，需要返回按钮的位置\n\n"
                "关闭此对话框后，点击返回按钮 (回到主色页面)",
                lambda res: self._wizard_set_global_then_continue(color_name, "back", res),
            )
            return

        self._wizard_capture_main_color(color_name)

    def _wizard_set_global_then_continue(self, color_name: str, which: str, res: ClickCaptureResult):
        if which == "shades":
            self._cfg.shades_panel_button_pos = res.pos
            self._confirm_capture("shades-panel button", res)
        elif which == "back":
            self._cfg.back_button_pos = res.pos
            self._confirm_capture("back button", res)
        self._save_cfg()
        self._refresh_config_view()
        # Continue capturing any remaining globals, then proceed.
        self._wizard_ensure_globals_then_continue(color_name)

    def _wizard_capture_main_color(self, name: str):
        self._capture_click_async(
            "添加新颜色",
            "第1步: 点击主调色板中的主色按钮",
            lambda res: self._wizard_after_main_capture(name, res),
        )

    def _wizard_after_main_capture(self, name: str, res: ClickCaptureResult):
        self._confirm_capture(f"main color '{name}'", res)
        main = MainColor(name=name, pos=res.pos, rgb=res.rgb, shades=[])
        self._cfg.main_colors.append(main)
        self._save_cfg()
        self._refresh_config_view()

        QtWidgets.QMessageBox.information(
            self,
            "添加新颜色",
            "第2步: 在游戏中打开色板\n"
            "然后逐个点击每个色板按钮 (左键点击)\n"
            "完成后点击'完成'",
        )

        # Collect shade picks until user clicks Finish.
        # Important: keep this NON-MODAL so you can freely interact with the game.
        shades: list[ShadeButton] = []
        self._shade_capture_active = True

        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle(f"捕获颜色 — {name}")
        dlg.setModal(False)
        dlg.setWindowFlags(dlg.windowFlags() | QtCore.Qt.WindowType.WindowStaysOnTopHint)

        v = QtWidgets.QVBoxLayout(dlg)
        lbl = QtWidgets.QLabel(
            "点击'捕获下一个色板'，然后点击游戏中色板按钮的位置\n"
            "重复直到完成，然后点击'完成'" 
        )
        lbl.setWordWrap(True)
        v.addWidget(lbl)

        lst = QtWidgets.QListWidget()
        v.addWidget(lst)

        row = QtWidgets.QHBoxLayout()
        btn_capture = QtWidgets.QPushButton("捕获下一个色板")
        btn_finish = QtWidgets.QPushButton("完成")
        row.addWidget(btn_capture)
        row.addWidget(btn_finish)
        v.addLayout(row)

        def add_shade_capture(res2: ClickCaptureResult):
            if not getattr(self, "_shade_capture_active", False):
                return
            shade_name = f"shade-{len(shades)+1}"
            sh = ShadeButton(name=shade_name, pos=res2.pos, rgb=res2.rgb)
            shades.append(sh)
            lst.addItem(f"{shade_name} @ {res2.pos} rgb={res2.rgb}")
            self.statusBar().showMessage(f"已捕获 {shade_name} 位置 {res2.pos} rgb={res2.rgb}", 4000)

        def capture_one():
            if not getattr(self, "_shade_capture_active", False):
                return

            ov = PointSelectOverlay(instruction="点击色板按钮位置 (ESC/右键取消)")
            self._point_overlay = ov

            def on_sel(p: PointResult):
                rgb = get_screen_pixel_rgb(int(p.x), int(p.y))
                r = ClickCaptureResult(pos=(int(p.x), int(p.y)), rgb=rgb)
                self._run_on_ui_thread(lambda: add_shade_capture(r))

            def on_cancel():
                self.statusBar().showMessage("已取消颜色捕获", 3000)

            ov.pointSelected.connect(on_sel)
            ov.cancelled.connect(on_cancel)
            ov.start()

        def finish():
            self._shade_capture_active = False
            # Save shades into matching main color
            for mc in self._cfg.main_colors:
                if mc.name == name and mc.pos == main.pos:
                    mc.shades = shades
                    break
            self._save_cfg()
            self._refresh_config_view()
            dlg.close()

            QtWidgets.QMessageBox.information(
                self,
                "颜色已保存",
                f"已保存 {len(shades)} 个颜色到 '{name}'。",
            )

        def on_close(_event):
            # If user closes the window, stop capturing to avoid orphan overlays.
            self._shade_capture_active = False

        dlg.closeEvent = on_close  # type: ignore[method-assign]

        btn_capture.clicked.connect(capture_one)
        btn_finish.clicked.connect(finish)

        dlg.show()
        dlg.raise_()
        dlg.activateWindow()

    def _on_remove_selected_color(self):
        idx = self.lst_colors.currentRow()
        if idx < 0:
            return
        if idx >= len(self._cfg.main_colors):
            return
        name = self._cfg.main_colors[idx].name
        if (
            QtWidgets.QMessageBox.question(
                self,
                "删除",
                f"是否删除颜色 '{name}'?",
            )
            != QtWidgets.QMessageBox.StandardButton.Yes
        ):
            return
        self._cfg.main_colors.pop(idx)
        self._save_cfg()
        self._refresh_config_view()

    def _on_fix_swap_rb(self):
        if (
            QtWidgets.QMessageBox.question(
                self,
                "交换 R/B 通道?",
                "如果捕获的调色板颜色看起来不对 (例如黄色显示为蓝色)\n"
                "这可能是 R/B 通道交换问题\n"
                "这将交换所有已保存主色/副色的红色和蓝色通道\n\n"
                "是否继续?",
            )
            != QtWidgets.QMessageBox.StandardButton.Yes
        ):
            return

        def swap(rgb):
            r, g, b = rgb
            return (b, g, r)

        for mc in self._cfg.main_colors:
            mc.rgb = swap(mc.rgb)
            for sh in mc.shades:
                sh.rgb = swap(sh.rgb)

        self._save_cfg()
        self._refresh_config_view()
        QtWidgets.QMessageBox.information(self, "完成", "已交换所有保存颜色的 R/B 通道")

    def _on_paint(self):
        if self._loaded is None:
            QtWidgets.QMessageBox.information(self, "缺少", "请先导入图片")
            return
        if self._canvas_rect is None:
            QtWidgets.QMessageBox.information(self, "缺少", "请先选择画布区域")
            return

        if (
            not self._cfg.main_colors
            or self._cfg.shades_panel_button_pos is None
            or self._cfg.back_button_pos is None
        ):
            QtWidgets.QMessageBox.information(
                self,
                "缺少设置",
                "请先设置颜色和通用按钮\n\n"
                "需要: 至少一个带色板的主色，以及色板面板和返回按钮。",
            )
            return

        # Safety prompt
        if (
            QtWidgets.QMessageBox.warning(
                self,
                "即将开始绘画",
                "这将控制鼠标并在游戏中自动点击\n"
                "确保游戏已聚焦且调色板/画布可见\n\n"
                "提示: 点击确定后请立即切换到游戏窗口",
                QtWidgets.QMessageBox.StandardButton.Ok
                | QtWidgets.QMessageBox.StandardButton.Cancel,
            )
            != QtWidgets.QMessageBox.StandardButton.Ok
        ):
            return

        if not self._paint_countdown(seconds=3):
            return

        self._start_paint_worker(resume=False)

    def _on_erase(self) -> None:
        if self._canvas_rect is None:
            QtWidgets.QMessageBox.information(self, "缺少", "请先选择画布区域")
            return

        if self._cfg.eraser_tool_button_pos is None or self._cfg.eraser_thickness_up_button_pos is None:
            QtWidgets.QMessageBox.information(
                self,
                "缺少设置",
                "请先捕获橡皮擦按钮和橡皮擦加粗按钮 (颜色设置标签页)",
            )
            return

        if (
            QtWidgets.QMessageBox.warning(
                self,
                "即将开始清除",
                "这将控制鼠标并清除游戏中所有选定的画布\n"
                "确保游戏已聚焦且画布可见\n\n"
                "提示: 点击确定后请立即切换到游戏窗口",
                QtWidgets.QMessageBox.StandardButton.Ok
                | QtWidgets.QMessageBox.StandardButton.Cancel,
            )
            != QtWidgets.QMessageBox.StandardButton.Ok
        ):
            return

        if not self._paint_countdown(seconds=3):
            return

        # Erasing invalidates any paused paint session.
        self._reset_paint_session()
        self._start_erase_worker()

    def _on_erase_done(self) -> None:
        self.btn_paint.setEnabled(True)
        self.btn_resume.setEnabled(False)
        self.btn_erase.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self._stop_esc_listener()
        self._hide_status_overlay()
        self.statusBar().showMessage("清除完成", 4000)

    def _on_erase_stopped(self, msg: str) -> None:
        self.btn_paint.setEnabled(True)
        self.btn_resume.setEnabled(False)
        self.btn_erase.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self._stop_esc_listener()
        self._hide_status_overlay()
        self.statusBar().showMessage(msg or "已停止清除", 4000)

    def _on_erase_error(self, msg: str) -> None:
        self.btn_paint.setEnabled(True)
        self.btn_resume.setEnabled(False)
        self.btn_erase.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self._stop_esc_listener()
        self._hide_status_overlay()
        QtWidgets.QMessageBox.warning(self, "清除失败", f"清除过程出错\n\n错误: {msg}")

    def _start_erase_worker(self) -> None:
        if self._canvas_rect is None:
            return

        self.btn_paint.setEnabled(False)
        self.btn_resume.setEnabled(False)
        self.btn_erase.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self._stop_flag = False
        self._stop_reason = None

        # Capture the active (foreground) window as the game window for overlay anchoring.
        self._game_window_rect = self._capture_foreground_window_rect()
        self._start_esc_listener()

        if bool(getattr(self._cfg, "status_overlay_enabled", True)):
            try:
                ov = self._ensure_status_overlay()
                if self._game_window_rect is not None:
                    ov.set_anchor_rect(self._game_window_rect)
                if not ov.isVisible():
                    ov.start()
                ov.set_status("开始清除…")
            except Exception:
                pass

        signals = WorkerSignals()
        qc = QtCore.Qt.ConnectionType.QueuedConnection
        signals.status.connect(self._on_worker_status, qc)
        signals.finished.connect(self._on_erase_done, qc)
        signals.error.connect(self._on_erase_error, qc)
        signals.stopped.connect(self._on_erase_stopped, qc)

        def work():
            try:
                opts = PainterOptions(
                    move_duration_s=self._cfg.move_duration_s,
                    mouse_down_s=self._cfg.mouse_down_s,
                    after_click_delay_s=self._cfg.after_click_delay_s,
                    panel_open_delay_s=self._cfg.panel_open_delay_s,
                    shade_select_delay_s=self._cfg.shade_select_delay_s,
                    row_delay_s=self._cfg.row_delay_s,
                    enable_drag_strokes=bool(getattr(self._cfg, "enable_drag_strokes", False)),
                    drag_step_duration_s=float(getattr(self._cfg, "drag_step_duration_s", 0.01)),
                    after_drag_delay_s=float(getattr(self._cfg, "after_drag_delay_s", 0.02)),
                    use_enhanced_timing=bool(getattr(self._cfg, "use_advanced_delays", False)),
                    use_hardware_mouse=bool(getattr(self._cfg, "use_hardware_mouse", False)),
                    hardware_click_only=bool(getattr(self, "_hardware_click_override", False)),
                    hardware_mouse_port=(
                        getattr(self, "_hardware_port_override", None)
                        or getattr(self._cfg, "hardware_mouse_port", None)
                    ),
                    hardware_mouse_baudrate=int(getattr(self, "_hardware_baudrate_override", 115200)),
                )

                grid_w, grid_h = self._selected_preset_wh()

                def status_cb(msg: str) -> None:
                    try:
                        signals.status.emit(str(msg))
                    except Exception:
                        pass

                erase_canvas(
                    cfg=self._cfg,
                    canvas_rect=self._canvas_rect,
                    grid_w=int(grid_w),
                    grid_h=int(grid_h),
                    options=opts,
                    should_stop=lambda: self._stop_flag,
                    status_cb=status_cb,
                )

                if self._stop_flag:
                    signals.stopped.emit("清除已停止")
                    return

                signals.finished.emit()
            except Exception as e:
                signals.error.emit(str(e))

        threading.Thread(target=work, daemon=True).start()

    def _paint_countdown(self, seconds: int = 3) -> bool:
        """显示开始前的倒计时"""
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle("准备开始")
        dlg.setModal(True)

        v = QtWidgets.QVBoxLayout(dlg)
        lbl = QtWidgets.QLabel()
        lbl.setWordWrap(True)
        v.addWidget(lbl)
        btn_cancel = QtWidgets.QPushButton("取消")
        v.addWidget(btn_cancel)

        remaining = {"n": max(0, int(seconds))}

        def update_text():
            n = remaining["n"]
            if n <= 0:
                lbl.setText("即将开始…")
            else:
                lbl.setText(
                    "请切换到游戏窗口。\n\n"
                    f"{n} 秒后开始…\n\n"
                    "提示: 将鼠标移到左上角"
                )

        timer = QtCore.QTimer(dlg)

        def tick():
            remaining["n"] -= 1
            update_text()
            if remaining["n"] <= 0:
                timer.stop()
                dlg.accept()

        def cancel():
            timer.stop()
            dlg.reject()

        btn_cancel.clicked.connect(cancel)

        update_text()
        timer.timeout.connect(tick)
        timer.start(1000)

        return dlg.exec() == QtWidgets.QDialog.DialogCode.Accepted

    def _on_stop(self):
        # Manual stop is a cancel.
        self._stop_reason = "stop"
        self._stop_flag = True
        self._stop_esc_listener()
    def _current_paint_session_sig(self) -> Optional[tuple]:
        if self._loaded is None or self._canvas_rect is None:
            return None
        return (
            self._loaded.path,
            self._loaded.grid.w,
            self._loaded.grid.h,
            tuple(self._canvas_rect),
            self._current_selection_key(),
            str(getattr(self._cfg, "paint_mode", "row")),
        )

    def _reset_paint_session(self) -> None:
        self._paint_total = 0
        self._paint_done.clear()
        self._paint_paused = False
        self._paint_session_sig = None
        self._paint_base_bucket_key = None
        self._paint_base_bucket_rgb = None
        self.btn_resume.setEnabled(False)

    def _on_progress(self, x: int, y: int, total: int):
        # Progress callbacks can arrive out of order (Paint-by-Color) and can
        # repeat due to verification repaints. Track unique completed cells.
        if self._loaded is None:
            return
        if total > 0:
            self._paint_total = int(total)
        key = (int(x), int(y))
        if key not in self._paint_done:
            self._paint_done.add(key)

        denom = max(1, int(self._paint_total) or int(total) or 1)
        pct = int((len(self._paint_done) / denom) * 100)
        self.progress.setValue(max(0, min(100, pct)))

        # Replica canvas progress (best-effort)
        if bool(getattr(self._cfg, "status_overlay_enabled", True)):
            try:
                ov = self._ensure_status_overlay()
                if self._game_window_rect is not None:
                    ov.set_anchor_rect(self._game_window_rect)
                if not ov.isVisible():
                    ov.start()
                ov.mark_painted(int(x), int(y))
            except Exception:
                pass

    def _on_paint_done(self):
        self.btn_paint.setEnabled(True)
        self.btn_resume.setEnabled(False)
        self.btn_erase.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.progress.setValue(100)
        self._stop_esc_listener()
        self._hide_status_overlay()
        self._reset_paint_session()

    def _on_paint_paused(self, msg: str) -> None:
        self.btn_paint.setEnabled(True)
        self.btn_resume.setEnabled(True)
        self.btn_erase.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self._stop_esc_listener()
        self._hide_status_overlay()
        self._paint_paused = True
        self.statusBar().showMessage(msg or "已暂停", 4000)

    def _on_paint_stopped(self, msg: str) -> None:
        self.btn_paint.setEnabled(True)
        self.btn_resume.setEnabled(False)
        self.btn_erase.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self._stop_esc_listener()
        self._hide_status_overlay()
        self._reset_paint_session()
        self.statusBar().showMessage(msg or "已停止", 4000)

    def _on_paint_error(self, msg: str):
        self.btn_paint.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.btn_erase.setEnabled(True)
        self._stop_esc_listener()
        self._hide_status_overlay()

        # Keep the session state so the user can tweak settings and resume.
        self._paint_paused = True
        self.btn_resume.setEnabled(True)
        QtWidgets.QMessageBox.warning(
            self,
            "绘画已暂停",
            "绘画过程中发生错误并已暂停\n\n"
            "您可以调整时序/验证设置，然后点击'继续'从最近完成的步骤继续\n\n"
            f"Error: {msg}",
        )

    def _start_paint_worker(self, resume: bool) -> None:
        if self._loaded is None or self._canvas_rect is None:
            return

        total = self._loaded.grid.w * self._loaded.grid.h
        if not resume:
            self._reset_paint_session()
            self._paint_total = total
            self._paint_session_sig = self._current_paint_session_sig()
        else:
            # Validate that the session hasn't changed.
            cur_sig = self._current_paint_session_sig()
            if self._paint_session_sig is None or cur_sig != self._paint_session_sig:
                QtWidgets.QMessageBox.information(
                    self,
                    "无法继续",
                    "图片/画布/设置自上次运行后已更改\n\n请重新开始绘画",
                )
                self._reset_paint_session()
                return

        self.btn_paint.setEnabled(False)
        self.btn_resume.setEnabled(False)
        self.btn_erase.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self._stop_flag = False
        self._stop_reason = None

        # Capture the active (foreground) window as the game window for overlay anchoring.
        # This runs after the countdown, so the user should have focused the game.
        self._game_window_rect = self._capture_foreground_window_rect()
        self._start_esc_listener()

        # Prepare the in-game status overlay (UI thread only).
        if bool(getattr(self._cfg, "status_overlay_enabled", True)):
            try:
                ov = self._ensure_status_overlay()
                if self._game_window_rect is not None:
                    ov.set_anchor_rect(self._game_window_rect)
                ov.set_grid(self._loaded.grid.w, self._loaded.grid.h, self._loaded.grid.pixels)
                if resume and self._paint_done:
                    for (xx, yy) in list(self._paint_done):
                        ov.mark_painted(int(xx), int(yy))
                if not ov.isVisible():
                    ov.start()
                ov.set_status("开始…")
            except Exception:
                pass

        signals = WorkerSignals()
        qc = QtCore.Qt.ConnectionType.QueuedConnection
        signals.progress.connect(self._on_worker_progress, qc)
        signals.status.connect(self._on_worker_status, qc)
        signals.verify_cell.connect(self._on_worker_verify_cell, qc)
        signals.bucket_base.connect(self._on_worker_bucket_base, qc)
        signals.finished.connect(self._on_paint_done, qc)
        signals.error.connect(self._on_paint_error, qc)
        signals.paused.connect(self._on_paint_paused, qc)
        signals.stopped.connect(self._on_paint_stopped, qc)

        def work():
            try:
                def hardware_disconnect_cb(reason: str) -> None:
                    # This callback may run on the serial monitor thread.
                    self._stop_reason = "hardware_disconnect"
                    self._stop_flag = True
                    try:
                        signals.status.emit(f"硬件鼠标已断开: {reason}")
                    except Exception:
                        pass

                opts = PainterOptions(
                    move_duration_s=self._cfg.move_duration_s,
                    mouse_down_s=self._cfg.mouse_down_s,
                    after_click_delay_s=self._cfg.after_click_delay_s,
                    panel_open_delay_s=self._cfg.panel_open_delay_s,
                    shade_select_delay_s=self._cfg.shade_select_delay_s,
                    row_delay_s=self._cfg.row_delay_s,
                    enable_drag_strokes=bool(getattr(self._cfg, "enable_drag_strokes", False)),
                    drag_step_duration_s=float(getattr(self._cfg, "drag_step_duration_s", 0.01)),
                    after_drag_delay_s=float(getattr(self._cfg, "after_drag_delay_s", 0.02)),
                    # Enhanced features
                    use_enhanced_timing=bool(getattr(self._cfg, "use_advanced_delays", False)),
                    use_hardware_mouse=bool(getattr(self._cfg, "use_hardware_mouse", False)),
                    hardware_click_only=bool(getattr(self, "_hardware_click_override", False)),
                    hardware_mouse_port=(
                        getattr(self, "_hardware_port_override", None)
                        or getattr(self._cfg, "hardware_mouse_port", None)
                    ),
                    hardware_mouse_baudrate=int(getattr(self, "_hardware_baudrate_override", 115200)),
                    delay_profile=str(getattr(self._cfg, "delay_profile", "default")),
                    enable_position_jitter=bool(getattr(self._cfg, "enable_position_jitter", True)),
                    enable_micro_pauses=bool(getattr(self._cfg, "enable_micro_pauses", True)),
                    hardware_disconnect_cb=hardware_disconnect_cb,
                )

                def get_pixel(x: int, y: int):
                    return self._loaded.grid.get(x, y)

                skip_fn = (lambda x, y: (int(x), int(y)) in self._paint_done) if resume else None

                def status_cb(msg: str) -> None:
                    try:
                        signals.status.emit(str(msg))
                    except Exception:
                        pass

                def verify_cb(pt: Optional[Tuple[int, int]]) -> None:
                    try:
                        if pt is None:
                            signals.verify_cell.emit(-1, -1)
                        else:
                            signals.verify_cell.emit(int(pt[0]), int(pt[1]))
                    except Exception:
                        pass

                def bucket_base_cb(main_name: str, sx: int, sy: int, r: int, g: int, b: int) -> None:
                    try:
                        signals.bucket_base.emit(str(main_name), int(sx), int(sy), int(r), int(g), int(b))
                    except Exception:
                        pass

                paint_grid(
                    cfg=self._cfg,
                    canvas_rect=self._canvas_rect,
                    grid_w=self._loaded.grid.w,
                    grid_h=self._loaded.grid.h,
                    get_pixel=get_pixel,
                    options=opts,
                    paint_mode=self._cfg.paint_mode,
                    skip=skip_fn,
                    allow_bucket_fill=(not resume),
                    allow_region_bucket_fill=(not resume) or (self._paint_base_bucket_key is not None),
                    resume_base_bucket_key=(
                        (self._paint_base_bucket_key[0], self._paint_base_bucket_key[1])
                        if resume and self._paint_base_bucket_key is not None
                        else None
                    ),
                    resume_base_bucket_rgb=(
                        self._paint_base_bucket_rgb if resume and self._paint_base_bucket_rgb is not None else None
                    ),
                    bucket_base_cb=bucket_base_cb,
                    progress_cb=lambda x, y: signals.progress.emit(x, y),
                    should_stop=lambda: self._stop_flag,
                    status_cb=status_cb,
                    verify_cb=verify_cb,
                )

                if self._stop_flag:
                    if self._stop_reason == "pause":
                        signals.paused.emit("已暂停 (ESC)")
                        return
                    if self._stop_reason == "stop":
                        signals.stopped.emit("已停止")
                        return
                    if self._stop_reason == "hardware_disconnect":
                        signals.stopped.emit("硬件鼠标已断开; 绘画已停止")
                        return

                signals.finished.emit()
            except Exception as e:
                if self._stop_reason == "hardware_disconnect":
                    signals.stopped.emit("硬件鼠标已断开; 绘画已停止")
                else:
                    signals.error.emit(str(e))

        threading.Thread(target=work, daemon=True).start()

    def _on_resume(self) -> None:
        if not self._paint_paused:
            return
        if self._loaded is None or self._canvas_rect is None:
            return
        if not self._paint_done:
            return

        # Short countdown to refocus the game window.
        if not self._paint_countdown(seconds=2):
            return

        self._paint_paused = False
        self._start_paint_worker(resume=True)


def _test_hardware_mouse_connection():
    """
    Test Hardware Mouse connection on startup if enabled.
    
    This function checks if hardware mouse is enabled in config,
    then attempts to auto-detect and connect to Arduino/ESP32.
    Prints status messages to console and returns connection info.
    
    Returns:
        dict: Connection result with 'success', 'port', 'version', 'message'
    """
    result = {
        'success': False,
        'enabled': False,
        'port': None,
        'version': None,
        'message': None
    }
    
    try:
        # Load config to check if hardware mouse is enabled
        config_path = default_config_path()
        cfg = load_config(config_path)
        
        # Check if hardware mouse is enabled
        use_hardware = bool(getattr(cfg, 'use_hardware_mouse', False))
        result['enabled'] = use_hardware
        
        if not use_hardware:
            print("[INFO] Hardware Mouse: Disabled")
            result['message'] = "硬件鼠标已禁用"
            return result
        
        print("[INFO] Hardware Mouse: Enabled - Testing connection...")
        
        # Try to import hardware mouse module
        try:
            from .hardware_mouse import HardwareMouse, find_arduino_port
        except ImportError as e:
            msg = f"Hardware Mouse module import failed: {e}"
            print(f"[WARNING] {msg}")
            result['message'] = f"硬件鼠标模块加载失败\n\n{e}"
            return result
        
        # Try to find Arduino port
        port = getattr(cfg, 'hardware_mouse_port', None)
        
        if not port:
            # Auto-detect
            print("[INFO] Auto-detecting Arduino/ESP32...")
            port = find_arduino_port()
            
        if not port:
            msg = "Arduino/ESP32 not detected"
            print(f"[WARNING] {msg}")
            print("[INFO] Please check:")
            print("  1. Arduino is plugged in via USB")
            print("  2. Drivers are installed")
            print("  3. Check Device Manager for COM port")
            print("[INFO] You can manually set port in mouse_config.json")
            result['message'] = (
                "❌ 未找到 Arduino/ESP32\n\n"
                "请检查:\n"
                "  1. Arduino 已插入 USB\n"
                "  2. 已安装驱动程序\n"
                "  3. 检查设备管理器 (Windows)\n\n"
                "或在 mouse_config.json 中设置端口"
            )
            return result
        
        # Try to connect
        print(f"[INFO] Connecting to {port}...")
        mouse = HardwareMouse()
        
        try:
            if mouse.connect(port):
                print(f"[SUCCESS] ✓ Hardware Mouse connected!")
                print(f"[INFO] Port: {mouse.device_port}")
                print(f"[INFO] Version: {mouse.device_version}")
                
                result['success'] = True
                result['port'] = mouse.device_port
                result['version'] = mouse.device_version
                
                # Test ping
                if mouse.ping():
                    print("[SUCCESS] ✓ Ping successful")
                else:
                    print("[WARNING] Ping failed (but connected)")
                
                # Get status
                status = mouse.get_status()
                if status:
                    print(f"[INFO] Device stats: {status}")
                    stats_str = ", ".join(f"{k}={v}" for k, v in status.items())
                else:
                    stats_str = "N/A"
                
                # Disconnect (will reconnect when painting starts)
                mouse.disconnect()
                print("[INFO] Connection test complete - ready to use!")
                
                result['message'] = (
                    f"✅ 硬件鼠标连接成功!\n\n"
                    f"端口: {result['port']}\n"
                    f"版本: {result['version']}\n"
                    f"状态: {stats_str}\n\n"
                    f"🎨 已准备就绪，可以安全绘画!"
                )
                
            else:
                msg = "Connection failed"
                print(f"[WARNING] {msg}")
                print("[INFO] Will fallback to PyAutoGUI")
                result['message'] = (
                    f"⚠️ 连接 {port} 失败\n\n"
                    f"将使用 PyAutoGUI 替代"
                )
                
        except Exception as e:
            msg = f"Connection error: {e}"
            print(f"[WARNING] {msg}")
            print("[INFO] Will fallback to PyAutoGUI")
            result['message'] = (
                f"⚠️ 连接错误\n\n"
                f"{e}\n\n"
                f"将使用 PyAutoGUI 替代"
            )
        
    except Exception as e:
        # Silent fail - don't crash the app
        print(f"[WARNING] Hardware Mouse test failed: {e}")
        print("[INFO] Continuing with PyAutoGUI...")
        result['message'] = f"⚠️ 硬件鼠标测试失败\n\n{e}\n\n使用 PyAutoGUI 替代"
    
    return result


def run(
    hardware_click: bool = False,
    hardware_port: Optional[str] = None,
    hardware_baudrate: int = 115200,
):
    # Qt on Windows can emit a scary-but-harmless DPI awareness warning on some setups.
    # Suppress that specific category to keep console output clean.
    rules = os.environ.get("QT_LOGGING_RULES", "")
    if "qt.qpa.window=false" not in rules:
        os.environ["QT_LOGGING_RULES"] = (rules + (";" if rules else "") + "qt.qpa.window=false").strip(";")

    app = QtWidgets.QApplication([])
    
    # Auto-connect to Hardware Mouse if enabled (before UI loads)
    connection_result = _test_hardware_mouse_connection()
    
    # Set white-pink theme with black text
    app.setStyleSheet("""
        QMainWindow {
            background-color: #ffffff;
            color: #000000;
        }
        QWidget {
            background-color: #ffffff;
            color: #000000;
        }
        QTabWidget::pane {
            border: 1px solid #C71585;
            background-color: #ffffff;
        }
        QTabBar::tab {
            background-color: #ffe0f0;
            color: #000000;
            border: 1px solid #C71585;
            padding: 8px 16px;
            margin-right: 2px;
        }
        QTabBar::tab:selected {
            background-color: #C71585;
            color: #ffffff;
        }
        QTabBar::tab:hover {
            background-color: #ff69b4;
            color: #000000;
        }
        QGroupBox {
            font-weight: bold;
            border: 2px solid #C71585;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 10px;
            color: #000000;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px 0 5px;
            background-color: #ffe0f0;
            color: #000000;
        }
        QPushButton {
            background-color: #C71585;
            color: #ffffff;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #ff69b4;
            color: #ffffff;
        }
        QPushButton:pressed {
            background-color: #8b0040;
            color: #ffffff;
        }
        QPushButton:disabled {
            background-color: #cccccc;
            color: #666666;
        }
        QLabel {
            color: #000000;
        }
        QComboBox {
            background-color: #ffe0f0;
            color: #000000;
            border: 1px solid #C71585;
            padding: 4px;
            border-radius: 3px;
        }
        QComboBox::drop-down {
            border: none;
        }
        QComboBox::down-arrow {
            width: 0;
            height: 0;
            border-left: 4px solid transparent;
            border-right: 4px solid transparent;
            border-top: 6px solid #C71585;
            margin: 2px;
        }
        QComboBox QAbstractItemView {
            background-color: #ffffff;
            color: #000000;
            border: 1px solid #C71585;
            selection-background-color: #C71585;
            selection-color: #000000;
        }
        QSpinBox {
            background-color: #ffe0f0;
            color: #000000;
            border: 1px solid #C71585;
            padding: 4px;
            border-radius: 3px;
        }
        QSpinBox::up-button {
            width: 0;
            height: 0;
            border: none;
        }
        QSpinBox::down-button {
            width: 0;
            height: 0;
            border: none;
        }
        QCheckBox {
            color: #000000;
        }
        QCheckBox::indicator {
            width: 16px;
            height: 16px;
            border: 2px solid #C71585;
            background-color: #ffe0f0;
            border-radius: 3px;
        }
        QCheckBox::indicator:checked {
            background-color: #C71585;
            border: 2px solid #C71585;
        }
        QCheckBox::indicator:hover {
            border-color: #ff69b4;
        }
        QListWidget {
            background-color: #ffe0f0;
            color: #000000;
            border: 1px solid #C71585;
            border-radius: 3px;
        }
        QListWidget::item {
            padding: 4px;
            border-bottom: 1px solid #ffcce6;
        }
        QListWidget::item:selected {
            background-color: #C71585;
            color: #000000;
        }
        QProgressBar {
            border: 2px solid #C71585;
            border-radius: 5px;
            text-align: center;
            color: #000000;
        }
        QProgressBar::chunk {
            background-color: #C71585;
            border-radius: 3px;
        }
        QStatusBar {
            background-color: #ffe0f0;
            color: #000000;
            border-top: 1px solid #C71585;
        }
    """)
    
    w = MainWindow(
        hardware_click_override=hardware_click,
        hardware_port_override=hardware_port,
        hardware_baudrate_override=hardware_baudrate,
    )
    w.resize(700, 400)
    w.show()
    
    # Show Hardware Mouse connection notification after window is shown
    if connection_result['enabled'] and connection_result['message']:
        # Use QTimer to show the message after the window is fully rendered
        def show_connection_status():
            if connection_result['success']:
                QtWidgets.QMessageBox.information(
                    w,
                    "🎮 Hardware Mouse",
                    connection_result['message']
                )
            elif connection_result['message']:
                QtWidgets.QMessageBox.warning(
                    w,
                    "⚠️ Hardware Mouse",
                    connection_result['message']
                )
        
        QtCore.QTimer.singleShot(500, show_connection_status)
    
    app.exec()
