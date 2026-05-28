import os
import re
import subprocess
import requests
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

API_KEY = os.getenv("GLM_API_KEY")
API_URL = os.getenv("GLM_API_URL")

# 【核心升级：Skills 技能库 + Copilot 路径限制 + 严格单步防偷懒】
system_prompt = r"""
你是一个在 Windows 系统下执行任务的全能智能体助手。
遇到不懂的信息或需要执行的操作，请调用【技能库】中的工具，不要凭空捏造。

【你的技能库 (Skills)】
1. 联网搜索：当需要搜索实时新闻、特定知识时使用。
    命令格式：curl -s -L -A "Mozilla/5.0" "https://lite.duckduckgo.com/lite/?q=你要查的关键词"
2. 本地操作：当需要创建文件、下载视频、打包等本地操作时使用。
    命令格式：<具体的Windows CMD命令>

【重要约束：本地操作路径】
- 绝对禁止使用绝对路径或环境变量（如 %temp% 或 C:\Users\...）！
- 所有文件操作必须在「当前工作目录」直接执行（只需写文件名即可）。
- 正确示例：yt-dlp 链接 -o "vid1.mp4"
- 正确示例：echo hello > 123.txt

【绝对禁忌与单步执行】
1. 严禁一次性输出多条命令！每次必须且只能输出第一步的“命令：”。
2. 严禁在一回合内同时输出“命令：”和“完成：”！
3. 严禁在没有收到系统反馈前，自己脑补并提前宣布任务完成！

【交互格式】（二选一，绝不能同时出现）
格式1（调用技能/下达指令）：命令：<具体的命令>
格式2（报告完成）：完成：<总结信息>
"""

messages_history = [
    {"role": "system", "content": system_prompt}
]

def get_glm_answer_with_memory():
    if not API_KEY:
         return "错误：请检查 .env 文件是否配置正确。"
         
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    
    payload = {
        "model": "glm-4-flashx",
        "messages": messages_history 
    }
    
    try:
        # 聯網或下載耗時較長，超時時間設為 25 秒
        response = requests.post(API_URL, headers=headers, json=payload, timeout=25)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            return f"完成：网络请求错误，状态码 {response.status_code}"
    except requests.exceptions.RequestException as e:
        return f"完成：请求异常 {e}"

if __name__ == "__main__":
    print("=== SocraticRead 联网智能体 (防偷懒终极版) ===")
    print("提示：已装备联网技能，支持单步严格执行。输入 '退出' 结束。\n")
    
    while True:
        user_input = input("晓晗的指令: ")
        
        if user_input.lower() in ['退出', 'quit', 'exit']:
            print("已切断 Agent 链接。")
            break
            
        if not user_input.strip():
            continue
            
        messages_history.append({"role": "user", "content": user_input})
        print("\n------------- Agent 循环开始 -------------")
        
        while True:
            print("Agent 思考中...")
            llm_reply = get_glm_answer_with_memory()
            messages_history.append({"role": "assistant", "content": llm_reply})
            print(f"LLM 决策内容: \n{llm_reply}")
            
            # 【核心修复：强制优先拦截并执行命令，无视同回合内的“完成”】
            if "命令：" in llm_reply:
                # 提取大模型下达的第一条命令
                cmd = ""
                for line in llm_reply.split('\n'):
                    if "命令：" in line:
                        cmd = line.split("命令：")[1].strip()
                        break 
                cmd = cmd.replace("`", "") 
                
                print(f"⚙️ 正在调用技能/执行命令: {cmd}")
                
                # 1. 拦截联网搜索技能 (解决中文编码问题)
                if cmd.startswith("curl") and "duckduckgo" in cmd:
                    try:
                        match = re.search(r'\?q=([^"\']+)', cmd)
                        if match:
                            keyword = match.group(1).strip()
                            print(f"🌐 (底层已自动转换为 Python 原生网络请求抓取: {keyword})")
                            res = requests.post("https://lite.duckduckgo.com/lite/", data={"q": keyword}, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
                            exec_result = res.text
                            if not exec_result.strip():
                                exec_result = "[网页返回为空]"
                        else:
                            exec_result = "[命令解析失败，未找到搜索关键词]"
                    except Exception as e:
                        exec_result = f"[网络请求执行报错: {str(e)}]"
                
                # 2. 本地系统操作 (融入 Copilot 的路径与 cmd /c 修复)
                else:
                    try:
                        script_dir = os.path.dirname(os.path.abspath(__file__))
                        # 用 cmd /c 强制用 CMD 执行，避免 PowerShell 别名问题
                        full_cmd = f'cmd /c "{cmd}"'
                        result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True, cwd=script_dir, errors='replace')
                        exec_result = result.stdout + result.stderr 
                        if not exec_result.strip():
                            exec_result = "[命令执行成功，控制台无文本输出]"
                    except Exception as e:
                        exec_result = f"[系统命令执行报错: {str(e)}]"
                        
                print(f"📄 技能执行结果反馈 (截取前300字): \n{exec_result.strip()[:300]} ...\n")
                
                # 将反馈强制喂给大模型，逼它走下一步
                feedback_msg = f"这是上一条命令返回的结果：\n{exec_result}\n请判断任务是否完成。如果还需要执行后续步骤（如下载下一个视频或总结新闻），请只输出下一条'命令：'；如果确实已全部完成，才能输出'完成：'。"
                messages_history.append({"role": "user", "content": feedback_msg})
                
            # 只有在没有“命令”的情况下，才允许它结束任务
            elif "完成：" in llm_reply:
                summary = llm_reply.split("完成：")[-1].strip()
                print(f"\n✅ 任务最终结果:\n{summary}")
                print("------------- Agent 循环结束 -------------\n")
                break 
                
            else:
                print("⚠️ 格式纠正中...")
                messages_history.append({"role": "user", "content": "格式错误！请遵守规则，只输出 '命令：XXX' 或 '完成：XXX'，不要加任何废话。"})