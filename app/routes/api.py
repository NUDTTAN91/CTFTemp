from flask import Blueprint, request, jsonify
import time
from ..services.session_manager import SessionManager
from ..services.docker_manager import DockerManager
from ..services.challenge_manager import ChallengeManager
from ..utils.logger import logger

# 创建API蓝图
api_bp = Blueprint('api', __name__, url_prefix='/api')

# 初始化服务
session_manager = SessionManager()
docker_manager = DockerManager()
challenge_manager = ChallengeManager()

@api_bp.route('/session/create', methods=['POST'])
def create_session():
    """创建新会话"""
    try:
        session_id = session_manager.create_session()
        logger.info(f"创建新会话: {session_id}")
        
        return jsonify({
            'success': True,
            'data': {
                'session_id': session_id
            }
        })
    except Exception as e:
        logger.error(f"创建会话失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/session/disconnect', methods=['POST'])
def disconnect_session():
    """断开会话"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        
        if not session_id:
            return jsonify({
                'success': False,
                'error': '缺少会话ID'
            }), 400
        
        # 停止会话相关的容器
        session_info = session_manager.get_session(session_id)
        if session_info and session_info.get('container_id'):
            docker_manager.stop_container(session_info['container_id'])
        
        # 删除会话
        session_manager.remove_session(session_id)
        logger.info(f"断开会话: {session_id}")
        
        return jsonify({
            'success': True,
            'message': '会话已断开'
        })
    except Exception as e:
        logger.error(f"断开会话失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/container/status', methods=['POST'])
def container_status():
    """获取容器状态"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        
        if not session_id:
            return jsonify({
                'success': False,
                'error': '缺少会话ID'
            }), 400
        
        # 检查会话是否存在
        session_info = session_manager.get_session(session_id)
        if not session_info:
            return jsonify({
                'success': False,
                'error': '会话不存在'
            }), 404
        
        container_info = None
        challenge_id = None
        
        if session_info.get('container_id'):
            container_info = docker_manager.get_container_info(session_info['container_id'])
            challenge_id = session_info.get('challenge_id')
        
        return jsonify({
            'success': True,
            'data': {
                'session_id': session_id,
                'container_info': container_info,
                'challenge_id': challenge_id
            }
        })
    except Exception as e:
        logger.error(f"获取容器状态失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/container/start', methods=['POST'])
def start_container():
    """启动挑战容器"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        challenge_id = data.get('challenge_id')
        
        if not session_id or not challenge_id:
            return jsonify({
                'success': False,
                'error': '缺少必要参数'
            }), 400
        
        # 检查会话是否存在
        session_info = session_manager.get_session(session_id)
        if not session_info:
            return jsonify({
                'success': False,
                'error': '会话不存在'
            }), 404
        
        # 获取挑战信息
        challenge = challenge_manager.get_challenge(challenge_id)
        if not challenge:
            return jsonify({
                'success': False,
                'error': '挑战不存在'
            }), 404
        
        # 如果已有容器在运行，先停止
        if session_info.get('container_id'):
            docker_manager.stop_container(session_info['container_id'])
        
        # 创建新容器
        container_info = docker_manager.create_container(session_id, challenge)
        
        # 更新会话信息
        session_manager.update_session(session_id, {
            'container_id': container_info['container_id'],
            'challenge_id': challenge_id,
            'host_port': container_info['host_port']
        })
        
        logger.info(f"会话 {session_id} 启动挑战 {challenge_id}")
        
        return jsonify({
            'success': True,
            'data': container_info
        })
    except Exception as e:
        logger.error(f"启动容器失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/container/stop', methods=['POST'])
def stop_container():
    """停止挑战容器"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        challenge_id = data.get('challenge_id')
        
        if not session_id:
            return jsonify({
                'success': False,
                'error': '缺少会话ID'
            }), 400
        
        # 检查会话是否存在
        session_info = session_manager.get_session(session_id)
        if not session_info:
            return jsonify({
                'success': False,
                'error': '会话不存在'
            }), 404
        
        # 停止容器
        if session_info.get('container_id'):
            success = docker_manager.stop_container(session_info['container_id'])
            if success:
                # 清理会话中的容器信息
                session_manager.update_session(session_id, {
                    'container_id': None,
                    'challenge_id': None,
                    'host_port': None
                })
                
                logger.info(f"会话 {session_id} 停止挑战")
                
                return jsonify({
                    'success': True,
                    'message': '容器已停止'
                })
            else:
                return jsonify({
                    'success': False,
                    'error': '停止容器失败'
                }), 500
        else:
            return jsonify({
                'success': False,
                'error': '没有运行的容器'
            }), 400
            
    except Exception as e:
        logger.error(f"停止容器失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/flag/submit', methods=['POST'])
def submit_flag():
    """提交Flag"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        flag = data.get('flag')
        
        if not session_id or not flag:
            return jsonify({
                'success': False,
                'error': '缺少必要参数'
            }), 400
        
        # 检查会话是否存在
        session_info = session_manager.get_session(session_id)
        if not session_info:
            return jsonify({
                'success': False,
                'error': '会话不存在'
            }), 404
        
        # 获取当前挑战
        challenge_id = session_info.get('challenge_id')
        if not challenge_id:
            return jsonify({
                'success': False,
                'error': '没有正在进行的挑战'
            }), 400
        
        # 验证Flag
        challenge = challenge_manager.get_challenge(challenge_id)
        if not challenge:
            return jsonify({
                'success': False,
                'error': '挑战不存在'
            }), 404
        
        if flag.strip() == challenge.flag.strip():
            logger.info(f"会话 {session_id} 提交正确Flag: {challenge_id}")
            return jsonify({
                'success': True,
                'message': 'Flag正确！'
            })
        else:
            logger.info(f"会话 {session_id} 提交错误Flag: {flag}")
            return jsonify({
                'success': False,
                'error': 'Flag错误'
            }), 400
            
    except Exception as e:
        logger.error(f"提交Flag失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/challenges', methods=['GET'])
def get_challenges():
    """获取挑战列表"""
    try:
        challenges = challenge_manager.get_all_challenges()
        challenges_data = []
        
        for challenge in challenges:
            challenges_data.append({
                'id': challenge.id,
                'name': challenge.name,
                'description': challenge.description,
                'category': challenge.category,
                'image': challenge.image,
                'ports': [{'container': p.container, 'protocol': p.protocol} for p in challenge.ports],
                'lifetime': challenge.lifetime
            })
        
        return jsonify({
            'success': True,
            'data': challenges_data
        })
    except Exception as e:
        logger.error(f"获取挑战列表失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@api_bp.route('/status', methods=['GET'])
def get_status():
    """获取系统状态"""
    try:
        # 获取Docker统计
        docker_stats = docker_manager.get_docker_stats()
        
        # 获取会话统计
        session_stats = session_manager.get_stats()
        
        return jsonify({
            'success': True,
            'data': {
                'docker': docker_stats,
                'sessions': session_stats,
                'timestamp': int(time.time())
            }
        })
    except Exception as e:
        logger.error(f"获取系统状态失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
