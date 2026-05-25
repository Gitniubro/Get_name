# get_name

中文古诗文起名应用 — 整合多源古典语料，提供智能起名与统计评估。

## 项目架构

```
get_name/
├── frontend/          # React 19 + TypeScript + Vite 前端
├── backend/           # Python FastAPI 后端
├── data/              # 共享数据（诗词 JSON、笔画表、名字库）
└── scripts/           # 数据迁移脚本
```

## 快速开始

### 1. 安装数据

```bash
# 将三个原始项目的数据复制到 data/ 目录
python scripts/setup_data.py
```

### 2. 启动后端

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
```

### 3. 启动前端

```bash
cd frontend
pnpm install
pnpm dev
```

打开 http://localhost:5173 访问应用。

## 打包成 Windows EXE

### 前置要求

- Windows 系统
- Python >= 3.11
- Node.js + pnpm

### 打包步骤

```bash
# 1. 进入后端目录
cd backend

# 2. 安装所有依赖（含打包工具）
uv sync --dev

# 3. 运行打包脚本
uv run python build_exe.py
```

打包完成后，EXE 文件位于 `dist/get_name.exe`。

### 使用方式

双击 `dist/get_name.exe` 即可运行：
- 自动启动后端服务（http://127.0.0.1:8000）
- 自动打开浏览器访问应用
- 按 `Ctrl+C` 停止服务

### 手动打包（高级）

```bash
# 先构建前端
cd frontend
pnpm install
pnpm build

# 复制数据到后端目录
cd ../backend
xcopy /E /I ..\data data

# 使用 PyInstaller 打包
uv run pyinstaller \
  --name get_name \
  --onefile \
  --windowed \
  --add-data "data;data" \
  --add-data "..\frontend\dist;frontend\dist" \
  --hidden-import uvicorn.logging \
  --hidden-import uvicorn.loops.auto \
  --hidden-import uvicorn.protocols.http.auto \
  --hidden-import uvicorn.protocols.websocket.auto \
  --hidden-import pydantic_core \
  --hidden-import jieba \
  --hidden-import opencc \
  --hidden-import pypinyin \
  launcher.py
```

## 功能特性

- **多库整合**: 诗经、楚辞、唐诗、宋词、乐府、古诗、辞赋（7个来源）
- **智能过滤**: 拼音过滤、首字母过滤、禁用字过滤、笔画数过滤、性别过滤
- **统计评估**: 名字独特性、性别倾向、积极度、温暖度、能力感
- **批量生成**: 一次生成数百候选，按独特性排序
- **收藏功能**: 本地收藏，支持导出 JSON

## 数据来源

- [gushi_namer](https://github.com/holynova/gushi_namer) — 诗词 JSON 数据与随机抽名算法
- [get_chinese_name](https://github.com/wrk226/get_chinese_name) — 规则过滤、笔画表、名字验证库
- [poetic-chinese-names](https://github.com/psiQAQ/poetic-chinese-names) — 多库整合流水线与统计评估
