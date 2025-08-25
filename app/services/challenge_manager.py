import json
import os
from typing import List, Optional
from ..models import Challenge, Port
from ..utils.logger import logger
from ..utils.helpers import load_config

class ChallengeManager:
    """挑战管理器"""
    
    def __init__(self):
        self.challenges: List[Challenge] = []
        self.load_challenges()
        logger.info(f"挑战管理器初始化完成，加载了 {len(self.challenges)} 个挑战")
    
    def load_challenges(self):
        """从配置文件加载挑战"""
        try:
            challenges_data = load_config('challenges')
            self.challenges = []
            
            for challenge_data in challenges_data.get('challenges', []):
                # 解析端口信息
                ports = []
                for port_data in challenge_data.get('ports', []):
                    port = Port(
                        container=port_data['container'],
                        protocol=port_data.get('protocol', 'tcp')
                    )
                    ports.append(port)
                
                # 创建挑战对象
                challenge = Challenge(
                    id=challenge_data['id'],
                    name=challenge_data['name'],
                    description=challenge_data['description'],
                    category=challenge_data['category'],
                    image=challenge_data['image'],
                    ports=ports,
                    flag=challenge_data['flag'],
                    lifetime=challenge_data.get('lifetime', 3600),
                    memory_limit=challenge_data.get('memory_limit', '128m'),
                    cpu_limit=challenge_data.get('cpu_limit', 0.5)
                )
                
                self.challenges.append(challenge)
            
            logger.info(f"成功加载 {len(self.challenges)} 个挑战")
            
        except Exception as e:
            logger.error(f"加载挑战配置失败: {e}")
            # 创建默认挑战
            self._create_default_challenges()
    
    def _create_default_challenges(self):
        """创建默认挑战"""
        logger.info("创建默认挑战")
        
        default_challenge = Challenge(
            id='web-basic',
            name='Web基础挑战',
            description='一个简单的Web挑战，使用nginx容器',
            category='Web',
            image='nginx',
            ports=[Port(container=80, protocol='tcp')],
            flag='flag{welcome_to_ctftemp}',
            lifetime=3600,
            memory_limit='128m',
            cpu_limit=0.5
        )
        
        self.challenges = [default_challenge]
    
    def get_challenge(self, challenge_id: str) -> Optional[Challenge]:
        """根据ID获取挑战"""
        for challenge in self.challenges:
            if challenge.id == challenge_id:
                return challenge
        return None
    
    def get_all_challenges(self) -> List[Challenge]:
        """获取所有挑战"""
        return self.challenges.copy()
    
    def add_challenge(self, challenge: Challenge) -> bool:
        """添加新挑战"""
        try:
            # 检查ID是否已存在
            if self.get_challenge(challenge.id):
                logger.warning(f"挑战ID已存在: {challenge.id}")
                return False
            
            self.challenges.append(challenge)
            logger.info(f"添加新挑战: {challenge.id}")
            return True
        except Exception as e:
            logger.error(f"添加挑战失败: {e}")
            return False
    
    def remove_challenge(self, challenge_id: str) -> bool:
        """删除挑战"""
        try:
            for i, challenge in enumerate(self.challenges):
                if challenge.id == challenge_id:
                    del self.challenges[i]
                    logger.info(f"删除挑战: {challenge_id}")
                    return True
            return False
        except Exception as e:
            logger.error(f"删除挑战失败: {e}")
            return False
    
    def reload_challenges(self):
        """重新加载挑战配置"""
        logger.info("重新加载挑战配置")
        self.load_challenges()
    
    def get_challenges_by_category(self, category: str) -> List[Challenge]:
        """根据分类获取挑战"""
        return [c for c in self.challenges if c.category.lower() == category.lower()]
    
    def search_challenges(self, keyword: str) -> List[Challenge]:
        """搜索挑战"""
        keyword = keyword.lower()
        results = []
        
        for challenge in self.challenges:
            if (keyword in challenge.name.lower() or 
                keyword in challenge.description.lower() or 
                keyword in challenge.category.lower()):
                results.append(challenge)
        
        return results
    
    def get_stats(self) -> dict:
        """获取挑战统计信息"""
        categories = {}
        for challenge in self.challenges:
            category = challenge.category
            if category not in categories:
                categories[category] = 0
            categories[category] += 1
        
        return {
            'total': len(self.challenges),
            'categories': categories
        }

