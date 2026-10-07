/* ==========================================================================
   Axiom CRM — AI Agent & Human Interaction Controller
   Handles:
   - AI Proposal & Approval Cockpit (HITL Modal & Approve/Reject actions)
   - Contextual AI Copilot Drawer (Tabs, Smart Reply generator, Copy)
   - Human Handoff & Safety Banner (AI Active vs Human Takeover toggle)
   ========================================================================== */

document.addEventListener('DOMContentLoaded', function () {
    let pendingCount = 3;

    // --- 1. AI PROPOSAL MODAL CONTROLLER ---
    const proposalModal = document.getElementById('ai-proposals-modal');
    const closeProposalBtn = document.getElementById('axiom-close-proposals-modal');
    const openProposalBtns = document.querySelectorAll('.axiom-open-proposals-btn');

    function openProposalModal() {
        if (proposalModal) {
            proposalModal.style.display = 'flex';
            document.body.style.overflow = 'hidden';
        }
    }

    function closeProposalModal() {
        if (proposalModal) {
            proposalModal.style.display = 'none';
            document.body.style.overflow = '';
        }
    }

    openProposalBtns.forEach(btn => {
        btn.addEventListener('click', function (e) {
            const href = btn.getAttribute('href');
            if (proposalModal && href === '#ai-proposals-cockpit') {
                e.preventDefault();
                openProposalModal();
            }
        });
    });

    if (closeProposalBtn) {
        closeProposalBtn.addEventListener('click', closeProposalModal);
    }

    if (proposalModal) {
        proposalModal.addEventListener('click', function (e) {
            if (e.target === proposalModal) {
                closeProposalModal();
            }
        });
    }

    // Modal Tabs filtering
    const tabBtns = document.querySelectorAll('.axiom-modal-tabs .axiom-tab-btn');
    const proposalCards = document.querySelectorAll('.axiom-proposal-card');

    tabBtns.forEach(btn => {
        btn.addEventListener('click', function () {
            tabBtns.forEach(b => b.classList.remove('active'));
            this.classList.add('active');

            const filter = this.getAttribute('data-filter');
            proposalCards.forEach(card => {
                if (filter === 'all' || card.getAttribute('data-category') === filter) {
                    card.style.display = 'block';
                } else {
                    card.style.display = 'none';
                }
            });
        });
    });

    // Update all counter badges in the UI
    function updateCounters(newCount) {
        pendingCount = newCount;
        const bannerCounter = document.getElementById('pending-proposals-count');
        if (bannerCounter) bannerCounter.textContent = pendingCount;

        const tabAllCounter = document.getElementById('tab-all-count');
        if (tabAllCounter) tabAllCounter.textContent = pendingCount;

        const sidebarCounters = document.querySelectorAll('.axiom-badge-counter');
        sidebarCounters.forEach(el => el.textContent = pendingCount);

        const floatingCounters = document.querySelectorAll('.floating-badge');
        floatingCounters.forEach(el => el.textContent = pendingCount);

        const bannerBtnText = document.querySelector('.axiom-open-proposals-btn span');
        if (bannerBtnText) bannerBtnText.textContent = `Xem hàng đợi duyệt (${pendingCount})`;

        if (pendingCount === 0) {
            const listContainer = document.getElementById('axiom-proposals-list');
            const emptyContainer = document.getElementById('axiom-proposals-empty');
            if (listContainer) listContainer.style.display = 'none';
            if (emptyContainer) emptyContainer.style.display = 'block';
            sidebarCounters.forEach(el => el.style.display = 'none');
            floatingCounters.forEach(el => el.style.display = 'none');
        }
    }

    // Approve / Reject Actions
    document.querySelectorAll('.btn-approve-proposal').forEach(btn => {
        btn.addEventListener('click', function () {
            const id = this.getAttribute('data-id');
            const card = document.getElementById(`prop-card-${id}`);
            if (card) {
                card.classList.add('approved');
                card.innerHTML = `
                    <div class="proposal-action-feedback approved-feedback">
                        <i class="material-icons">check_circle</i>
                        <div>
                            <h4>Đã chấp thuận đề xuất & ghi sổ thành công (Execution Ledger)</h4>
                            <p>Thao tác đã được chuyển tới domain service và lưu vết kiểm toán bất biến.</p>
                        </div>
                    </div>
                `;
                setTimeout(() => {
                    card.style.display = 'none';
                    updateCounters(Math.max(0, pendingCount - 1));
                }, 1200);
            }
        });
    });

    document.querySelectorAll('.btn-reject-proposal').forEach(btn => {
        btn.addEventListener('click', function () {
            const id = this.getAttribute('data-id');
            const card = document.getElementById(`prop-card-${id}`);
            if (card) {
                card.classList.add('rejected');
                card.innerHTML = `
                    <div class="proposal-action-feedback rejected-feedback">
                        <i class="material-icons">cancel</i>
                        <div>
                            <h4>Đã từ chối đề xuất</h4>
                            <p>Không có dữ liệu CRM nào bị thay đổi. Lý do từ chối đã được lưu vào nhật ký huấn luyện.</p>
                        </div>
                    </div>
                `;
                setTimeout(() => {
                    card.style.display = 'none';
                    updateCounters(Math.max(0, pendingCount - 1));
                }, 1200);
            }
        });
    });

    // --- 2. HUMAN HANDOFF TOGGLE CONTROLLER ---
    const takeoverBtn = document.getElementById('axiom-toggle-takeover-btn');
    const handoffBanner = document.getElementById('axiom-handoff-banner');
    const statusText = document.getElementById('handoff-status-text');
    const takeoverText = document.getElementById('takeover-btn-text');

    if (takeoverBtn && handoffBanner && statusText) {
        takeoverBtn.addEventListener('click', function () {
            const isHuman = handoffBanner.getAttribute('data-status') === 'human_takeover';

            if (isHuman) {
                // Switch back to AI Active
                handoffBanner.setAttribute('data-status', 'ai_active');
                statusText.textContent = 'AI đang hỗ trợ tự động (HITL Gated)';
                statusText.className = 'status-badge status-ai-active';
                takeoverText.textContent = 'Nhân sự tiếp quản';
                takeoverBtn.classList.remove('axiom-btn-coral');
                takeoverBtn.classList.add('axiom-btn-subtle');
            } else {
                // Switch to Human Takeover
                handoffBanner.setAttribute('data-status', 'human_takeover');
                statusText.textContent = 'Nhân sự đã tiếp quản (AI tạm ngưng gửi thông điệp)';
                statusText.className = 'status-badge status-human-control';
                takeoverText.textContent = 'Bật lại AI tự động';
                takeoverBtn.classList.remove('axiom-btn-subtle');
                takeoverBtn.classList.add('axiom-btn-coral');
            }
        });
    }

    // --- 3. CONTEXTUAL AI COPILOT DRAWER CONTROLLER ---
    const copilotDrawer = document.getElementById('axiom-copilot-drawer');
    const openCopilotTrigger = document.getElementById('axiom-open-copilot-trigger');
    const openCopilotBtns = document.querySelectorAll('.axiom-open-copilot-trigger-btn');
    const closeCopilotBtn = document.getElementById('axiom-close-copilot-btn');

    function toggleCopilot() {
        if (document.getElementById('axiom-copilot-context')) {
            return; // Managed exclusively by AxiomSalesGuidanceController
        }
        if (copilotDrawer) {
            copilotDrawer.classList.toggle('open');
        }
    }

    if (openCopilotTrigger) {
        openCopilotTrigger.addEventListener('click', toggleCopilot);
    }

    openCopilotBtns.forEach(btn => {
        btn.addEventListener('click', toggleCopilot);
    });

    if (closeCopilotBtn) {
        closeCopilotBtn.addEventListener('click', function () {
            if (copilotDrawer) copilotDrawer.classList.remove('open');
        });
    }

    // Copilot Tabs
    const copilotTabBtns = document.querySelectorAll('.copilot-drawer-tabs .copilot-tab-btn');
    const copilotPanes = document.querySelectorAll('.copilot-tab-pane');

    copilotTabBtns.forEach(btn => {
        btn.addEventListener('click', function () {
            copilotTabBtns.forEach(b => b.classList.remove('active'));
            copilotPanes.forEach(p => p.classList.remove('active'));

            this.classList.add('active');
            const target = this.getAttribute('data-tab');
            const pane = document.getElementById(`pane-${target}`);
            if (pane) pane.classList.add('active');
        });
    });

    // Smart Reply Tone Switcher
    const toneButtons = document.querySelectorAll('.tone-btn');
    const replyBody = document.getElementById('copilot-reply-text');

    const replyTones = {
        formal: `Kính gửi Anh/Chị,\n\nCảm ơn Anh/Chị và Quý đối tác đã dành thời gian trao đổi về nhu cầu tích hợp hệ thống CRM với giải pháp ERP hiện tại.\n\nTheo yêu cầu từ phía kỹ thuật về bảo mật dữ liệu và kiến trúc phân quyền, chúng tôi đã chuẩn bị sẵn tài liệu kiến trúc mẫu và kịch bản demo trực tiếp luồng đồng bộ API.\n\nChúng tôi xin phép đề xuất một buổi làm việc kỹ thuật 30 phút vào thứ Năm tuần này (14:00 - 14:30) để cùng chuyên gia giải pháp trao đổi chi tiết. Anh/Chị xem lịch có phù hợp không ạ?\n\nTrân trọng,\nĐội ngũ Tư vấn Giải pháp Axiom CRM`,
        friendly: `Chào Anh An và team Quý đối tác,\n\nEm đã nhận được phản hồi của bên mình về giải pháp CRM kết nối ERP rồi ạ! Bên em rất hào hứng được đồng hành cùng dự án này.\n\nTeam kỹ thuật bên em đã phác thảo xong tài liệu kiến trúc và luồng tích hợp dữ liệu như anh yêu cầu. Nếu tiện, thứ Năm tuần này lúc 14:00 mình set một buổi demo nhanh 30 phút qua Google Meet để hai bên cùng trao đổi trực tiếp anh nhé!\n\nChúc anh một ngày làm việc hiệu quả ạ!`,
        direct: `Chào Anh An,\n\nAxiom CRM đã chuẩn bị xong tài liệu tích hợp API ERP và kịch bản demo bảo mật.\n\nĐề xuất lịch trao đổi kỹ thuật: Thứ Năm (14:00 - 14:30). Xin vui lòng xác nhận nếu khung giờ này thuận tiện cho anh.\n\nCảm ơn anh.`
    };

    toneButtons.forEach(btn => {
        btn.addEventListener('click', function () {
            toneButtons.forEach(b => b.classList.remove('active'));
            this.classList.add('active');
            const tone = this.getAttribute('data-tone');
            if (replyBody && replyTones[tone]) {
                replyBody.textContent = replyTones[tone];
            }
        });
    });

    // Copy reply draft
    const copyReplyBtn = document.getElementById('copilot-copy-reply-btn');
    const copyHint = document.getElementById('copy-hint');

    if (copyReplyBtn && replyBody) {
        copyReplyBtn.addEventListener('click', function () {
            navigator.clipboard.writeText(replyBody.textContent).then(() => {
                if (copyHint) {
                    copyHint.style.display = 'inline';
                    setTimeout(() => {
                        copyHint.style.display = 'none';
                    }, 2000);
                }
            });
        });
    }
});
