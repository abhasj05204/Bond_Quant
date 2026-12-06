'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import { health, publicDemo, batchLimit } from '../lib/api';
import { pages } from './shell';

export function Overview() {
  const [status, setStatus] = useState('checking');
  useEffect(() => {
    const controller = new AbortController();
    health(controller.signal).then(ok => setStatus(ok ? 'online' : 'offline'))
      .catch(() => { if (!controller.signal.aborted) setStatus('offline'); });
    return () => controller.abort();
  }, []);
  return <>
    <header className="topbar"><span>Fixed income / Overview</span><span role="status" className={'status ' + (status === 'online' ? 'good' : '')}>API {status}</span></header>
    <div className="intro"><p className="eyebrow">RESEARCH WORKSPACE</p><h1>Fixed income overview</h1><p>Price bonds, inspect payment schedules and explore risk using an independent decimal-based engine.</p></div>
    <div className="overview-metrics">
      <div className="metric"><span>Engine precision</span><strong>34 digits</strong><small>Scoped decimal context</small></div>
      <div className="metric"><span>HTTP portfolio limit</span><strong>{batchLimit.toLocaleString('en-US')}</strong><small>Requests per batch</small></div>
      <div className="metric"><span>Data provenance</span><strong>Synthetic</strong><small>Editable research presets</small></div>
    </div>
    <section className="overview-grid" aria-label="Analytics modules">
      {pages.slice(1).map(([href, label, description], i) => <Link className="panel module-link" key={href} href={href}>
        <p className="eyebrow">MODULE {String(i + 1).padStart(2, '0')}</p><h2>{label}</h2><p>{description}</p><span>Open workspace →</span>
      </Link>)}
    </section>
    <p className="workspace-footer">No live market feed. All valuations use explicit dates and inputs.{publicDemo && " The free demo may need a cold start; retry if the API is waking up."}</p>
  </>;
}
