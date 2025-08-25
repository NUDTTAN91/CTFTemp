from flask import Blueprint, render_template, request, jsonify, session
from ..utils.helpers import load_config
from ..utils.logger import logger

web_bp = Blueprint('web', __name__)

@web_bp.route('/')
def index():
    """主页"""
    try:
        # 加载挑战配置
        challenges_config = load_config('challenges')
        challenges = challenges_config.get('challenges', [])
        
        # 只返回公开信息（不包含flag）
        public_challenges = []
        for challenge in challenges:
            public_info = {
                'id': challenge['id'],
                'name': challenge['name'],
                'description': challenge['description'],
                'category': challenge['category'],
                'lifetime': challenge['lifetime'],
                'hints': challenge.get('hints', [])
            }
            public_challenges.append(public_info)
        
        return render_template('index.html', challenges=public_challenges)
        
    except Exception as e:
        logger.error(f"加载主页失败: {e}")
        return render_template('error.html', error="页面加载失败"), 500

@web_bp.route('/challenge/<challenge_id>')
def challenge_detail(challenge_id):
    """挑战详情页"""
    try:
        challenges_config = load_config('challenges')
        challenges = challenges_config.get('challenges', [])
        
        # 查找指定挑战
        challenge = None
        for c in challenges:
            if c['id'] == challenge_id:
                challenge = c
                break
        
        if not challenge:
            return render_template('error.html', error="挑战不存在"), 404
        
        # 返回公开信息
        public_info = {
            'id': challenge['id'],
            'name': challenge['name'],
            'description': challenge['description'],
            'category': challenge['category'],
            'lifetime': challenge['lifetime'],
            'hints': challenge.get('hints', [])
        }
        
        return render_template('challenge.html', challenge=public_info)
        
    except Exception as e:
        logger.error(f"加载挑战详情失败: {e}")
        return render_template('error.html', error="页面加载失败"), 500

@web_bp.route('/status')
def status():
    """系统状态页面"""
    return render_template('status.html')

@web_bp.errorhandler(404)
def not_found(error):
    """404错误处理"""
    return render_template('error.html', error="页面不存在"), 404

@web_bp.errorhandler(500)
def internal_error(error):
    """500错误处理"""
    logger.error(f"内部服务器错误: {error}")
    return render_template('error.html', error="内部服务器错误"), 500
