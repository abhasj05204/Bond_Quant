'use client';

import { useEffect, useRef, useState, type FormEvent } from 'react';
import { YieldSolver } from './bond-analytics';
import { BondForm } from './bond-form';
import { ValuationResults } from './valuation-results';
import { health, post, publicDemo, requestTimeout } from '../lib/api';
import type { PricingRequest, PricingResult } from '../lib/pricing';
import presets from '../lib/samples.json';

export function Workstation() {
  const [request, setRequest] = useState<PricingRequest>(() => structuredClone(presets.fixed_rate) as PricingRequest);
  const [result, setResult] = useState<PricingResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [connection, setConnection] = useState<'checking' | 'online' | 'offline'>('checking');
  const active = useRef<AbortController | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    health(controller.signal).then(ok => setConnection(ok ? 'online' : 'offline'))
      .catch(() => { if (!controller.signal.aborted) setConnection('offline'); });
    return () => { controller.abort(); active.current?.abort(); };
  }, []);

  function change(next: PricingRequest) {
    active.current?.abort();
    active.current = null;
    setRequest(next);
    setResult(null);
    setError('');
    setBusy(false);
  }

  async function calculate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    setBusy(true);
    setError('');
    setResult(null);
    const timer = setTimeout(() => controller.abort('timeout'), publicDemo ? requestTimeout : 30000);
    try {
      const priced = await post<PricingResult>('/v1/price', { request }, controller.signal);
      if (active.current === controller) {
        setResult(priced);
        setConnection('online');
      }
    } catch (err) {
      if (active.current === controller) {
        setError(controller.signal.reason === 'timeout' ? 'Valuation timed out. Please try again.' :
          err instanceof Error ? err.message : 'Valuation failed.');
      }
    } finally {
      clearTimeout(timer);
      if (active.current === controller) {
        active.current = null;
        setBusy(false);
      }
    }
  }

  return <>
    <header className="topbar"><span>Fixed income <span className="slash">/</span> Valuation</span>
      <span className={'status ' + (connection === 'online' ? 'good' : '')} role="status"><i /> API {connection}</span></header>
    <div className="intro"><p className="eyebrow">BOND PRICING ENGINE</p><h1>Pricing workstation</h1><p>Value fixed-rate and zero-coupon instruments using explicit conventions and market assumptions.</p></div>
    {error && <div className="error" role="alert"><strong>Valuation failed</strong><p>{error}</p></div>}
    <div className="workstation-grid">
      <BondForm value={request} onChange={change} onSubmit={calculate} busy={busy} />
      <div className="results" aria-busy={busy}><ValuationResults result={result} /><YieldSolver key={JSON.stringify(request)} request={request} /></div>
    </div>
    <footer className="workspace-footer">Deterministic valuation · Decimal arithmetic · Synthetic research presets</footer>
  </>;
}
