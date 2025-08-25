// 主应用逻辑
class CTFTempApp {
    constructor() {
        this.sessionId = null;
        this.containerInfo = null;
        this.statusCheckInterval = null;
        this.currentChallenge = null;
        
        this.init();
    }

    async init() {
        console.log('CTFTemp 应用初始化...');
        
        // 绑定事件
        this.bindEvents();
        
        // 恢复会话
        await this.restoreSession();
        
        // 开始状态检查
        this.startStatusCheck();
        
        console.log('CTFTemp 应用初始化完成');
    }

    bindEvents() {
        // 创建会话按钮
        const createSessionBtn = document.getElementById('create-session-btn');
        if (createSessionBtn) {
            createSessionBtn.addEventListener('click', () => this.createSession());
        }

        // 断开会话按钮
        const disconnectSessionBtn = document.getElementById('disconnect-session-btn');
        if (disconnectSessionBtn) {
            disconnectSessionBtn.addEventListener('click', () => this.disconnectSession());
        }

        // 开始挑战按钮
        document.querySelectorAll('.start-challenge-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const challengeId = e.target.dataset.challengeId;
                this.startChallenge(challengeId);
            });
        });

        // 停止挑战按钮
        document.querySelectorAll('.stop-challenge-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const challengeId = e.target.dataset.challengeId;
                this.stopChallenge(challengeId);
            });
        });

        // Flag提交表单
        const flagForm = document.getElementById('flag-form');
        if (flagForm) {
            flagForm.addEventListener('submit', (e) => this.submitFlag(e));
        }
    }

    // 恢复会话 - 修复版本
    async restoreSession() {
        try {
            // 使用修复后的存储方法
            const savedSession = Utils.storage.get('ctftemp_session', null);
            
            if (savedSession && savedSession.sessionId) {
                console.log('发现保存的会话:', savedSession.sessionId);
                this.sessionId = savedSession.sessionId;
                this.updateSessionDisplay();
                
                // 检查会话是否仍然有效
                await this.checkSessionStatus();
            } else {
                console.log('没有找到保存的会话');
                this.updateSessionDisplay();
            }
        } catch (error) {
            console.error('恢复会话失败:', error);
            // 清理可能损坏的会话数据
            Utils.storage.remove('ctftemp_session');
            this.sessionId = null;
            this.updateSessionDisplay();
        }
    }

    // 创建会话
    async createSession() {
        try {
            const createBtn = document.getElementById('create-session-btn');
            const originalText = createBtn.textContent;
            createBtn.textContent = '创建中...';
            createBtn.disabled = true;

            const response = await Utils.request('/api/session/create', {
                method: 'POST'
            });

            if (response.success) {
                this.sessionId = response.data.session_id;
                
                // 保存会话到本地存储
                Utils.storage.set('ctftemp_session', {
                    sessionId: this.sessionId,
                    createdAt: Date.now()
                });
                
                this.updateSessionDisplay();
                Utils.showNotification('会话创建成功', 'success');
            } else {
                throw new Error(response.error || '创建会话失败');
            }
        } catch (error) {
            console.error('创建会话失败:', error);
            Utils.showNotification('创建会话失败: ' + error.message, 'error');
        } finally {
            const createBtn = document.getElementById('create-session-btn');
            createBtn.textContent = '创建会话';
            createBtn.disabled = false;
        }
    }

    // 断开会话
    async disconnectSession() {
        try {
            if (this.sessionId) {
                await Utils.request('/api/session/disconnect', {
                    method: 'POST',
                    body: JSON.stringify({ session_id: this.sessionId })
                });
            }
        } catch (error) {
            console.error('断开会话失败:', error);
        } finally {
            // 清理本地数据
            this.sessionId = null;
            this.containerInfo = null;
            this.currentChallenge = null;
            
            Utils.storage.remove('ctftemp_session');
            
            this.updateSessionDisplay();
            this.updateChallengeButtons();
            
            Utils.showNotification('会话已断开', 'info');
        }
    }

    // 检查会话状态
    async checkSessionStatus() {
        if (!this.sessionId) return;

        try {
            const response = await Utils.request('/api/container/status', {
                method: 'POST',
                body: JSON.stringify({ session_id: this.sessionId })
            });

            if (response.success) {
                this.containerInfo = response.data.container_info;
                this.currentChallenge = response.data.challenge_id;
                this.updateSessionDisplay();
                this.updateChallengeButtons();
            } else {
                // 会话可能已过期
                if (response.error && response.error.includes('会话不存在')) {
                    console.log('会话已过期，清理本地数据');
                    await this.disconnectSession();
                }
            }
        } catch (error) {
            console.error('检查会话状态失败:', error);
        }
    }

    // 开始挑战
    async startChallenge(challengeId) {
        if (!this.sessionId) {
            Utils.showNotification('请先创建会话', 'error');
            return;
        }

        try {
            const startBtn = document.querySelector(`[data-challenge-id="${challengeId}"].start-challenge-btn`);
            const originalText = startBtn.textContent;
            startBtn.textContent = '启动中...';
            startBtn.disabled = true;

            const response = await Utils.request('/api/container/start', {
                method: 'POST',
                body: JSON.stringify({
                    session_id: this.sessionId,
                    challenge_id: challengeId
                })
            });

            if (response.success) {
                this.containerInfo = response.data;
                this.currentChallenge = challengeId;
                this.updateChallengeButtons();
                Utils.showNotification('挑战启动成功', 'success');
            } else {
                throw new Error(response.error || '启动挑战失败');
            }
        } catch (error) {
            console.error('启动挑战失败:', error);
            Utils.showNotification('启动挑战失败: ' + error.message, 'error');
        } finally {
            const startBtn = document.querySelector(`[data-challenge-id="${challengeId}"].start-challenge-btn`);
            startBtn.textContent = '开始挑战';
            startBtn.disabled = false;
        }
    }

    // 停止挑战
    async stopChallenge(challengeId) {
        if (!this.sessionId) return;

        try {
            const stopBtn = document.querySelector(`[data-challenge-id="${challengeId}"].stop-challenge-btn`);
            const originalText = stopBtn.textContent;
            stopBtn.textContent = '停止中...';
            stopBtn.disabled = true;

            const response = await Utils.request('/api/container/stop', {
                method: 'POST',
                body: JSON.stringify({
                    session_id: this.sessionId,
                    challenge_id: challengeId
                })
            });

            if (response.success) {
                this.containerInfo = null;
                this.currentChallenge = null;
                this.updateChallengeButtons();
                Utils.showNotification('挑战已停止', 'info');
            } else {
                throw new Error(response.error || '停止挑战失败');
            }
        } catch (error) {
            console.error('停止挑战失败:', error);
            Utils.showNotification('停止挑战失败: ' + error.message, 'error');
        } finally {
            const stopBtn = document.querySelector(`[data-challenge-id="${challengeId}"].stop-challenge-btn`);
            stopBtn.textContent = '停止挑战';
            stopBtn.disabled = false;
        }
    }

    // 提交Flag
    async submitFlag(event) {
        event.preventDefault();
        
        const flagInput = document.getElementById('flag-input');
        const flag = flagInput.value.trim();
        
        if (!flag) {
            Utils.showNotification('请输入flag', 'error');
            return;
        }

        if (!this.sessionId) {
            Utils.showNotification('请先创建会话', 'error');
            return;
        }

        try {
            const submitBtn = event.target.querySelector('button[type="submit"]');
            const originalText = submitBtn.textContent;
            submitBtn.textContent = '提交中...';
            submitBtn.disabled = true;

            const response = await Utils.request('/api/flag/submit', {
                method: 'POST',
                body: JSON.stringify({
                    session_id: this.sessionId,
                    flag: flag
                })
            });

            const resultDiv = document.getElementById('flag-result');
            resultDiv.style.display = 'block';

            if (response.success) {
                resultDiv.className = 'flag-result success';
                resultDiv.textContent = '🎉 恭喜！Flag正确！';
                flagInput.value = '';
                Utils.showNotification('Flag提交成功！', 'success');
            } else {
                resultDiv.className = 'flag-result error';
                resultDiv.textContent = '❌ ' + (response.error || 'Flag错误');
                Utils.showNotification('Flag错误', 'error');
            }
        } catch (error) {
            console.error('提交Flag失败:', error);
            const resultDiv = document.getElementById('flag-result');
            resultDiv.style.display = 'block';
            resultDiv.className = 'flag-result error';
            resultDiv.textContent = '❌ 提交失败: ' + error.message;
            Utils.showNotification('提交失败: ' + error.message, 'error');
        } finally {
            const submitBtn = event.target.querySelector('button[type="submit"]');
            submitBtn.textContent = '提交Flag';
            submitBtn.disabled = false;
        }
    }

    // 更新会话显示
    updateSessionDisplay() {
        const sessionIdElement = document.getElementById('session-id');
        const sessionStatusElement = document.getElementById('session-status');
        const containerStatusElement = document.getElementById('container-status');
        const createBtn = document.getElementById('create-session-btn');
        const disconnectBtn = document.getElementById('disconnect-session-btn');

        if (this.sessionId) {
            sessionIdElement.textContent = this.sessionId.substring(0, 8) + '...';
            sessionStatusElement.innerHTML = '<span class="status-indicator status-online"></span>在线';
            
            if (this.containerInfo && this.containerInfo.status === 'running') {
                containerStatusElement.innerHTML = '<span class="status-indicator status-online"></span>运行中';
            } else {
                containerStatusElement.innerHTML = '<span class="status-indicator status-offline"></span>未启动';
            }
            
            createBtn.style.display = 'none';
            disconnectBtn.style.display = 'inline-block';
        } else {
            sessionIdElement.textContent = '未连接';
            sessionStatusElement.innerHTML = '<span class="status-indicator status-offline"></span>离线';
            containerStatusElement.innerHTML = '<span class="status-indicator status-offline"></span>未启动';
            
            createBtn.style.display = 'inline-block';
            disconnectBtn.style.display = 'none';
        }
    }

    // 更新挑战按钮状态
    updateChallengeButtons() {
        document.querySelectorAll('.challenge-card').forEach(card => {
            const challengeId = card.dataset.challengeId;
            const startBtn = card.querySelector('.start-challenge-btn');
            const stopBtn = card.querySelector('.stop-challenge-btn');
            const accessDiv = card.querySelector('.challenge-access');
            
            if (this.currentChallenge === challengeId && this.containerInfo) {
                // 当前挑战正在运行
                startBtn.style.display = 'none';
                stopBtn.style.display = 'inline-block';
                accessDiv.style.display = 'block';
                
                const accessLink = accessDiv.querySelector('.access-link');
                // 修复端口获取逻辑
                const port = this.containerInfo.host_port || this.containerInfo.port;
                if (port) {
                    const url = `${window.location.protocol}//${window.location.hostname}:${port}`;
                    accessLink.href = url;
                    accessLink.textContent = url;
                } else {
                    accessLink.href = '#';
                    accessLink.textContent = '端口获取中...';
                }
            } else {
                // 挑战未运行
                startBtn.style.display = 'inline-block';
                stopBtn.style.display = 'none';
                accessDiv.style.display = 'none';
            }
            
            // 如果没有会话，禁用所有按钮
            if (!this.sessionId) {
                startBtn.disabled = true;
                stopBtn.disabled = true;
            } else {
                startBtn.disabled = false;
                stopBtn.disabled = false;
            }
        });
    }

    // 开始状态检查
    startStatusCheck() {
        // 每5秒检查一次状态
        this.statusCheckInterval = setInterval(() => {
            this.checkSessionStatus();
        }, 5000);
    }

    // 停止状态检查
    stopStatusCheck() {
        if (this.statusCheckInterval) {
            clearInterval(this.statusCheckInterval);
            this.statusCheckInterval = null;
        }
    }
}

// 页面加载完成后初始化应用
document.addEventListener('DOMContentLoaded', function() {
    window.ctfTempApp = new CTFTempApp();
});

// 页面卸载时清理
window.addEventListener('beforeunload', function() {
    if (window.ctfTempApp) {
        window.ctfTempApp.stopStatusCheck();
    }
});
