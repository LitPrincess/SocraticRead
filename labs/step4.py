import os
import subprocess
import requests
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

API_KEY = os.getenv("GLM_API_KEY")
API_URL = os.getenv("GLM_API_URL")

# 【核心升级：严格单步防偷懒 + 本地路径限制 + 实时流式输出】
system_prompt = r"""
你是一个在 Windows 系统下执行任务的智能体助手。
你必须严格按照【单步执行】的逻辑工作。

【绝对禁忌】
1. 严禁一次性输出多条命令！每次必须且只能输出第一步的“命令：”。
2. 严禁在一回合内同时输出“命令：”和“完成：”！
3. 严禁在没有收到系统反馈前，自己脑补并提前宣布任务完成！

【重要约束：本地操作路径】
- 绝对禁止使用绝对路径或环境变量（如 %temp% 或 C:\Users\...）！
- 所有文件操作必须在“当前工作目录”直接执行（只需写文件名即可）。
- 正确示例：yt-dlp 视频链接 -o "vid1.mp4"
- 正确示例：echo hello > 123.txt

【交互格式】（二选一，绝不能同时出现）
格式1（下达指令）：命令：<具体的 Windows CMD 命令>
格式2（报告完成）：完成：<向用户总结最终结果>

【正确的工作流剧本】
用户：用 yt-dlp 下载两个视频并打包。
你的回复：命令：yt-dlp 视频链接1 -o "vid1.mp4"
系统反馈：[命令执行成功...]
你的回复：命令：yt-dlp 视频链接2 -o "vid2.mp4"
系统反馈：[命令执行成功...]
你的回复：命令：powershell -Command "Compress-Archive -Path 'vid1.mp4', 'vid2.mp4' -DestinationPath 'videos.zip' -Update"
系统反馈：[命令执行成功...]
你的回复：完成：两个视频已下载并成功打包为 zip 文件。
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
        # 考虑到大模型处理多步任务的思考时间，超时放宽到 25 秒
        response = requests.post(API_URL, headers=headers, json=payload, timeout=25)
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            return f"完成：网络请求错误，状态码 {response.status_code}"
    except requests.exceptions.RequestException as e:
        return f"完成：请求异常 {e}"

if __name__ == "__main__":
    print("=== SocraticRead 本地执行 Agent (流式输出终极版) ===")
    print("提示：支持实时查看下载进度条！输入 '退出' 结束。\n")
    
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
            
            # 【修复点 1：命令执行的优先级最高，无视同回合内的“完成”】
            if "命令：" in llm_reply:
                # 提取第一条命令
                cmd = ""
                for line in llm_reply.split('\n'):
                    if "命令：" in line:
                        cmd = line.split("命令：")[1].strip()
                        break 
                cmd = cmd.replace("`", "") 
                
                print(f"⚙️ 正在执行系统命令: {cmd}")
                
                # 【修复点 2：实时流式输出，解决假死卡顿问题】
                try:
                    script_dir = os.path.dirname(os.path.abspath(__file__))
                    full_cmd = f'cmd /c "{cmd}"'
                    
                    # 使用 Popen 打开实时数据管道
                    process = subprocess.Popen(full_cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=script_dir, errors='replace')
                    
                    exec_result = ""
                    print("⬇️ 开始接收底层实时输出：")
                    # 实时读取并打印每一行输出，这样就能看到 yt-dlp 的进度条了
                    for line in process.stdout:
                        print(line, end="") # 打印到屏幕
                        exec_result += line # 收集给大模型
                        
                    process.wait() # 等待进程彻底结束
                    print("\n⬆️ 底层执行结束。")
                    
                    if not exec_result.strip():
                        exec_result = "[命令执行成功，控制台无文本输出]"
                except Exception as e:
                    exec_result = f"[系统执行严重错误: {str(e)}]"
                    
                print(f"📄 执行结果已记录 (准备反馈给大模型)。\n")
                
                # 把真实的执行结果喂给大模型
                feedback_msg = f"这是上一条命令的执行结果：\n{exec_result}\n请判断任务是否完成。如果还需要执行后续步骤，请只输出下一条'命令：'；如果确实已全部完成，才能输出'完成：'。"
                messages_history.append({"role": "user", "content": feedback_msg})
                
            # 只有当没有命令，且明确有“完成”时，才结束
            elif "完成：" in llm_reply:
                summary = llm_reply.split("完成：")[-1].strip()
                print(f"\n✅ 任务最终结果:\n{summary}")
                print("------------- Agent 循环结束 -------------\n")
                break 
                
            else:
                print("⚠️ 未检测到预定义格式，正在纠正...")
                messages_history.append({"role": "user", "content": "格式错误！必须以'命令：XXX' 或 '完成：XXX' 格式回复。不要加任何其他废话。"})
                messages_history.append({"role": "user", "content": "格式错误！必须以'命令：XXX' 或 '完成：XXX' 格式回复。不要加任何其他废话。"})
# 使用yt-dlp命令下载 https://www.bilibili.com/video/BV1jEAaz3E6K/ 和 https://www.bilibili.com/video/BV1qgwyz3Ei8/ ，并将它们打包并压缩成一个 zip