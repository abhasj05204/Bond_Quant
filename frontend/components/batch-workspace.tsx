'use client';
import { useRef, useState } from 'react';
import { Heading, Input, JsonEditor, readJson, ErrorNotice, Metrics, Table, Export, useAnalysis } from './analysis-ui';
import { publicDemo, batchLimit } from '../lib/api';
import presets from '../lib/samples.json';
import type { PricingResult } from '../lib/pricing';

type BatchResult = {total:number;succeeded:number;failed:number;results:{index:number;status:string;result?:PricingResult;error?:{message:string}}[]};

export function BatchWorkspace(){
  const initial=()=>JSON.stringify(Object.values(presets),null,2);
  const [requests,setRequests]=useState(initial);
  const editVersion=useRef(0);
  const [workers,setWorkers]=useState('2');
  const [detail,setDetail]=useState(false);
  const [filter,setFilter]=useState('all');
  const [error,setError]=useState('');
  const analysis=useAnalysis<BatchResult>();
  function reset(){analysis.clear();setError('');}
  const rows=analysis.result?.results.filter(r=>filter==='all'||r.status===filter)??[];
  return <><Heading title="Batch pricing" description="Value independent instruments in input order. Each invalid request is reported separately."/>
    <ErrorNotice error={error||analysis.error}/>
    <div className="workstation-grid">
      <form className="panel" onSubmit={e=>{e.preventDefault();reset();try{void analysis.run('/v1/batch',{requests:readJson(requests),workers:Number(workers),include_cashflows:detail});}catch(err){setError(err instanceof Error?err.message:'Invalid JSON');}}}>
        <div className="panel-heading"><h2>Portfolio requests</h2><button className="secondary" type="button" onClick={()=>{editVersion.current++;setRequests(initial());reset();}}>Reset samples</button></div>
        <JsonEditor label="Pricing requests JSON array" value={requests} onChange={v=>{editVersion.current++;setRequests(v);reset();}}/>
        <label className="field assumptions"><span>Import JSON file (max 2 MiB)</span><input type="file" accept=".json,application/json" onChange={async e=>{const file=e.target.files?.[0];if(!file)return;const version=++editVersion.current;reset();if(file.size>2*1024*1024){setError('File exceeds 2 MiB.');return;}try{const text=await file.text();if(version===editVersion.current)setRequests(text);}catch{if(version===editVersion.current)setError('Unable to read file.');}}}/></label>
        <fieldset><legend>Execution settings</legend><Input label="Workers" value={workers} options={publicDemo?['1','2']:['1','2','3','4']} onChange={v=>{setWorkers(v);reset();}}/>
          <label className="check"><input type="checkbox" checked={detail} onChange={e=>{setDetail(e.target.checked);reset();}}/> Include discounted cash flows in export</label>
          <p className="small muted">HTTP limit: {batchLimit.toLocaleString('en-US')} rows and 2 MiB body. Use the CLI for larger portfolios. No cross-currency totals.</p>
        </fieldset><button className="primary" disabled={analysis.busy}>{analysis.busy?'Pricing portfolio…':'Run batch pricing'}</button>
      </form>
      <section className="panel" aria-busy={analysis.busy}><div className="panel-heading"><h2>Portfolio results</h2>{analysis.result&&<Export value={analysis.result} name="batch-pricing"/>}</div>
        {analysis.result?<><Metrics items={[['Total requests',analysis.result.total],['Succeeded',analysis.result.succeeded],['Failed',analysis.result.failed]]}/>
          <Input label="Filter results" value={filter} options={['all','ok','error']} onChange={setFilter}/>
          <p className="small muted">{rows.length} matching rows</p>
          <Table label="Batch results" columns={['Index','Bond ID','Currency','Clean price','Dirty price','Status']} rows={rows.map(r=>[r.index,r.result?.bond_id??'—',r.result?.currency??'—',r.result?.clean_price??'—',r.result?.dirty_price??'—',r.error?.message??'OK'])}/>
        </>:<p className="muted">Submit a portfolio to view per-instrument outcomes.</p>}
      </section>
    </div></>;
}
