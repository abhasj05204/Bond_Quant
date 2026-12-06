import type { FormEvent } from 'react';
import type { BondTerms, PricingRequest } from '../lib/pricing';
import presets from '../lib/samples.json';

const frequencies = ['annual', 'semiannual', 'quarterly', 'monthly'];
const dayCounts = ['ACT/360', 'ACT/365F', 'ACT/ACT ISDA', 'ACT/ACT ICMA', '30/360 US', '30E/360'];
const businessDays = ['unadjusted', 'following', 'modified_following', 'preceding', 'modified_preceding'];

function Field({ label, value, onChange, type = 'text', options, required = true }: {
  label: string; value: string; onChange: (value: string) => void;
  type?: string; options?: string[]; required?: boolean;
}) {
  return <label className="field"><span>{label}</span>{options ?
    <select value={value} onChange={e => onChange(e.target.value)}>
      {options.map(option => <option key={option} value={option}>{option.replaceAll('_', ' ')}</option>)}
    </select> :
    <input type={type} required={required} value={value} onChange={e => onChange(e.target.value)} />
  }</label>;
}

export function BondForm({ value, onChange, onSubmit, busy, submitLabel = 'Calculate bond price' }: {
  value: PricingRequest; onChange: (value: PricingRequest) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void; busy: boolean; submitLabel?: string;
}) {
  const bond = value.bond;
  const zero = bond.kind === 'zero_coupon';
  function updateBond<K extends keyof BondTerms>(key: K, next: BondTerms[K]) {
    onChange({ ...value, bond: { ...bond, [key]: next } });
  }
  function updateRequest<K extends keyof PricingRequest>(key: K, next: PricingRequest[K]) {
    onChange({ ...value, [key]: next });
  }
  function setKind(kind: string) {
    if (kind === 'zero_coupon') {
      const { first_coupon_date, penultimate_coupon_date, ...rest } = bond;
      onChange({ ...value, bond: { ...rest, kind, coupon_rate: '0', frequency: 'none',
        end_of_month: false, day_count: bond.day_count === 'ACT/ACT ICMA' ? 'ACT/365F' : bond.day_count } });
    } else {
      onChange({ ...value, bond: { ...bond, kind: 'fixed_rate', coupon_rate: '0.08', frequency: 'semiannual' } });
    }
  }
  function setMode(mode: string) {
    const { market, credit_spread, yield_rate, yield_frequency, ...rest } = value;
    onChange(mode === 'curve'
      ? { ...rest, market: { ...presets.fixed_rate_curve.market, currency: presets.fixed_rate_curve.market.currency }, credit_spread: '0' }
      : { ...rest, yield_rate: '0.10' });
  }
  return <form className="panel form-panel" onSubmit={onSubmit}>
    <div className="panel-heading"><div><p className="eyebrow">01 / INPUT</p><h2>Bond configuration</h2></div></div>
    <div className="preset-bar">
      {([['fixed_rate', 'Fixed rate'], ['zero_coupon_yield', 'Zero coupon'],
        ['irregular_coupon', 'Irregular coupon'], ['fixed_rate_curve', 'Market curve']] as const).map(([key, label]) =>
        <button type="button" className="preset" key={key} onClick={() => onChange(structuredClone(presets[key]) as PricingRequest)}>{label}</button>)}
    </div>
    <p className="muted small">Presets use synthetic data. Rates are annual fractions (0.08 = 8%).</p>
    <fieldset><legend>Instrument terms</legend><div className="fields">
      <Field label="Bond ID" value={bond.bond_id} onChange={v => updateBond('bond_id', v)} />
      <Field label="Currency" value={bond.currency} onChange={v => updateBond('currency', v.toUpperCase())} />
      <Field label="Instrument type" value={bond.kind} options={['fixed_rate', 'zero_coupon']} onChange={setKind} />
      <Field label="Face value" value={bond.face_value} onChange={v => updateBond('face_value', v)} />
      {!zero && <><Field label="Coupon rate" value={bond.coupon_rate} onChange={v => updateBond('coupon_rate', v)} />
      <Field label="Payment frequency" value={bond.frequency} options={frequencies} onChange={v => updateBond('frequency', v)} /></>}
      <Field label="Issue date" type="date" value={bond.issue_date} onChange={v => updateBond('issue_date', v)} />
      <Field label="Maturity date" type="date" value={bond.maturity_date} onChange={v => updateBond('maturity_date', v)} />
      <Field label="Day count" value={bond.day_count} options={zero ? dayCounts.filter(d => d !== 'ACT/ACT ICMA') : dayCounts} onChange={v => updateBond('day_count', v)} />
      <Field label="Business day" value={bond.business_day ?? 'unadjusted'} options={businessDays} onChange={v => updateBond('business_day', v)} />
      <Field label="Redemption factor" value={bond.redemption_factor ?? '1'} onChange={v => updateBond('redemption_factor', v)} />
    </div>
    {!zero && <details><summary>Irregular coupon conventions</summary><div className="fields">
      <Field label="First coupon date" type="date" required={false} value={bond.first_coupon_date ?? ''} onChange={v => updateBond('first_coupon_date', v || undefined)} />
      <Field label="Penultimate coupon date" type="date" required={false} value={bond.penultimate_coupon_date ?? ''} onChange={v => updateBond('penultimate_coupon_date', v || undefined)} />
      <label className="check"><input type="checkbox" checked={bond.end_of_month ?? false} onChange={e => updateBond('end_of_month', e.target.checked)} /> End of month</label>
    </div></details>}
    </fieldset>
    <fieldset><legend>Valuation assumptions</legend><div className="fields">
      <Field label="Valuation date" type="date" value={value.valuation_date} onChange={v => updateRequest('valuation_date', v)} />
      <Field label="Settlement date" type="date" value={value.settlement_date} onChange={v => updateRequest('settlement_date', v)} />
      <Field label="Pricing mode" value={value.market ? 'curve' : 'yield'} options={['yield', 'curve']} onChange={setMode} />
      {value.market ? <Field label="Credit spread" value={value.credit_spread ?? '0'} onChange={v => updateRequest('credit_spread', v)} /> :
        <Field label="Yield rate" value={value.yield_rate ?? ''} onChange={v => updateRequest('yield_rate', v)} />}
    </div>
    {value.market && <div className="market-note"><strong>{value.market.snapshot_id}</strong><p>Synthetic curve · {value.market.currency} · {value.market.as_of_date}</p>
      <div className="curve-points">{value.market.points.map(point => <span key={point.maturity_date}>{point.maturity_date} <b>{point.zero_rate}</b></span>)}</div>
      <p className="small">This fixed INR curve requires an INR bond and a valuation date on or after the snapshot. Custom curves belong to the analytics workspace.</p>
    </div>}
    </fieldset>
    <button className="primary" type="submit" disabled={busy}>{busy ? 'Calculating valuation…' : submitLabel} <span aria-hidden="true">→</span></button>
  </form>;
}
