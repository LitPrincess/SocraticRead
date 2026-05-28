# SocraticRead 项目开发流程

本文档记录从 0 到 1 构建 SocraticRead 终端 AI 阅读伴侣的完整开发程序，对应 `labs/` 目录下的渐进式实验代码。

---

## 阶段 0：产品定义与需求分析

**产出**：`docs/product_design.md`

1. 明确产品定位：「桌面智力伴侣」，非侵入式终端 AI
2. 四维需求分析：认知（理解幻觉）、交互（物理隔离）、感官（心流声景）、行为（量化反馈）
3. 定义核心功能：启发式对话、情境声景、Start/Pause/End 三阶段流程
4. 确定技术路线：ESP32-S3 硬件 + Flask 后端 + GLM 大模型 + SQLite

---

## 阶段 1：大模型 API 接入（step1.py）

**目标**：验证 GLM API 连通性与基础对话能力

```
用户输入 → requests.post(GLM API) → 打印 AI 回复
```

**关键实现**：
- 使用 `python-dotenv` 管理 `GLM_API_KEY` / `GLM_API_URL`
- OpenAI 兼容格式的 `messages`  payload
- 模型选用 `glm-4-flashx`（低延迟，适合终端场景）

**验证命令**：
```bash
python labs/step1.py
```

**测试用例**：「如果用一句话概括《悲惨世界》的核心矛盾，你会怎么说？」

---

## 阶段 2：终端交互循环（step2.py）

**目标**：实现 CLI 持续对话，模拟终端设备上的交互体验

**关键实现**：
- `while True` 包裹 input/output 循环
- 退出机制：`退出` / `quit` / `exit`
- 空输入过滤

**局限**：每轮请求独立，无上下文记忆

---

## 阶段 3：多轮对话记忆（step3.py）

**目标**：让 AI 导师「记住」阅读过程中的前文，支撑连续思辨

**关键实现**：
```python
messages_history = [{"role": "system", "content": "..."}]
# 每轮：append user → 请求 API → append assistant
```

**意义**：苏格拉底式阅读需要跨轮追问，记忆是 Agent 的基础能力

---

## 阶段 4：Agent 命令执行循环（step4.py）

**目标**：从「对话助手」升级为「可执行任务的 Agent」

**核心架构 —— ReAct 式命令-反馈循环**：

```
用户指令
  → LLM 输出「命令：xxx」或「完成：xxx」
  → 若命令：subprocess 执行 → 结果反馈给 LLM → 继续循环
  → 若完成：输出总结，结束本轮
```

**关键约束（防偷懒）**：
1. 严禁一次输出多条命令
2. 严禁同回合内同时输出「命令」和「完成」
3. 严禁未收到系统反馈就宣布完成

**技术细节**：
- `subprocess.Popen` 实时流式读取 stdout（解决 yt-dlp 等长任务假死）
- `cmd /c` 包装，避免 PowerShell 别名问题
- 工作目录锁定为脚本目录，禁止绝对路径

---

## 阶段 5：联网技能 + 技能库（step5.py）

**目标**：扩展 Agent 能力边界，支持联网检索

**新增技能**：
| 技能 | 触发方式 | 底层实现 |
|------|----------|----------|
| 联网搜索 | `curl ... duckduckgo ...` | Python `requests.post` 替代 curl（解决中文编码） |
| 本地操作 | Windows CMD 命令 | `subprocess.run` |

**System Prompt 设计**：将技能库、路径约束、单步执行规则写入 system 角色，约束 LLM 行为

---

## 阶段 6：Web 控制台（app.py + templates/）

**目标**：提供可视化交互界面，模拟终端设备的 Web 管理端

**后端（Flask）**：
- `GET /`：渲染聊天控制台
- `POST /api/chat`：接收用户消息，运行 Agent 循环，返回结构化响应

**前端**：
- 用户消息 / Agent 执行步骤 / 最终结果 分类型渲染
- 双模式切换：苏格拉底阅读 / 联网 Agent

**Agent 循环优化**：
- 底层执行日志静默喂给 LLM，前端只展示「净输出」
- 响应头禁用缓存，避免开发时页面 stale

**启动**：
```bash
python app.py
# 访问 http://127.0.0.1:5000
# host='0.0.0.0' 支持局域网内 ESP32 等设备访问
```

---

## 阶段 7：硬件集成（规划中）

**目标**：将软件 Agent 部署到 ESP32-S3 终端

| 模块 | 芯片/组件 | 功能 |
|------|-----------|------|
| 主控 | ESP32-S3 | WiFi 通信、按键中断、音频 I/O |
| 输入 | INMP441 | 语音采集 → 云端/端侧 ASR |
| 输出 | MAX98357 | TTS 语音合成 + 情境声景播放 |
| 显示 | 墨水屏 | 阅读进度、心流曲线 |
| 按键 | 物理按钮 | Start / Pause / End 三态 |

**软件闭环**：
```
按键事件 → ESP32 HTTP 请求 Flask 后端
         → GLM 生成苏格拉底式反问
         → TTS 合成 → 扬声器播放
         → 阅读数据写入 SQLite
```

---

## 开发环境与工具

- **语言**：Python 3.10+
- **依赖管理**：pip + requirements.txt
- **API 密钥**：`.env` 文件（勿提交 Git）
- **IDE**：VS Code / Cursor
- **版本控制**：Git + GitHub

## 常见问题

**Q: API 返回 401？**  
A: 检查 `.env` 中 `GLM_API_KEY` 是否正确，是否在智谱开放平台已开通 API。

**Q: Agent 一次性输出多条命令？**  
A: System Prompt 中已约束单步执行；若仍出现，在 feedback 中强调「只输出下一条命令」。

**Q: 局域网设备无法访问？**  
A: 确认 `app.run(host='0.0.0.0')` 且防火墙放行 5000 端口。

---

## 与华为终端 AI 岗位的关联

| 岗位要求 | 本项目体现 |
|----------|------------|
| 端侧 AI 应用开发 | ESP32-S3 硬件方案 + 低延迟 GLM-FlashX |
| 大模型接入与 Prompt 工程 | 苏格拉底式 system prompt、Agent 技能库设计 |
| Agent 编排 | 命令-反馈循环、多轮记忆、技能路由 |
| 多模态交互 | ASR/TTS 音频链路（硬件规划） |
| 工程化交付 | 分阶段迭代、Web 原型、Git 仓库管理 |
