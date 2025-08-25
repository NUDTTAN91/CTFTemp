import uuid
import hashlib
import time
import re
from typing import Optional, Dict, Any
import json
import os

def generate_session_id() -> str:
    """生成唯一的会话ID"""
    return str(uuid.uuid4())

def generate_user_fingerprint(request) -> str:
    """生成用户指纹"""
    user_agent = request.headers.get('User-Agent', '')
    accept_language = request.headers.get('Accept-Language', '')
    accept_encoding = request.headers.get('Accept-Encoding', '')
    
    fingerprint_data = f"{user_agent}|{accept_language}|{accept_encoding}"
    return hashlib.md5(fingerprint_data.encode()).hexdigest()

def get_client_ip(request) -> str:
    """获取客户端真实IP"""
    if request.headers.get('X-Forwarded-For'):
        return request.headers.get('X-Forwarded-For').split(',')[0].strip()
    elif request.headers.get('X-Real-IP'):
        return request.headers.get('X-Real-IP')
    else:
        return request.remote_addr

def is_valid_flag(flag: str) -> bool:
    """验证flag格式"""
    pattern = r'^flag\{[a-zA-Z0-9_\-\{\}]+\}$'
    return bool(re.match(pattern, flag))

def load_config(config_name: str) -> Dict[Any, Any]:
    """加载配置文件"""
    config_path = os.path.join(
        os.path.dirname(__file__), 
        f'../../config/{config_name}.json'
    )
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"配置文件 {config_name}.json 不存在")
    except json.JSONDecodeError:
        raise ValueError(f"配置文件 {config_name}.json 格式错误")

def get_current_timestamp() -> int:
    """获取当前时间戳"""
    return int(time.time())

def format_time_duration(seconds: int) -> str:
    """格式化时间长度"""
    if seconds < 60:
        return f"{seconds}秒"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes}分钟"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        if minutes > 0:
            return f"{hours}小时{minutes}分钟"
        else:
            return f"{hours}小时"

def sanitize_container_name(name: str) -> str:
    """清理容器名称，确保符合Docker命名规范"""
    # 只保留字母、数字、下划线和连字符
    sanitized = re.sub(r'[^a-zA-Z0-9_-]', '', name)
    # 确保不以连字符开头
    sanitized = re.sub(r'^-+', '', sanitized)
    # 限制长度
    return sanitized[:63]

def validate_port_range(port: int, start: int = 1024, end: int = 65535) -> bool:
    """验证端口范围"""
    return start <= port <= end

def calculate_container_expiry(lifetime: int) -> int:
    """计算容器过期时间"""
    return get_current_timestamp() + lifetime

def is_expired(expiry_time: int) -> bool:
    """检查是否已过期"""
    return get_current_timestamp() > expiry_time

def generate_random_port(start: int = 8000, end: int = 9000) -> int:
    """生成随机端口"""
    import random
    return random.randint(start, end)

def format_memory_limit(memory_str: str) -> int:
    """将内存限制字符串转换为字节数"""
    memory_str = memory_str.lower()
    if memory_str.endswith('k'):
        return int(memory_str[:-1]) * 1024
    elif memory_str.endswith('m'):
        return int(memory_str[:-1]) * 1024 * 1024
    elif memory_str.endswith('g'):
        return int(memory_str[:-1]) * 1024 * 1024 * 1024
    else:
        return int(memory_str)

def safe_json_loads(json_str: str, default=None):
    """安全的JSON解析"""
    try:
        return json.loads(json_str)
    except (json.JSONDecodeError, TypeError):
        return default

def create_response(success: bool, message: str, data: Optional[Dict] = None) -> Dict:
    """创建标准API响应"""
    response = {
        'success': success,
        'message': message,
        'timestamp': get_current_timestamp()
    }
    if data:
        response['data'] = data
    return response
