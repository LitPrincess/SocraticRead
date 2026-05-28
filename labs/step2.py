import os
import requests
from dotenv import load_dotenv

# 加载 .env 文件中的变量
load_dotenv()

API_KEY = os.getenv("GLM_API_KEY")
API_URL = os.getenv("GLM_API_URL")

def get_glm_answer(input_text):
    """
    向 GLM 大模型发送请求并获取回复（无上下文记忆版）
    """
    if not API_KEY:
         return "错误：请检查 .env 文件是否配置正确。"
         
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    
    payload = {
        "model": "glm-4-flashx",
        "messages": [
            {"role": "system", "content": "请用简洁的中文回复。"},
            {"role": "user", "content": input_text}
        ]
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
    print("=== SocraticRead AI 测试终端 (无记忆模式) ===")
    print("提示：输入 '退出' 或 'quit' 结束对话。\n")
    
    # 使用 While 循环包裹交互逻辑
    while True:
        # 获取你的手动输入
        user_input = input("晓晗: ")
        
        # 退出机制
        if user_input.lower() in ['退出', 'quit', 'exit']:
            print("已结束对话，期待下次探讨。")
            break
            
        # 防止输入空字符导致请求报错
        if not user_input.strip():
            continue
            
        print("导师思考中...")
        # 调用 API 获取回复
        answer = get_glm_answer(user_input)
        print(f"AI 导师: {answer}\n")
        print("-" * 40) # 打印分割线，让终端显示更清晰