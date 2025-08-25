/**
 * API调用封装
 */

 class APIClient {
    constructor(baseURL = '/api') {
        this.baseURL = baseURL;
        this.defaultHeaders = {
            'Content-Type': 'application/json'
        };
    }

    /**
     * 发送HTTP请求
     * @param {string} endpoint - API端点
     * @param {Object} options - 请求选项
     * @returns {Promise<Object>} 响应数据
     */
    async request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;
        const config = {
            headers: { ...this.defaultHeaders, ...options.headers },
            ...options
        };

        try {
            const response = await fetch(url, config);
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const data = await response.json();
            return data;
        } catch (error) {
            console.error('API请求失败:', error);
            throw error;
        }
    }

    /**
     * GET请求
     * @param {string} endpoint - API端点
     * @param {Object} params - 查询参数
     * @returns {Promise<Object>} 响应数据
     */
    async get(endpoint, params = {}) {
        const url = new URL(`${this.baseURL}${endpoint}`, window.location.origin);
        Object.keys(params).forEach(key => {
            if (params[key] !== undefined && params[key] !== null) {
                url.searchParams.append(key, params[key]);
            }
        });

        return this.request(url.pathname + url.search, {
            method: 'GET'
        });
    }

    /**
     * POST请求
     * @param {string} endpoint - API端点
     * @param {Object} data - 请求数据
     * @returns {Promise<Object>} 响应数据
     */
    async post(endpoint, data = {}) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    /**
     * PUT请求
     * @param {string} endpoint - API端点
     * @param {Object} data - 请求数据
     * @returns {Promise<Object>} 响应数据
     */
    async put(endpoint, data = {}) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    /**
     * DELETE请求
     * @param {string} endpoint - API端点
     * @returns {Promise<Object>} 响应数据
     */
    async delete(endpoint) {
        return this.request(endpoint, {
            method: 'DELETE'
        });
    }

    // === 具体的API方法 ===

    /**
     * 创建会话
     * @param {string} sessionId - 现有会话ID（可选）
     * @returns {Promise<Object>} 会话信息
     */
    async createSession(sessionId = null) {
        const data = sessionId ? { session_id: sessionId } : {};
        return this.post('/session', data);
    }

    /**
     * 获取挑战列表
     * @returns {Promise<Object>} 挑战列表
     */
    async getChallenges() {
        return this.get('/challenges');
    }

    /**
     * 获取指定挑战信息
     * @param {string} challengeId - 挑战ID
     * @returns {Promise<Object>} 挑战信息
     */
    async getChallenge(challengeId) {
        return this.get(`/challenge/${challengeId}`);
    }

    /**
     * 启动容器
     * @param {string} sessionId - 会话ID
     * @param {string} challengeId - 挑战ID
     * @returns {Promise<Object>} 容器信息
     */
    async startContainer(sessionId, challengeId) {
        return this.post('/container/start', {
            session_id: sessionId,
            challenge_id: challengeId
        });
    }

    /**
     * 停止容器
     * @param {string} sessionId - 会话ID
     * @returns {Promise<Object>} 操作结果
     */
    async stopContainer(sessionId) {
        return this.post('/container/stop', {
            session_id: sessionId
        });
    }

    /**
     * 获取容器状态
     * @param {string} sessionId - 会话ID
     * @returns {Promise<Object>} 容器状态
     */
    async getContainerStatus(sessionId) {
        return this.post('/container/status', {
            session_id: sessionId
        });
    }

    /**
     * 提交Flag
     * @param {string} sessionId - 会话ID
     * @param {string} challengeId - 挑战ID
     * @param {string} flag - Flag内容
     * @returns {Promise<Object>} 验证结果
     */
    async submitFlag(sessionId, challengeId, flag) {
        return this.post('/flag/submit', {
            session_id: sessionId,
            challenge_id: challengeId,
            flag: flag
        });
    }

    /**
     * 获取系统统计信息
     * @returns {Promise<Object>} 统计信息
     */
    async getStats() {
        return this.get('/stats');
    }

    /**
     * 健康检查
     * @returns {Promise<Object>} 健康状态
     */
    async healthCheck() {
        return this.get('/health');
    }
}

// 创建全局API实例
const API = new APIClient();

// 导出到全局
window.API = API;
window.APIClient = APIClient;
