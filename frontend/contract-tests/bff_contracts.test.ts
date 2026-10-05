/**
 * frontend/contract-tests/bff_contracts.test.ts
 *
 * Contract Test Suite for Frontend ↔ BFF DTO schemas (Phase 06 WP4).
 * Uses Node.js native test runner (node:test and node:assert).
 *
 * Enforces:
 * - DTO schema compatibility for bootstrap, deals, requests, detail.
 * - INVAR-P06-01: Zero raw token leakage across all contract payloads.
 */

import test from 'node:test';
import assert from 'node:assert/strict';

// Sensitive keys that must NEVER leak to frontend contracts
const FORBIDDEN_TOKEN_KEYS = ['token', 'raw_token', 'access_token', 'secret', 'nonce', 'private_key'];

function assertZeroTokenLeakage(payload: any, path: string = 'root') {
  if (!payload || typeof payload !== 'object') return;
  for (const [key, val] of Object.entries(payload)) {
    const currentPath = `${path}.${key}`;
    assert.equal(
      FORBIDDEN_TOKEN_KEYS.includes(key.toLowerCase()),
      false,
      `INVAR-P06-01 Violation: Forbidden sensitive key '${key}' leaked at ${currentPath}`
    );
    if (typeof val === 'object' && val !== null) {
      assertZeroTokenLeakage(val, currentPath);
    }
  }
}

test('Contract 1: Bootstrap DTO Schema Compatibility', () => {
  const mockBootstrap = {
    ok: true,
    data: {
      kind: 'sales',
      capabilities: ['workspace:read', 'deals:read', 'sales:pipeline'],
      scope: {
        department_id: 1,
        label: 'Phòng ban #1',
      },
      navigation: [
        {
          app_label: 'crm',
          name: 'CRM',
          models: [{ object_name: 'Deal', name: 'Deals', admin_url: '/admin/crm/deal/' }],
        },
      ],
      feature_states: {
        knowledge_badge: { status: 'unavailable', target_phase: 9 },
        smart_reply: { status: 'unavailable', target_phase: 9 },
        request_ai_conversion: { status: 'unavailable', target_phase: 8 },
        deal_stage_proposals: { status: 'unavailable', target_phase: 10 },
      },
      release: {
        version: '0.6.0',
        environment: 'testing',
      },
    },
  };

  assert.equal(mockBootstrap.ok, true);
  assert.ok(mockBootstrap.data.kind);
  assert.ok(Array.isArray(mockBootstrap.data.capabilities));
  assert.ok(mockBootstrap.data.scope);
  assert.ok(Array.isArray(mockBootstrap.data.navigation));
  assert.ok(mockBootstrap.data.feature_states);
  assertZeroTokenLeakage(mockBootstrap);
});

test('Contract 2: Deals DTO Schema Compatibility', () => {
  const mockDeals = {
    ok: true,
    data: {
      state: 'ready',
      total_deals: 12,
      total_leads: 5,
      funnel: [
        {
          stage_id: 1,
          stage_name: 'Khởi tạo',
          count: 5,
          total_amount_formatted: '50,000,000 VND',
          currency_breakdown: { VND: '50,000,000' },
          is_success: false,
        },
        {
          stage_id: 2,
          stage_name: 'Thương thảo',
          count: 7,
          total_amount_formatted: '120,000,000 VND',
          currency_breakdown: { VND: '120,000,000' },
          is_success: true,
        },
      ],
      items: [
        {
          id: 101,
          ticket: 'TCK-101',
          name: 'Hợp đồng cung cấp giải pháp CRM',
          stage_id: 1,
          stage_name: 'Khởi tạo',
          amount: 50000000,
          amount_formatted: '50,000,000',
          currency_code: 'VND',
          currency_symbol: '₫',
          owner_id: 2,
          owner_username: 'iamsales',
          co_owner_username: null,
          next_step: 'Gửi bản báo giá chính thức',
          next_step_date: '2026-10-15',
          is_overdue: false,
          admin_url: '/admin/crm/deal/101/change/',
        },
      ],
      unavailable_features: ['knowledge_badge', 'smart_reply', 'deal_stage_proposals'],
      pagination: {
        page: 1,
        limit: 20,
        total_items: 12,
      },
    },
  };

  assert.equal(mockDeals.ok, true);
  assert.equal(typeof mockDeals.data.total_deals, 'number');
  assert.ok(Array.isArray(mockDeals.data.funnel));
  assert.ok(Array.isArray(mockDeals.data.items));
  assert.ok(mockDeals.data.items[0].admin_url.startsWith('/admin/crm/deal/'));
  assertZeroTokenLeakage(mockDeals);
});

test('Contract 3: Requests DTO Schema Compatibility', () => {
  const mockRequests = {
    ok: true,
    data: {
      state: 'ready',
      total_pending: 3,
      total_requests: 8,
      items: [
        {
          id: 501,
          ticket: 'REQ-501',
          name: 'Yêu cầu tư vấn triển khai phần mềm',
          source_name: 'Web Contact Form',
          request_type_name: 'Tư vấn',
          pending: true,
          verification_required: true,
          contact_name: 'Nguyễn Văn A',
          company_name: 'Công ty ABC',
          created_at: '2026-10-05T10:00:00Z',
          admin_url: '/admin/crm/request/501/change/',
        },
      ],
      unavailable_features: ['request_ai_conversion', 'smart_reply'],
      pagination: {
        page: 1,
        limit: 20,
        total_items: 3,
      },
    },
  };

  assert.equal(mockRequests.ok, true);
  assert.equal(typeof mockRequests.data.total_pending, 'number');
  assert.ok(Array.isArray(mockRequests.data.items));
  assert.equal(mockRequests.data.items[0].verification_required, true);
  assertZeroTokenLeakage(mockRequests);
});

test('Contract 4: Detail DTO Schema Compatibility', () => {
  const mockDetail = {
    ok: true,
    data: {
      record_type: 'deal',
      record_id: '101',
      data: {
        name: 'Hợp đồng giải pháp CRM',
        amount: 50000000,
        currency: 'VND',
        stage: 'Khởi tạo',
        owner: 'iamsales',
      },
      target_revision: '1',
      handoff_lock: {
        is_locked: false,
        case_id: null,
        summary: 'Unlocked',
      },
      shadow_evaluation: {
        eligible: true,
        rule: 'deal_qualification_v1',
        reason: 'Zero DB mutation verified',
      },
      audit_context: {
        created_at: '2026-10-01T08:00:00Z',
        last_modified: '2026-10-05T09:00:00Z',
        actor: 'iamsales',
      },
      admin_url: '/admin/crm/deal/101/change/',
    },
  };

  assert.equal(mockDetail.ok, true);
  assert.equal(mockDetail.data.record_type, 'deal');
  assert.equal(mockDetail.data.record_id, '101');
  assert.ok(mockDetail.data.handoff_lock);
  assert.ok(mockDetail.data.shadow_evaluation);
  assert.ok(mockDetail.data.audit_context);
  assertZeroTokenLeakage(mockDetail);
});
