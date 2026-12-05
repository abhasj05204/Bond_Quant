import Link from 'next/link';
import type { ReactNode } from 'react';

export function Shell({ children }: { children: ReactNode }) {
  return (
    <div className="workspace">
      <aside className="sidebar">
        <Link href="/" className="brand"><span className="brand-mark">BQ</span><span>BondQuant<small>Fixed income analytics</small></span></Link>
        <div className="nav-label">WORKSPACE</div>
        <nav aria-label="Workspace">
          <Link href="/" className="nav-link" aria-current="page"><span>01</span> Pricing workstation</Link>
          <a href="/#cashflows" className="nav-link"><span>02</span> Cash-flow schedule</a>
        </nav>
        <div className="sidebar-note"><strong>Research environment</strong><p>Synthetic presets. Explicit valuation dates. No live market feed.</p></div>
        <div className="sidebar-footer">BondQuant / v0.1</div>
      </aside>
      <main className="main-area">{children}</main>
    </div>
  );
}
