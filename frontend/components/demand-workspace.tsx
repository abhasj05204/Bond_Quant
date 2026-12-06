'use client';
import { useState } from 'react';
import { Heading, Input, JsonEditor, readJson, ErrorNotice, Metrics, Table, Plot, Export, useAnalysis } from './analysis-ui';
import sample from '../lib/demand-sample.json';
import presets from '../lib/samples.json';

type DemandResult = {model:{elasticity:string;r_squared:string|null;log_residual_rmse:string;slope_standard_error:string;sample_count:number;price_basis:string;source:string};base_price:string;base_quantity:string;baseline_extrapolated:boolean;endpoint_arc_elasticity:string|null;scenarios:{price_change_pct:string;price?:string;quantity?:string;quantity_change_pct?:string;extrapolated?:boolean;error?:{message:string}}[]};

export function DemandWorkspace(){
  const [dataset,setDataset]=useState(JSON.stringify(sample,null,2));
  const [bond,setBond]=useState(JSON.stringify(presets.fixed_rate,null,2));
  const [mode,setMode]=useState('manual price');
  const [price,setPrice]=useState('100');
  const [changes,setChanges]=useState('-10,-5,0,5,10');
  const [extrapolate,setExtrapolate]=useState(false);
  const [error,setError]=useState('');
  const analysis=useAnalysis<DemandResult>();
  function reset(){analysis.clear();setError('');}
  return <><Heading title="Demand elasticity" description="Fit a constant-elasticity log-log model and explore demand sensitivity. Observational estimates are not causal forecasts."/>
    <ErrorNotice error={error||analysis.error}/>
    <div className="workstation-grid">
      <form className="panel" onSubmit={e=>{e.preventDefault();reset();try{void analysis.run('/v1/demand',{dataset:readJson(dataset),changes:changes.split(',').map(x=>x.trim()),extrapolate,...(mode==='bond valuation'?{request:readJson(bond)}:{price})});}catch(err){setError(err instanceof Error?err.message:'Invalid JSON');}}}>
        <div className="panel-heading"><h2>Demand observations</h2><button type="button" className="secondary" onClick={()=>{setDataset(JSON.stringify(sample,null,2));reset();}}>Reset dataset</button></div>
        <JsonEditor label="Demand dataset JSON" value={dataset} onChange={v=>{setDataset(v);reset();}}/>
        <fieldset><legend>Scenario assumptions</legend>
          <Input label="Price source" value={mode} options={['manual price','bond valuation']} onChange={v=>{setMode(v);reset();}}/>
          {mode==='manual price'?<Input label="Base price per 100" value={price} onChange={v=>{setPrice(v);reset();}}/>:<JsonEditor label="Bond request JSON" value={bond} onChange={v=>{setBond(v);reset();}}/>}
          <Input label="Price changes (%)" value={changes} onChange={v=>{setChanges(v);reset();}}/>
          <label className="check"><input type="checkbox" checked={extrapolate} onChange={e=>{setExtrapolate(e.target.checked);reset();}}/> Allow extrapolation outside observed prices</label>
        </fieldset><button className="primary" disabled={analysis.busy}>{analysis.busy?'Estimating…':'Estimate elasticity'}</button>
      </form>
      <section className="panel" aria-busy={analysis.busy}><div className="panel-heading"><h2>Demand model results</h2>{analysis.result&&<Export value={analysis.result} name="demand-analysis"/>}</div>
        {analysis.result?<><Metrics items={[['Elasticity',analysis.result.model.elasticity],['Log-space R²',analysis.result.model.r_squared],['Log residual RMSE',analysis.result.model.log_residual_rmse],['Slope standard error',analysis.result.model.slope_standard_error],['Observations',analysis.result.model.sample_count],['Arc elasticity',analysis.result.endpoint_arc_elasticity],['Base price',analysis.result.base_price],['Base quantity',analysis.result.base_quantity]]}/>
          <p className="small muted">Source: {analysis.result.model.source} · {analysis.result.model.price_basis}{analysis.result.baseline_extrapolated?' · Baseline extrapolated':''}</p>
          <Plot title="Fitted demand scenarios" unit="Quantity" numericX points={analysis.result.scenarios.filter(r=>!r.error).sort((a,b)=>Number(a.price)-Number(b.price)).map(r=>({label:r.price!,x:Number(r.price),value:r.quantity!}))}/>
          <Table label="Demand scenarios" columns={['Price change %','Price','Quantity','Quantity change %','Status']} rows={analysis.result.scenarios.map(r=>[r.price_change_pct,r.price??'—',r.quantity??'—',r.quantity_change_pct??'—',r.error?.message??(r.extrapolated?'Extrapolated':'Within range')])}/>
        </>:<p className="muted">Estimate the model to view diagnostics and scenarios.</p>}
      </section>
    </div></>;
}
