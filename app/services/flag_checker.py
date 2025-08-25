import time
from typing import Dict, Any, List
from flask import request
from ..models import Submission, Challenge
from ..utils.helpers import get_client_ip, is_valid_flag
from ..utils.logger import logger
from .data_manager import DataManager

class FlagChecker:
    """Flag验证和作弊检测服务"""
    
    def __init__(self, data_manager: DataManager):
        self.data_manager = data_manager
        self.rate_limits = {}  # 简单的内存速率限制
    
    def check_flag(self, session_id: str, challenge: Challenge, 
                   submitted_flag: str) -> Dict[str, Any]:
        """检查提交的Flag"""
        start_time = time.time()
        
        # 基本验证
        if not is_valid_flag(submitted_flag):
            return {
                'success': False,
                'message': 'Flag格式不正确',
                'is_correct': False,
                'is_suspicious': False
            }
        
        # 速率限制检查
        if self._is_rate_limited(session_id):
            return {
                'success': False,
                'message': '提交过于频繁，请稍后再试',
                'is_correct': False,
                'is_suspicious': True
            }
        
        # 验证Flag
        is_correct = challenge.validate_flag(submitted_flag)
        response_time = (time.time() - start_time) * 1000  # 转换为毫秒
        
        # 创建提交记录
        submission = Submission(
            session_id=session_id,
            challenge_id=challenge.id,
            submitted_flag=submitted_flag,
            is_correct=is_correct,
            ip_address=get_client_ip(request),
            user_agent=request.headers.get('User-Agent', ''),
            submitted_at=int(time.time()),
            response_time=response_time
        )
        
        # 作弊检测
        previous_submissions = self.data_manager.get_submissions_by_session(session_id)
        is_suspicious = submission.is_suspicious(previous_submissions)
        
        # 保存提交记录
        self.data_manager.save_submission(submission)
        
        # 更新速率限制
        self._update_rate_limit(session_id)
        
        # 记录日志
        if is_correct:
            logger.info(f"正确Flag提交 - 会话: {session_id}, 题目: {challenge.id}")
        else:
            logger.info(f"错误Flag提交 - 会话: {session_id}, 题目: {challenge.id}, Flag: {submitted_flag}")
        
        if is_suspicious:
            logger.warning(f"可疑提交检测 - 会话: {session_id}, IP: {submission.ip_address}")
        
        return {
            'success': True,
            'message': '答案正确！' if is_correct else '答案错误，请重试',
            'is_correct': is_correct,
            'is_suspicious': is_suspicious,
            'response_time': response_time
        }
    
    def _is_rate_limited(self, session_id: str) -> bool:
        """检查是否触发速率限制"""
        current_time = time.time()
        
        if session_id not in self.rate_limits:
            self.rate_limits[session_id] = []
        
        # 清理1分钟前的记录
        self.rate_limits[session_id] = [
            t for t in self.rate_limits[session_id] 
            if current_time - t < 60
        ]
        
        # 检查1分钟内的提交次数
        return len(self.rate_limits[session_id]) >= 5
    
    def _update_rate_limit(self, session_id: str):
        """更新速率限制记录"""
        current_time = time.time()
        
        if session_id not in self.rate_limits:
            self.rate_limits[session_id] = []
        
        self.rate_limits[session_id].append(current_time)
    
    def get_submission_stats(self, session_id: str) -> Dict[str, Any]:
        """获取提交统计"""
        submissions = self.data_manager.get_submissions_by_session(session_id)
        
        total_submissions = len(submissions)
        correct_submissions = len([s for s in submissions if s.is_correct])
        suspicious_submissions = len([s for s in submissions if s.is_suspicious([])])
        
        # 按题目分组统计
        challenge_stats = {}
        for submission in submissions:
            challenge_id = submission.challenge_id
            if challenge_id not in challenge_stats:
                challenge_stats[challenge_id] = {
                    'total': 0,
                    'correct': 0,
                    'first_correct_time': None
                }
            
            challenge_stats[challenge_id]['total'] += 1
            if submission.is_correct:
                challenge_stats[challenge_id]['correct'] += 1
                if challenge_stats[challenge_id]['first_correct_time'] is None:
                    challenge_stats[challenge_id]['first_correct_time'] = submission.submitted_at
        
        return {
            'total_submissions': total_submissions,
            'correct_submissions': correct_submissions,
            'suspicious_submissions': suspicious_submissions,
            'success_rate': correct_submissions / total_submissions if total_submissions > 0 else 0,
            'challenge_stats': challenge_stats
        }
    
    def detect_cheating_patterns(self, session_id: str) -> List[str]:
        """检测作弊模式"""
        submissions = self.data_manager.get_submissions_by_session(session_id)
        warnings = []
        
        if not submissions:
            return warnings
        
        # 检查提交频率
        if len(submissions) > 50:
            warnings.append("提交次数异常频繁")
        
        # 检查响应时间
        fast_submissions = [s for s in submissions if s.response_time < 500]  # 小于0.5秒
        if len(fast_submissions) > 5:
            warnings.append("响应时间异常快速")
        
        # 检查IP变化
        ips = set(s.ip_address for s in submissions)
        if len(ips) > 3:
            warnings.append("IP地址频繁变化")
        
        # 检查User-Agent变化
        user_agents = set(s.user_agent for s in submissions)
        if len(user_agents) > 2:
            warnings.append("浏览器信息频繁变化")
        
        return warnings
