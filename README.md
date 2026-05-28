# SocraticRead

> 面向终端场景的启发式深度阅读 AI 伴侣 —— 产品方案 + 大模型 Agent 原型

## 简历一句话（华为 BG 终端 AI 应用工程师）

**独立设计并实现 SocraticRead 终端 AI 阅读伴侣：基于 ESP32-S3 硬件架构与 GLM 大模型，构建「苏格拉底式启发对话 + 情境声景 + 阅读行为量化」闭环，完成 Flask 后端 Agent 编排、多轮记忆、联网技能调用与 Web 控制台原型，探索端侧 AI 在非侵入式阅读场景下的落地路径。**

---

## 项目简介

SocraticRead 是一款定位于「桌面智力伴侣」的终端 AI 产品。它将阅读从单向信息摄入转化为交互式思辨，通过：

- **苏格拉底式启发提问**：拒绝快餐式总结，引导用户自行推导结论
- **情境化动态声景**：根据文本语义匹配背景氛围（硬件方案）
- **阅读行为量化**：心流时长、阅读速度等元认知反馈（规划中）
- **物理按键交互**：ESP32-S3 + 麦克风/扬声器，捍卫注意力主权（硬件方案）

本仓库包含完整产品方案文档，以及基于 **智谱 GLM-4** 的软件原型（分阶段实验代码 + Web 控制台）。

## 技术栈

| 层级 | 技术 |
|------|------|
| 大模型 | 智谱 GLM-4-FlashX（OpenAI 兼容 API） |
| 后端 | Python 3 + Flask |
| Agent | 多轮对话记忆、命令-反馈循环、联网搜索技能 |
| 前端 | HTML/CSS/JS Web 控制台 |
| 终端硬件（方案） | ESP32-S3、INMP441、MAX98357 |
| 数据 | SQLite（规划中） |

## 快速开始

```bash
# 1. 克隆仓库
git clone https://github.com/LitPrincess/SocraticRead.git
cd SocraticRead

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 API Key（在 https://open.bigmodel.cn 申请）
copy .env.example .env
# 编辑 .env，填入 GLM_API_KEY

# 4. 启动 Web 控制台
python app.py

# 5. 浏览器访问 http://127.0.0.1:5000
```

## 项目结构

```
SocraticRead/
├── app.py                 # 主程序：Flask Web + 双模式 Agent
├── templates/index.html   # Web 控制台
├── docs/
│   ├── product_design.md  # 产品定义、需求分析、技术方案
│   └── development.md     # 分阶段开发流程
├── labs/                  # 渐进式实验代码（step1 → step5）
├── requirements.txt
└── .env.example
```

## 开发阶段概览

| 阶段 | 文件 | 能力 |
|------|------|------|
| Step 1 | `labs/step1.py` | GLM API 单次调用 |
| Step 2 | `labs/step2.py` | 终端多轮对话（无记忆） |
| Step 3 | `labs/step3.py` | 多轮对话 + 上下文记忆 |
| Step 4 | `labs/step4.py` | Agent 命令执行循环 |
| Step 5 | `labs/step5.py` | 联网搜索技能 + 防偷懒单步执行 |
| 最终 | `app.py` | Web 控制台 + 苏格拉底/Agent 双模式 |

详细说明见 [docs/development.md](docs/development.md)。

## 核心架构

```
用户输入 → Flask API → GLM 大模型
                ↓
         Agent 决策循环
         ├─ 完成：返回启发式回复
         └─ 命令：执行本地 CMD / 联网搜索 → 反馈给 LLM → 继续循环
                ↓
         Web 前端渲染（用户消息 / 执行步骤 / 最终结果）
```

## 硬件方案（规划中）

- **主控**：ESP32-S3
- **音频输入**：INMP441 数字麦克风（ASR）
- **音频输出**：MAX98357 功放扬声器（TTS + 情境声景）
- **交互**：实体按键 Start / Pause / End
- **后端**：Flask 服务对接 LLM，SQLite 存储阅读数据

## 作者

龚晓晗 · 信息产品设计课程项目

## License

MIT
