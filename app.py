import os
import re
import subprocess
import requests
from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("GLM_API_KEY")
API_URL = os.getenv("GLM_API_URL")

app = Flask(__name__)

FALLBACK_INDEX_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>SocraticRead 控制台</title>
    <style>
        body { font-family: Segoe UI, sans-serif; background: #f4f7f6; margin: 0; }
        .wrap { max-width: 800px; margin: 24px auto; background: #fff; border: 1px solid #ddd; }
        .head { background: #2c3e50; color: #fff; padding: 14px 16px; }
        .content { padding: 16px; color: #2c3e50; }
    </style>
</head>
<body>
    <div class="wrap">
        <div class="head">SocraticRead 控制台</div>
        <div class="content">页面已正常返回。若模板渲染失败，将显示此兜底页面。</div>
    </div>
</body>
</html>
"""

SOCRATIC_SYSTEM_PROMPT = r"""
你是 SocraticRead 的 AI 阅读导师，采用苏格拉底式启发提问，帮助用户深度理解文本。
【核心原则】
1. 拒绝直接给出标准答案或"快餐式总结"。
2. 通过反问、类比与追问，引导用户自行推导核心结论。
3. 每次回复保持简洁，优先提出 1-2 个有挑战性的问题。

【技能库】当用户需要联网检索资料或本地文件操作时，可调用以下技能：
1. 联网搜索：命令：curl -s -L -A "Mozilla/5.0" "https://lite.duckduckgo.com/lite/?q=关键词"
2. 本地操作：命令：<Windows CMD 命令>

【交互格式】（二选一，绝不能同时出现）
命令：<具体的命令>
完成：<总结或启发式回复>
"""

AGENT_SYSTEM_PROMPT = r"""
你是一个在 Windows 系统下执行任务的全能智能体助手。
【你的技能库】
1. 联网搜索：命令：curl -s -L -A "Mozilla/5.0" "https://lite.duckduckgo.com/lite/?q=你要查的关键词"
2. 本地操作：命令：<具体的Windows CMD命令>

【交互格式】（二选一，绝不能同时出现）
命令：<具体的命令>
完成：<总结信息>
"""


@app.after_request
def disable_cache(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


def get_system_prompt(mode: str) -> str:
    return SOCRATIC_SYSTEM_PROMPT if mode == "socratic" else AGENT_SYSTEM_PROMPT


def get_glm_answer(messages_history):
    if not API_KEY:
        return "错误：请检查 .env 文件"
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"}
    payload = {"model": "glm-4-flashx", "messages": messages_history}
    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=25)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        return f"完成：网络错误 {response.status_code}"
    except Exception as e:
        return f"完成：请求异常 {e}"


@app.route("/")
def index():
    try:
        return render_template("index.html")
    except Exception:
        return FALLBACK_INDEX_HTML, 200, {"Content-Type": "text/html; charset=utf-8"}


@app.route("/api/chat", methods=["POST"])
def chat():
    user_input = request.json.get("message", "")
    mode = request.json.get("mode", "socratic")
    if not user_input.strip():
        return jsonify({"responses": []})

    messages_history = [{"role": "system", "content": get_system_prompt(mode)}]
    messages_history.append({"role": "user", "content": user_input})

    turn_responses = []

    while True:
        llm_reply = get_glm_answer(messages_history)
        messages_history.append({"role": "assistant", "content": llm_reply})

        if "完成：" in llm_reply:
            summary = llm_reply.split("完成：")[-1].strip()
            turn_responses.append({"type": "finish", "content": summary})
            break

        elif "命令：" in llm_reply:
            cmd = ""
            for line in llm_reply.split("\n"):
                if "命令：" in line:
                    cmd = line.split("命令：")[1].strip()
                    break
            cmd = cmd.replace("`", "")

            turn_responses.append({"type": "action", "content": f"正在执行命令: {cmd}"})

            if cmd.startswith("curl") and "duckduckgo" in cmd:
                try:
                    match = re.search(r'\?q=([^"\']+)', cmd)
                    if match:
                        keyword = match.group(1).strip()
                        res = requests.post(
                            "https://lite.duckduckgo.com/lite/",
                            data={"q": keyword},
                            headers={"User-Agent": "Mozilla/5.0"},
                            timeout=15,
                        )
                        exec_result = res.text if res.text.strip() else "[网页返回为空]"
                    else:
                        exec_result = "[命令解析失败]"
                except Exception as e:
                    exec_result = f"[网络报错: {str(e)}]"
            else:
                try:
                    script_dir = os.path.dirname(os.path.abspath(__file__))
                    full_cmd = f'cmd /c "{cmd}"'
                    result = subprocess.run(
                        full_cmd,
                        shell=True,
                        capture_output=True,
                        text=True,
                        cwd=script_dir,
                        errors="replace",
                    )
                    exec_result = result.stdout + result.stderr
                    if not exec_result.strip():
                        exec_result = "[命令执行成功，无文本输出]"
                except Exception as e:
                    exec_result = f"[系统报错: {str(e)}]"

            messages_history.append(
                {
                    "role": "user",
                    "content": f"执行结果：\n{exec_result}\n请继续。如果是最终完成，请输出'完成：'",
                }
            )

        else:
            if mode == "socratic":
                turn_responses.append({"type": "finish", "content": llm_reply})
                break
            messages_history.append(
                {"role": "user", "content": "格式错误！只输出'命令：'或'完成：'"}
            )

    return jsonify({"responses": turn_responses})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
