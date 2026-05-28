import os
import requests
from dotenv import load_dotenv

# 加载 .env 文件中的变量
load_dotenv()

# 读取配置
API_KEY = os.getenv("GLM_API_KEY")
API_URL = os.getenv("GLM_API_URL")

def get_glm_answer(input_text):
    """
    向 GLM 大模型发送请求并获取回复
    """
    if not API_KEY:
         return "错误：请检查 .env 文件是否配置正确。"
         
    # 对应 C++ 中的 http.addHeader
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}"
    }
    
    # 对应 C++ 中的 payload 字符串拼接
    # Python 中直接使用字典，requests 库会自动处理 JSON 序列化
    payload = {
        "model": "glm-4-flashx",
        "messages": [
            {"role": "system", "content": "请用简洁的中文回复。"},
            {"role": "user", "content": input_text}
        ]
    }
    
    try:
        # 对应 C++ 中的 http.POST() 和 setTimeout(10000)
        response = requests.post(API_URL, headers=headers, json=payload, timeout=10)
        
        # 对应 if (code == 200)
        if response.status_code == 200:
            # 对应 ArduinoJson 解析
            result = response.json()
            return result["choices"][0]["message"]["content"]
        else:
            return f"错误：HTTP 状态码 {response.status_code}, 详情：{response.text}"
            
    except requests.exceptions.RequestException as e:
        return f"请求异常：{e}"

# 本地测试入口
if __name__ == "__main__":
    print("=== SocraticRead AI 测试终端 ===")
    test_input = "如果用一句话概括《悲惨世界》的核心矛盾，你会怎么说？"
    print(f"用户：{test_input}")
    
    print("正在呼叫 GLM API...\n")
    answer = get_glm_answer(test_input)
    print(f"AI 导师：{answer}")