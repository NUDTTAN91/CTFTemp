import threading
import time
from typing import Optional
from ..utils.logger import logger
from ..utils.helpers import load_config

class CleanupService:
    """清理服务"""
    
    def __init__(self):
        self.config = load_config('settings')
        self.cleanup_config = self.config.get('cleanup', {})
        self.interval = self.cleanup_config.get('interval', 300)  # 默认5分钟
        
        self.running = False
        self.thread: Optional[threading.Thread] = None
        
        # 延迟导入避免循环依赖
        self.docker_manager = None
        self.session_manager = None
        
        logger.info(f"清理服务初始化完成，清理间隔: {self.interval}秒")
    
    def _get_managers(self):
        """延迟获取管理器实例"""
        if not self.docker_manager or not self.session_manager:
            from .docker_manager import DockerManager
            from .session_manager import SessionManager
            
            try:
                self.docker_manager = DockerManager()
                self.session_manager = SessionManager()
            except Exception as e:
                logger.error(f"获取管理器实例失败: {e}")
                return False
        return True
    
    def start(self):
        """启动清理服务"""
        if self.running:
            logger.warning("清理服务已在运行")
            return
        
        self.running = True
        self.thread = threading.Thread(target=self._cleanup_loop, daemon=True)
        self.thread.start()
        
        logger.info(f"清理服务已启动，清理间隔: {self.interval}秒")
    
    def stop(self):
        """停止清理服务"""
        if not self.running:
            return
        
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)
        
        logger.info("清理服务已停止")
    
    def _cleanup_loop(self):
        """清理循环"""
        while self.running:
            try:
                self._perform_cleanup()
            except Exception as e:
                logger.error(f"清理过程中发生错误: {e}")
            
            # 等待下次清理
            for _ in range(self.interval):
                if not self.running:
                    break
                time.sleep(1)
    
    def _perform_cleanup(self):
        """执行清理操作"""
        if not self._get_managers():
            logger.error("无法获取管理器实例，跳过清理")
            return
        
        try:
            # 清理过期容器
            expired_containers = self.docker_manager.cleanup_expired_containers()
            if expired_containers > 0:
                logger.info(f"清理了 {expired_containers} 个过期容器")
            
            # 清理过期会话
            expired_sessions = self.session_manager.cleanup_expired_sessions()
            if expired_sessions > 0:
                logger.info(f"清理了 {expired_sessions} 个过期会话")
            
            # 清理日志文件（如果配置了）
            self._cleanup_logs()
            
        except Exception as e:
            logger.error(f"清理操作失败: {e}")
    
    def _cleanup_logs(self):
        """清理旧日志文件"""
        try:
            retention_days = self.cleanup_config.get('log_retention_days', 7)
            if retention_days <= 0:
                return
            
            import os
            import glob
            from datetime import datetime, timedelta
            
            log_dir = 'data/logs'
            if not os.path.exists(log_dir):
                return
            
            cutoff_time = datetime.now() - timedelta(days=retention_days)
            log_files = glob.glob(os.path.join(log_dir, '*.log*'))
            
            cleaned_files = 0
            for log_file in log_files:
                try:
                    file_time = datetime.fromtimestamp(os.path.getmtime(log_file))
                    if file_time < cutoff_time:
                        os.remove(log_file)
                        cleaned_files += 1
                except Exception as e:
                    logger.warning(f"清理日志文件失败 {log_file}: {e}")
            
            if cleaned_files > 0:
                logger.info(f"清理了 {cleaned_files} 个旧日志文件")
                
        except Exception as e:
            logger.error(f"清理日志文件失败: {e}")
    
    def force_cleanup(self):
        """强制执行一次清理"""
        logger.info("执行强制清理")
        self._perform_cleanup()
    
    def get_status(self) -> dict:
        """获取清理服务状态"""
        return {
            'running': self.running,
            'interval': self.interval,
            'thread_alive': self.thread.is_alive() if self.thread else False
        }

