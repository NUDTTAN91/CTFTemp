// 工具函数
const Utils = {
    // API请求封装
    async request(url, options = {}) {
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
            },
        };

        const config = { ...defaultOptions, ...options };
        
        try {
            const response = await fetch(url, config);
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.error || `HTTP error! status: ${response.status}`);
            }
            
            return data;
        } catch (error) {
            console.error('API请求失败:', error);
            throw error;
        }
    },

    // 显示通知
    showNotification(message, type = 'info', duration = 3000) {
        // 移除现有通知
        const existing = document.querySelector('.notification');
        if (existing) {
            existing.remove();
        }

        // 创建新通知
        const notification = document.createElement('div');
        notification.className = `notification ${type}`;
        notification.textContent = message;
        
        document.body.appendChild(notification);

        // 自动移除
        setTimeout(() => {
            if (notification.parentNode) {
                notification.remove();
            }
        }, duration);
    },

    // 格式化时间
    formatTime(seconds) {
        const hours = Math.floor(seconds / 3600);
        const minutes = Math.floor((seconds % 3600) / 60);
        const secs = seconds % 60;
        
        if (hours > 0) {
            return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
        } else {
            return `${minutes}:${secs.toString().padStart(2, '0')}`;
        }
    },

    // 格式化日期
    formatDate(timestamp) {
        const date = new Date(timestamp * 1000);
        return date.toLocaleString('zh-CN');
    },

    // 复制到剪贴板
    async copyToClipboard(text) {
        try {
            await navigator.clipboard.writeText(text);
            this.showNotification('已复制到剪贴板', 'success');
        } catch (err) {
            console.error('复制失败:', err);
            this.showNotification('复制失败', 'error');
        }
    },

    // 生成随机ID
    generateId() {
        return Math.random().toString(36).substr(2, 9);
    },

    // 防抖函数
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },

    // 节流函数
    throttle(func, limit) {
        let inThrottle;
        return function() {
            const args = arguments;
            const context = this;
            if (!inThrottle) {
                func.apply(context, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        }
    },

    // 验证邮箱
    validateEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    },

    // 验证URL
    validateUrl(url) {
        try {
            new URL(url);
            return true;
        } catch {
            return false;
        }
    },

    // 获取URL参数
    getUrlParams() {
        const params = new URLSearchParams(window.location.search);
        const result = {};
        for (const [key, value] of params) {
            result[key] = value;
        }
        return result;
    },

    // 设置URL参数
    setUrlParam(key, value) {
        const url = new URL(window.location);
        url.searchParams.set(key, value);
        window.history.pushState({}, '', url);
    },

    // 移除URL参数
    removeUrlParam(key) {
        const url = new URL(window.location);
        url.searchParams.delete(key);
        window.history.pushState({}, '', url);
    },

    // 滚动到元素
    scrollToElement(element, offset = 0) {
        const elementPosition = element.offsetTop;
        const offsetPosition = elementPosition - offset;

        window.scrollTo({
            top: offsetPosition,
            behavior: 'smooth'
        });
    },

    // 检查元素是否在视口中
    isInViewport(element) {
        const rect = element.getBoundingClientRect();
        return (
            rect.top >= 0 &&
            rect.left >= 0 &&
            rect.bottom <= (window.innerHeight || document.documentElement.clientHeight) &&
            rect.right <= (window.innerWidth || document.documentElement.clientWidth)
        );
    },

    // 本地存储封装
    storage: {
        // 设置数据
        set(key, value) {
            try {
                const data = JSON.stringify(value);
                localStorage.setItem(key, data);
                return true;
            } catch (error) {
                console.error('本地存储设置失败:', error);
                return false;
            }
        },

        // 获取数据 - 修复版本
        get(key, defaultValue = null) {
            try {
                const data = localStorage.getItem(key);
                if (data === null) {
                    return defaultValue;
                }
                
                // 检查数据是否为空字符串或无效JSON
                if (data === '' || data.trim() === '') {
                    console.warn(`本地存储键 ${key} 为空，返回默认值`);
                    return defaultValue;
                }
                
                return JSON.parse(data);
            } catch (error) {
                console.error('获取本地存储失败:', error);
                console.warn(`清理损坏的本地存储键: ${key}`);
                
                // 清理损坏的数据
                try {
                    localStorage.removeItem(key);
                } catch (removeError) {
                    console.error('清理本地存储失败:', removeError);
                }
                
                return defaultValue;
            }
        },

        // 移除数据
        remove(key) {
            try {
                localStorage.removeItem(key);
                return true;
            } catch (error) {
                console.error('本地存储移除失败:', error);
                return false;
            }
        },

        // 清空所有数据
        clear() {
            try {
                localStorage.clear();
                return true;
            } catch (error) {
                console.error('本地存储清空失败:', error);
                return false;
            }
        },

        // 获取所有键
        keys() {
            try {
                return Object.keys(localStorage);
            } catch (error) {
                console.error('获取本地存储键失败:', error);
                return [];
            }
        },

        // 检查键是否存在
        has(key) {
            try {
                return localStorage.getItem(key) !== null;
            } catch (error) {
                console.error('检查本地存储键失败:', error);
                return false;
            }
        }
    },

    // 会话存储封装
    sessionStorage: {
        set(key, value) {
            try {
                const data = JSON.stringify(value);
                sessionStorage.setItem(key, data);
                return true;
            } catch (error) {
                console.error('会话存储设置失败:', error);
                return false;
            }
        },

        get(key, defaultValue = null) {
            try {
                const data = sessionStorage.getItem(key);
                if (data === null) {
                    return defaultValue;
                }
                
                if (data === '' || data.trim() === '') {
                    console.warn(`会话存储键 ${key} 为空，返回默认值`);
                    return defaultValue;
                }
                
                return JSON.parse(data);
            } catch (error) {
                console.error('获取会话存储失败:', error);
                console.warn(`清理损坏的会话存储键: ${key}`);
                
                try {
                    sessionStorage.removeItem(key);
                } catch (removeError) {
                    console.error('清理会话存储失败:', removeError);
                }
                
                return defaultValue;
            }
        },

        remove(key) {
            try {
                sessionStorage.removeItem(key);
                return true;
            } catch (error) {
                console.error('会话存储移除失败:', error);
                return false;
            }
        },

        clear() {
            try {
                sessionStorage.clear();
                return true;
            } catch (error) {
                console.error('会话存储清空失败:', error);
                return false;
            }
        }
    }
};

// 全局错误处理
window.addEventListener('error', function(event) {
    console.error('全局错误:', event.error);
    Utils.showNotification('发生了一个错误，请刷新页面重试', 'error');
});

// 全局未处理的Promise拒绝
window.addEventListener('unhandledrejection', function(event) {
    console.error('未处理的Promise拒绝:', event.reason);
    Utils.showNotification('网络请求失败，请检查网络连接', 'error');
});

// 导出工具对象
window.Utils = Utils;
