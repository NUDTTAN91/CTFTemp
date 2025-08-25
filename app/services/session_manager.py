import uuid
import time
import threading
from typing import Dict, Optional, Any
from ..utils.logger import logger

class SessionManager:
    """会话管理器"""
    
    def __init__(self):
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.RLock()
        logger.info("会话管理器初始化完成")
    
    def create_session(self) -> str:
        """创建新会话"""
        session_id = str(uuid.uuid4())
        
        with self.lock:
            self.sessions[session_id] = {
                'id': session_id,
                'created_at': int(time.time()),
                'last_activity': int(time.time()),
                'container_id': None,
                'challenge_id': None,
                'host_port': None,
                'status': 'active'
            }
        
        logger.info(f"创建新会话: {session_id}")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """获取会话信息"""
        with self.lock:
            session = self.sessions.get(session_id)
            if session:
                # 更新最后活动时间
                session['last_activity'] = int(time.time())
            return session
    
    def update_session(self, session_id: str, data: Dict[str, Any]) -> bool:
        """更新会话信息"""
        with self.lock:
            if session_id in self.sessions:
                self.sessions[session_id].update(data)
                self.sessions[session_id]['last_activity'] = int(time.time())
                return True
            return False
    
    def remove_session(self, session_id: str) -> bool:
        """删除会话"""
        with self.lock:
            if session_id in self.sessions:
                del self.sessions[session_id]
                logger.info(f"删除会话: {session_id}")
                return True
            return False
    
    def get_all_sessions(self) -> Dict[str, Dict[str, Any]]:
        """获取所有会话"""
        with self.lock:
            return self.sessions.copy()
    
    def cleanup_expired_sessions(self, max_age: int = 3600) -> int:
        """清理过期会话"""
        current_time = int(time.time())
        expired_sessions = []
        
        with self.lock:
            for session_id, session in self.sessions.items():
                if current_time - session['last_activity'] > max_age:
                    expired_sessions.append(session_id)
            
            for session_id in expired_sessions:
                del self.sessions[session_id]
        
        if expired_sessions:
            logger.info(f"清理了 {len(expired_sessions)} 个过期会话")
        
        return len(expired_sessions)
    
    def get_stats(self) -> Dict[str, Any]:
        """获取会话统计信息"""
        with self.lock:
            total_sessions = len(self.sessions)
            active_sessions = len([s for s in self.sessions.values() if s.get('container_id')])
            
            return {
                'total': total_sessions,
                'active': active_sessions,
                'idle': total_sessions - active_sessions
            }
