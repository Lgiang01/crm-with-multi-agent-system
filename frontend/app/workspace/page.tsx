import React from 'react';
import { redirect } from 'next/navigation';

interface BootstrapResponse {
  ok: boolean;
  data?: {
    kind?: string;
    capabilities?: string[];
    scope?: {
      department_id?: number | null;
      label?: string;
    };
  };
}

async function getBootstrapData(): Promise<BootstrapResponse | null> {
  const bffUrl = process.env.NEXT_PUBLIC_BFF_URL || 'http://localhost:8000';
  try {
    const res = await fetch(`${bffUrl}/workspace/bootstrap`, {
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

export default async function WorkspaceLandingPage() {
  const bootstrap = await getBootstrapData();

  if (bootstrap?.data?.kind === 'operator') {
    redirect('/workspace/operator');
  }

  // Default to sales for manager, chief, admin_ops
  if (bootstrap?.data?.kind) {
    redirect('/workspace/sales');
  }

  return (
    <div style={{ padding: '32px 16px', maxWidth: '800px', margin: '0 auto', textAlign: 'center' }}>
      <div style={{ background: '#FFFFFF', border: '1px solid #E5E4E0', borderRadius: '8px', padding: '32px' }}>
        <h1 style={{ fontSize: '24px', fontWeight: 700, margin: '0 0 12px' }}>
          Chào mừng đến với Axiom CRM Workspace
        </h1>
        <p style={{ color: '#57534E', fontSize: '14px', marginBottom: '24px' }}>
          Vui lòng chọn không gian làm việc tương ứng với quyền hạn của bạn:
        </p>

        <div style={{ display: 'flex', gap: '16px', justifyContent: 'center', flexWrap: 'wrap' }}>
          <a
            href="/workspace/sales"
            style={{
              padding: '12px 24px',
              borderRadius: '6px',
              background: '#0F172A',
              color: '#FFFFFF',
              fontWeight: 600,
              textDecoration: 'none',
              minHeight: '44px',
              display: 'inline-flex',
              alignItems: 'center',
            }}
          >
            Sales My Work &rarr;
          </a>
          <a
            href="/workspace/operator"
            style={{
              padding: '12px 24px',
              borderRadius: '6px',
              background: '#F5F5F4',
              color: '#1C1917',
              border: '1px solid #D6D3D1',
              fontWeight: 600,
              textDecoration: 'none',
              minHeight: '44px',
              display: 'inline-flex',
              alignItems: 'center',
            }}
          >
            Operator Inbox &rarr;
          </a>
        </div>
      </div>
    </div>
  );
}
