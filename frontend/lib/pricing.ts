export type BondTerms = {
  bond_id: string;
  currency: string;
  kind: 'fixed_rate' | 'zero_coupon';
  face_value: string;
  coupon_rate: string;
  issue_date: string;
  maturity_date: string;
  frequency: string;
  day_count: string;
  business_day?: string;
  redemption_factor?: string;
  calendar_id?: string;
  end_of_month?: boolean;
  first_coupon_date?: string;
  penultimate_coupon_date?: string;
};

export type MarketSnapshot = {
  snapshot_id: string;
  as_of_date: string;
  currency: string;
  source: string;
  day_count: string;
  rate_convention: { compounding: string; frequency?: string };
  points: { maturity_date: string; zero_rate: string }[];
  extrapolation?: string;
};

export type PricingRequest = {
  bond: BondTerms;
  valuation_date: string;
  settlement_date: string;
  yield_rate?: string;
  yield_frequency?: string;
  market?: MarketSnapshot;
  credit_spread?: string;
};

export type CashFlow = {
  accrual_start: string;
  accrual_end: string;
  payment_date: string;
  coupon: string;
  principal: string;
  total: string;
  year_fraction: string;
  discount_time: string;
  discount_factor: string;
  present_value: string;
};

export type PricingResult = {
  bond_id: string;
  currency: string;
  settlement_date: string;
  pricing_mode: 'yield' | 'curve';
  market_source?: string;
  market_snapshot_id?: string;
  clean_price: string;
  dirty_price: string;
  accrued_interest: string;
  clean_per_100: string;
  dirty_per_100: string;
  cashflows: CashFlow[];
};

// Keep decimal strings intact, including in the display and download.
export function amount(value: string): string {
  const [whole, fraction] = value.split('.');
  return whole.replace(/\B(?=(\d{3})+(?!\d))/g, ',') + (fraction ? '.' + fraction : '');
}

export function previewAmount(value: string): string {
  const [whole, fraction] = value.split('.');
  return amount(whole + (fraction ? '.' + fraction.slice(0, 4) : '')) +
    (fraction && fraction.length > 4 ? '…' : '');
}

export function csvFor(result: PricingResult): string {
  const keys = ['payment_date', 'accrual_start', 'accrual_end', 'coupon', 'principal',
    'total', 'year_fraction', 'discount_time', 'discount_factor', 'present_value'] as const;
  return [keys.join(','), ...result.cashflows.map(row => keys.map(key => row[key]).join(','))].join('\n');
}
