import docker
import socket
import time
import threading
from typing import Dict, List, Optional, Any
from ..utils.logger import logger
from ..utils.helpers import load_config

class DockerManager:
    """Docker容器管理器"""
    
    def __init__(self):
        self.client = docker.from_env()
        self.config = load_config('settings')
        self.docker_config = self.config.get('docker', {})
        self.network_name = self.docker_config.get('network_name', 'ctftemp_network')
        self.port_range = self.docker_config.get('port_range', {'start': 8000, 'end': 9000})
        
        # 端口分配锁，防止并发冲突
        self.port_lock = threading.Lock()
        self.allocated_ports = set()
        
        # 验证Docker连接
        try:
            containers = self.client.containers.list(all=True)
            logger.info(f"Docker连接成功，容器数: {len(containers)}")
            logger.info(f"Docker配置加载成功: {self.docker_config}")
        except Exception as e:
            logger.error(f"Docker连接失败: {e}")
            raise
        
        # 初始化已分配端口
        self._initialize_allocated_ports()
        
        logger.info("Docker客户端初始化成功")
    
    def _initialize_allocated_ports(self):
        """初始化已分配的端口列表"""
        try:
            # 只检查CTFTemp容器的端口占用
            containers = self.client.containers.list(all=True)
            for container in containers:
                if container.name.startswith('ctftemp_') and not container.name.endswith('_app'):
                    ports = container.attrs.get('NetworkSettings', {}).get('Ports', {})
                    for container_port, host_bindings in ports.items():
                        if host_bindings:
                            for binding in host_bindings:
                                host_port = int(binding['HostPort'])
                                # 只关心我们配置范围内的端口
                                if self.port_range['start'] <= host_port <= self.port_range['end']:
                                    self.allocated_ports.add(host_port)
            
            logger.info(f"初始化已分配端口: {sorted(self.allocated_ports)}")
        except Exception as e:
            logger.error(f"初始化端口分配失败: {e}")
    
    def _get_available_port(self) -> int:
        """获取可用端口（线程安全）"""
        with self.port_lock:
            logger.info("正在获取可用端口...")
            start_port = self.port_range['start']
            end_port = self.port_range['end']
            
            logger.info(f"正在寻找可用端口，范围: {start_port}-{end_port}")
            logger.info(f"当前已分配端口: {sorted(self.allocated_ports)}")
            
            for port in range(start_port, end_port + 1):
                if port not in self.allocated_ports:
                    # 检查端口是否真的可用
                    if self._is_port_available(port):
                        self.allocated_ports.add(port)
                        logger.info(f"分配端口: {port}")
                        return port
                    else:
                        # 如果端口不可用，添加到已分配列表
                        self.allocated_ports.add(port)
                        logger.warning(f"端口 {port} 被占用，跳过")
            
            raise Exception(f"没有可用端口 (范围: {start_port}-{end_port}, 已分配: {len(self.allocated_ports)})")
    
    def _is_port_available(self, port: int) -> bool:
        """检查端口是否可用"""
        try:
            # 检查TCP端口
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                sock.settimeout(1)
                result = sock.bind(('0.0.0.0', port))
                return True
        except OSError as e:
            return False
    
    def _release_port(self, port: int):
        """释放端口"""
        with self.port_lock:
            if port in self.allocated_ports:
                self.allocated_ports.remove(port)
                logger.info(f"释放端口: {port}")
    
    def create_container(self, session_id: str, challenge) -> Dict[str, Any]:
        """创建并启动容器"""
        host_port = None
        try:
            session_short = session_id[:8]
            logger.info(f"开始创建容器 - 会话: {session_short}, 挑战: {challenge.id}")
            
            # 容器配置
            image = challenge.image
            container_name = f"ctftemp_{challenge.id}_{session_short}"
            
            logger.info(f"使用镜像: {image}")
            logger.info(f"容器名称: {container_name}")
            
            # 清理同名容器
            self._cleanup_existing_container(container_name)
            
            # 获取可用端口
            host_port = self._get_available_port()
            
            # 端口映射配置
            port_bindings = {}
            for port_config in challenge.ports:
                container_port = port_config.container
                port_bindings[f'{container_port}/{port_config.protocol}'] = host_port
                logger.info(f"端口映射: {container_port} -> {host_port}")
                break  # 目前只支持单端口
            
            # 资源限制
            memory_limit = self._parse_memory_limit(challenge.memory_limit)
            cpu_limit_float = float(challenge.cpu_limit)
            
            logger.info(f"资源限制 - 内存: {memory_limit}, CPU限制: {cpu_limit_float}")
            
            # 创建并启动容器 - 使用正确的API
            logger.info("正在创建并启动容器...")
            container = self.client.containers.run(
                image=image,
                name=container_name,
                ports=port_bindings,
                mem_limit=memory_limit,
                cpu_quota=int(cpu_limit_float * 100000),
                cpu_period=100000,
                detach=True,
                remove=False,
                restart_policy={"Name": "no"}
            )
            
            # 等待容器启动
            logger.info("等待容器启动...")
            time.sleep(3)
            
            # 验证容器状态
            container.reload()
            if container.status != 'running':
                raise Exception(f"容器启动失败，状态: {container.status}")
            
            container_info = {
                'container_id': container.id,
                'container_name': container_name,
                'host_port': host_port,
                'status': 'running',
                'created_at': int(time.time())
            }
            
            logger.info(f"容器创建成功: {container_name} -> {host_port}")
            return container_info
            
        except Exception as e:
            # 如果创建失败，释放已分配的端口
            if host_port is not None:
                self._release_port(host_port)
            
            logger.error(f"Docker API错误: {e}")
            raise Exception(f"容器创建失败: {e}")
    
    def _cleanup_existing_container(self, container_name: str):
        """清理已存在的同名容器"""
        try:
            existing_container = self.client.containers.get(container_name)
            logger.warning(f"发现同名容器，正在清理: {container_name}")
            
            # 获取容器端口信息并释放
            ports = existing_container.attrs.get('NetworkSettings', {}).get('Ports', {})
            for container_port, host_bindings in ports.items():
                if host_bindings:
                    for binding in host_bindings:
                        host_port = int(binding['HostPort'])
                        self._release_port(host_port)
            
            # 停止并删除容器
            if existing_container.status == 'running':
                existing_container.stop(timeout=10)
            existing_container.remove(force=True)
            
            # 等待容器完全清理
            time.sleep(1)
            
        except docker.errors.NotFound:
            # 容器不存在，无需清理
            pass
        except Exception as e:
            logger.error(f"清理容器失败: {e}")
    
    def stop_container(self, container_id: str) -> bool:
        """停止并删除容器"""
        try:
            container = self.client.containers.get(container_id)
            
            # 获取端口信息并释放
            ports = container.attrs.get('NetworkSettings', {}).get('Ports', {})
            for container_port, host_bindings in ports.items():
                if host_bindings:
                    for binding in host_bindings:
                        host_port = int(binding['HostPort'])
                        self._release_port(host_port)
            
            # 停止容器
            if container.status == 'running':
                container.stop(timeout=10)
            
            # 删除容器
            container.remove(force=True)
            
            logger.info(f"容器已停止并删除: {container_id}")
            return True
            
        except docker.errors.NotFound:
            logger.warning(f"容器不存在: {container_id}")
            return True
        except Exception as e:
            logger.error(f"停止容器失败: {e}")
            return False
    
    def get_container_info(self, container_id: str) -> Optional[Dict[str, Any]]:
        """获取容器信息"""
        try:
            container = self.client.containers.get(container_id)
            
            # 获取端口映射
            ports = container.attrs.get('NetworkSettings', {}).get('Ports', {})
            host_port = None
            
            for container_port, host_bindings in ports.items():
                if host_bindings and len(host_bindings) > 0:
                    host_port = int(host_bindings[0]['HostPort'])
                    break
            
            return {
                'container_id': container.id,
                'container_name': container.name,
                'status': container.status,
                'host_port': host_port,
                'created_at': int(time.mktime(time.strptime(container.attrs['Created'][:19], '%Y-%m-%dT%H:%M:%S'))) if container.attrs.get('Created') else None
            }
            
        except docker.errors.NotFound:
            logger.warning(f"容器不存在: {container_id}")
            return None
        except Exception as e:
            logger.error(f"获取容器信息失败: {e}")
            return None
    
    def cleanup_expired_containers(self, max_age: int = 3600) -> int:
        """清理过期容器"""
        try:
            current_time = time.time()
            expired_count = 0
            
            containers = self.client.containers.list(all=True)
            for container in containers:
                if not container.name.startswith('ctftemp_') or container.name.endswith('_app'):
                    continue
                
                created_time = container.attrs.get('Created')
                if created_time:
                    created_timestamp = time.mktime(time.strptime(created_time[:19], '%Y-%m-%dT%H:%M:%S'))
                    if current_time - created_timestamp > max_age:
                        logger.info(f"清理过期容器: {container.name}")
                        
                        # 释放端口
                        ports = container.attrs.get('NetworkSettings', {}).get('Ports', {})
                        for container_port, host_bindings in ports.items():
                            if host_bindings:
                                for binding in host_bindings:
                                    host_port = int(binding['HostPort'])
                                    self._release_port(host_port)
                        
                        # 删除容器
                        if container.status == 'running':
                            container.stop(timeout=10)
                        container.remove(force=True)
                        expired_count += 1
            
            return expired_count
            
        except Exception as e:
            logger.error(f"清理过期容器失败: {e}")
            return 0
    
    def get_docker_stats(self) -> Dict[str, Any]:
        """获取Docker统计信息"""
        try:
            containers = self.client.containers.list(all=True)
            ctftemp_containers = [c for c in containers if c.name.startswith('ctftemp_') and not c.name.endswith('_app')]
            running_containers = [c for c in ctftemp_containers if c.status == 'running']
            
            return {
                'total_containers': len(ctftemp_containers),
                'running_containers': len(running_containers),
                'allocated_ports': len(self.allocated_ports),
                'available_ports': (self.port_range['end'] - self.port_range['start'] + 1) - len(self.allocated_ports)
            }
            
        except Exception as e:
            logger.error(f"获取Docker统计失败: {e}")
            return {
                'total_containers': 0,
                'running_containers': 0,
                'allocated_ports': 0,
                'available_ports': 0
            }
    
    def _parse_memory_limit(self, memory_str: str) -> int:
        """解析内存限制字符串"""
        try:
            memory_str = str(memory_str).lower().strip()
            if memory_str.endswith('k'):
                return int(memory_str[:-1]) * 1024
            elif memory_str.endswith('m'):
                return int(memory_str[:-1]) * 1024 * 1024
            elif memory_str.endswith('g'):
                return int(memory_str[:-1]) * 1024 * 1024 * 1024
            else:
                # 如果没有单位，假设是字节
                return int(memory_str)
        except (ValueError, TypeError) as e:
            logger.warning(f"解析内存限制失败: {memory_str}, 使用默认值128MB")
            return 128 * 1024 * 1024  # 默认128MB
