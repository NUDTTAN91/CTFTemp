from dataclasses import dataclass
from typing import List, Optional, Dict, Any
import time

@dataclass
class Port:
    """端口配置"""
    container: int
    protocol: str = 'tcp'

@dataclass
class Challenge:
    """挑战模型"""
    id: str
    name: str
    description: str
    category: str
    image: str
    ports: List[Port]
    flag: str
    lifetime: int = 3600  # 默认1小时
    memory_limit: str = '128m'
    cpu_limit: float = 0.5
    
    def get_primary_port(self) -> int:
        """获取主要端口"""
        if self.ports:
            return self.ports[0].container
        return 80
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'image': self.image,
            'ports': [{'container': p.container, 'protocol': p.protocol} for p in self.ports],
            'flag': self.flag,
            'lifetime': self.lifetime,
            'memory_limit': self.memory_limit,
            'cpu_limit': self.cpu_limit
        }

@dataclass
class UserSession:
    """用户会话模型"""
    id: str
    created_at: int
    last_activity: int
    container_id: Optional[str] = None
    challenge_id: Optional[str] = None
    host_port: Optional[int] = None
    status: str = 'active'
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'created_at': self.created_at,
            'last_activity': self.last_activity,
            'container_id': self.container_id,
            'challenge_id': self.challenge_id,
            'host_port': self.host_port,
            'status': self.status
        }

@dataclass
class Submission:
    """提交记录模型"""
    id: str
    session_id: str
    challenge_id: str
    flag: str
    is_correct: bool
    submitted_at: int
    ip_address: Optional[str] = None
    
    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            'id': self.id,
            'session_id': self.session_id,
            'challenge_id': self.challenge_id,
            'flag': self.flag,
            'is_correct': self.is_correct,
            'submitted_at': self.submitted_at,
            'ip_address': self.ip_address
        }
