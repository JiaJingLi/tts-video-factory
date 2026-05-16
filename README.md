# AI 配音工厂 (TTS Video Factory)

从文字脚本到配音/视频的**一站式本地部署系统**，支持在线/离线声音引擎热切换，输出可选音频或视频格式。

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## ✨ 功能特性

- 🎙️ **统一 API 接口**，输入文字脚本即可生成配音
- 🔄 **引擎热切换**：在线（MiMo-TTS）/ 离线（GPT-SoVITS）无缝切换
- 🎵 **多格式输出**：音频（WAV/MP3/AAC/OGG/FLAC）或视频（MP4/AVI/MOV/MKV）
- 🎬 **视频合成**：支持自定义背景图/背景视频
- 🔒 **完全离线可运行**（使用 GPT-SoVITS 引擎时）
- 🖥️ **本地 GUI 界面** + **Web 界面** 双入口

## 🏗️ 架构概览

```
客户端/GUI
    │
    ▼ HTTP POST
FastAPI 网关 (gateway/api.py)
    │
    ├── 声音模型注册表 (gateway/models_registry.py)
    │
    ├── GPT-SoVITS 引擎 (engines/gpt_sovits_engine.py)  ← 本地离线
    ├── MiMo TTS 引擎  (engines/mimo_engine.py)          ← 云端在线
    │
    └── 视频合成器 (synthesizer/video_pipeline.py) ← FFmpeg + MoviePy
```

## 📁 项目结构

```
tts-video-factory/
├── gateway/
│   ├── api.py              # FastAPI 主应用、路由定义
│   ├── models_registry.py  # 声音模型注册与管理
│   └── schemas.py          # Pydantic 请求/响应模型
├── engines/
│   ├── base_engine.py      # 引擎抽象基类
│   ├── gpt_sovits_engine.py# GPT-SoVITS 本地引擎
│   └── mimo_engine.py      # MiMo 云端引擎
├── synthesizer/
│   └── video_pipeline.py   # 音频→视频合成、格式转换
├── static/
│   └── index.html          # Web 前端界面
├── outputs/                # 生成文件目录（Git 忽略）
├── samples/                # 声音样本目录（Git 忽略）
├── tts_gui.py              # 本地 tkinter GUI
├── config.py               # 全局配置（从环境变量读取）
├── .env.example            # 环境变量配置示例
├── requirements.txt
└── Dockerfile
```

## 🚀 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/JiaJingLi/tts-video-factory.git
cd tts-video-factory
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

> **注意**：还需要安装系统级 [FFmpeg](https://ffmpeg.org/download.html)，并确保已加入 PATH。

### 3. 配置环境变量

```bash
# 复制示例配置文件
cp .env.example .env

# 编辑 .env，填入你的 MiMo API Key（使用 GPT-SoVITS 则可留空）
```

`.env` 内容示例：

```env
MIMO_API_KEY=你的MiMo_API_Key
GPT_SOVITS_API=http://127.0.0.1:9880
```

### 4. 启动服务

```bash
# 方式一：命令行启动 API 服务
uvicorn gateway.api:app --host 127.0.0.1 --port 8000

# 方式二：启动本地 GUI
python tts_gui.py
```

浏览器访问 `http://127.0.0.1:8000` 即可使用 Web 界面。

### 5. Docker 部署

```bash
docker build -t tts-video-factory .
docker run -p 8000:8000 \
  -e MIMO_API_KEY=你的Key \
  -v $(pwd)/outputs:/app/outputs \
  tts-video-factory
```

## 🎤 使用 GPT-SoVITS 本地引擎（克隆自己的声音）

GPT-SoVITS 是一款开源声音克隆工具，可用自己的声音训练 TTS 模型。

### 安装 GPT-SoVITS

参考 [GPT-SoVITS 官方仓库](https://github.com/RVC-Boss/GPT-SoVITS) 安装，并下载预训练模型。

### 训练流程

| 步骤 | 说明 |
|------|------|
| 准备音频 | 1-2 小时清晰朗读（WAV/MP3/MP4） |
| 音频切片 | 自动切分为 3-10 秒片段 |
| ASR 标注 | faster-whisper 自动生成文字标注 |
| 特征提取 | BERT + HuBERT + 说话人验证特征 |
| 模型训练 | SoVITS + GPT 训练（CPU 约 2h / GPU 约 30min） |

### 启动 GPT-SoVITS API

```bash
cd G:/GPT-SoVITS
python api_v2.py -a 127.0.0.1 -p 9880
```

## 📡 API 接口

### 生成配音/视频

```
POST /api/v1/generate
```

请求示例：

```json
{
  "script": "欢迎收看今天的节目",
  "voice_model": "mimo-v2.5-tts",
  "output_type": "audio",
  "output_format": "mp3"
}
```

### 获取模型列表

```
GET /api/v1/models
```

### 获取引擎列表

```
GET /api/v1/engines
```

## ⚙️ 配置说明

所有配置通过环境变量或 `.env` 文件设置：

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `MIMO_API_KEY` | MiMo API 密钥 | 无（必填，使用 MiMo 引擎时） |
| `MIMO_BASE_URL` | MiMo API 地址 | `https://token-plan-cn.xiaomimimo.com/v1` |
| `GPT_SOVITS_API` | GPT-SoVITS 本地 API 地址 | `http://127.0.0.1:9880` |
| `GPT_SOVITS_REF_AUDIO` | 参考音频路径 | 自动查找 |
| `GPT_SOVITS_PROMPT_TEXT` | 参考音频文字内容 | 无 |

## 🔧 环境要求

| 组件 | 最低要求 | 推荐 |
|------|----------|------|
| Python | 3.10+ | 3.12 |
| 内存 | 8GB | 16GB+ |
| GPU | 无（CPU 可运行） | NVIDIA RTX 3060+ |
| FFmpeg | 4.0+ | 8.0+ |

## 📝 License

MIT License — 欢迎 Fork 和 Star ⭐
