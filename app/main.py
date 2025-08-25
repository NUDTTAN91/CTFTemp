from flask import Flask
from .routes import web_bp, api_bp
from .services.docker_manager import DockerManager
from .services.session_manager import SessionManager
from .services.challenge_manager import ChallengeManager
from .services.cleanup_service import CleanupService
from .utils.logger import logger
from .utils.helpers import load_config
import os

def create_app():
    """创建Flask应用"""
    app = Flask(__name__)
    
    # 加载配置
    config = load_config('settings')
    app.config.update(config)
    
    # 设置模板和静态文件路径
    template_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'templates')
    static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'static')
    
    app.template_folder = template_dir
    app.static_folder = static_dir
    
    logger.info(f"模板目录: {app.template_folder}")
    logger.info(f"静态文件目录: {app.static_folder}")
    
    # 注册蓝图
    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)
    
    logger.info("路由注册完成")
    
    return app

def initialize_services():
    """初始化所有服务"""
    try:
        # 初始化Docker管理器
        docker_manager = DockerManager()
        
        # 初始化会话管理器
        session_manager = SessionManager()
        
        # 初始化挑战管理器
        challenge_manager = ChallengeManager()
        
        # 初始化清理服务
        cleanup_service = CleanupService()
        cleanup_service.start()
        
        logger.info("所有服务初始化成功")
        return True
    except Exception as e:
        logger.error(f"服务初始化失败: {e}")
        return False

def main():
    """主函数"""
    logger.info("CTFTemp应用启动中...")
    
    # 初始化服务
    if not initialize_services():
        logger.error("服务初始化失败，退出应用")
        return
    
    # 创建Flask应用
    app = create_app()
    
    # 获取配置
    config = load_config('settings')
    host = config['app']['host']
    port = config['app']['port']
    debug = config['app']['debug']
    
    logger.info(f"启动CTFTemp服务: {host}:{port}")
    
    # 启动应用
    app.run(host=host, port=port, debug=debug)

if __name__ == '__main__':
    main()
