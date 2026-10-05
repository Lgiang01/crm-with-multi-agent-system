import React from 'react';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Axiom CRM — Read-Only Workspace',
  description: 'Enterprise Read-Only Workspace for Sales and Operator Roles (Phase 06 WP4)',
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="vi">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no" />
        <style dangerouslySetInnerHTML={{ __html: `
          :root {
            --gov-bg: #FAF9F6;
            --gov-surface: #FFFFFF;
            --gov-surface-muted: #F5F5F4;
            --gov-border: #E5E4E0;
            --gov-border-strong: #D6D3D1;
            --gov-text: #1C1917;
            --gov-text-muted: #57534E;
            --gov-focus: #0284C7;
            --gov-spruce: #0B363B;
            --gov-primary: #0F172A;
            --gov-pastel-blue-bg: #E0F2FE;
            --gov-pastel-blue-text: #075985;
            --gov-pastel-green-bg: #DCFCE7;
            --gov-pastel-green-text: #166534;
            --gov-pastel-amber-bg: #FEF3C7;
            --gov-pastel-amber-text: #92400E;
            --gov-pastel-red-bg: #FEE2E2;
            --gov-pastel-red-text: #991B1B;
          }
          *, *::before, *::after { box-sizing: border-box; }
          html, body {
            margin: 0; padding: 0;
            background-color: var(--gov-bg);
            color: var(--gov-text);
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            font-size: 14px;
            overflow-x: hidden;
          }
          .skip-link {
            position: absolute; top: -100px; left: 16px; z-index: 9999;
            padding: 12px 16px; background: var(--gov-spruce); color: #fff;
            text-decoration: none; font-weight: 600; min-height: 44px; min-width: 44px;
            display: inline-flex; align-items: center; justify-content: center;
          }
          .skip-link:focus { top: 16px; outline: 3px solid var(--gov-focus); }
          .sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }
          .touch-target { min-height: 44px; min-width: 44px; display: inline-flex; align-items: center; justify-content: center; }
        `}} />
      </head>
      <body>
        <a href="#main-content" className="skip-link">
          Chuyển đến nội dung chính (Skip to content)
        </a>
        <div id="aria-status" role="status" aria-live="polite" className="sr-only"></div>
        <div id="aria-alert" role="alert" aria-live="assertive" className="sr-only"></div>

        <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
          <header style={{ background: 'var(--gov-surface)', borderBottom: '1px solid var(--gov-border)', width: '100%' }}>
            <div style={{ maxWidth: '1440px', margin: '0 auto', padding: '0 16px', display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', minHeight: '56px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <a href="/workspace" style={{ fontWeight: 700, fontSize: '16px', color: 'var(--gov-text)', textDecoration: 'none', minHeight: '44px', display: 'inline-flex', alignItems: 'center' }}>
                  Axiom CRM Workspace
                </a>
                <span style={{ padding: '2px 8px', borderRadius: '4px', fontSize: '11px', fontWeight: 600, background: 'var(--gov-pastel-blue-bg)', color: 'var(--gov-pastel-blue-text)' }}>
                  Read-Only SPA
                </span>
              </div>
              <nav style={{ display: 'flex', gap: '8px' }}>
                <a href="/workspace/sales" className="touch-target" style={{ padding: '8px 12px', textDecoration: 'none', color: 'var(--gov-text-muted)', fontWeight: 500 }}>
                  Sales My Work
                </a>
                <a href="/workspace/operator" className="touch-target" style={{ padding: '8px 12px', textDecoration: 'none', color: 'var(--gov-text-muted)', fontWeight: 500 }}>
                  Operator Inbox
                </a>
              </nav>
            </div>
          </header>

          <main id="main-content" tabIndex={-1} style={{ flex: '1 0 auto', maxWidth: '1440px', width: '100%', margin: '0 auto', padding: '24px 16px 48px' }}>
            {children}
          </main>

          <footer style={{ background: 'var(--gov-surface)', borderTop: '1px solid var(--gov-border)', padding: '16px', textAlign: 'center', fontSize: '12px', color: 'var(--gov-text-muted)' }}>
            Axiom CRM Control Plane &bull; Phase 06 Next.js Read-Only SPA &bull; Zero Token in DOM Invariant
          </footer>
        </div>
      </body>
    </html>
  );
}
