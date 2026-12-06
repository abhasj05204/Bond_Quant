const { test, expect } = require('@playwright/test');
const base = 'http://localhost:3000';

test('overview links and every analytics module use real backend results', async ({ page }) => {
  await page.goto(base);
  await expect(page.getByRole('status')).toContainText('API online');
  await expect(page.getByRole('navigation').getByRole('link')).toHaveCount(8);
  const routes = [
    ['/cashflows','Generate cash flows','Contractual payments', '/v1/cashflows'],
    ['/curve','Calculate curve','Curve results', '/v1/curve'],
    ['/risk','Calculate risk','Analytical risk', '/v1/risk'],
    ['/scenarios','Run scenarios','Shock results', '/v1/scenarios'],
    ['/demand','Estimate elasticity','Demand scenarios', '/v1/demand'],
    ['/batch','Run batch pricing','Batch results', '/v1/batch'],
  ];
  for (const [route, button, region, endpoint] of routes) {
    await page.goto(base+route);
    await expect(page.getByRole('navigation').locator('[aria-current=page]')).toHaveAttribute('href',route);
    const responsePromise=page.waitForResponse(r=>r.url().endsWith(endpoint)&&r.request().method()==='POST');
    await page.getByRole('button',{name:button,exact:true}).click();
    expect((await responsePromise).ok()).toBeTruthy();
    await expect(page.getByRole('region',{name:region})).toBeVisible();
    await page.setViewportSize({width:390,height:844});
    expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
    await page.setViewportSize({width:1280,height:900});
  }
});

test('curve editing, yield solving and batch error isolation', async ({page})=>{
  await page.goto(base+'/curve');
  await page.getByLabel('Zero rate 2').fill('0.075');
  await page.getByRole('button',{name:'Calculate curve'}).click();
  await expect(page.getByRole('region',{name:'Curve results'})).toContainText('0.075');
  await page.getByLabel('Chart series').selectOption('discount_factor');
  await expect(page.getByRole('img',{name:'Interpolated term structure'})).toBeVisible();
  await page.goto(base+'/pricing');
  await page.getByRole('button',{name:'Solve yield'}).click();
  await expect(page.getByText('Implied annual yield')).toBeVisible();
  await page.goto(base+'/batch');
  await page.getByLabel('Pricing requests JSON array').fill(JSON.stringify([require('../lib/samples.json').fixed_rate,{}]));
  await page.getByRole('button',{name:'Run batch pricing'}).click();
  await expect(page.getByRole('region',{name:'Batch results'})).toBeVisible();
  await page.getByLabel('Filter results').selectOption('error');
  await expect(page.getByText('1 matching rows')).toBeVisible();
  await expect(page.getByRole('region',{name:'Batch results'})).toContainText('missing fields');
});

test('portfolio editor rejects ambiguous and rounded inputs before sending', async ({page})=>{
  await page.goto(base+'/batch');
  for(const [raw,message] of [
    ['[{"bond":{},"bond":{}}]','Duplicate JSON field'],
    ['[{"face_value":0.1234567890123456789}]','Use quoted strings'],
    ['['.repeat(34)+'0'+']'.repeat(34),'JSON nesting'],
  ]){
    await page.getByLabel('Pricing requests JSON array').fill(raw);
    await page.getByRole('button',{name:'Run batch pricing'}).click();
    await expect(page.getByRole('alert').filter({hasText:'Analysis failed'})).toContainText(message);
  }
});
