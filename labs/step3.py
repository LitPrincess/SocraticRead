import os
import requests
from dotenv import load_dotenv

# 加载 .env 文件中的变量
load_dotenv()

API_KEY = os.getenv("GLM_API_KEY")
API_URL = os.getenv("GLM_API_URL")

# 【核心改动 1】定义全局对话列表，将 System Prompt 作为列表的基石
messages_history = [
    {"role": "system", "content": "请用简洁的中文回复。"}
]

def get_glm_answer_with_memory():
    """
    向 GLM 发送包含完整历史记录的请求
    """
    if not API_KEY:
         return "错误：请检查 .env 文件是否配置正确。"
         
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    
    payload = {
        "model": "glm-4-flashx",
        "messages": messages_history # 【核心改动 2】直接将整个历史列表传给大模型
    }
    
    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            return f"错误：HTTP 状态码 {response.status_code}, 详情：{response.text}"
            
        
    except requests.exceptions.RequestException as e:
        return f"请求异常：{e}"

# 本地持续对话测试入口
if __name__ == "__main__":
    print("=== SocraticRead AI 测试终端 (记忆模式) ===")
    print("提示：输入 '退出' 或 'quit' 结束对话。\n")
    
    while True:
        user_input = input("晓晗: ")
        
        if user_input.lower() in ['退出', 'quit', 'exit']:
            print("已结束对话，期待下次探讨。")
            break
            
        if not user_input.strip():
            continue
            
        # 【核心改动 3】提问前：把你的话作为 user 存入记忆
        messages_history.append({"role": "user", "content": user_input})
        
        print("导师思考中...")
        answer = get_glm_answer_with_memory()
        
        # 【核心改动 4】拿到回复后：把大模型的话作为 assistant 存入记忆，完成一个闭环
        messages_history.append({"role": "assistant", "content": answer})
        
        print(f"AI 导师: {answer}\n")
        print("-" * 40)