import { amount, previewAmount, csvFor, type PricingResult } from '../lib/pricing';

function download(name: string, content: string, type: string) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement('a');
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function ValuationResults({ result }: { result: PricingResult | null }) {
  return <div className="results">
    <section className="panel result-panel">
      <div className="panel-heading"><div><p className="eyebrow">02 / OUTPUT</p><h2>Valuation summary</h2></div>
        {result && <span className="status good">Calculated</span>}</div>
      {!result ? <div className="empty"><span className="empty-symbol">∑</span><h3>No valuation yet</h3><p>Configure a bond and calculate its price. Results will appear here directly from the financial engine.</p></div> :
        <>
          <div className="result-meta"><strong>{result.bond_id}</strong><span>{result.currency} · {result.pricing_mode} pricing · Settlement {result.settlement_date}</span></div>
          <div className="metrics">
            {([['Clean price', result.clean_price], ['Dirty price', result.dirty_price],
              ['Accrued interest', result.accrued_interest], ['Clean price / 100', result.clean_per_100],
              ['Dirty price / 100', result.dirty_per_100]]).map(([label, value]) =>
              <div className="metric" key={label}><span>{label}</span><strong title={amount(value)}>{previewAmount(value)}</strong><small>{label.includes('/ 100') ? 'Per 100 face value' : result.currency}</small></div>)}
          </div>
          <p className="small muted">Preview values are truncated for readability. Full decimal values are available in the table and JSON export.</p>
          <div className="export-bar"><button type="button" className="secondary" onClick={() => download('valuation.json', JSON.stringify(result, null, 2), 'application/json')}>Export JSON</button></div>
        </>}
    </section>
    <section className="panel cashflow-panel" id="cashflows">
      <div className="panel-heading"><div><p className="eyebrow">03 / SCHEDULE</p><h2>Discounted cash flows</h2></div>{result && <button className="secondary" type="button" onClick={() => download('cashflows.csv', csvFor(result), 'text/csv')}>Export CSV</button>}</div>
      {!result ? <p className="muted">The payment schedule will appear after valuation.</p> :
        <><p className="small muted">{result.cashflows.length} remaining payments · amounts in {result.currency}</p>
          <div className="table-scroll" tabIndex={0} role="region" aria-label="Discounted cash flows">
            <table><thead><tr>{['Payment date','Coupon','Principal','Total','Year fraction','Discount factor','Present value'].map(label => <th scope="col" key={label}>{label}</th>)}</tr></thead>
              <tbody>{result.cashflows.map((row, i) => <tr key={i}><td>{row.payment_date}</td>{([row.coupon,row.principal,row.total,row.year_fraction,row.discount_factor,row.present_value]).map((v,j) => <td key={j} title={amount(v)}>{amount(v)}</td>)}</tr>)}</tbody>
            </table>
          </div></>}
    </section>
  </div>;
}
