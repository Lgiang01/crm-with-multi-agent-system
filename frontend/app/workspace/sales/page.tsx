import React from 'react';

interface DealItem {
  id: string | number;
  ticket?: string;
  name?: string;
  stage_name?: string;
  amount?: string | number;
  amount_formatted?: string;
  currency_symbol?: string;
  currency_code?: string;
  owner_username?: string;
  next_step?: string;
  next_step_date?: string;
  admin_url?: string;
}

interface FunnelItem {
  stage_id: number;
  stage_name: string;
  count: number;
  total_amount_formatted?: string;
  currency_breakdown?: Record<string, string>;
  is_success?: boolean;
}

interface DealsResponse {
  ok: boolean;
  data?: {
    state?: string;
    total_deals?: number;
    total_leads?: number;
    funnel?: FunnelItem[];
    items?: DealItem[];
    unavailable_features?: string[];
  };
}

async function getDealsData(): Promise<DealsResponse | null> {
  const bffUrl = process.env.NEXT_PUBLIC_BFF_URL || 'http://localhost:8000';
  try {
    const res = await fetch(`${bffUrl}/workspace/deals`, {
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

export default async function SalesWorkspacePage() {
  const dealsData = await getDealsData();
  const deals = dealsData?.data?.items || [];
  const funnel = dealsData?.data?.funnel || [];
  const totalDeals = dealsData?.data?.total_deals || 0;
  const totalLeads = dealsData?.data?.total_leads || 0;

  return (
    <div>
      {/* Header bar */}
      <div style={{ background: '#FFFFFF', border: '1px solid #E5E4E0', borderRadius: '6px', padding: '20px', marginBottom: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
          <div>
            <h1 style={{ fontSize: '20px', fontWeight: 700, margin: '0 0 6px' }}>Sales My Work (Read-Only)</h1>
            <p style={{ margin: 0, color: '#57534E', fontSize: '13px' }}>
              Cơ hội bán hàng trong phạm vi phân quyền sở hữu/đồng sở hữu và phòng ban.
            </p>
          </div>
          <div style={{ display: 'flex', gap: '20px' }}>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '11px', textTransform: 'uppercase', color: '#57534E', fontWeight: 600 }}>Tổng số Deals</div>
              <div style={{ fontSize: '20px', fontWeight: 700 }}>{totalDeals}</div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '11px', textTransform: 'uppercase', color: '#57534E', fontWeight: 600 }}>Leads trong phạm vi</div>
              <div style={{ fontSize: '20px', fontWeight: 700 }}>{totalLeads}</div>
            </div>
          </div>
        </div>
      </div>

      {/* AI Features Notice */}
      <div style={{ background: '#F5F5F4', border: '1px solid #E5E4E0', borderRadius: '6px', padding: '14px 18px', marginBottom: '20px' }}>
        <div style={{ fontSize: '11px', fontWeight: 700, textTransform: 'uppercase', color: '#57534E', marginBottom: '8px' }}>
          Trạng thái tính năng AI (Phase 06 Read-Only Boundary)
        </div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
          <span style={{ display: 'inline-flex', alignItems: 'center', padding: '4px 8px', borderRadius: '4px', fontSize: '12px', fontWeight: 600, background: '#FEF3C7', color: '#92400E', border: '1px solid #FDE68A' }}>
            Knowledge Citation Badge (Phase 9)
          </span>
          <span style={{ display: 'inline-flex', alignItems: 'center', padding: '4px 8px', borderRadius: '4px', fontSize: '12px', fontWeight: 600, background: '#FEF3C7', color: '#92400E', border: '1px solid #FDE68A' }}>
            Smart Reply Draft (Phase 9)
          </span>
          <span style={{ display: 'inline-flex', alignItems: 'center', padding: '4px 8px', borderRadius: '4px', fontSize: '12px', fontWeight: 600, background: '#FEF3C7', color: '#92400E', border: '1px solid #FDE68A' }}>
            Deal Stage Proposals (Phase 10)
          </span>
          <span style={{ display: 'inline-flex', alignItems: 'center', padding: '4px 8px', borderRadius: '4px', fontSize: '12px', fontWeight: 600, background: '#FEF3C7', color: '#92400E', border: '1px solid #FDE68A' }}>
            NLQ Analytics (Phase 12)
          </span>
        </div>
      </div>

      {/* Funnel */}
      {funnel.length > 0 && (
        <div style={{ background: '#FFFFFF', border: '1px solid #E5E4E0', borderRadius: '6px', padding: '20px', marginBottom: '20px' }}>
          <h2 style={{ fontSize: '16px', fontWeight: 700, margin: '0 0 16px' }}>Phễu Bán Hàng (Pipeline Funnel)</h2>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#F5F5F4', borderBottom: '1px solid #D6D3D1' }}>
                  <th style={{ padding: '10px 12px' }}>Giai đoạn (Stage)</th>
                  <th style={{ padding: '10px 12px', textAlign: 'right' }}>Số lượng Deals</th>
                  <th style={{ padding: '10px 12px', textAlign: 'right' }}>Tổng giá trị</th>
                </tr>
              </thead>
              <tbody>
                {funnel.map((item) => (
                  <tr key={item.stage_id} style={{ borderBottom: '1px solid #E5E4E0' }}>
                    <td style={{ padding: '10px 12px', fontWeight: 600 }}>{item.stage_name}</td>
                    <td style={{ padding: '10px 12px', textAlign: 'right' }}>{item.count}</td>
                    <td style={{ padding: '10px 12px', textAlign: 'right' }}>{item.total_amount_formatted || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Deals list */}
      <div style={{ background: '#FFFFFF', border: '1px solid #E5E4E0', borderRadius: '6px', padding: '20px' }}>
        <h2 style={{ fontSize: '16px', fontWeight: 700, margin: '0 0 16px' }}>Danh Sách Cơ Hội Bán Hàng (My Deals)</h2>
        {deals.length > 0 ? (
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#F5F5F4', borderBottom: '1px solid #D6D3D1' }}>
                  <th style={{ padding: '10px 12px' }}>Ticket</th>
                  <th style={{ padding: '10px 12px' }}>Tên Cơ Hội</th>
                  <th style={{ padding: '10px 12px' }}>Giai đoạn</th>
                  <th style={{ padding: '10px 12px', textAlign: 'right' }}>Giá trị</th>
                  <th style={{ padding: '10px 12px' }}>Phụ trách</th>
                  <th style={{ padding: '10px 12px' }}>Bước tiếp theo</th>
                  <th style={{ padding: '10px 12px', textAlign: 'center' }}>Thao tác</th>
                </tr>
              </thead>
              <tbody>
                {deals.map((deal) => (
                  <tr key={deal.id} style={{ borderBottom: '1px solid #E5E4E0' }}>
                    <td style={{ padding: '10px 12px', fontWeight: 700 }}>
                      <a href={`/workspace/detail/deal/${deal.id}`} style={{ color: '#0284C7', textDecoration: 'none' }}>
                        {deal.ticket || deal.id}
                      </a>
                    </td>
                    <td style={{ padding: '10px 12px', fontWeight: 600 }}>{deal.name || 'Deal'}</td>
                    <td style={{ padding: '10px 12px' }}>{deal.stage_name || '—'}</td>
                    <td style={{ padding: '10px 12px', textAlign: 'right', fontWeight: 600 }}>
                      {deal.amount_formatted || deal.amount} {deal.currency_symbol || ''}
                    </td>
                    <td style={{ padding: '10px 12px', color: '#57534E' }}>{deal.owner_username || '—'}</td>
                    <td style={{ padding: '10px 12px' }}>{deal.next_step || '—'}</td>
                    <td style={{ padding: '10px 12px', textAlign: 'center' }}>
                      <a
                        href={`/workspace/detail/deal/${deal.id}`}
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
            <p style={{ margin: 0, fontWeight: 600 }}>Không tìm thấy Deals nào trong phạm vi.</p>
          </div>
        )}
      </div>
    </div>
  );
}
