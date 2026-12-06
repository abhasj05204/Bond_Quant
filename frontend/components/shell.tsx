'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import type { ReactNode } from 'react';

export const pages = [
  ['/', 'Overview', 'Engine health and research workspace'],
  ['/pricing', 'Bond pricing', 'Price instruments and solve yield'],
  ['/cashflows', 'Cash-flow analysis', 'Inspect contractual payments'],
  ['/curve', 'Yield curve', 'Inspect and interpolate market rates'],
  ['/risk', 'Risk analytics', 'Duration, convexity and DV01'],
  ['/scenarios', 'Scenario analysis', 'Rate and spread shocks'],
  ['/demand', 'Demand elasticity', 'Estimate price-demand sensitivity'],
  ['/batch', 'Batch pricing', 'Value a portfolio of instruments'],
] as const;

export function Shell({ children }: { children: ReactNode }) {
  const path = usePathname();
  return <div className="workspace">
    <aside className="sidebar">
      <Link href="/" className="brand"><span className="brand-mark">BQ</span><span>BondQuant<small>Fixed income analytics</small></span></Link>
      <div className="nav-label">WORKSPACE</div>
      <nav aria-label="Workspace">{pages.map(([href, label], index) =>
        <Link key={href} href={href} className="nav-link" aria-current={path === href ? 'page' : undefined}>
          <span>{String(index + 1).padStart(2, '0')}</span>{label}
        </Link>)}</nav>
      <div className="sidebar-note"><strong>Research environment</strong><p>Synthetic presets. Explicit valuation dates. No live market feed.</p></div>
      <div className="sidebar-footer">BondQuant / v0.1</div>
    </aside>
    <main className="main-area">{children}</main>
  </div>;
}
