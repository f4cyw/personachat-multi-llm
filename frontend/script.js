/**
 * PersonaChat Frontend JavaScript
 * FastAPI 백엔드와 연동하는 채팅 인터페이스
 */

class PersonaChatApp {
    constructor() {
        this.selectedPersona = null;
        this.currentSessionId = null;
        this.isLoading = false;
        this.settings = {
            provider: 'openai',
            temperature: 0.7
        };
        
        // API 엔드포인트
        this.apiBase = 'http://localhost:8001/api/v1';
        
        this.initializeElements();
        this.bindEvents();
        this.loadPersonas();
        this.updateStats();
        this.loadSettings();
    }
    
    /**
     * DOM 요소 초기화
     */
    initializeElements() {
        // 메인 요소들
        this.personaList = document.getElementById('personaList');
        this.selectedPersonaElement = document.getElementById('selectedPersona');
        this.chatMessages = document.getElementById('chatMessages');
        this.messageInput = document.getElementById('messageInput');
        this.sendBtn = document.getElementById('sendBtn');
        this.inputStatus = document.getElementById('inputStatus');
        
        // 통계 요소들
        this.totalMessages = document.getElementById('totalMessages');
        this.totalCost = document.getElementById('totalCost');
        this.sessionCount = document.getElementById('sessionCount');
        
        // 설정 요소들
        this.llmProvider = document.getElementById('llmProvider');
        this.temperature = document.getElementById('temperature');
        this.tempValue = document.getElementById('tempValue');
        
        // 이미지 프롬프트
        this.imagePromptSection = document.getElementById('imagePromptSection');
        this.imagePromptContent = document.getElementById('imagePromptContent');
        this.toggleImagePrompt = document.getElementById('toggleImagePrompt');
        
        // 이미지 생성 토글
        this.imageGenerationToggle = document.getElementById('imageGenerationToggle');
        
        // 모달 및 오버레이
        this.loadingOverlay = document.getElementById('loadingOverlay');
        this.loadingText = document.getElementById('loadingText');
        this.errorModal = document.getElementById('errorModal');
        this.errorMessage = document.getElementById('errorMessage');
        this.modalClose = document.getElementById('modalClose');
        
        // 버튼들
        this.newSessionBtn = document.getElementById('newSessionBtn');
        this.clearChatBtn = document.getElementById('clearChatBtn');
    }
    
    /**
     * 이벤트 바인딩
     */
    bindEvents() {
        // 메시지 전송
        this.sendBtn.addEventListener('click', () => this.sendMessage());
        this.messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });
        
        // 입력창 자동 크기 조절
        this.messageInput.addEventListener('input', () => {
            this.autoResizeTextarea();
        });
        
        // 설정 변경
        this.llmProvider.addEventListener('change', (e) => {
            this.settings.provider = e.target.value;
            this.saveSettings();
        });
        
        this.temperature.addEventListener('input', (e) => {
            this.settings.temperature = parseFloat(e.target.value);
            this.tempValue.textContent = e.target.value;
            this.saveSettings();
        });
        
        // 버튼 이벤트
        this.newSessionBtn.addEventListener('click', () => this.newSession());
        this.clearChatBtn.addEventListener('click', () => this.clearChat());
        
        // 이미지 프롬프트 토글
        this.toggleImagePrompt.addEventListener('click', () => this.toggleImagePromptVisibility());
        
        // 이미지 생성 토글
        this.imageGenerationToggle.addEventListener('change', (e) => {
            this.updateImageGenerationToggle();
        });
        
        // 모달 닫기
        this.modalClose.addEventListener('click', () => this.hideErrorModal());
        this.errorModal.addEventListener('click', (e) => {
            if (e.target === this.errorModal) this.hideErrorModal();
        });
        
        // 설정 로드
        this.loadSettings();
    }
    
    /**
     * 페르소나 목록 로드
     */
    async loadPersonas() {
        try {
            this.showPersonaLoading();
            
            const response = await fetch(`${this.apiBase}/personas`);
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            const personas = await response.json();
            this.displayPersonas(personas);
            
        } catch (error) {
            console.error('페르소나 로드 실패:', error);
            this.showPersonaError();
        }
    }
    
    /**
     * 페르소나 목록 표시
     */
    displayPersonas(personas) {
        this.personaList.innerHTML = '';
        
        if (!personas || personas.length === 0) {
            this.personaList.innerHTML = `
                <div class="persona-card loading">
                    <i class="fas fa-exclamation-triangle"></i> 사용 가능한 페르소나가 없습니다.
                </div>
            `;
            return;
        }
        
        personas.forEach(persona => {
            const personaCard = this.createPersonaCard(persona);
            this.personaList.appendChild(personaCard);
        });
    }
    
    /**
     * 페르소나 카드 생성
     */
    createPersonaCard(persona) {
        const card = document.createElement('div');
        card.className = 'persona-card';
        card.dataset.personaId = persona.id;
        
        // 특성 태그 생성
        const traits = persona.personality?.traits?.positive?.slice(0, 3) || [];
        const traitTags = traits.map(trait => 
            `<span class="trait-tag">${trait.trait || trait}</span>`
        ).join('');
        
        card.innerHTML = `
            <div class="persona-name">${persona.name}</div>
            <div class="persona-details">${persona.age}세 • ${persona.occupation}</div>
            <div class="persona-traits">${traitTags}</div>
        `;
        
        card.addEventListener('click', () => this.selectPersona(persona));
        
        return card;
    }
    
    /**
     * 페르소나 선택
     */
    async selectPersona(persona) {
        try {
            // 이전 선택 해제
            document.querySelectorAll('.persona-card').forEach(card => {
                card.classList.remove('active');
            });
            
            // 새 선택 활성화
            const selectedCard = document.querySelector(`[data-persona-id="${persona.id}"]`);
            if (selectedCard) {
                selectedCard.classList.add('active');
            }
            
            this.selectedPersona = persona;
            this.updateSelectedPersonaDisplay();
            this.enableChat();
            
            // 기존 세션 찾기 또는 새 세션 생성
            await this.resumeOrCreateSession(persona.id);
            
        } catch (error) {
            console.error('페르소나 선택 실패:', error);
            this.showError('페르소나 선택에 실패했습니다.');
        }
    }
    
    /**
     * 선택된 페르소나 표시 업데이트
     */
    updateSelectedPersonaDisplay() {
        if (!this.selectedPersona) {
            this.selectedPersonaElement.innerHTML = `
                <div class="persona-avatar">
                    <i class="fas fa-user"></i>
                </div>
                <div class="persona-info">
                    <div class="persona-name">페르소나를 선택해주세요</div>
                    <div class="persona-status">오프라인</div>
                </div>
            `;
            return;
        }
        
        // 아바타 이니셜 생성
        const initial = this.selectedPersona.name.charAt(0);
        
        this.selectedPersonaElement.innerHTML = `
            <div class="persona-avatar">
                ${initial}
            </div>
            <div class="persona-info">
                <div class="persona-name">${this.selectedPersona.name}</div>
                <div class="persona-status online">온라인</div>
            </div>
        `;
    }
    
    /**
     * 채팅 활성화
     */
    enableChat() {
        this.messageInput.disabled = false;
        this.sendBtn.disabled = false;
        this.imageGenerationToggle.disabled = false;
        this.inputStatus.textContent = '메시지를 입력하세요...';
        this.messageInput.focus();
    }
    
    /**
     * 채팅 비활성화
     */
    disableChat() {
        this.messageInput.disabled = true;
        this.sendBtn.disabled = true;
        this.imageGenerationToggle.disabled = true;
        this.inputStatus.textContent = '페르소나를 선택하면 대화를 시작할 수 있습니다.';
    }
    
    /**
     * 로딩 중 채팅 비활성화
     */
    disableChatDuringLoading() {
        this.messageInput.disabled = true;
        this.sendBtn.disabled = true;
        this.imageGenerationToggle.disabled = true;
    }
    
    /**
     * 로딩 후 채팅 활성화
     */
    enableChatAfterLoading() {
        if (this.selectedPersona) {
            this.messageInput.disabled = false;
            this.sendBtn.disabled = false;
            this.imageGenerationToggle.disabled = false;
            this.messageInput.focus();
        }
    }
    
    /**
     * 기존 세션 재개 또는 새 세션 생성
     */
    async resumeOrCreateSession(personaId) {
        try {
            // 페르소나별 세션 ID 키
            const sessionKey = `personachat_session_${personaId}`;
            const existingSessionId = localStorage.getItem(sessionKey);
            
            if (existingSessionId) {
                // 기존 세션 재개
                console.log(`기존 세션 재개: ${existingSessionId}`);
                this.currentSessionId = existingSessionId;
                
                // 기존 대화 로드 (실제로는 서버에서 대화 히스토리를 가져와야 하지만 
                // 지금은 단순히 세션 ID만 재사용)
                this.clearMessages();
                this.addWelcomeMessage();
                this.updateStats();
            } else {
                // 새 세션 생성
                console.log('새 세션 생성');
                this.currentSessionId = this.generateSessionId();
                localStorage.setItem(sessionKey, this.currentSessionId);
                
                this.clearMessages();
                this.addWelcomeMessage();
                this.updateStats();
            }
            
        } catch (error) {
            console.error('세션 초기화 실패:', error);
            this.showError('세션을 초기화할 수 없습니다.');
        }
    }

    /**
     * 새 세션 시작 (명시적으로 새 세션이 필요할 때)
     */
    async newSession() {
        if (!this.selectedPersona) {
            this.showError('먼저 페르소나를 선택해주세요.');
            return;
        }
        
        try {
            // 기존 세션 ID 삭제하고 새로 생성
            const sessionKey = `personachat_session_${this.selectedPersona.id}`;
            localStorage.removeItem(sessionKey);
            
            this.currentSessionId = this.generateSessionId();
            localStorage.setItem(sessionKey, this.currentSessionId);
            
            this.clearMessages();
            this.addWelcomeMessage();
            this.updateStats();
            
        } catch (error) {
            console.error('새 세션 시작 실패:', error);
            this.showError('새 세션을 시작할 수 없습니다.');
        }
    }
    
    /**
     * 메시지 전송
     */
    async sendMessage() {
        const message = this.messageInput.value.trim();
        if (!message || this.isLoading || !this.selectedPersona) {
            return;
        }
        
        try {
            this.isLoading = true;
            this.disableChatDuringLoading();
            
            // 사용자 메시지 표시
            this.addMessage('user', message);
            this.messageInput.value = '';
            this.autoResizeTextarea();
            
            // 이미지 생성 여부에 따른 로딩 메시지
            const isImageGenerationEnabled = this.imageGenerationToggle.checked;
            const loadingText = isImageGenerationEnabled ? 
                '응답과 이미지를 생성하고 있어요...' : 
                '응답을 생성하고 있어요...';
            
            // AI 로딩 메시지 표시 (나중에 교체될 임시 메시지)
            const loadingMessageElement = this.addLoadingMessage(loadingText, isImageGenerationEnabled);
            
            // API 호출
            const response = await this.callChatAPI(message);
            
            // 로딩 메시지 제거
            this.removeLoadingMessage(loadingMessageElement);
            
            if (response.success) {
                // AI 응답 표시
                const messageMetadata = {
                    cost: response.data.total_cost,
                    emotion: response.data.ai_emotion
                };
                
                // 이미지가 있으면 추가
                if (response.data.image_file_path || response.data.image_url) {
                    messageMetadata.image = {
                        file_path: response.data.image_file_path,
                        url: response.data.image_url,
                        provider: response.data.image_provider
                    };
                }
                
                this.addMessage('assistant', response.data.ai_response, messageMetadata);
                
                // 이미지 프롬프트 표시
                if (response.data.image_prompt) {
                    this.showImagePrompt(response.data.image_prompt);
                }
                
                // 통계 업데이트
                this.updateStats();
                
            } else {
                this.addMessage('assistant', '죄송합니다. 응답을 생성하는 중 오류가 발생했습니다.', {
                    error: true
                });
                this.showError(response.error || '응답 생성에 실패했습니다.');
            }
            
        } catch (error) {
            console.error('메시지 전송 실패:', error);
            
            // 기존 로딩 메시지가 있다면 제거
            const existingLoading = this.chatMessages.querySelector('.loading-message');
            if (existingLoading) {
                this.removeLoadingMessage(existingLoading);
            }
            
            this.addMessage('assistant', '네트워크 오류가 발생했습니다. 잠시 후 다시 시도해주세요.', {
                error: true
            });
            this.showError('네트워크 연결을 확인해주세요.');
        } finally {
            this.isLoading = false;
            this.enableChatAfterLoading();
        }
    }
    
    /**
     * 채팅 API 호출
     */
    async callChatAPI(message) {
        const requestData = {
            user_id: this.getUserId(),
            session_id: this.currentSessionId,
            user_message: message,
            persona_id: this.selectedPersona.id,
            llm_provider: this.settings.provider,
            temperature: this.settings.temperature,
            image_generation_enabled: this.imageGenerationToggle.checked
        };
        
        const response = await fetch(`${this.apiBase}/chat/send`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData)
        });
        
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        
        return await response.json();
    }
    
    /**
     * 메시지 추가
     */
    addMessage(role, content, metadata = {}) {
        // 환영 메시지 제거
        const welcomeMessage = this.chatMessages.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.remove();
        }
        
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role}`;
        
        const avatar = role === 'user' ? 
            '<i class="fas fa-user"></i>' : 
            (this.selectedPersona?.name?.charAt(0) || '<i class="fas fa-robot"></i>');
        
        const timestamp = new Date().toLocaleTimeString('ko-KR', {
            hour: '2-digit',
            minute: '2-digit'
        });
        
        let metaInfo = '';
        if (metadata.cost) {
            metaInfo += `<span class="message-cost">$${metadata.cost.toFixed(6)}</span>`;
        }
        if (metadata.emotion) {
            metaInfo += `<span class="message-emotion">${metadata.emotion}</span>`;
        }
        
        let imageHTML = '';
        if (metadata.image) {
            imageHTML = this.createImageHTML(metadata.image);
        }
        
        messageDiv.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div class="message-content ${metadata.error ? 'error' : ''}">
                <div class="message-text">${this.formatMessage(content)}</div>
                ${imageHTML}
                <div class="message-meta">
                    <span class="message-time">${timestamp}</span>
                    ${metaInfo}
                </div>
            </div>
        `;
        
        this.chatMessages.appendChild(messageDiv);
        this.scrollToBottom();
    }
    
    /**
     * 환영 메시지 추가
     */
    addWelcomeMessage() {
        if (!this.selectedPersona) return;
        
        const welcomeDiv = document.createElement('div');
        welcomeDiv.className = 'message assistant welcome';
        
        const avatar = this.selectedPersona.name.charAt(0);
        const timestamp = new Date().toLocaleTimeString('ko-KR', {
            hour: '2-digit',
            minute: '2-digit'
        });
        
        welcomeDiv.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div class="message-content">
                <div class="message-text">
                    안녕하세요! 저는 ${this.selectedPersona.name}입니다. 
                    오늘 기분은 어떠세요? 편하게 대화해요! 😊
                </div>
                <div class="message-meta">
                    <span class="message-time">${timestamp}</span>
                </div>
            </div>
        `;
        
        this.chatMessages.appendChild(welcomeDiv);
        this.scrollToBottom();
    }
    
    /**
     * 메시지 포맷팅
     */
    formatMessage(message) {
        // 줄바꿈을 <br>로 변환
        return message.replace(/\n/g, '<br>');
    }
    
    /**
     * 로딩 메시지 추가
     */
    addLoadingMessage(text, hasImageGeneration = false) {
        // 환영 메시지 제거
        const welcomeMessage = this.chatMessages.querySelector('.welcome-message');
        if (welcomeMessage) {
            welcomeMessage.remove();
        }
        
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message assistant loading-message';
        
        const avatar = this.selectedPersona?.name?.charAt(0) || '<i class="fas fa-robot"></i>';
        const timestamp = new Date().toLocaleTimeString('ko-KR', {
            hour: '2-digit',
            minute: '2-digit'
        });
        
        // 이미지 생성 로딩 플레이스홀더
        const imageLoadingHTML = hasImageGeneration ? 
            '<div class="image-loading-placeholder"><i class="fas fa-image"></i> 이미지 생성 중...</div>' : '';
        
        messageDiv.innerHTML = `
            <div class="message-avatar">${avatar}</div>
            <div class="message-content loading">
                <div class="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
                <div class="loading-text">${text}</div>
                ${imageLoadingHTML}
                <div class="message-meta">
                    <span class="message-time">${timestamp}</span>
                </div>
            </div>
        `;
        
        this.chatMessages.appendChild(messageDiv);
        this.scrollToBottom();
        
        return messageDiv;
    }
    
    /**
     * 로딩 메시지 제거
     */
    removeLoadingMessage(messageElement) {
        if (messageElement && messageElement.parentNode) {
            messageElement.style.opacity = '0';
            messageElement.style.transform = 'translateY(-10px)';
            setTimeout(() => {
                if (messageElement.parentNode) {
                    messageElement.parentNode.removeChild(messageElement);
                }
            }, 300);
        }
    }
    
    /**
     * 메시지 지우기
     */
    clearMessages() {
        this.chatMessages.innerHTML = '';
    }
    
    /**
     * 대화 지우기
     */
    clearChat() {
        if (confirm('현재 대화를 모두 지우시겠습니까?')) {
            this.clearMessages();
            if (this.selectedPersona) {
                this.addWelcomeMessage();
            }
        }
    }
    
    /**
     * 이미지 프롬프트 표시
     */
    showImagePrompt(prompt) {
        this.imagePromptContent.textContent = prompt;
        this.imagePromptSection.style.display = 'block';
        
        // 자동으로 펼쳐서 보여주기
        this.toggleImagePrompt.innerHTML = '<i class="fas fa-eye-slash"></i>';
    }
    
    /**
     * 이미지 프롬프트 표시/숨김 토글
     */
    toggleImagePromptVisibility() {
        const content = this.imagePromptContent;
        const btn = this.toggleImagePrompt;
        
        if (content.style.display === 'none') {
            content.style.display = 'block';
            btn.innerHTML = '<i class="fas fa-eye-slash"></i>';
        } else {
            content.style.display = 'none';
            btn.innerHTML = '<i class="fas fa-eye"></i>';
        }
    }
    
    /**
     * 통계 업데이트
     */
    async updateStats() {
        try {
            const response = await fetch(`${this.apiBase}/stats/${this.getUserId()}`);
            if (response.ok) {
                const stats = await response.json();
                this.totalMessages.textContent = stats.total_messages || 0;
                this.totalCost.textContent = `$${(stats.total_cost || 0).toFixed(4)}`;
                this.sessionCount.textContent = stats.session_count || 0;
            }
        } catch (error) {
            console.error('통계 업데이트 실패:', error);
        }
    }
    
    /**
     * 로딩 표시 (레거시 - 필요시에만 사용)
     */
    showLoading(text = 'AI가 응답을 생성하는 중...') {
        this.loadingText.textContent = text;
        this.loadingOverlay.classList.add('show');
    }
    
    /**
     * 로딩 숨김 (레거시 - 필요시에만 사용)
     */
    hideLoading() {
        this.loadingOverlay.classList.remove('show');
    }
    
    /**
     * 페르소나 로딩 표시
     */
    showPersonaLoading() {
        this.personaList.innerHTML = `
            <div class="persona-card loading">
                <div class="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
                <span style="margin-left: 10px;">페르소나 로딩 중...</span>
            </div>
        `;
    }
    
    /**
     * 페르소나 오류 표시
     */
    showPersonaError() {
        this.personaList.innerHTML = `
            <div class="persona-card loading">
                <i class="fas fa-exclamation-triangle"></i> 페르소나 로드 실패
            </div>
        `;
    }
    
    /**
     * 오류 모달 표시
     */
    showError(message) {
        this.errorMessage.textContent = message;
        this.errorModal.classList.add('show');
    }
    
    /**
     * 오류 모달 숨김
     */
    hideErrorModal() {
        this.errorModal.classList.remove('show');
    }
    
    /**
     * 채팅 영역 하단으로 스크롤
     */
    scrollToBottom() {
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }
    
    /**
     * 텍스트 영역 자동 크기 조절
     */
    autoResizeTextarea() {
        this.messageInput.style.height = 'auto';
        this.messageInput.style.height = Math.min(this.messageInput.scrollHeight, 120) + 'px';
    }
    
    /**
     * 설정 저장
     */
    saveSettings() {
        localStorage.setItem('personachat_settings', JSON.stringify(this.settings));
    }
    
    /**
     * 설정 로드
     */
    loadSettings() {
        const saved = localStorage.getItem('personachat_settings');
        if (saved) {
            this.settings = { ...this.settings, ...JSON.parse(saved) };
            this.llmProvider.value = this.settings.provider;
            this.temperature.value = this.settings.temperature;
            this.tempValue.textContent = this.settings.temperature;
        }
    }
    
    /**
     * 사용자 ID 생성/반환
     */
    getUserId() {
        let userId = localStorage.getItem('personachat_user_id');
        if (!userId) {
            userId = `user_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
            localStorage.setItem('personachat_user_id', userId);
        }
        return userId;
    }
    
    /**
     * 세션 ID 생성
     */
    generateSessionId() {
        return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    }
    
    /**
     * 이미지 HTML 생성
     */
    createImageHTML(imageData) {
        if (!imageData) return '';
        
        // 이미지 URL 생성 (로컬 파일 또는 외부 URL)
        let imageUrl = '';
        if (imageData.file_path) {
            // 로컬 파일 경로를 FastAPI 엔드포인트 URL로 변환
            // ./generated_images/user123/session_001_1692123456789.jpg
            // -> /api/v1/generated_images/user123/session_001_1692123456789.jpg
            const pathParts = imageData.file_path.replace('./generated_images/', '').split('/');
            if (pathParts.length >= 2) {
                const userId = pathParts[0];
                const filename = pathParts[1];
                imageUrl = `${this.apiBase}/generated_images/${userId}/${filename}`;
            } else {
                console.warn('이미지 파일 경로 형식이 올바르지 않습니다:', imageData.file_path);
            }
        } else if (imageData.url) {
            // 외부 URL (OpenAI 등)
            imageUrl = imageData.url;
        }
        
        if (!imageUrl) return '';
        
        const providerIcon = imageData.provider === 'openai' ? 'fas fa-robot' : 'fas fa-image';
        
        return `
            <div class="message-image">
                <img src="${imageUrl}" alt="Generated Image" loading="lazy" 
                     onerror="this.parentElement.innerHTML='<div class=\\'image-error\\'>이미지를 로드할 수 없습니다</div>'">
                <div class="image-provider">
                    <i class="${providerIcon}"></i> ${imageData.provider}
                </div>
            </div>
        `;
    }
    
    /**
     * 이미지 생성 토글 업데이트
     */
    updateImageGenerationToggle() {
        const toggleContainer = document.querySelector('.image-generation-toggle');
        if (this.imageGenerationToggle.checked) {
            toggleContainer.classList.add('enabled');
        } else {
            toggleContainer.classList.remove('enabled');
        }
    }
}

// DOM 로드 완료 후 앱 시작
document.addEventListener('DOMContentLoaded', () => {
    window.personaChatApp = new PersonaChatApp();
});

// 글로벌 오류 처리
window.addEventListener('error', (event) => {
    console.error('전역 오류:', event.error);
});

window.addEventListener('unhandledrejection', (event) => {
    console.error('처리되지 않은 Promise 거부:', event.reason);
});