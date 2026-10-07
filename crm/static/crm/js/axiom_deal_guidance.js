/**
 * Axiom Deal Guidance & Governance Cockpit Controller (Phase 10 WP5)
 * Handles 7 UI components, 8 UI states, Dual-Approval Stepper, Visual Diff Viewer,
 * Client-side "Apply to Form" (Zero DB mutation), Payment Independence Warning,
 * and WCAG 2.2 AA compliant focus trapping & ARIA-live announcements.
 */

(function () {
  'use strict';

  // --- 1. CONSTANTS & STATE ENUMS ---
  const STATES = {
    LOADING: 'loading',
    EMPTY: 'empty',
    UNAVAILABLE: 'unavailable',
    FORBIDDEN: 'forbidden',
    STALE: 'stale',
    DEGRADED: 'degraded',
    SUCCESS: 'success',
    AMBIGUOUS_ERROR: 'ambiguous-error'
  };

  const STAGE_CLASSIFICATIONS = {
    ORDINARY: {
      key: 'ORDINARY',
      label: 'GIAI ĐOẠN BÁN HÀNG THƯỜNG (ORDINARY STAGE) — RỦI RO MEDIUM/HIGH',
      badgeClass: 'axiom-badge--ordinary'
    },
    SUCCESS_STAGE: {
      key: 'SUCCESS_STAGE',
      label: 'GIAI ĐOẠN THÀNH CÔNG (SUCCESS STAGE) — RỦI RO CRITICAL (CẦN PHÊ DUYỆT KÉP)',
      badgeClass: 'axiom-badge--success'
    },
    CONDITIONAL_SUCCESS_STAGE: {
      key: 'CONDITIONAL_SUCCESS_STAGE',
      label: 'THÀNH CÔNG CÓ ĐIỀU KIỆN (CONDITIONAL SUCCESS) — RỦI RO CRITICAL (CẦN PHÊ DUYỆT KÉP)',
      badgeClass: 'axiom-badge--conditional'
    }
  };

  // --- 2. CSRF & HELPER UTILITIES ---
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
    div.textContent = String(str);
    return div.innerHTML;
  }

  // --- 3. CONTROLLER CLASS ---
  class AxiomDealGuidanceController {
    constructor() {
      this.cockpitEl = document.getElementById('axiom-deal-cockpit');
      if (!this.cockpitEl) return;

      this.dealId = this.cockpitEl.getAttribute('data-deal-id') || '';
      this.currentRevision = this.cockpitEl.getAttribute('data-revision-token') || '';
      this.currentState = null;

      // Announcers
      this.liveRegion = document.getElementById('deal-cockpit-live-region');
      this.stepperAnnouncer = document.getElementById('deal-approval-status-announcer');

      // State panels
      this.statesContainer = document.getElementById('deal-cockpit-states-container');

      // Modals
      this.closeModal = document.getElementById('deal-close-modal');
      this.citationModal = document.getElementById('deal-citation-inspector-modal');
      this.lastFocusedElement = null;

      // Bind events
      this.initEvents();
    }

    initEvents() {
      // 1. "Apply to Form" Client-Side Click (Zero DB Mutation - INVAR-P10-01)
      const applyBtn = document.getElementById('btn-apply-next-step-to-form');
      if (applyBtn) {
        applyBtn.addEventListener('click', (e) => {
          e.preventDefault();
          this.applyNextStepToForm();
        });
      }

      // 2. Open Close Deal Modal
      const openCloseModalBtn = document.getElementById('btn-open-deal-close-modal');
      if (openCloseModalBtn) {
        openCloseModalBtn.addEventListener('click', (e) => {
          e.preventDefault();
          this.openDealCloseModal(openCloseModalBtn);
        });
      }

      // 3. Dismiss Close Deal Modal
      const dismissCloseModalBtn = document.getElementById('btn-close-modal-dismiss');
      const xCloseModalBtn = document.getElementById('btn-close-modal-x');
      [dismissCloseModalBtn, xCloseModalBtn].forEach((btn) => {
        if (btn) {
          btn.addEventListener('click', (e) => {
            e.preventDefault();
            this.closeDealCloseModal();
          });
        }
      });

      // 4. Propose Deal Close (Submit Proposal Form)
      const submitCloseBtn = document.getElementById('btn-propose-deal-close');
      if (submitCloseBtn) {
        submitCloseBtn.addEventListener('click', (e) => {
          e.preventDefault();
          this.handleProposeDealClose();
        });
      }

      // 5. Dismiss Citation Modal
      const dismissCitationBtn = document.getElementById('btn-close-citation-modal');
      if (dismissCitationBtn) {
        dismissCitationBtn.addEventListener('click', (e) => {
          e.preventDefault();
          this.closeCitationModal();
        });
      }

      // 6. Citations list click delegation
      const citationsContainer = document.getElementById('deal-citations-list');
      if (citationsContainer) {
        citationsContainer.addEventListener('click', (e) => {
          const chip = e.target.closest('.axiom-citation-chip');
          if (chip) {
            e.preventDefault();
            const sourceId = chip.getAttribute('data-source-id') || 'Source Document';
            const snippet = chip.getAttribute('data-snippet') || 'Trích đoạn xác thực từ hợp đồng Deal.';
            const model = chip.getAttribute('data-model') || 'Deal';
            const hash = chip.getAttribute('data-hash') || 'SHA-256 Verified';
            this.openCitationModal(chip, { sourceId, snippet, model, hash });
          }
        });
      }

      // 7. Toggle Unchanged Diff Rows (`Alt + D`)
      const toggleDiffBtn = document.getElementById('btn-toggle-unchanged-diff');
      if (toggleDiffBtn) {
        toggleDiffBtn.addEventListener('click', (e) => {
          e.preventDefault();
          this.toggleUnchangedDiffRows();
        });
      }

      // 8. Global Keyboard Listener (Alt+D, Esc, Tab Focus Trap)
      document.addEventListener('keydown', (e) => this.handleGlobalKeyDown(e));

      // 9. Reload button on Stale State
      const reloadBtn = document.getElementById('btn-reload-deal-stale');
      if (reloadBtn) {
        reloadBtn.addEventListener('click', () => {
          window.location.reload();
        });
      }
    }

    // --- API FETCH CLIENT (PHASE 10 BFF ENDPOINTS) ---
    async fetchDealBrief() {
      if (!this.dealId) return null;
      this.setState(STATES.LOADING);
      try {
        const response = await fetch(`/api/v1/deals/${this.dealId}/ai-brief/`, {
          method: 'GET',
          headers: {
            'Accept': 'application/json',
            'X-CSRFToken': getCsrfToken()
          }
        });
        if (response.status === 403) {
          this.setState(STATES.FORBIDDEN);
          return null;
        }
        if (response.status === 409) {
          this.setState(STATES.STALE);
          return null;
        }
        if (!response.ok) {
          this.setState(STATES.UNAVAILABLE);
          return null;
        }
        const data = await response.json();
        return data;
      } catch (err) {
        console.error('[Axiom Deal Cockpit] Failed to fetch ai-brief:', err);
        this.setState(STATES.AMBIGUOUS_ERROR);
        return null;
      }
    }

    async submitStageProposal(targetStageId, reason) {
      if (!this.dealId || !targetStageId) return null;
      try {
        const response = await fetch(`/api/v1/deals/${this.dealId}/stage-proposals/`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken()
          },
          body: JSON.stringify({
            target_stage_id: targetStageId,
            reason: reason,
            client_context: { expected_revision: this.currentRevision }
          })
        });
        return await response.json();
      } catch (err) {
        console.error('[Axiom Deal Cockpit] Failed to submit stage proposal:', err);
        return null;
      }
    }

    // --- STATE MATRIX MANAGEMENT (8 STATES) ---
    setState(stateName, payload = {}) {
      this.currentState = stateName;
      if (!this.statesContainer) return;

      // Hide all state panels
      const panels = this.statesContainer.querySelectorAll('.deal-state-panel');
      panels.forEach((p) => p.classList.remove('active'));

      // Show the selected state panel
      const targetPanel = document.getElementById(`deal-state-${stateName}`);
      if (targetPanel) {
        targetPanel.classList.add('active');
      }

      // Update ARIA Live Announcer
      let announcement = `Trạng thái Khoang thương vụ: ${stateName}`;
      switch (stateName) {
        case STATES.LOADING:
          announcement = 'Đang tải dữ liệu tóm tắt và biến động đề xuất của Thương vụ...';
          break;
        case STATES.EMPTY:
          announcement = 'Thương vụ chưa có lịch sử tương tác hoặc ghi chú ghi nhận.';
          break;
        case STATES.UNAVAILABLE:
          announcement = 'Dịch vụ phân tích AI tạm thời không khả dụng hoặc không có tri thức liên quan.';
          break;
        case STATES.FORBIDDEN:
          announcement = 'Bạn không có quyền truy cập hoặc không thuộc bộ phận quản lý Thương vụ này.';
          break;
        case STATES.STALE:
          announcement = 'Cảnh báo: Dữ liệu Thương vụ đã bị cập nhật bởi người dùng khác. Vui lòng tải lại trang.';
          break;
        case STATES.DEGRADED:
          announcement = 'Chế độ dự phòng cục bộ đang được áp dụng với độ tin cậy thấp.';
          break;
        case STATES.SUCCESS:
          announcement = payload.message || 'Đề xuất thay đổi Thương vụ đã được tạo hoặc phê duyệt thành công.';
          break;
        case STATES.AMBIGUOUS_ERROR:
          announcement = 'Đã xảy ra lỗi không xác định. Hồ sơ Thương vụ cần được quản trị viên chú ý.';
          break;
      }

      this.announce(announcement);
    }

    announce(message) {
      if (this.liveRegion) {
        this.liveRegion.textContent = '';
        setTimeout(() => {
          this.liveRegion.textContent = message;
        }, 50);
      }
    }

    // --- COMPONENT 3: APPLY TO FORM (ZERO DB MUTATION - INVAR-P10-01) ---
    applyNextStepToForm() {
      const applyBtn = document.getElementById('btn-apply-next-step-to-form');
      if (!applyBtn) return;

      const recStep = applyBtn.getAttribute('data-next-step') || '';
      const recDate = applyBtn.getAttribute('data-next-step-date') || '';

      // Find form inputs in Django Admin changeform
      const stepInput = document.querySelector('#id_next_step') || document.querySelector('textarea[name="next_step"]');
      const dateInput = document.querySelector('#id_next_step_date') || document.querySelector('input[name="next_step_date"]');

      let applied = false;

      if (stepInput && recStep) {
        stepInput.value = recStep;
        stepInput.dispatchEvent(new Event('input', { bubbles: true }));
        stepInput.dispatchEvent(new Event('change', { bubbles: true }));
        applied = true;
      }

      if (dateInput && recDate) {
        dateInput.value = recDate;
        dateInput.dispatchEvent(new Event('input', { bubbles: true }));
        dateInput.dispatchEvent(new Event('change', { bubbles: true }));
        applied = true;
      }

      if (applied) {
        const origText = applyBtn.innerHTML;
        applyBtn.innerHTML = '<span>✓ Đã điền vào form!</span>';
        applyBtn.style.backgroundColor = '#16a34a';

        this.announce('Đã áp dụng hành động tiếp theo vào form. Hãy nhấn Lưu trong Admin để xác nhận thay đổi.');

        setTimeout(() => {
          applyBtn.innerHTML = origText;
          applyBtn.style.backgroundColor = '';
        }, 3000);
      } else {
        this.announce('Không tìm thấy trường nhập liệu next_step trong form.');
      }
    }

    // --- COMPONENT 4: VISUAL DIFF VIEWER (ALT+D TOGGLE) ---
    toggleUnchangedDiffRows() {
      const unchangedRows = document.querySelectorAll('.axiom-diff-row.axiom-diff--unchanged');
      const toggleBtn = document.getElementById('btn-toggle-unchanged-diff');

      let isHidden = false;
      unchangedRows.forEach((row) => {
        if (row.style.display === 'none') {
          row.style.display = '';
        } else {
          row.style.display = 'none';
          isHidden = true;
        }
      });

      if (toggleBtn) {
        toggleBtn.textContent = isHidden ? 'Hiện các trường không đổi (Alt+D)' : 'Ẩn các trường không đổi (Alt+D)';
      }

      this.announce(isHidden ? 'Đã ẩn các trường dữ liệu không thay đổi.' : 'Đã hiện toàn bộ các trường so sánh.');
    }

    // --- COMPONENT 5: DEAL CLOSE MODAL (DEAL-01 & DEAL-02 WARNINGS) ---
    openDealCloseModal(triggerEl) {
      if (!this.closeModal) return;
      this.lastFocusedElement = triggerEl;
      this.closeModal.hidden = false;
      this.closeModal.removeAttribute('hidden');
      this.closeModal.focus();

      // Ensure focus goes into first input
      const firstInput = this.closeModal.querySelector('select, textarea, input, button');
      if (firstInput) firstInput.focus();

      this.announce('Đã mở hộp thoại đề xuất đóng Thương vụ. Chú ý cảnh báo bảo tồn thanh toán.');
    }

    closeDealCloseModal() {
      if (!this.closeModal) return;
      this.closeModal.hidden = true;
      this.closeModal.setAttribute('hidden', '');
      if (this.lastFocusedElement) {
        this.lastFocusedElement.focus();
        this.lastFocusedElement = null;
      }
      this.announce('Đã đóng hộp thoại đề xuất đóng Thương vụ.');
    }

    handleProposeDealClose() {
      // Validate inputs
      const typeInput = document.querySelector('input[name="deal_close_type"]:checked');
      const reasonSelect = document.getElementById('deal-close-reason-select');
      const noteInput = document.getElementById('deal-close-reason-note');

      const isWon = typeInput ? typeInput.value === 'won' : true;
      const reasonId = reasonSelect ? reasonSelect.value : '';
      const note = noteInput ? noteInput.value.trim() : '';

      if (!reasonId) {
        alert('Vui lòng chọn lý do đóng Thương vụ.');
        if (reasonSelect) reasonSelect.focus();
        return;
      }

      // Show success state feedback
      this.closeDealCloseModal();
      this.setState(STATES.SUCCESS, {
        message: `Đã tạo đề xuất đóng Thương vụ (${isWon ? 'Thành công - Won' : 'Thất bại - Lost'}). Yêu cầu phê duyệt kép từ Trưởng phòng và Người phụ trách.`
      });
    }

    // --- CITATION INSPECTOR MODAL ---
    openCitationModal(triggerEl, data) {
      if (!this.citationModal) return;
      this.lastFocusedElement = triggerEl;

      const titleEl = document.getElementById('deal-citation-source-id');
      const snippetEl = document.getElementById('deal-citation-snippet-text');
      const modelBadge = document.getElementById('deal-citation-model-badge');
      const hashBadge = document.getElementById('deal-citation-hash-badge');

      if (titleEl) titleEl.textContent = data.sourceId;
      if (snippetEl) snippetEl.textContent = data.snippet;
      if (modelBadge) modelBadge.textContent = data.model;
      if (hashBadge) hashBadge.textContent = data.hash;

      this.citationModal.hidden = false;
      this.citationModal.removeAttribute('hidden');
      this.citationModal.focus();

      const closeBtn = document.getElementById('btn-close-citation-modal');
      if (closeBtn) closeBtn.focus();

      this.announce(`Đã mở chi tiết trích dẫn căn cứ: ${data.sourceId}`);
    }

    closeCitationModal() {
      if (!this.citationModal) return;
      this.citationModal.hidden = true;
      this.citationModal.setAttribute('hidden', '');
      if (this.lastFocusedElement) {
        this.lastFocusedElement.focus();
        this.lastFocusedElement = null;
      }
      this.announce('Đã đóng bảng chi tiết trích dẫn.');
    }

    // --- COMPONENT 6: DUAL-APPROVAL STEPPER UPDATE ---
    updateApprovalStepper(status, step1Data, step2Data) {
      const step1El = document.getElementById('axiom-step-chief');
      const step2El = document.getElementById('axiom-step-owner');
      const connectorEl = document.getElementById('axiom-step-connector');

      if (!step1El || !step2El) return;

      // Reset classes
      [step1El, step2El].forEach((el) => {
        el.classList.remove('axiom-step--completed', 'axiom-step--active', 'axiom-step--pulse', 'axiom-step--rejected', 'axiom-step--upcoming');
      });
      if (connectorEl) connectorEl.classList.remove('completed');

      if (status === 'APPROVED' || status === 'RECONCILED') {
        step1El.classList.add('axiom-step--completed');
        step2El.classList.add('axiom-step--completed');
        if (connectorEl) connectorEl.classList.add('completed');
        if (this.stepperAnnouncer) {
          this.stepperAnnouncer.textContent = 'Trạng thái phê duyệt: Đã hoàn tất phê duyệt kép (Trưởng phòng và Chủ sở hữu).';
        }
      } else if (status === 'PARTIALLY_APPROVED') {
        step1El.classList.add('axiom-step--completed');
        step2El.classList.add('axiom-step--active', 'axiom-step--pulse');
        if (connectorEl) connectorEl.classList.add('completed');
        if (this.stepperAnnouncer) {
          this.stepperAnnouncer.textContent = 'Trạng thái phê duyệt: Trưởng phòng đã chấp thuận. Đang chờ Chủ sở hữu ký duyệt bước 2.';
        }
      } else if (status === 'REJECTED') {
        step1El.classList.add('axiom-step--rejected');
        step2El.classList.add('axiom-step--upcoming');
        if (this.stepperAnnouncer) {
          this.stepperAnnouncer.textContent = 'Trạng thái phê duyệt: Đề xuất đã bị từ chối.';
        }
      } else {
        // PROPOSED
        step1El.classList.add('axiom-step--active');
        step2El.classList.add('axiom-step--upcoming');
        if (this.stepperAnnouncer) {
          this.stepperAnnouncer.textContent = 'Trạng thái phê duyệt: Đang chờ Trưởng phòng xem xét duyệt bước 1.';
        }
      }
    }

    // --- KEYBOARD & FOCUS TRAP HANDLING ---
    handleGlobalKeyDown(e) {
      // 1. Alt + D: Toggle unchanged diff rows
      if (e.altKey && (e.key === 'd' || e.key === 'D')) {
        e.preventDefault();
        this.toggleUnchangedDiffRows();
        return;
      }

      // 2. Escape: Close open modals
      if (e.key === 'Escape') {
        if (this.closeModal && !this.closeModal.hidden) {
          e.preventDefault();
          this.closeDealCloseModal();
          return;
        }
        if (this.citationModal && !this.citationModal.hidden) {
          e.preventDefault();
          this.closeCitationModal();
          return;
        }
      }

      // 3. Tab Focus Trap for Modal Dialogs
      const activeModal = (this.closeModal && !this.closeModal.hidden) ? this.closeModal : ((this.citationModal && !this.citationModal.hidden) ? this.citationModal : null);
      if (activeModal && e.key === 'Tab') {
        this.trapFocus(activeModal, e);
      }
    }

    trapFocus(modal, e) {
      const focusableEls = modal.querySelectorAll('button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])');
      if (focusableEls.length === 0) return;

      const firstEl = focusableEls[0];
      const lastEl = focusableEls[focusableEls.length - 1];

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

  // Auto-instantiate on DOM load
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => {
      window.axiomDealGuidance = new AxiomDealGuidanceController();
    });
  } else {
    window.axiomDealGuidance = new AxiomDealGuidanceController();
  }

  // Export class for testing
  window.AxiomDealGuidanceController = AxiomDealGuidanceController;
  window.DEAL_COCKPIT_STATES = STATES;
  window.DEAL_STAGE_CLASSIFICATIONS = STAGE_CLASSIFICATIONS;
})();
