import requests

# 创建会话
session = requests.Session()

# 先登录
login_data = {
    'username': 'admin',
    'password': 'admin123'
}
login_response = session.post('http://127.0.0.1:5000/login', data=login_data)
print(f"登录状态: {login_response.status_code}")
print(f"登录URL: {login_response.url}")

# 然后访问API
api_response = session.get('http://127.0.0.1:5000/api/tree/1')
print(f"\nAPI状态: {api_response.status_code}")
print(f"API内容类型: {api_response.headers.get('Content-Type')}")

try:
    data = api_response.json()
    print("API返回JSON数据成功")
    print(f"节点名称: {data.get('name')}")
    print(f"子女数量: {len(data.get('children', []))}")
except Exception as e:
    print(f"JSON解析失败: {e}")
    print(f"响应内容前500字符:\n{api_response.text[:500]}")
