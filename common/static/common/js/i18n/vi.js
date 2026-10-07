/**
 * Axiom CRM — Client-Side Localization Engine (Vietnamese vi-VN)
 * Central dictionary, term lookup and cultural formatting utilities:
 * - Date format: dd/mm/yyyy
 * - Time format: 24h (HH:mm)
 * - Currency format: 1.000.000 ₫ (dot separator, space before ₫)
 */

(function () {
  'use strict';

  const DICTIONARY = {
    // CRM Domain
    'deal': 'Thương vụ',
    'deals': 'Thương vụ',
    'lead': 'Khách hàng tiềm năng',
    'leads': 'Khách hàng tiềm năng',
    'workspace': 'Không gian làm việc',
    'workspaces': 'Không gian làm việc',
    'dashboard': 'Bảng điều khiển',
    'request': 'Yêu cầu',
    'requests': 'Yêu cầu',
    'proposal': 'Đề xuất',
    'action_proposal': 'Đề xuất hành động',
    'approval': 'Phê duyệt',
    'rejection': 'Từ chối',
    'reconciliation': 'Đối soát',
    'citation': 'Trích dẫn',
    'evidence': 'Bằng chứng',
    'audit_trail': 'Nhật ký kiểm toán',
    'execution_ledger': 'Sổ cái thực thi',
    'outbox': 'Hộp thư đi',
    'kill_switch': 'Khóa ngắt khẩn cấp',

    // UI Controls & Actions
    'save': 'Lưu',
    'cancel': 'Hủy bỏ',
    'submit': 'Gửi',
    'approve': 'Phê duyệt',
    'reject': 'Từ chối',
    'edit': 'Chỉnh sửa',
    'delete': 'Xóa',
    'view': 'Xem',
    'search': 'Tìm kiếm',
    'filter': 'Bộ lọc',
    'apply_filter': 'Áp dụng bộ lọc',
    'clear_filter': 'Xóa bộ lọc',
    'close': 'Đóng',
    'loading': 'Đang tải...',
    'empty': 'Trống',
    'error': 'Lỗi',
    'success': 'Thành công',
    'warning': 'Cảnh báo',
    'info': 'Thông tin',

    // Error & State Messages
    'permission_denied': 'Không có quyền truy cập',
    'invalid_input': 'Dữ liệu không hợp lệ',
    'required_field': 'Trường bắt buộc',
    'network_error': 'Lỗi kết nối mạng',
    'session_expired': 'Phiên làm việc đã hết hạn',
    'stale_revision': 'Dữ liệu đã bị thay đổi (Xung đột phiên bản)',
    'degraded_mode': 'Chế độ vận hành suy giảm',
    'ambiguous_state': 'Trạng thái chưa xác định'
  };

  const AxiomI18n = {
    locale: 'vi-VN',

    /**
     * Translate key to Vietnamese string.
     * @param {string} key
     * @param {string} defaultText
     * @returns {string}
     */
    t: function (key, defaultText = '') {
      if (!key) return defaultText;
      const normalized = String(key).toLowerCase().trim().replace(/[\s-]+/g, '_');
      return DICTIONARY[normalized] || defaultText || key;
    },

    /**
     * Format currency according to Vietnamese standard:
     * - VND: 1.000.000 ₫ (dot separator, space before ₫)
     * - USD: $1,000.00
     * @param {number|string} amount
     * @param {string} currency
     * @returns {string}
     */
    formatCurrency: function (amount, currency = 'VND') {
      const num = Number(amount);
      if (isNaN(num)) return '0 ₫';

      if (currency.toUpperCase() === 'VND') {
        const formatted = Math.round(num).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.');
        return `${formatted} ₫`;
      } else if (currency.toUpperCase() === 'USD') {
        const formatted = num.toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ',');
        return `$${formatted}`;
      }
      return `${num} ${currency}`;
    },

    /**
     * Format date to dd/mm/yyyy.
     * @param {Date|string|number} dateInput
     * @returns {string}
     */
    formatDate: function (dateInput) {
      const d = dateInput instanceof Date ? dateInput : new Date(dateInput);
      if (isNaN(d.getTime())) return '';
      const day = String(d.getDate()).padStart(2, '0');
      const month = String(d.getMonth() + 1).padStart(2, '0');
      const year = d.getFullYear();
      return `${day}/${month}/${year}`;
    },

    /**
     * Format time to 24h format (HH:mm).
     * @param {Date|string|number} dateInput
     * @returns {string}
     */
    formatTime: function (dateInput) {
      const d = dateInput instanceof Date ? dateInput : new Date(dateInput);
      if (isNaN(d.getTime())) return '';
      const hours = String(d.getHours()).padStart(2, '0');
      const minutes = String(d.getMinutes()).padStart(2, '0');
      return `${hours}:${minutes}`;
    },

    /**
     * Format combined datetime: dd/mm/yyyy HH:mm
     * @param {Date|string|number} dateInput
     * @returns {string}
     */
    formatDateTime: function (dateInput) {
      const datePart = this.formatDate(dateInput);
      const timePart = this.formatTime(dateInput);
      return datePart ? `${datePart} ${timePart}` : '';
    }
  };

  // Expose globally
  window.AxiomI18n = AxiomI18n;
})();
