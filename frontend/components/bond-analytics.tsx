'use client';

import { useState, type FormEvent } from 'react';
import { BondForm } from './bond-form';
import { Heading, ErrorNotice, Input, Metrics, Export, Table, Plot, useAnalysis } from './analysis-ui';
import { amount, type PricingRequest, type CashFlow } from '../lib/pricing';
import presets from '../lib/samples.json';

type Amounts = { clean_price: string; dirty_price: string; accrued_interest: string };
type Schedule = { currency: string; remaining_coupon: string; remaining_principal: string; remaining_total: string; accrued_interest: string; cashflows: CashFlow[] };
type Risk = { currency: string; baseline: Amounts; effective_duration: string; effective_convexity: string; dv01: string; pv01: string; up_price: string; down_price: string; bump_bps: string; analytical: Record<string,string> | null };
type Scenario = { shock_bps: string; dirty_price?: string; clean_price?: string; price_change?: string; change_pct?: string; error?: {message: string} };
type Stress = { baseline: Amounts; scenarios: Scenario[] };
type Yield = { yield_rate: string; iterations: number; price_residual: string };

export function BondAnalytics({ mode }: { mode: 'cashflows' | 'risk' | 'scenarios' }) {
  const [request, setRequest] = useState<PricingRequest>(() => structuredClone(presets.fixed_rate) as PricingRequest);
  const [axis, setAxis] = useState('rate');
  const [bump, setBump] = useState('1');
  const [shocks, setShocks] = useState('-100,-50,-25,0,25,50,100');
  const analysis = useAnalysis<Schedule | Risk | Stress>();
  const titles = { cashflows: 'Cash-flow analysis', risk: 'Risk analytics', scenarios: 'Scenario analysis' };
  const descriptions = { cashflows: 'Inspect remaining contractual payments and accrued interest.', risk: 'Measure price sensitivity to rate or credit-spread changes.', scenarios: 'Reprice the instrument across a user-defined shock grid.' };
  function change(next: PricingRequest) { setRequest(next); if (!next.market) setAxis('rate'); analysis.clear(); }
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const extra = mode === 'risk' ? { axis, bump_bps: bump } :
      mode === 'scenarios' ? { axis, shocks: shocks.split(',').map(x => x.trim()) } : {};
    void analysis.run('/v1/' + mode, { request, ...extra });
  }
  return <><Heading title={titles[mode]} description={descriptions[mode]} />
    <ErrorNotice error={analysis.error}/>
    <div className="workstation-grid">
      <div className="results">
        {mode !== 'cashflows' && <section className="panel"><h2>Shock assumptions</h2><div className="fields assumptions">
          <Input label="Shock axis" value={axis} options={request.market ? ['rate','spread'] : ['rate']} onChange={v => {setAxis(v);analysis.clear();}}/>
          {mode === 'risk' ? <Input label="Bump (basis points)" value={bump} onChange={v=>{setBump(v);analysis.clear();}}/> :
            <Input label="Shocks (comma-separated bps)" value={shocks} onChange={v=>{setShocks(v);analysis.clear();}}/>}
        </div></section>}
        <BondForm value={request} onChange={change} onSubmit={submit} busy={analysis.busy} submitLabel={mode === 'cashflows' ? 'Generate cash flows' : mode === 'risk' ? 'Calculate risk' : 'Run scenarios'}/>
      </div>
      <section className="panel" aria-busy={analysis.busy}><div className="panel-heading"><h2>Analysis results</h2>{analysis.result && <Export value={analysis.result} name={mode}/>}</div>
        {!analysis.result ? <p className="muted">{analysis.busy ? 'Computing…' : 'Submit the instrument to view results.'}</p> :
          mode === 'cashflows' ? <ScheduleResult data={analysis.result as Schedule}/> :
          mode === 'risk' ? <RiskResult data={analysis.result as Risk}/> :
          <StressResult data={analysis.result as Stress} currency={request.bond.currency}/>}
      </section>
    </div>
  </>;
}

function ScheduleResult({ data }: { data: Schedule }) {
  const [series, setSeries] = useState('total');
  return <><Metrics items={[['Remaining coupon',data.remaining_coupon,data.currency],['Remaining principal',data.remaining_principal,data.currency],['Remaining total',data.remaining_total,data.currency],['Accrued interest',data.accrued_interest,data.currency]]}/>
    <Input label="Chart series" value={series} options={['total','coupon','principal']} onChange={setSeries}/>
    <Plot title="Contractual payments" unit={data.currency} mode="bar" numericX points={data.cashflows.map(r=>({label:r.payment_date,x:Date.parse(r.payment_date),value:r[series as 'total'|'coupon'|'principal']}))}/>
    <Table label="Contractual payments" columns={['Payment date','Accrual start','Accrual end','Coupon','Principal','Total','Year fraction']} rows={data.cashflows.map(r=>[r.payment_date,r.accrual_start,r.accrual_end,amount(r.coupon),amount(r.principal),amount(r.total),r.year_fraction])}/>
  </>;
}
function RiskResult({ data }: { data: Risk }) {
  return <><Metrics items={[['Effective duration',data.effective_duration,'Years'],['Effective convexity',data.effective_convexity],['DV01',data.dv01,data.currency],['PV01',data.pv01,data.currency],['Baseline dirty price',data.baseline.dirty_price,data.currency]]}/>
    <Plot title="Sensitivity around baseline" unit={data.currency} points={[{label:'−'+data.bump_bps+' bp',value:data.down_price},{label:'0 bp',value:data.baseline.dirty_price},{label:'+'+data.bump_bps+' bp',value:data.up_price}]}/>
    {data.analytical && <><h3>Analytical measures</h3><Table label="Analytical risk" columns={['Measure','Exact value']} rows={Object.entries(data.analytical).map(([k,v])=>[k.replaceAll('_',' '),String(v)])}/></>}
  </>;
}
function StressResult({ data, currency }: { data: Stress; currency: string }) {
  const [series,setSeries] = useState('dirty_price');
  const rows = data.scenarios;
  return <><Metrics items={[['Baseline dirty price',data.baseline.dirty_price,currency],['Scenarios',rows.length],['Successful',rows.filter(r=>!r.error).length]]}/>
    <Input label="Chart series" value={series} options={['dirty_price','change_pct']} onChange={setSeries}/>
    <Plot title="Shock response" unit={series==='change_pct'?'%':currency} numericX points={rows.filter(r=>!r.error).sort((a,b)=>Number(a.shock_bps)-Number(b.shock_bps)).map(r=>({label:r.shock_bps+' bp',x:Number(r.shock_bps),value:r[series as 'dirty_price'|'change_pct']!}))}/>
    <Table label="Shock results" columns={['Shock (bp)','Clean price','Dirty price','Change','Change %','Status']} rows={rows.map(r=>[r.shock_bps,r.clean_price??'—',r.dirty_price??'—',r.price_change??'—',r.change_pct??'—',r.error?.message??'OK'])}/>
  </>;
}

export function YieldSolver({ request }: { request: PricingRequest }) {
  const [target,setTarget] = useState('10000');
  const [basis,setBasis] = useState('clean');
  const analysis = useAnalysis<Yield>();
  if (request.market) return <p className="small muted">Yield inversion is available for flat-yield requests only.</p>;
  return <section className="panel"><h2>Implied yield solver</h2><p className="small muted">Target price is in bond currency, not per 100 face value.</p>
    <form onSubmit={e=>{e.preventDefault();void analysis.run('/v1/yield',{request,target_price:target,clean:basis==='clean'});}}>
      <div className="fields assumptions"><Input label="Target price" value={target} onChange={v=>{setTarget(v);analysis.clear();}}/><Input label="Price basis" value={basis} options={['clean','dirty']} onChange={v=>{setBasis(v);analysis.clear();}}/></div>
      <button className="primary" disabled={analysis.busy}>{analysis.busy?'Solving…':'Solve yield'}</button>
    </form><ErrorNotice error={analysis.error}/>
    {analysis.result && <Metrics items={[['Implied annual yield',analysis.result.yield_rate,'Annual fraction'],['Iterations',analysis.result.iterations],['Price residual',analysis.result.price_residual]]}/>}
  </section>;
}
