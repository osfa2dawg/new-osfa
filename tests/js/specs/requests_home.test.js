// templates/info_requests/home.html — request list table, delete and sign.
import { afterEach, describe, expect, it } from 'vitest';
import { closeAll, flush, loadPage } from '../harness.js';
import { CURRENT_USER, apiRequest, apiUser, link } from '../fixtures.js';

afterEach(closeAll);

const me = apiUser({ id: CURRENT_USER.id });
const other = apiUser({ id: 2 });

async function open(requests, { routes, ...options } = {}) {
  const page = loadPage('requests_home', {
    url: 'http://localhost/requests/',
    routes: { 'GET /api/requests': { body: requests }, ...routes },
    ...options,
  });
  await flush();
  return page;
}

const rows = (document) => [...document.querySelectorAll('#table-body tr')];

describe('request table', () => {
  it('renders one row per request with its fields', async () => {
    const { document } = await open([
      apiRequest({ id: 1, number: 20260001, subject: 'First', priority: 'H', source: 'BOR', department: 'Loans' }),
      apiRequest({ id: 2, number: 20260002, subject: 'Second' }),
    ]);

    const [first, second] = rows(document);
    expect(rows(document)).toHaveLength(2);
    const cells = [...first.querySelectorAll('td')].map((td) => td.textContent.trim());
    expect(cells.slice(0, 3)).toEqual(['P', '20260001', 'First']);
    expect(cells.slice(4, 7)).toEqual(['H', 'BOR', 'Loans']);
    expect(second.textContent).toContain('Second');
  });

  it('links each row to view/edit forms', async () => {
    const { document } = await open([apiRequest({ id: 9 })]);
    const hrefs = [...rows(document)[0].querySelectorAll('a')].map((a) => a.getAttribute('href'));
    expect(hrefs).toContain('/requests/form/view/9');
    expect(hrefs).toContain('/requests/form/edit/9');
  });

  it('shows approved flag as 0/1', async () => {
    const { document } = await open([apiRequest({ approved: false }), apiRequest({ id: 6, approved: true })]);
    const approvedCells = rows(document).map((r) => r.querySelectorAll('td')[7].textContent);
    expect(approvedCells).toEqual(['0', '1']);
  });

  it('shows "Signed" when nobody is pending', async () => {
    const { document } = await open([
      apiRequest({ osfarequestuser_set: [link(other, '2026-01-01T00:00:00Z')] }),
    ]);
    expect(rows(document)[0].lastElementChild.textContent.trim()).toBe('Signed');
  });

  it('counts pending signatures', async () => {
    const { document } = await open([
      apiRequest({ osfarequestuser_set: [link(other), link(apiUser({ id: 3 })), link(apiUser({ id: 4 }), '2026-01-01')] }),
    ]);
    expect(rows(document)[0].lastElementChild.textContent.replace(/\s+/g, ' ').trim()).toBe('2 Pending');
  });

  it("offers a Sign button only on rows awaiting the current user's signature", async () => {
    const { document } = await open([
      apiRequest({ id: 1, osfarequestuser_set: [link(me)] }),
      apiRequest({ id: 2, osfarequestuser_set: [link(me, '2026-01-01')] }),
      apiRequest({ id: 3, osfarequestuser_set: [link(other)] }),
    ]);

    const buttons = [...document.querySelectorAll('.sign-button')];
    expect(buttons.map((b) => b.dataset.requestId)).toEqual(['1']);
    expect(buttons[0].dataset.userId).toBe(String(CURRENT_USER.id));
  });

  it('shows an empty-state row', async () => {
    const { document } = await open([]);
    expect(document.querySelector('#table-body').textContent).toContain('No items found.');
  });

  it('shows an error row when the API fails', async () => {
    const { document } = await open(null, { routes: { 'GET /api/requests': { status: 500 } } });
    expect(document.querySelector('#table-body').textContent).toContain('Could not load requests at this time.');
  });
});

describe('delete', () => {
  it('does nothing when the user cancels the confirm', async () => {
    const { document, fetch } = await open([apiRequest({ id: 4 })], { confirm: () => false });

    document.querySelector('.delete-request i').click();
    await flush();

    expect(fetch.calls.filter((c) => c.method === 'DELETE')).toHaveLength(0);
  });

  it('sends DELETE with the CSRF token then reloads the table', async () => {
    let list = [apiRequest({ id: 4 })];
    const { document, fetch } = await open(null, {
      routes: {
        'GET /api/requests': () => ({ body: list }),
        'DELETE /api/requests/4': () => { list = []; return { status: 204 }; },
      },
    });

    document.querySelector('.delete-request').click();
    await flush();

    const del = fetch.calls.find((c) => c.method === 'DELETE');
    expect(del.url).toBe('/api/requests/4');
    expect(del.headers['X-CSRFToken']).toBe(document.querySelector('[name=csrfmiddlewaretoken]').value);
    expect(document.querySelector('#table-body').textContent).toContain('No items found.');
  });
});

describe('sign', () => {
  it('POSTs the signature and refreshes the table', async () => {
    let signed = null;
    const { document, fetch } = await open(null, {
      routes: {
        'GET /api/requests': () => ({ body: [apiRequest({ id: 1, osfarequestuser_set: [link(me, signed)] })] }),
        [`POST /api/requests/signature/1/${CURRENT_USER.id}`]: () => {
          signed = '2026-01-01T00:00:00Z';
          return { body: { status: 'ok' } };
        },
      },
    });

    document.querySelector('.sign-button').click();
    await flush();

    const post = fetch.calls.find((c) => c.method === 'POST');
    expect(post.headers['X-CSRFToken']).toBeTruthy();
    expect(document.querySelector('.sign-button')).toBeNull();
    expect(rows(document)[0].lastElementChild.textContent.trim()).toBe('Signed');
  });

  it('re-enables the button if signing fails', async () => {
    const { document } = await open([apiRequest({ id: 1, osfarequestuser_set: [link(me)] })], {
      routes: { [`POST /api/requests/signature/1/${CURRENT_USER.id}`]: { status: 500 } },
    });
    const button = document.querySelector('.sign-button');

    button.click();
    expect(button.disabled).toBe(true);
    expect(button.textContent).toContain('Signing...');
    await flush();

    expect(button.disabled).toBe(false);
    expect(button.textContent).toContain('Sign');
    expect(button.textContent).not.toContain('Signing');
  });
});
