import logging
import logging.handlers
import os
from typing import Dict, Any
from .helpers import load_config

def setup_logger(name: str = 'ctftemp') -> logging.Logger:
    """设置日志记录器"""
    
    # 默认日志配置
    default_config = {
        'level': 'INFO',
        'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        'file': 'data/logs/ctftemp.log',
        'max_size': '10MB',
        'backup_count': 5,
        'console': True
    }
    
    try:
        config = load_config('settings')
        log_config = config.get('logging', default_config)
    except Exception as e:
        print(f"警告: 无法加载日志配置，使用默认配置: {e}")
        log_config = default_config
    
    # 创建日志器
    logger = logging.getLogger(name)
    
    # 避免重复添加处理器
    if logger.handlers:
        return logger
    
    # 设置日志级别
    level = getattr(logging, log_config.get('level', 'INFO').upper())
    logger.setLevel(level)
    
    # 创建格式器
    formatter = logging.Formatter(log_config.get('format', default_config['format']))
    
    # 控制台处理器
    if log_config.get('console', True):
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
    
    # 文件处理器
    log_file = log_config.get('file', default_config['file'])
    if log_file:
        try:
            # 确保日志目录存在
            log_dir = os.path.dirname(log_file)
            if log_dir and not os.path.exists(log_dir):
                os.makedirs(log_dir, exist_ok=True)
            
            # 解析文件大小
            max_size = log_config.get('max_size', default_config['max_size'])
            if isinstance(max_size, str):
                if max_size.upper().endswith('MB'):
                    max_bytes = int(float(max_size[:-2]) * 1024 * 1024)
                elif max_size.upper().endswith('KB'):
                    max_bytes = int(float(max_size[:-2]) * 1024)
                else:
                    max_bytes = int(max_size)
            else:
                max_bytes = int(max_size)
            
            # 创建轮转文件处理器
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=max_bytes,
                backupCount=log_config.get('backup_count', default_config['backup_count'])
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
            
        except Exception as e:
            print(f"警告: 无法设置文件日志: {e}")
    
    return logger

# 创建全局日志器实例
logger = setup_logger()

def get_logger(name: str = None) -> logging.Logger:
    """获取日志器实例"""
    if name:
        return setup_logger(name)
    return logger
