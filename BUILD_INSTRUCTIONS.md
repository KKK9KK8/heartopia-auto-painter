# 🔨 如何将程序打包为 EXE

## 打包步骤

### 1. 安装 Python
- 从 [python.org](https://www.python.org/downloads/) 下载 Python 3.10 或更高版本
- 确保 Python 已添加到 PATH（使用命令 `python --version` 测试）

### 2. 设置环境
运行 `setup_build.bat` 安装所有依赖项：
```batch
setup_build.bat
```

该文件将执行以下操作：
- 创建虚拟环境 (.venv)
- 从 requirements.txt 安装依赖包
- 安装 PyInstaller 用于打包
- 安装用于 stealth 打包的额外依赖包

### 3. 打包程序
设置完成后，运行：
```batch
build_stealth.bat
```

exe 文件将生成在：`dist\Painter_Stealth.exe`

## 📋 必要文件

### 主要文件
- ✅ `config.json` - 配置文件（已创建）
- ✅ `main.py` - 主程序
- ✅ `requirements.txt` - Python 依赖包
- ✅ `build_stealth.py` - 打包脚本
- ✅ `src/` - 源代码文件夹

### 打包脚本
- `setup_build.bat` - 用于设置环境
- `build_stealth.bat` - 用于打包 exe
- `build_stealth.py` - 使用反检测技术的 Python 打包脚本

## 🛠️ 使用的反检测技术

`build_stealth.py` 使用以下技术：
1. **随机可执行文件名** - 规避签名数据库
2. **去除调试符号** - 减少可供逆向工程的信息
3. **代码优化级别 2** - 改变字节码结构
4. **移除 PyInstaller 元数据** - 减少 PyInstaller 特征
5. **签名随机化** - 改变文件哈希
6. **反调试包装器** - 运行时检测调试器
7. **反虚拟机检测** - 检测虚拟机环境

## ⚠️ 重要说明

1. **这些技术是基础性的** - 仍可能被以下系统检测到：
   - 现代杀毒软件
   - 内核级反作弊系统
   - 行为分析系统

2. **使用场景** - 建议仅用于：
   - 个人环境
   - 测试用途
   - 不建议用于有反作弊系统的在线游戏

3. **风险**：
   - 可能被游戏封禁
   - 可能被杀毒软件标记
   - 风险自负

## 🔍 故障排除

### 问题：虚拟环境未创建
```batch
python -m venv .venv
```

### 问题：PyInstaller 无法运行
```batch
pip install --upgrade pyinstaller
```

### 问题：打包时出现依赖项错误
```batch
pip install --upgrade -r requirements.txt
pip install pywin32 psutil pyarmor
```

### 问题：找不到 config.json
config.json 文件已预先创建，如果丢失，请重新运行 setup_build.bat

## 📦 打包输出

打包成功后，你将获得：
- `dist\Painter_Stealth.exe` - 主 exe 文件
- 大小约 50-100 MB（取决于依赖项）

## 🚀 测试

1. 直接运行 exe：
```batch
dist\Painter_Stealth.exe
```

2. 或使用测试工具：
```batch
build_painter_tester.bat
```

## 📞 需要帮助？

如果遇到问题：
1. 检查所有文件是否完整
2. 重新运行 setup_build.bat
3. 检查控制台中的错误信息
4. 先尝试用 Python 运行：`python main.py`
