/**
 * Axiom Cited Sales Guidance & AI Copilot Controller
 * Phase 09 WP5: 8 UI States, CSRF Handling, Focus Trap, WAI-ARIA APG, Non-Color Uncertainty Cues
 */

(function () {
    'use strict';

    // --- 1. CONSTANTS & UI STATES ---
    const STATES = {
        IDLE: 'IDLE',
        LOADING: 'LOADING',
        GROUNDED_ANSWER: 'GROUNDED_ANSWER',
        NO_RELEVANT_KNOWLEDGE: 'NO_RELEVANT_KNOWLEDGE',
        HANDOFF_REQUIRED: 'HANDOFF_REQUIRED',
        STALE_CITATION_DETECTED: 'STALE_CITATION_DETECTED',
        ERROR: 'ERROR',
        UNAUTHORIZED: 'UNAUTHORIZED'
    };

    const UNCERTAINTY_TIERS = {
        VERIFIED: {
            className: 'tier-verified',
            label: 'ĐÃ XÁC THỰC (VERIFIED)',
            ariaLabel: 'Bằng chứng trích dẫn đầy đủ, độ bất định thấp nhất',
            iconSvg: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/></svg>'
        },
        LOW: {
            className: 'tier-low',
            label: 'ĐỘ BẤT ĐỊNH THẤP',
            ariaLabel: 'Độ tin cậy cao, có trích dẫn bảo chứng',
            iconSvg: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/></svg>'
        },
        MEDIUM: {
            className: 'tier-medium',
            label: 'ĐỘ BẤT ĐỊNH TRUNG BÌNH',
            ariaLabel: 'Kèm giả định nghiệp vụ, cần kiểm tra bổ sung',
            iconSvg: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
        },
        HIGH: {
            className: 'tier-high',
            label: 'ĐỘ BẤT ĐỊNH CAO',
            ariaLabel: 'Khuyến nghị xác nhận quản lý trước khi áp dụng',
            iconSvg: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>'
        },
        UNKNOWN: {
            className: 'tier-fail-closed',
            label: 'CHƯA ĐỦ BẰNG CHỨNG (FAIL-CLOSED)',
            ariaLabel: 'Không có bằng chứng bảo chứng, từ chối suy đoán',
            iconSvg: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>'
        }
    };

    // --- 2. CSRF & API HELPERS ---
    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    function getCsrfToken() {
        const inputToken = document.querySelector('input[name="csrfmiddlewaretoken"]');
        if (inputToken && inputToken.value) return inputToken.value;
        return getCookie('csrftoken') || '';
    }

    function escapeHtml(str) {
        if (!str) return '';
        const div = document.createElement('div');
        div.textContent = str;
        return div.innerHTML;
    }

    // --- 3. CONTROLLER CLASS ---
    class AxiomSalesGuidanceController {
        constructor() {
            this.drawer = document.getElementById('axiom-copilot-drawer');
            this.openTrigger = document.getElementById('axiom-open-copilot-trigger');
            this.closeBtn = document.getElementById('axiom-close-copilot-btn');
            this.contextEl = document.getElementById('axiom-copilot-context');
            this.chipsContainer = document.getElementById('axiom-copilot-chips');
            this.resultsContainer = document.getElementById('axiom-copilot-results');
            this.queryInput = document.getElementById('axiom-copilot-query-input');
            this.submitBtn = document.getElementById('axiom-copilot-submit-btn');
            this.recommendBtn = document.getElementById('axiom-copilot-recommend-btn');
            this.productFitCard = document.getElementById('axiom-copilot-product-fit-card');
            this.liveRegion = document.getElementById('axiom-copilot-live-region');
            this.uncertaintyBadge = document.getElementById('axiom-uncertainty-badge');
            
            // Citation Inspector Modal
            this.citationOverlay = document.getElementById('citation-inspector-drawer');
            this.citationCloseBtn = document.getElementById('citation-drawer-close-btn');

            this.currentState = STATES.IDLE;
            this.storedCitations = {};
            this.previouslyFocusedEl = null;

            this.init();
        }

        init() {
            if (!this.drawer) return;

            // Resolve Entity Context
            this.entityType = this.contextEl ? this.contextEl.getAttribute('data-entity-type') : null;
            const rawEntityId = this.contextEl ? this.contextEl.getAttribute('data-entity-id') : null;
            this.entityId = rawEntityId ? parseInt(rawEntityId, 10) : null;
            this.departmentId = this.contextEl ? this.contextEl.getAttribute('data-department-id') : null;

            // Bind Drawer Triggers
            if (this.openTrigger) {
                this.openTrigger.addEventListener('click', () => this.toggleDrawer());
            }

            const extraTriggers = document.querySelectorAll('.axiom-open-copilot-trigger-btn');
            extraTriggers.forEach(btn => btn.addEventListener('click', () => this.toggleDrawer()));

            if (this.closeBtn) {
                this.closeBtn.addEventListener('click', () => this.closeDrawer());
            }

            // Keyboard navigation & Focus trap
            document.addEventListener('keydown', (e) => this.handleGlobalKeyDown(e));

            // Query Input & Submit
            if (this.submitBtn) {
                this.submitBtn.addEventListener('click', () => this.handleQuerySubmit());
            }

            if (this.queryInput) {
                this.queryInput.addEventListener('keydown', (e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                        e.preventDefault();
                        this.handleQuerySubmit();
                    }
                });
            }

            // Recommendations Button
            if (this.recommendBtn) {
                this.recommendBtn.addEventListener('click', () => this.handleRecommendationsRequest());
            }

            // Suggestion Chips
            if (this.chipsContainer) {
                this.chipsContainer.addEventListener('click', (e) => {
                    const chip = e.target.closest('.copilot-chip-btn');
                    if (chip) {
                        const prompt = chip.getAttribute('data-prompt') || chip.textContent;
                        if (this.queryInput) {
                            this.queryInput.value = prompt;
                            this.handleQuerySubmit();
                        }
                    }
                });
            }

            // Citation Inspector Close
            if (this.citationCloseBtn) {
                this.citationCloseBtn.addEventListener('click', () => this.closeCitationInspector());
            }

            if (this.citationOverlay) {
                this.citationOverlay.addEventListener('click', (e) => {
                    if (e.target === this.citationOverlay) {
                        this.closeCitationInspector();
                    }
                });
            }

            // Initial State Render
            this.renderState(STATES.IDLE);
        }

        toggleDrawer() {
            if (this.drawer && this.drawer.classList.contains('open')) {
                this.closeDrawer();
            } else {
                this.openDrawer();
            }
        }

        openDrawer() {
            this.previouslyFocusedEl = document.activeElement;
            this.drawer.classList.add('open');
            this.drawer.setAttribute('aria-hidden', 'false');
            if (this.openTrigger) this.openTrigger.setAttribute('aria-expanded', 'true');

            // Focus on query input
            setTimeout(() => {
                if (this.queryInput) this.queryInput.focus();
            }, 100);

            // Fetch contextual details if available and currently idle
            if (this.currentState === STATES.IDLE && this.entityType && this.entityId) {
                this.fetchContext();
            }
        }

        closeDrawer() {
            this.drawer.classList.remove('open');
            this.drawer.setAttribute('aria-hidden', 'true');
            if (this.openTrigger) this.openTrigger.setAttribute('aria-expanded', 'false');

            if (this.previouslyFocusedEl && typeof this.previouslyFocusedEl.focus === 'function') {
                this.previouslyFocusedEl.focus();
            }
        }

        handleGlobalKeyDown(e) {
            if (e.key === 'Escape') {
                if (this.citationOverlay && !this.citationOverlay.hasAttribute('hidden')) {
                    e.preventDefault();
                    this.closeCitationInspector();
                    return;
                }
                if (this.drawer && this.drawer.classList.contains('open')) {
                    e.preventDefault();
                    this.closeDrawer();
                    return;
                }
            }

            // Focus Trap within Open Drawer
            if (this.drawer && this.drawer.classList.contains('open')) {
                const isCitationOpen = this.citationOverlay && !this.citationOverlay.hasAttribute('hidden');
                const container = isCitationOpen ? this.citationOverlay : this.drawer;

                if (e.key === 'Tab') {
                    const focusable = container.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])');
                    if (focusable.length === 0) return;
                    const firstEl = focusable[0];
                    const lastEl = focusable[focusable.length - 1];

                    if (e.shiftKey) {
                        if (document.activeElement === firstEl) {
                            e.preventDefault();
                            lastEl.focus();
                        }
                    } else {
                        if (document.activeElement === lastEl) {
                            e.preventDefault();
                            firstEl.focus();
                        }
                    }
                }
            }
        }

        announceLive(message) {
            if (this.liveRegion) {
                this.liveRegion.textContent = message;
            }
        }

        setUncertaintyBadge(tierKey) {
            if (!this.uncertaintyBadge) return;
            const tier = UNCERTAINTY_TIERS[tierKey] || UNCERTAINTY_TIERS.UNKNOWN;

            this.uncertaintyBadge.className = `uncertainty-badge ${tier.className}`;
            this.uncertaintyBadge.setAttribute('aria-label', tier.ariaLabel);
            this.uncertaintyBadge.innerHTML = `${tier.iconSvg} <span>${tier.label}</span>`;
        }

        renderState(state, payload = {}) {
            this.currentState = state;
            if (!this.resultsContainer) return;

            switch (state) {
                case STATES.IDLE:
                    this.setUncertaintyBadge('VERIFIED');
                    this.resultsContainer.innerHTML = `
                        <div class="copilot-state-card state-idle">
                            <div class="idle-icon">💡</div>
                            <strong>Hỏi đáp Trợ lý Tri thức</strong>
                            <p style="margin: 4px 0 0 0; font-size: 12px;">Nhập câu hỏi hoặc chọn gợi ý bên dưới để tra cứu chính sách, SLA, hoặc kiểm tra mức độ phù hợp sản phẩm.</p>
                        </div>
                    `;
                    break;

                case STATES.LOADING:
                    this.resultsContainer.innerHTML = `
                        <div class="copilot-state-card state-loading" role="status">
                            <div class="copilot-spinner" aria-hidden="true"></div>
                            <div>
                                <strong>Đang truy xuất & tái thẩm định...</strong>
                                <div style="font-size: 11px; opacity: 0.85;">Kiểm tra mã băm SHA-256 live hash đối chiếu bản sửa đổi...</div>
                            </div>
                        </div>
                    `;
                    this.announceLive('Đang xử lý câu hỏi tư vấn...');
                    break;

                case STATES.GROUNDED_ANSWER:
                    this.renderGroundedAnswer(payload);
                    break;

                case STATES.NO_RELEVANT_KNOWLEDGE:
                    this.setUncertaintyBadge('UNKNOWN');
                    this.resultsContainer.innerHTML = `
                        <div class="copilot-state-card state-no-knowledge" role="alert">
                            <h4>🛡️ Chưa Đủ Bằng Chứng (Fail-Closed)</h4>
                            <p>${escapeHtml(payload.message || 'Không tìm thấy tài liệu chính sách hoặc sản phẩm phù hợp đã được kiểm chứng. Theo tiêu chuẩn an toàn RAG, hệ thống từ chối suy đoán.')}</p>
                            <div style="margin-top: 8px; font-size: 11px;">Độ tin cậy: <strong>0.0 (Không suy đoán)</strong></div>
                        </div>
                    `;
                    this.announceLive('Không có dữ liệu kiểm chứng phù hợp. Trợ lý từ chối suy đoán.');
                    break;

                case STATES.HANDOFF_REQUIRED:
                    this.setUncertaintyBadge('HIGH');
                    this.resultsContainer.innerHTML = `
                        <div class="copilot-state-card state-handoff" role="alert">
                            <h4>⚠️ Yêu Cầu Chuyển Giao Giám Sát (Handoff)</h4>
                            <p>${escapeHtml(payload.message || 'Phát hiện mâu thuẫn chính sách hoặc yêu cầu vượt quá thẩm quyền tự động. Vui lòng chuyển giao hồ sơ cho Giám sát viên xem xét.')}</p>
                        </div>
                    `;
                    this.announceLive('Yêu cầu chuyển giao hồ sơ cho người giám sát.');
                    break;

                case STATES.STALE_CITATION_DETECTED:
                    this.setUncertaintyBadge('MEDIUM');
                    this.resultsContainer.innerHTML = `
                        <div class="copilot-state-card state-handoff" role="alert">
                            <h4>🔄 Phát Hiện Tài Liệu Đã Cập Nhật (Stale Revision)</h4>
                            <p>${escapeHtml(payload.message || 'Một số tài liệu trích dẫn đã có bản cập nhật mới trên hệ thống. Để đảm bảo an toàn, các trích dẫn lỗi thời đã được tự động loại trừ.')}</p>
                        </div>
                    `;
                    this.announceLive('Cảnh báo: Tài liệu trích dẫn đã thay đổi bản sửa đổi.');
                    break;

                case STATES.UNAUTHORIZED:
                    this.setUncertaintyBadge('UNKNOWN');
                    this.resultsContainer.innerHTML = `
                        <div class="copilot-state-card state-unauthorized" role="alert">
                            <strong>⛔ Không Có Quyền Truy Cập (403)</strong>
                            <p style="margin: 4px 0 0 0; font-size: 12px;">Bạn không có quyền xem thông tin của đối tượng này hoặc thuộc phòng ban khác (PERM-02).</p>
                        </div>
                    `;
                    this.announceLive('Không có quyền truy cập đối tượng.');
                    break;

                case STATES.ERROR:
                default:
                    this.setUncertaintyBadge('UNKNOWN');
                    this.resultsContainer.innerHTML = `
                        <div class="copilot-state-card state-error" role="alert">
                            <strong>Lỗi Xử Lý</strong>
                            <p style="margin: 4px 0 0 0; font-size: 12px;">${escapeHtml(payload.message || 'Đã xảy ra sự cố trong quá trình giao tiếp máy chủ.')}</p>
                        </div>
                    `;
                    this.announceLive('Lỗi giao tiếp máy chủ.');
                    break;
            }
        }

        renderGroundedAnswer(data) {
            const uncertaintyTier = data.uncertainty_tier || 'VERIFIED';
            this.setUncertaintyBadge(uncertaintyTier);

            // Store citations for inspector
            if (Array.isArray(data.citations)) {
                data.citations.forEach(c => {
                    this.storedCitations[c.citation_id] = c;
                });
            }

            let html = `
                <div class="copilot-state-card state-grounded-answer">
                    <div class="answer-markdown">${escapeHtml(data.answer_text)}</div>
            `;

            if (Array.isArray(data.citations) && data.citations.length > 0) {
                html += `
                    <div class="grounded-citations-list">
                        <div class="grounded-citations-title">Căn Cứ Trích Dẫn Đã Xác Minh (${data.citations.length})</div>
                        <div>
                `;
                data.citations.forEach(c => {
                    html += `
                        <button type="button" class="citation-chip-link" data-citation-id="${escapeHtml(c.citation_id)}" aria-label="Xem chi tiết trích dẫn ${escapeHtml(c.citation_id)}">
                            <span>📄</span>
                            <span>${escapeHtml(c.citation_id)}</span>
                        </button>
                    `;
                });
                html += `</div></div>`;
            }

            html += `</div>`;
            this.resultsContainer.innerHTML = html;

            // Bind Citation Chips
            const chips = this.resultsContainer.querySelectorAll('.citation-chip-link');
            chips.forEach(btn => {
                btn.addEventListener('click', (e) => {
                    const cid = btn.getAttribute('data-citation-id');
                    this.openCitationInspector(cid);
                });
            });

            // Render Product Fit Draft Card if included
            if (data.product_fit_recommendations) {
                this.renderProductFitCard(data.product_fit_recommendations);
            }

            this.announceLive('Đã nhận câu trả lời có trích dẫn nguồn.');
        }

        renderProductFitCard(draft) {
            if (!this.productFitCard) return;

            let html = `
                <div class="product-fit-header">
                    <h4 class="product-fit-title">Phù Hợp Sản Phẩm (Product Fit)</h4>
                    <span class="draft-pill-badge">DRAFT - CHỈ ĐỌC</span>
                </div>
            `;

            const items = draft.recommended_products || draft.products || [];
            if (items.length === 0) {
                html += `<div style="font-size: 12px; color: #64748b;">Chưa có sản phẩm phù hợp được đề xuất.</div>`;
            } else {
                items.forEach(prod => {
                    const score = prod.fit_score !== undefined ? `${Math.round(prod.fit_score * 100)}%` : 'N/A';
                    html += `
                        <div class="product-fit-item">
                            <div class="product-fit-item-title">
                                <span>${escapeHtml(prod.product_name || `Product #${prod.product_id}`)}</span>
                                <span class="product-fit-score">${score}</span>
                            </div>
                            <div class="product-fit-rationale">${escapeHtml(prod.rationale || '')}</div>
                        </div>
                    `;
                });
            }

            html += `
                <div class="product-fit-notice">
                    ⚠️ <strong>INVAR-P09-01 (Zero CRM Mutation):</strong> Đây là phân tích chỉ đọc phục vụ tham khảo. Hệ thống tuyệt đối không tự ý thêm hoặc chỉnh sửa sản phẩm trong Deal/Request.
                </div>
            `;

            this.productFitCard.innerHTML = html;
            this.productFitCard.style.display = 'block';
        }

        openCitationInspector(citationId) {
            const citation = this.storedCitations[citationId];
            if (!citation || !this.citationOverlay) return;

            const titleEl = document.getElementById('citation-source-id');
            if (titleEl) titleEl.textContent = citation.citation_id;

            const modelEl = document.getElementById('citation-model-badge');
            if (modelEl) modelEl.textContent = citation.source_model || 'N/A';

            const idEl = document.getElementById('citation-id-badge');
            if (idEl) idEl.textContent = `ID: #${citation.source_id || 'N/A'}`;

            const hashEl = document.getElementById('citation-hash-badge');
            if (hashEl) hashEl.textContent = `Revision: ${citation.source_revision ? citation.source_revision.substring(0, 10) + '...' : 'Verified'}`;

            const snippetEl = document.getElementById('citation-snippet-text');
            if (snippetEl) snippetEl.textContent = citation.safe_snippet || '(Không có trích đoạn)';

            this.citationOverlay.removeAttribute('hidden');
            if (this.citationCloseBtn) this.citationCloseBtn.focus();
        }

        closeCitationInspector() {
            if (!this.citationOverlay) return;
            this.citationOverlay.setAttribute('hidden', '');
            if (this.queryInput) this.queryInput.focus();
        }

        async fetchContext() {
            try {
                let url = '/api/v1/sales/guidance/context?';
                if (this.entityType === 'deal' && this.entityId) {
                    url += `deal_id=${this.entityId}`;
                } else if (this.entityType === 'request' && this.entityId) {
                    url += `request_id=${this.entityId}`;
                } else {
                    return;
                }

                const res = await fetch(url, {
                    headers: { 'Accept': 'application/json' }
                });
                if (res.ok) {
                    const json = await res.json();
                    if (json.data) {
                        const tagEl = document.getElementById('copilot-current-entity-label');
                        if (tagEl) {
                            tagEl.textContent = `${this.entityType.toUpperCase()} #${json.data.id}: ${json.data.title || ''}`;
                        }
                    }
                }
            } catch (err) {
                console.warn('Could not fetch sales guidance context', err);
            }
        }

        async handleQuerySubmit() {
            if (!this.queryInput) return;
            const query = this.queryInput.value.trim();
            if (!query) return;

            this.renderState(STATES.LOADING);
            if (this.submitBtn) this.submitBtn.disabled = true;

            const payload = {
                query: query,
                include_product_fit: true,
                min_similarity: 0.0
            };

            if (this.entityType === 'deal' && this.entityId) {
                payload.scope = 'deal';
                payload.deal_id = this.entityId;
            } else if (this.entityType === 'request' && this.entityId) {
                payload.scope = 'request';
                payload.request_id = this.entityId;
            } else {
                payload.scope = 'global';
            }

            try {
                const response = await fetch('/api/v1/sales/guidance/query', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCsrfToken()
                    },
                    body: JSON.stringify(payload)
                });

                const json = await response.json();

                if (response.status === 401) {
                    this.renderState(STATES.UNAUTHORIZED, { message: json.error?.message || 'Yêu cầu đăng nhập.' });
                    return;
                }
                if (response.status === 403) {
                    this.renderState(STATES.UNAUTHORIZED, { message: json.error?.message || 'Không có quyền truy cập.' });
                    return;
                }
                if (!response.ok) {
                    this.renderState(STATES.ERROR, { message: json.error?.message || `Lỗi máy chủ (${response.status})` });
                    return;
                }

                const resData = json.data;
                if (!resData) {
                    this.renderState(STATES.ERROR, { message: 'Dữ liệu phản hồi không hợp lệ.' });
                    return;
                }

                if (resData.status === 'NO_RELEVANT_KNOWLEDGE') {
                    this.renderState(STATES.NO_RELEVANT_KNOWLEDGE, { message: resData.answer_text });
                } else if (resData.status === 'HANDOFF_REQUIRED') {
                    this.renderState(STATES.HANDOFF_REQUIRED, { message: resData.answer_text });
                } else {
                    this.renderState(STATES.GROUNDED_ANSWER, resData);
                }

            } catch (err) {
                this.renderState(STATES.ERROR, { message: err.message || 'Lỗi mạng khi kết nối máy chủ.' });
            } finally {
                if (this.submitBtn) this.submitBtn.disabled = false;
            }
        }

        async handleRecommendationsRequest() {
            if (!this.entityType || !this.entityId) {
                alert('Tính năng đề xuất sản phẩm yêu cầu mở từ chi tiết Deal hoặc Request.');
                return;
            }

            if (this.recommendBtn) this.recommendBtn.disabled = true;
            this.announceLive('Đang phân tích độ phù hợp sản phẩm...');

            const payload = {};
            if (this.entityType === 'deal') payload.deal_id = this.entityId;
            if (this.entityType === 'request') payload.request_id = this.entityId;

            try {
                const response = await fetch('/api/v1/sales/guidance/recommendations', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': getCsrfToken()
                    },
                    body: JSON.stringify(payload)
                });

                const json = await response.json();
                if (response.ok && json.data) {
                    this.renderProductFitCard(json.data);
                    this.announceLive('Đã tải dự thảo phân tích phù hợp sản phẩm.');
                } else {
                    alert(json.error?.message || 'Không thể tạo đề xuất sản phẩm.');
                }
            } catch (err) {
                alert('Lỗi kết nối khi lấy đề xuất sản phẩm.');
            } finally {
                if (this.recommendBtn) this.recommendBtn.disabled = false;
            }
        }
    }

    // Auto-initialize when document is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => new AxiomSalesGuidanceController());
    } else {
        new AxiomSalesGuidanceController();
    }
})();

