'use client';
import { useState } from 'react';
import { Heading, Input, ErrorNotice, Metrics, Table, Plot, Export, useAnalysis } from './analysis-ui';
import type { MarketSnapshot } from '../lib/pricing';
import presets from '../lib/samples.json';

type CurveResult = { snapshot_id:string; currency:string; source:string; points:{date:string;zero_rate:string;discount_factor:string}[] };

export function CurveWorkspace() {
  const [market,setMarket] = useState<MarketSnapshot>(()=>structuredClone(presets.fixed_rate_curve.market));
  const [dates,setDates] = useState('2027-03-01,2028-03-01,2029-03-01,2030-03-01,2032-03-01');
  const [spread,setSpread] = useState('0');
  const [series,setSeries] = useState('zero_rate');
  const analysis=useAnalysis<CurveResult>();
  function update<K extends keyof MarketSnapshot>(key:K,value:MarketSnapshot[K]) {setMarket(m=>({...m,[key]:value}));analysis.clear();}
  function point(index:number,key:'maturity_date'|'zero_rate',value:string) {update('points',market.points.map((p,i)=>i===index?{...p,[key]:value}:p));}
  return <><Heading title="Yield curve analytics" description="Configure a market snapshot, interpolate zero rates and inspect discount factors."/>
    <ErrorNotice error={analysis.error}/>
    <div className="workstation-grid">
      <form className="panel" onSubmit={e=>{e.preventDefault();void analysis.run('/v1/curve',{market,dates:dates.split(',').map(x=>x.trim()),spread});}}>
        <div className="panel-heading"><h2>Market snapshot</h2><button className="secondary" type="button" onClick={()=>{setMarket(structuredClone(presets.fixed_rate_curve.market));setDates('2027-03-01,2028-03-01,2029-03-01,2030-03-01,2032-03-01');setSpread('0');analysis.clear();}}>Reset preset</button></div>
        <div className="fields">
          <Input label="Snapshot ID" value={market.snapshot_id} onChange={v=>update('snapshot_id',v)}/>
          <Input label="As-of date" type="date" value={market.as_of_date} onChange={v=>update('as_of_date',v)}/>
          <Input label="Currency" value={market.currency} onChange={v=>update('currency',v.toUpperCase())}/>
          <Input label="Data source" value={market.source} options={['synthetic','provided']} onChange={v=>update('source',v)}/>
          <Input label="Day count" value={market.day_count} options={['ACT/360','ACT/365F','ACT/ACT ISDA','30/360 US','30E/360']} onChange={v=>update('day_count',v)}/>
          <Input label="Extrapolation" value={market.extrapolation??'reject'} options={['reject','flat_zero']} onChange={v=>update('extrapolation',v)}/>
          <Input label="Compounding" value={market.rate_convention.compounding} options={['continuous','simple','periodic']} onChange={v=>update('rate_convention',v==='periodic'?{compounding:v,frequency:'annual'}:{compounding:v})}/>
          {market.rate_convention.compounding==='periodic'&&<Input label="Compounding frequency" value={market.rate_convention.frequency??'annual'} options={['annual','semiannual','quarterly','monthly']} onChange={v=>update('rate_convention',{compounding:'periodic',frequency:v})}/>}
        </div>
        <fieldset><legend>Curve pillars (ascending maturities)</legend>
          {market.points.map((p,i)=><div className="pillar" key={i}><Input label={'Maturity '+(i+1)} type="date" value={p.maturity_date} onChange={v=>point(i,'maturity_date',v)}/><Input label={'Zero rate '+(i+1)} value={p.zero_rate} onChange={v=>point(i,'zero_rate',v)}/><button type="button" className="secondary" disabled={market.points.length===1} onClick={()=>update('points',market.points.filter((_,j)=>i!==j))}>Remove</button></div>)}
          <button type="button" className="secondary" disabled={market.points.length>=100} onClick={()=>update('points',[...market.points,{maturity_date:'',zero_rate:'0.07'}])}>Add pillar</button>
        </fieldset>
        <fieldset><legend>Query assumptions</legend><Input label="Query dates (comma-separated)" value={dates} onChange={v=>{setDates(v);analysis.clear();}}/><Input label="Spread (annual fraction)" value={spread} onChange={v=>{setSpread(v);analysis.clear();}}/></fieldset>
        <button className="primary" disabled={analysis.busy}>{analysis.busy?'Interpolating…':'Calculate curve'}</button>
      </form>
      <section className="panel" aria-busy={analysis.busy}><div className="panel-heading"><h2>Interpolated curve</h2>{analysis.result&&<Export value={analysis.result} name="yield-curve"/>}</div>
        {analysis.result?<><Metrics items={[['Snapshot',analysis.result.snapshot_id],['Currency',analysis.result.currency],['Query points',analysis.result.points.length]]}/>
        <Input label="Chart series" value={series} options={['zero_rate','discount_factor']} onChange={setSeries}/>
        <Plot title="Interpolated term structure" unit={series==='zero_rate'?'Annual fraction':'Factor'} numericX points={[...analysis.result.points].sort((a,b)=>a.date.localeCompare(b.date)).map(p=>({label:p.date,x:Date.parse(p.date),value:p[series as 'zero_rate'|'discount_factor']}))}/>
        <Table label="Curve results" columns={['Date','Zero rate','Discount factor']} rows={analysis.result.points.map(p=>[p.date,p.zero_rate,p.discount_factor])}/></>:<p className="muted">Submit a market snapshot to view interpolation results.</p>}
      </section>
    </div></>;
}
