// templates/info_home/notaries.html
import { afterEach, describe, expect, it } from 'vitest';
import { closeAll, flush, loadPage } from '../harness.js';
import { apiUser } from '../fixtures.js';

afterEach(closeAll);

async function open(spec) {
  const page = loadPage('notaries', { url: 'http://localhost/notaries/', routes: { 'GET /api/notaries': spec } });
  await flush();
  return page;
}

const rowTexts = (document) =>
  [...document.querySelectorAll('#table-body tr')].map((tr) => [...tr.cells].map((td) => td.textContent.trim()));

describe('notaries table', () => {
  it('renders name, email, phone and department per notary', async () => {
    const { document } = await open({
      body: [apiUser({ first_name: 'Ann', last_name: 'Lee', email: 'ann@x.edu', phone_number: '555-1234', department_name: 'Loans' })],
    });
    expect(rowTexts(document)).toEqual([['Ann Lee', 'ann@x.edu', '555-1234', 'Loans']]);
  });

  it('shows "-" when a notary has no phone number', async () => {
    const { document } = await open({ body: [apiUser({ phone_number: '', department_name: 'Loans' })] });
    expect(rowTexts(document)[0][2]).toBe('-');
  });

  it('shows an empty-state row', async () => {
    const { document } = await open({ body: [] });
    expect(document.querySelector('#table-body').textContent).toContain('No notaries found.');
  });

  it('shows an error row when the API fails', async () => {
    const { document } = await open({ status: 500 });
    expect(document.querySelector('#table-body').textContent).toContain('Could not load notaries at this time.');
  });

  // The API omits department_name for users without a department (see
  // tests/python/unit/test_models_serializers.py).
  it.fails('KNOWN BUG: notary without a department shows "undefined"', async () => {
    const { document } = await open({ body: [apiUser({ phone_number: '1' })] });
    expect(rowTexts(document)[0][3]).not.toBe('undefined');
  });
});
