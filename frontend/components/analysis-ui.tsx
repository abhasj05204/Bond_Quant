'use client';

import { useEffect, useRef, useState, type ReactNode } from 'react';
import { post, requestTimeout } from '../lib/api';
import { amount, previewAmount } from '../lib/pricing';

export function useAnalysis<T>() {
  const [result, setResult] = useState<T | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const active = useRef<AbortController | null>(null);
  useEffect(() => () => active.current?.abort(), []);
  function clear() {
    active.current?.abort();
    active.current = null;
    setResult(null); setError(''); setBusy(false);
  }
  async function run(path: string, payload: unknown) {
    clear();
    const controller = new AbortController();
    active.current = controller;
    setBusy(true);
    const timer = setTimeout(() => controller.abort('timeout'), requestTimeout);
    try {
      const data = await post<T>(path, payload, controller.signal);
      if (active.current === controller) setResult(data);
    } catch (err) {
      if (active.current === controller) setError(controller.signal.reason === 'timeout'
        ? 'Request timed out. Try a smaller workload.' : err instanceof Error ? err.message : 'Request failed.');
    } finally {
      clearTimeout(timer);
      if (active.current === controller) { active.current = null; setBusy(false); }
    }
  }
  return { result, error, busy, clear, run };
}

export function Heading({ title, description }: { title: string; description: string }) {
  return <div className="intro"><p className="eyebrow">FIXED INCOME / ANALYTICS</p><h1>{title}</h1><p>{description}</p></div>;
}

export function ErrorNotice({ error }: { error: string }) {
  return error ? <div className="error" role="alert"><strong>Analysis failed</strong><p>{error}</p></div> : null;
}

export function Input({ label, value, onChange, options, type = 'text' }: {
  label: string; value: string; onChange: (value: string) => void; options?: readonly string[]; type?: string;
}) {
  return <label className="field"><span>{label}</span>{options ?
    <select value={value} onChange={e => onChange(e.target.value)}>{options.map(x => <option key={x}>{x}</option>)}</select> :
    <input required type={type} value={value} onChange={e => onChange(e.target.value)} />}</label>;
}

export function JsonEditor({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return <label className="field"><span>{label}</span><textarea rows={12} spellCheck={false} value={value}
    onChange={e => onChange(e.target.value)} /><small>Use quoted decimal strings for exact financial inputs.</small></label>;
}

export function readJson(text: string): unknown {
  // Validate duplicate keys before JSON.parse can silently discard them.
  if (new TextEncoder().encode(text).length > 2 * 1024 * 1024) throw new Error('JSON exceeds 2 MiB.');
  let index = 0;
  const skip = () => { while (/\s/.test(text[index] ?? '') && index < text.length) index++; };
  function stringToken(): string {
    const start = index++;
    while (index < text.length) {
      const char = text[index++];
      if (char === '\\') index++;
      else if (char === '"') return JSON.parse(text.slice(start, index)) as string;
    }
    throw new Error('Unterminated JSON string.');
  }
  function value(depth: number): void {
    skip();
    if (depth > 32) throw new Error('JSON nesting exceeds 32 levels.');
    if (text[index] === '"') { stringToken(); return; }
    if (text[index] === '{' || text[index] === '[') {
      const object = text[index++] === '{';
      const close = object ? '}' : ']';
      const keys = new Set<string>();
      skip();
      if (text[index] === close) { index++; return; }
      for (;;) {
        skip();
        if (object) {
          if (text[index] !== '"') throw new Error('Expected JSON object key.');
          const key = stringToken();
          if (keys.has(key)) throw new Error('Duplicate JSON field: ' + key);
          keys.add(key);
          skip();
          if (text[index++] !== ':') throw new Error('Expected colon.');
        }
        value(depth + 1);
        skip();
        const separator = text[index++];
        if (separator === close) return;
        if (separator !== ',') throw new Error('Expected JSON separator.');
      }
    }
    const token = /^[^\s,}\]]+/.exec(text.slice(index))?.[0];
    if (!token) throw new Error('Expected JSON value.');
    index += token.length;
    if (/^-?\d/.test(token) && (!/^-?\d+$/.test(token) || !Number.isSafeInteger(Number(token))))
      throw new Error('Use quoted strings for decimals and large integers.');
  }
  value(0);
  return JSON.parse(text);
}

export function Metrics({ items }: { items: [string, string | number | null | undefined, string?][] }) {
  return <div className="metrics analytics-metrics">{items.map(([label, value, unit]) =>
    <div key={label} className="metric"><span>{label}</span><strong title={String(value ?? 'Unavailable')}>
      {typeof value === 'string' && /^-?\d+(\.\d+)?$/.test(value) ? previewAmount(value) : value ?? '—'}</strong>
      {unit && <small>{unit}</small>}</div>)}</div>;
}

export function Export({ value, name }: { value: unknown; name: string }) {
  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(value, null, 2)], { type: 'application/json' }));
    const a = document.createElement('a'); a.href = url; a.download = name + '.json'; a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return <button type="button" className="secondary" onClick={download}>Export JSON</button>;
}

export function Table({ columns, rows, label }: { columns: string[]; rows: ReactNode[][]; label: string }) {
  return <div className="table-scroll" tabIndex={0} role="region" aria-label={label}><table>
    <thead><tr>{columns.map(x => <th key={x} scope="col">{x}</th>)}</tr></thead>
    <tbody>{rows.map((row, i) => <tr key={i}>{row.map((cell, j) => <td key={j}>{cell}</td>)}</tr>)}</tbody>
  </table></div>;
}

export function Plot({ title, points, unit, mode = 'line', numericX = false }: {
  title: string; points: { label: string; value: string; x?: number }[]; unit: string; mode?: 'line' | 'bar'; numericX?: boolean;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const data = points.map(p => ({ ...p, n: Number(p.value) })).filter(p => Number.isFinite(p.n));
  if (!data.length) return <p className="muted">No plottable values. Exact results remain in the table.</p>;
  const scale = Math.max(...data.map(p => Math.abs(p.n))) || 1;
  const values = data.map(p => p.n / scale);
  const low = Math.min(...values, ...(mode === 'bar' ? [0] : []));
  const high = Math.max(...values, ...(mode === 'bar' ? [0] : []));
  const min = low === high ? low - 0.1 : low;
  const max = low === high ? high + 0.1 : high;
  const span = max - min;
  const xs = data.map((p, i) => numericX && Number.isFinite(p.x) ? p.x! : i);
  const xmin = Math.min(...xs), xmax = Math.max(...xs);
  const x = (i: number) => 64 + (xmax === xmin ? .5 : (xs[i] - xmin) / (xmax - xmin)) * 590;
  const y = (n: number) => 22 + (max - n) / span * 180;
  const selected = hover === null ? undefined : data[hover];
  return <figure className="plot"><figcaption>{title} <small>({unit}; approximate chart)</small></figcaption>
    <svg viewBox="0 0 690 250" role="img" aria-label={title}>
      {[0, 1, 2, 3].map(i => <g key={i}><line x1="64" x2="654" y1={22+i*60} y2={22+i*60} stroke="#354858" strokeDasharray="3 4"/>
        <text x="58" y={26+i*60} textAnchor="end" fill="#9eafbd" fontSize="10">{((max-i*span/3)*scale).toPrecision(4)}</text></g>)}
      {mode === 'line' && <polyline fill="none" stroke="#76d9bd" strokeWidth="2" points={values.map((n,i) => x(i)+','+y(n)).join(' ')} />}
      {data.map((p,i) => <g key={i}>
        {mode === 'bar' ? <rect x={x(i)-Math.min(14,230/data.length)} y={Math.min(y(values[i]),y(0))} width={Math.min(28,460/data.length)} height={Math.max(1,Math.abs(y(values[i])-y(0)))} fill="#76d9bd"/> :
          <circle cx={x(i)} cy={y(values[i])} r={hover===i?6:3} fill="#76d9bd"/>}
        <circle cx={x(i)} cy={y(values[i])} r="12" fill="transparent" onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)} onFocus={() => setHover(i)} onBlur={() => setHover(null)} tabIndex={0} aria-label={p.label+': '+p.value}><title>{p.label}: {p.value}</title></circle>
      </g>)}
      <text x="64" y="229" fill="#9eafbd" fontSize="10">{data[0].label}</text>
      <text x="654" y="229" fill="#9eafbd" fontSize="10" textAnchor="end">{data[data.length-1].label}</text>
    </svg>
    <p className="small muted" aria-live="polite">{selected ? selected.label + ': ' + amount(selected.value) + ' ' + unit : 'Hover or focus a point to inspect its exact value.'}</p>
    {data.length !== points.length && <p className="small muted">Values outside the chart numeric range were omitted.</p>}
  </figure>;
}
