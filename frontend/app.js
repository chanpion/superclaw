// API 配置
const API_BASE_URL = 'http://localhost:8000/api/v1';
const CHAT_ENDPOINT = `${API_BASE_URL}/chat`;
const LOGIN_ENDPOINT = `${API_BASE_URL}/token`;
const CONFIG_ENDPOINT = `${API_BASE_URL}/config`;

// DOM 元素
const messagesContainer = document.getElementById('messagesContainer');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const streamToggle = document.getElementById('streamToggle');
const newChatBtn = document.getElementById('newChatBtn');
const welcomeTime = document.getElementById('welcomeTime');
const userInfo = document.getElementById('userInfo');
const logoutBtn = document.getElementById('logoutBtn');

// 状态管理
let isSending = false;
let conversationHistory = [];
let authToken = localStorage.getItem('authToken') || null;
let isLoggedIn = !!authToken;
let authEnabled = true; // 默认启用认证
let currentSessionId = generateSessionId(); // 当前会话 ID

// 初始化
async function initializeApp() {
    // 先检查认证配置
    await checkAuthConfig();
    
    initializeEventListeners();
    updateWelcomeTime();
    autoResizeTextarea();
    
    // 如果启用认证，检查登录状态
    if (authEnabled) {
        if (!isLoggedIn) {
            showLoginModal();
        } else {
            updateUserInfo();
        }
    } else {
        // 如果不启用认证，自动使用匿名 token
        await autoLoginAsAnonymous();
    }
}

document.addEventListener('DOMContentLoaded', initializeApp);

// 检查认证配置
async function checkAuthConfig() {
    try {
        const response = await fetch(`${API_BASE_URL}/config`);
        if (response.ok) {
            const config = await response.json();
            authEnabled = config.auth_enabled !== false;
            console.log(`认证${authEnabled ? '已启用' : '未启用'}`);
        }
    } catch (error) {
        console.error('获取配置失败:', error);
        // 如果获取失败，默认启用认证
        authEnabled = true;
    }
}

// 自动以匿名用户登录
async function autoLoginAsAnonymous() {
    try {
        const formData = new URLSearchParams();
        formData.append('username', 'anonymous');
        formData.append('password', 'anonymous');
        
        const response = await fetch(LOGIN_ENDPOINT, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: formData.toString()
        });
        
        if (response.ok) {
            const data = await response.json();
            authToken = data.access_token;
            isLoggedIn = true;
            localStorage.setItem('authToken', authToken);
            console.log('已自动以匿名用户登录');
        }
    } catch (error) {
        console.error('自动登录失败:', error);
    }
}

// 初始化事件监听器
function initializeEventListeners() {
    // 发送按钮点击事件
    sendBtn.addEventListener('click', sendMessage);
    
    // 输入框回车发送（Shift+Enter 换行）
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    // 输入框自动调整高度
    messageInput.addEventListener('input', autoResizeTextarea);
    
    // 新建对话
    newChatBtn.addEventListener('click', startNewConversation);
    
    // 登出
    if (logoutBtn) {
        logoutBtn.addEventListener('click', logout);
    }
}

// 更新时间显示
function updateWelcomeTime() {
    const now = new Date();
    welcomeTime.textContent = formatTime(now);
}

// 格式化时间
function formatTime(date) {
    return date.toLocaleTimeString('zh-CN', {
        hour: '2-digit',
        minute: '2-digit'
    });
}

// 自动调整文本框高度
function autoResizeTextarea() {
    messageInput.style.height = 'auto';
    const newHeight = Math.min(messageInput.scrollHeight, 150);
    messageInput.style.height = newHeight + 'px';
}

// 开始新对话
function startNewConversation() {
    messagesContainer.innerHTML = '';
    conversationHistory = [];
    currentSessionId = generateSessionId(); // 生成新的会话 ID
    addBotMessage('你好！我是 AI 智能助手，有什么我可以帮助你的吗？');
}

// 添加用户消息
function addUserMessage(text) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message user-message';
    
    messageDiv.innerHTML = `
        <div class="message-avatar">👤</div>
        <div class="message-content">
            <div class="message-text">${escapeHtml(text)}</div>
            <div class="message-time">${formatTime(new Date())}</div>
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
    return messageDiv;
}

// 添加机器人消息
function addBotMessage(text) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot-message';
    
    messageDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="message-text"></div>
            <div class="message-time">${formatTime(new Date())}</div>
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
    
    // 使用打字机效果显示消息
    typeWriterEffect(messageDiv.querySelector('.message-text'), text, 100);
    
    return messageDiv;
}

// 打字机效果函数
function typeWriterEffect(element, text, speed = 50) {
    let i = 0;
    const interval = setInterval(() => {
        if (i < text.length) {
            element.textContent += text.charAt(i);
            i++;
            scrollToBottom();
        } else {
            clearInterval(interval);
        }
    }, speed);
}

// 添加加载指示器
function addLoadingIndicator() {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message bot-message';
    messageDiv.id = 'loadingIndicator';
    
    messageDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="typing-indicator">
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
                <div class="typing-dot"></div>
            </div>
        </div>
    `;
    
    messagesContainer.appendChild(messageDiv);
    scrollToBottom();
    return messageDiv;
}

// 添加发送中状态提示
function addSendingStatus() {
    const statusDiv = document.createElement('div');
    statusDiv.className = 'sending-status';
    statusDiv.id = 'sendingStatus';
    
    statusDiv.innerHTML = `
        <div class="sending-spinner"></div>
        <span>AI 正在思考中...</span>
    `;
    
    // 插入到消息容器顶部
    messagesContainer.insertBefore(statusDiv, messagesContainer.firstChild);
    scrollToBottom();
    return statusDiv;
}

// 移除发送中状态提示
function removeSendingStatus() {
    const sendingStatus = document.getElementById('sendingStatus');
    if (sendingStatus) {
        sendingStatus.remove();
    }
}

// 移除加载指示器
function removeLoadingIndicator() {
    const loadingIndicator = document.getElementById('loadingIndicator');
    if (loadingIndicator) {
        loadingIndicator.remove();
    }
}

// 滚动到底部
function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

// HTML 转义
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 发送消息
async function sendMessage() {
    const message = messageInput.value.trim();
    
    if (!message || isSending) return;
    
    // 禁用发送按钮和输入框
    setIsSending(true);
    
    // 添加用户消息到界面
    addUserMessage(message);
    messageInput.value = '';
    autoResizeTextarea();
    
    // 添加发送中状态提示
    addSendingStatus();
    
    // 添加加载指示器
    addLoadingIndicator();
    
    try {
        const useStream = streamToggle.checked;
        
        if (useStream) {
            await sendStreamingMessage(message);
        } else {
            await sendNormalMessage(message);
        }
    } catch (error) {
        console.error('发送消息失败:', error);
        removeLoadingIndicator();
        removeSendingStatus();
        addBotMessage(`抱歉，发生错误：${error.message}`);
    } finally {
        setIsSending(false);
    }
}

// 设置发送状态
function setIsSending(sending) {
    isSending = sending;
    sendBtn.disabled = sending;
    messageInput.disabled = sending;
    
    if (sending) {
        sendBtn.innerHTML = '<span>发送中...</span>';
    } else {
        sendBtn.innerHTML = `
            <span>发送</span>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                <path d="M22 2L11 13" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
                <path d="M22 2L15 22L11 13L2 9L22 2Z" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
        `;
    }
}

// 发送普通消息
async function sendNormalMessage(message) {
    const response = await fetch(CHAT_ENDPOINT, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${authToken}`
        },
        body: JSON.stringify({
            message: message,
            session_id: currentSessionId,
            user_id: getCurrentUserId(),
            context: conversationHistory.length > 0 ? {
                history: conversationHistory
            } : null,
            stream: false
        })
    });
    
    // 移除加载指示器和发送状态
    removeLoadingIndicator();
    removeSendingStatus();
    
    if (!response.ok) {
        const errorData = await response.json();
        // 如果是 401，说明 token 失效，需要重新登录
        if (response.status === 401) {
            localStorage.removeItem('authToken');
            showLoginModal();
            throw new Error('登录已过期，请重新登录');
        }
        throw new Error(errorData.detail || '发送失败');
    }
    
    const data = await response.json();
    
    if (data.status === 'success') {
        // 创建空的消息元素
        const botMessageDiv = document.createElement('div');
        botMessageDiv.className = 'message bot-message';
        botMessageDiv.innerHTML = `
            <div class="message-avatar">🤖</div>
            <div class="message-content">
                <div class="message-text"></div>
                <div class="message-time">${formatTime(new Date())}</div>
            </div>
        `;
        messagesContainer.appendChild(botMessageDiv);
        
        // 使用打字机效果显示回复
        typeWriterEffect(botMessageDiv.querySelector('.message-text'), data.response, 100);
        
        // 更新对话历史
        conversationHistory.push({
            role: 'user',
            content: message
        });
        conversationHistory.push({
            role: 'assistant',
            content: data.response
        });
    } else {
        addBotMessage(`错误：${data.error || '未知错误'}`);
    }
}

// 发送流式消息
async function sendStreamingMessage(message) {
    const response = await fetch(CHAT_ENDPOINT, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${authToken}`
        },
        body: JSON.stringify({
            message: message,
            session_id: currentSessionId,
            user_id: getCurrentUserId(),
            context: conversationHistory.length > 0 ? {
                history: conversationHistory
            } : null,
            stream: true
        })
    });
    
    // 移除加载指示器和发送状态
    removeLoadingIndicator();
    removeSendingStatus();
    
    if (!response.ok) {
        const errorData = await response.json();
        // 如果是 401，说明 token 失效，需要重新登录
        if (response.status === 401) {
            localStorage.removeItem('authToken');
            showLoginModal();
            throw new Error('登录已过期，请重新登录');
        }
        throw new Error(errorData.detail || '发送失败');
    }
    
    // 创建消息容器
    const botMessageDiv = document.createElement('div');
    botMessageDiv.className = 'message bot-message';
    botMessageDiv.innerHTML = `
        <div class="message-avatar">🤖</div>
        <div class="message-content">
            <div class="message-text"></div>
            <div class="message-time">${formatTime(new Date())}</div>
        </div>
    `;
    messagesContainer.appendChild(botMessageDiv);
    
    const messageTextElement = botMessageDiv.querySelector('.message-text');
    let fullResponse = '';
    
    // 处理流式响应
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let chunkCount = 0;
    
    console.log('[Stream] 开始接收流式数据...');
    
    while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        
        const chunk = decoder.decode(value);
        chunkCount++;
        console.log(`[Stream] 收到第 ${chunkCount} 个数据块:`, chunk.substring(0, 100));
        
        const lines = chunk.split('\n');
        
        for (const line of lines) {
            if (line.startsWith('data: ')) {
                try {
                    const data = JSON.parse(line.slice(6));
                    console.log('[Stream] 解析数据:', data);
                    
                    if (data.type === 'content') {
                        // 后端已经逐字发送了，直接追加
                        fullResponse += data.content;
                        messageTextElement.textContent = fullResponse;
                        scrollToBottom();
                    } else if (data.type === 'result' && data.execution_result) {
                        // 显示执行结果
                        const resultText = '\n\n[执行结果]:' + JSON.stringify(data.execution_result, null, 2);
                        fullResponse += resultText;
                        messageTextElement.textContent = fullResponse;
                    }
                } catch (e) {
                    console.error('解析流式数据失败:', e, '原始数据:', line);
                }
            }
        }
    }
    
    console.log('[Stream] 接收完成，共', chunkCount, '个数据块');
    
    // 更新对话历史
    conversationHistory.push({
        role: 'user',
        content: message
    });
    conversationHistory.push({
        role: 'assistant',
        content: fullResponse
    });
    
    scrollToBottom();
}

// 页面可见性改变时保存状态
document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
        // 页面隐藏时可以保存状态
        console.log('页面已隐藏');
    } else {
        console.log('页面已显示');
    }
});

// 显示登录模态框
function showLoginModal() {
    const modalHTML = `
        <div class="login-modal" id="loginModal">
            <div class="login-container">
                <h2>🔐 用户登录</h2>
                <form id="loginForm">
                    <div class="form-group">
                        <label for="username">用户名</label>
                        <input type="text" id="username" required placeholder="请输入用户名">
                    </div>
                    <div class="form-group">
                        <label for="password">密码</label>
                        <input type="password" id="password" required placeholder="请输入密码">
                    </div>
                    <button type="submit" class="btn-primary btn-full">登录</button>
                </form>
                <p class="login-hint">默认账号：admin / 123456</p>
            </div>
        </div>
    `;
    
    document.body.insertAdjacentHTML('beforeend', modalHTML);
    
    const loginForm = document.getElementById('loginForm');
    loginForm.addEventListener('submit', handleLogin);
}

// 处理登录
async function handleLogin(e) {
    e.preventDefault();
    
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const submitBtn = e.target.querySelector('button[type="submit"]');
    
    // 禁用按钮
    submitBtn.disabled = true;
    submitBtn.textContent = '登录中...';
    
    try {
        // 使用 FormData 格式发送
        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);
        
        const response = await fetch(LOGIN_ENDPOINT, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded'
            },
            body: formData.toString()
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || '登录失败');
        }
        
        const data = await response.json();
        authToken = data.access_token;
        isLoggedIn = true;
        
        // 保存 token
        localStorage.setItem('authToken', authToken);
        
        // 关闭登录框
        const modal = document.getElementById('loginModal');
        modal.remove();
        
        // 显示欢迎消息
        addBotMessage(`欢迎回来，${username}！`);
        
    } catch (error) {
        alert(`登录失败：${error.message}`);
        submitBtn.disabled = false;
        submitBtn.textContent = '登录';
    }
}

// 登出
function logout() {
    authToken = null;
    isLoggedIn = false;
    localStorage.removeItem('authToken');
    showLoginModal();
}

// 更新用户信息显示
function updateUserInfo() {
    if (userInfo && authToken) {
        try {
            // 解码 JWT token 获取用户名
            const payload = JSON.parse(atob(authToken.split('.')[1]));
            const username = payload.sub;
            userInfo.textContent = `👤 ${username}`;
            userInfo.className = 'user-info';
        } catch (e) {
            console.error('解析 token 失败:', e);
            userInfo.textContent = '👤 用户';
        }
    }
}

// 生成会话 ID
function generateSessionId() {
    return `session_${Date.now()}_${Math.random().toString(36).substring(2, 15)}`;
}

// 获取当前用户 ID（从 token 中提取）
function getCurrentUserId() {
    if (!authToken) return 'anonymous';
    
    try {
        const payload = JSON.parse(atob(authToken.split('.')[1]));
        return payload.sub || 'anonymous';
    } catch (e) {
        return 'anonymous';
    }
}
