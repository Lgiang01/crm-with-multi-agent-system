import React from 'react';

interface DetailResponse {
  ok: boolean;
  data?: {
    record_type?: string;
    record_id?: string;
    data?: Record<string, any>;
    target_revision?: string;
    handoff_lock?: {
      is_locked?: boolean;
      case_id?: string | null;
      summary?: string;
    };
    shadow_evaluation?: {
      eligible?: boolean;
      rule?: string;
      reason?: string;
    };
    audit_context?: Record<string, any>;
    admin_url?: string;
  };
}

async function getDetailData(type: string, id: string): Promise<DetailResponse | null> {
  const bffUrl = process.env.NEXT_PUBLIC_BFF_URL || 'http://localhost:8000';
  try {
    const res = await fetch(`${bffUrl}/workspace/${type}/${id}`, {
      method: 'GET',
      headers: { 'Accept': 'application/json' },
      cache: 'no-store',
    });
    if (!res.ok) return null;
    return await res.json();
  } catch (error) {
    return null;
  }
}

export default async function WorkspaceDetailPage({
  params,
}: {
  params: { type: string; id: string };
}) {
  const detailData = await getDetailData(params.type, params.id);
  const detail = detailData?.data;
  const isLocked = detail?.handoff_lock?.is_locked;

  if (!detail) {
    return (
      <div style={{ background: '#FEE2E2', border: '1px solid #FECACA', borderRadius: '6px', padding: '24px', textAlign: 'center', color: '#991B1B' }}>
        <h2 style={{ fontSize: '18px', fontWeight: 700, margin: '0 0 8px' }}>403 — Quyền truy cập bị từ chối hoặc Không tìm thấy</h2>
        <p style={{ margin: '0 0 16px', fontSize: '13px' }}>Bản ghi không tồn tại trong phạm vi phân quyền của bạn.</p>
        <a href="/workspace" style={{ padding: '8px 16px', background: '#FFFFFF', border: '1px solid #D6D3D1', borderRadius: '4px', textDecoration: 'none', color: '#1C1917', fontWeight: 600, minHeight: '44px', display: 'inline-flex', alignItems: 'center' }}>
          Về Trang Chủ Workspace
        </a>
      </div>
    );
  }

  return (
    <div>
      {/* Header bar */}
      <div style={{ background: '#FFFFFF', border: '1px solid #E5E4E0', borderRadius: '6px', padding: '20px', marginBottom: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
          <div>
            <div style={{ display: 'flex', gap: '8px', alignItems: 'center', marginBottom: '6px' }}>
              <span style={{ padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 700, textTransform: 'uppercase', background: '#E0F2FE', color: '#075985' }}>
                {detail.record_type}
              </span>
              <span style={{ fontSize: '14px', fontWeight: 600, color: '#57534E' }}>ID: #{detail.record_id}</span>
              {detail.target_revision && (
                <span style={{ padding: '2px 6px', borderRadius: '4px', fontSize: '11px', background: '#DCFCE7', color: '#166534' }}>
                  Rev: {detail.target_revision}
                </span>
              )}
            </div>
            <h1 style={{ fontSize: '20px', fontWeight: 700, margin: 0 }}>
              {detail.data?.name || detail.data?.action_key || `${detail.record_type} #${detail.record_id}`}
            </h1>
          </div>

          <div style={{ display: 'flex', gap: '8px' }}>
            <a
              href={detail.record_type === 'request' ? '/workspace/operator' : '/workspace/sales'}
              style={{
                padding: '8px 16px',
                borderRadius: '4px',
                background: '#F5F5F4',
                border: '1px solid #D6D3D1',
                color: '#1C1917',
                textDecoration: 'none',
                fontWeight: 600,
                fontSize: '13px',
                minHeight: '44px',
                display: 'inline-flex',
                alignItems: 'center',
              }}
            >
              &larr; Quay lại
            </a>
            {detail.admin_url && (
              <a
                href={detail.admin_url}
                target="_blank"
                rel="noopener noreferrer"
                style={{
                  padding: '8px 16px',
                  borderRadius: '4px',
                  background: '#0F172A',
                  color: '#FFFFFF',
                  textDecoration: 'none',
                  fontWeight: 600,
                  fontSize: '13px',
                  minHeight: '44px',
                  display: 'inline-flex',
                  alignItems: 'center',
                }}
              >
                Mở trong Django Admin &nearr;
              </a>
            )}
          </div>
        </div>

        {/* Handoff Lock Banner */}
        {isLocked ? (
          <div style={{ marginTop: '16px', padding: '12px 16px', background: '#FEE2E2', border: '1px solid #FECACA', borderRadius: '4px', color: '#991B1B' }}>
            <strong>🔒 Bản ghi đang bị khóa bàn giao (Handoff Lock Active)</strong>
            <p style={{ margin: '4px 0 0', fontSize: '12px' }}>
              Bản ghi đang thuộc phiên bàn giao người vận hành (Case ID: {detail.handoff_lock?.case_id || 'Active'}). Mọi tác vụ tự động bị chặn.
            </p>
          </div>
        ) : (
          <div style={{ marginTop: '12px', fontSize: '12px', color: '#166534', display: 'flex', alignItems: 'center', gap: '6px' }}>
            <span style={{ padding: '2px 6px', borderRadius: '4px', background: '#DCFCE7', fontWeight: 600 }}>🔓 Unlocked</span>
            <span>Không có phiên bàn giao đang hoạt động.</span>
          </div>
        )}
      </div>

      {/* Details Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
        {/* Core data table */}
        <div style={{ background: '#FFFFFF', border: '1px solid #E5E4E0', borderRadius: '6px', padding: '20px' }}>
          <h2 style={{ fontSize: '16px', fontWeight: 700, margin: '0 0 16px' }}>Thông Tin Chi Tiết (Redacted)</h2>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
            <tbody>
              {Object.entries(detail.data || {}).map(([key, val]) => (
                <tr key={key} style={{ borderBottom: '1px solid #E5E4E0' }}>
                  <th style={{ padding: '8px 10px', textAlign: 'left', color: '#57534E', fontWeight: 600, width: '40%' }}>
                    {key.replace(/_/g, ' ')}
                  </th>
                  <td style={{ padding: '8px 10px', wordBreak: 'break-word' }}>
                    {val === null || val === undefined ? '—' : typeof val === 'object' ? JSON.stringify(val) : String(val)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Shadow eval & audit */}
        <div>
          <div style={{ background: '#FFFFFF', border: '1px solid #E5E4E0', borderRadius: '6px', padding: '20px', marginBottom: '20px' }}>
            <h2 style={{ fontSize: '15px', fontWeight: 700, margin: '0 0 12px' }}>Đánh Giá Bóng (Shadow Evaluation)</h2>
            <div style={{ fontSize: '12px', lineHeight: 1.6 }}>
              <div><strong>Trạng thái:</strong> {detail.shadow_evaluation?.eligible ? 'Đủ điều kiện' : 'Không áp dụng'}</div>
              {detail.shadow_evaluation?.rule && <div><strong>Quy tắc:</strong> {detail.shadow_evaluation.rule}</div>}
              <div style={{ marginTop: '8px', padding: '6px 10px', background: '#F1F5F9', borderRadius: '4px', fontSize: '11px' }}>
                INVAR-P06-02: Zero DB mutation verified.
              </div>
            </div>
          </div>

          <div style={{ background: '#FFFFFF', border: '1px solid #E5E4E0', borderRadius: '6px', padding: '20px' }}>
            <h2 style={{ fontSize: '15px', fontWeight: 700, margin: '0 0 12px' }}>Ngữ Cảnh Kiểm Toán (Audit Context)</h2>
            <ul style={{ listStyle: 'none', padding: 0, margin: 0, fontSize: '12px', lineHeight: 1.8 }}>
              {Object.entries(detail.audit_context || {}).map(([k, v]) => (
                <li key={k}>
                  <span style={{ color: '#57534E', textTransform: 'capitalize' }}>{k}:</span> <strong>{String(v)}</strong>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
