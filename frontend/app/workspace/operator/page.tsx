import React from 'react';

interface RequestItem {
  id: string | number;
  ticket?: string;
  name?: string;
  source_name?: string;
  request_type_name?: string;
  pending?: boolean;
  verification_required?: boolean;
  contact_name?: string;
  company_name?: string;
  created_at?: string;
  admin_url?: string;
}

interface RequestsResponse {
  ok: boolean;
  data?: {
    state?: string;
    total_pending?: number;
    total_requests?: number;
    items?: RequestItem[];
  };
}

async function getRequestsData(): Promise<RequestsResponse | null> {
  const bffUrl = process.env.NEXT_PUBLIC_BFF_URL || 'http://localhost:8000';
  try {
    const res = await fetch(`${bffUrl}/workspace/requests`, {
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

export default async function OperatorWorkspacePage() {
  const requestsData = await getRequestsData();
  const requests = requestsData?.data?.items || [];
  const totalPending = requestsData?.data?.total_pending || 0;
  const totalRequests = requestsData?.data?.total_requests || 0;

  return (
    <div>
      {/* Header bar */}
      <div style={{ background: '#FFFFFF', border: '1px solid #E5E4E0', borderRadius: '6px', padding: '20px', marginBottom: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
          <div>
            <h1 style={{ fontSize: '20px', fontWeight: 700, margin: '0 0 6px' }}>Operator Inbox (Read-Only)</h1>
            <p style={{ margin: 0, color: '#57534E', fontSize: '13px' }}>
              Hàng đợi yêu cầu khách hàng trong phạm vi phòng ban. Chế độ chỉ đọc — không có chuyển đổi ngầm.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '20px' }}>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '11px', textTransform: 'uppercase', color: '#57534E', fontWeight: 600 }}>Yêu cầu Chờ xử lý</div>
              <div style={{ fontSize: '20px', fontWeight: 700 }}>{totalPending}</div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '11px', textTransform: 'uppercase', color: '#57534E', fontWeight: 600 }}>Tổng số trong phòng ban</div>
              <div style={{ fontSize: '20px', fontWeight: 700 }}>{totalRequests}</div>
            </div>
          </div>
        </div>
      </div>

      {/* Requests table */}
      <div style={{ background: '#FFFFFF', border: '1px solid #E5E4E0', borderRadius: '6px', padding: '20px' }}>
        <h2 style={{ fontSize: '16px', fontWeight: 700, margin: '0 0 16px' }}>Hàng Đợi Yêu Cầu (Incoming Requests Queue)</h2>
        {requests.length > 0 ? (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#F5F5F4', borderBottom: '1px solid #D6D3D1' }}>
                  <th style={{ padding: '10px 12px' }}>Ticket / ID</th>
                  <th style={{ padding: '10px 12px' }}>Tiêu đề Yêu cầu</th>
                  <th style={{ padding: '10px 12px' }}>Nguồn / Loại</th>
                  <th style={{ padding: '10px 12px' }}>Trạng thái</th>
                  <th style={{ padding: '10px 12px' }}>Khách hàng</th>
                  <th style={{ padding: '10px 12px', textAlign: 'center' }}>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {requests.map((req) => (
                  <tr key={req.id} style={{ borderBottom: '1px solid #E5E4E0' }}>
                    <td style={{ padding: '10px 12px', fontWeight: 700 }}>
                      <a href={`/workspace/detail/request/${req.id}`} style={{ color: '#0284C7', textDecoration: 'none' }}>
                        {req.ticket || req.id}
                      </a>
                    </td>
                    <td style={{ padding: '10px 12px', fontWeight: 600 }}>
                      {req.name || 'Yêu cầu'}
                      {req.verification_required && (
                        <div style={{ marginTop: '4px' }}>
                          <span style={{ display: 'inline-flex', alignItems: 'center', padding: '2px 6px', borderRadius: '4px', fontSize: '11px', fontWeight: 600, background: '#FEF3C7', color: '#92400E', border: '1px solid #FDE68A' }}>
                            ⚠️ Cần xác minh thủ công
                          </span>
                        </div>
                      )}
                    </td>
                    <td style={{ padding: '10px 12px' }}>{req.source_name || 'Trực tiếp'}</td>
                    <td style={{ padding: '10px 12px' }}>
                      <span style={{ display: 'inline-flex', padding: '2px 6px', borderRadius: '4px', fontSize: '11px', fontWeight: 600, background: req.pending ? '#E0F2FE' : '#DCFCE7', color: req.pending ? '#075985' : '#166534' }}>
                        {req.pending ? 'Đang chờ' : 'Đã xử lý'}
                      </span>
                    </td>
                    <td style={{ padding: '10px 12px', color: '#57534E' }}>{req.contact_name || req.company_name || '—'}</td>
                    <td style={{ padding: '10px 12px', textAlign: 'center' }}>
                      <a
                        href={`/workspace/detail/request/${req.id}`}
                        style={{
                          padding: '6px 12px',
                          borderRadius: '4px',
                          background: '#F5F5F4',
                          border: '1px solid #D6D3D1',
                          color: '#1C1917',
                          textDecoration: 'none',
                          fontSize: '12px',
                          fontWeight: 600,
                          minHeight: '44px',
                          display: 'inline-flex',
                          alignItems: 'center',
                        }}
                      >
                        Chi tiết
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div style={{ textAlign: 'center', padding: '32px 16px', color: '#57534E' }}>
            <p style={{ margin: 0, fontWeight: 600 }}>Hộp thư đến đang trống. Không có yêu cầu chờ xử lý.</p>
          </div>
        )}
      </div>
    </div>
  );
}
