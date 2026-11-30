// templates/info_requests/form.html — add / edit / view modes, validation,
// attachments, signing, and the payload sent to /api/requests.
import { afterEach, describe, expect, it } from 'vitest';
import { closeAll, flush, loadPage } from '../harness.js';
import { CURRENT_USER, apiRequest, apiUser, link } from '../fixtures.js';

afterEach(closeAll);

const me = apiUser({ id: CURRENT_USER.id, first_name: 'Tess', last_name: 'Ter', isRequestor: true });
const alice = apiUser({ id: 2, first_name: 'Alice', last_name: 'Adams', isRequestor: true });
const bob = apiUser({ id: 3, first_name: 'Bob', last_name: 'Brown', isRequestor: true });
const boss = apiUser({ id: 9, first_name: 'Big', last_name: 'Boss', isRequestorAdmin: true });

const $ = (document, id) => document.getElementById(id);
const hasError = (el) => el.classList.contains('border-danger');
const today = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

function fillRequired(document) {
  $(document, 'inputSubject').value = '  New report  ';
  $(document, 'inputDeadline').value = '2026-12-01';
  $(document, 'inputPriority').value = 'H';
  $(document, 'inputSource').value = 'OSFA';
  $(document, 'inputDepartment').value = 'Loans';
}

function submit(document) {
  $(document, 'formRequest').dispatchEvent(new document.defaultView.Event('submit', { cancelable: true }));
}

function selectFiles(window, names) {
  const input = window.document.getElementById('fileInput');
  const files = names.map((n) => new window.File([n], n, { type: 'text/plain' }));
  Object.defineProperty(input, 'files', { value: files, configurable: true });
  input.dispatchEvent(new window.Event('change'));
}

const lastCall = (fetch, method) => fetch.calls.filter((c) => c.method === method).at(-1);

async function openEdit(request, { variant = 'form_edit', requestors = [me, alice, bob], routes = {} } = {}) {
  const page = loadPage(variant, {
    url: 'http://localhost/requests/form/edit/5',
    routes: {
      'GET /api/requests/5': () => ({ body: request }),
      'GET /api/users/requestors': { body: requestors },
      'PATCH /api/requests/5': { body: {} },
      ...routes,
    },
  });
  await flush();
  return page;
}

// ------------------------------------------------------------------ helpers

describe('formatSignedDate', () => {
  const { window } = loadPage('form_add');
  const fmt = (v) => window.eval('formatSignedDate')(v);

  it('formats an ISO timestamp as MM/DD/YYYY', () => {
    expect(fmt('2026-03-04T12:00:00Z')).toBe('03/04/2026');
  });
  it('returns empty string for empty input', () => {
    expect(fmt(null)).toBe('');
    expect(fmt('')).toBe('');
  });
  it('returns unparseable input unchanged', () => {
    expect(fmt('not a date')).toBe('not a date');
  });
});

describe('getCSRFToken', () => {
  it('prefers the hidden form input', () => {
    const { window, document } = loadPage('form_add', { cookie: 'csrftoken=fromcookie' });
    expect(window.eval('getCSRFToken()')).toBe(document.querySelector('[name=csrfmiddlewaretoken]').value);
  });
  it('falls back to the csrftoken cookie', () => {
    const { window, document } = loadPage('form_add', { cookie: ['other=1', 'csrftoken=abc%3D'] });
    document.querySelector('[name=csrfmiddlewaretoken]').remove();
    expect(window.eval('getCSRFToken()')).toBe('abc=');
  });
});

// ---------------------------------------------------------------- add mode

describe('add mode', () => {
  const openAdd = (routes = {}) =>
    loadPage('form_add', { url: 'http://localhost/requests/form/add', routes: { 'POST /api/requests/': { status: 201, body: {} }, ...routes } });

  it('pre-fills number, status and today as request date', () => {
    const { document } = openAdd();
    expect($(document, 'inputNumber').value).toBe('2026-0042');
    expect($(document, 'inputNumber').readOnly).toBe(true);
    expect($(document, 'inputStatus').value).toBe('P');
    expect($(document, 'inputRequestDate').value).toBe(today());
  });

  it('hides edit-only sections and the Sign button', () => {
    const { document } = openAdd();
    for (const id of ['containerApprovalAuthority', 'containerRequestingUsers', 'containerDeleteDate', 'cmdSignRequest']) {
      expect($(document, id).style.display, id).toBe('none');
    }
  });

  it('flags every missing required field and does not submit', () => {
    const { document, fetch } = openAdd();
    $(document, 'inputRequestDate').value = '';

    submit(document);

    for (const id of ['inputSubject', 'inputDeadline', 'inputRequestDate', 'inputPriority', 'inputSource', 'inputDepartment']) {
      expect(hasError($(document, id)), id).toBe(true);
    }
    expect(fetch.calls).toHaveLength(0);
  });

  it('accepts ASAP / ANYTIME instead of a deadline date', () => {
    const { document } = openAdd();
    fillRequired(document);
    $(document, 'inputDeadline').value = '';
    $(document, 'radioAnytime').checked = true;

    submit(document);

    expect(hasError($(document, 'inputDeadline'))).toBe(false);
  });

  it('clears previous error highlighting on resubmit', () => {
    const { document } = openAdd();
    submit(document);
    expect(hasError($(document, 'inputSubject'))).toBe(true);

    fillRequired(document);
    submit(document);

    expect(hasError($(document, 'inputSubject'))).toBe(false);
  });

  it('POSTs the form as multipart data and returns to the list', async () => {
    const { document, fetch, navigations } = openAdd();
    fillRequired(document);
    $(document, 'inputDeadline').value = '';
    $(document, 'radioAsap').checked = true;
    $(document, 'inputSynopsis').value = ' details ';

    submit(document);
    await flush();

    const call = lastCall(fetch, 'POST');
    expect(call.url).toBe('/api/requests/');
    expect(call.headers['X-CSRFToken']).toBe(document.querySelector('[name=csrfmiddlewaretoken]').value);
    const body = Object.fromEntries(call.body.entries());
    expect(body).toMatchObject({
      subject: 'New report',
      number: '20260042',
      deadline: '',
      deadline_select: 'ASAP',
      request_date: today(),
      priority: 'H',
      source: 'OSFA',
      department: 'Loans',
      status: 'P',
      comment: 'details',
      complete_date: 'null', // backend keys off this literal string
    });
    expect(body).not.toHaveProperty('remove_attachment_ids');
    expect(navigations).toEqual(['/requests/']);
  });

  it('stays on the page when the save fails', async () => {
    const { document, navigations } = openAdd({ 'POST /api/requests/': { status: 400, body: {} } });
    fillRequired(document);
    submit(document);
    await flush();
    expect(navigations).toEqual([]);
  });

  it('accumulates selected files, lets you remove one, and uploads the rest', async () => {
    const { window, document, fetch } = openAdd();

    selectFiles(window, ['a.txt', 'b.txt']);
    selectFiles(window, ['c.txt']);
    const listed = () => [...document.querySelectorAll('#fileList li')].map((li) => li.textContent.trim());
    expect(listed()).toEqual(['a.txt', 'b.txt', 'c.txt']);

    document.querySelectorAll('#fileList li button')[1].click();
    expect(listed()).toEqual(['a.txt', 'c.txt']);

    fillRequired(document);
    submit(document);
    await flush();

    // new FormData(form) also carries the (now empty) native file input as a
    // nameless part; Django's multipart parser discards parts with no filename.
    const uploaded = lastCall(fetch, 'POST').body.getAll('attachments').map((f) => f.name).filter(Boolean);
    expect(uploaded).toEqual(['a.txt', 'c.txt']);
  });

  it('closes back to the request list', () => {
    const { document, navigations } = openAdd();
    $(document, 'cmdCloseRequest').click();
    expect(navigations).toEqual(['/requests']);
  });

  it.fails('KNOWN BUG: lists requestors to pick from (getRequestors is never called in add mode)', async () => {
    const { document } = loadPage('form_add', { routes: { 'GET /api/users/requestors': { body: [me, alice] } } });
    await flush();
    expect(document.querySelectorAll('[id^=requestorCheck_]').length).toBe(2);
  });
});

// --------------------------------------------------------------- edit mode

describe('edit mode', () => {
  it('loads the request into the form', async () => {
    const { document } = await openEdit(apiRequest({ delete_date: '2027-01-01' }));

    expect($(document, 'inputSubject').value).toBe('Fix the report');
    expect($(document, 'inputNumber').value).toBe('20260005');
    expect($(document, 'inputPriority').value).toBe('H');
    expect($(document, 'inputSource').value).toBe('OSFA');
    expect($(document, 'inputDepartment').value).toBe('Loans');
    expect($(document, 'inputProgram').value).toBe('RPT01');
    expect($(document, 'inputSynopsis').value).toBe('Please hurry');
    expect($(document, 'inputDeadline').value).toBe('2026-02-01');
    expect($(document, 'inputRequestDate').value).toBe('2026-01-15');
    expect($(document, 'inputDeleteDate').value).toBe('2027-01-01');
  });

  it('splits linked users into requestors and approval authority with signature status', async () => {
    const { document } = await openEdit(apiRequest({
      osfarequestuser_set: [link(alice, '2026-03-04T12:00:00Z'), link(bob), link(boss)],
    }));

    const requesting = $(document, 'inputRequestingUsersView').textContent;
    expect(requesting).toContain('Alice Adams [Signed: 03/04/2026]');
    expect(requesting).toContain('Bob Brown [Pending]');
    expect(requesting).not.toContain('Big Boss');
    expect($(document, 'inputApprovalAuthorityView').textContent).toContain('Big Boss [Pending]');
  });

  it('shows "None" when nobody is linked', async () => {
    const { document } = await openEdit(apiRequest());
    expect($(document, 'inputRequestingUsersView').textContent).toBe('None');
    expect($(document, 'inputApprovalAuthorityView').textContent).toBe('None');
  });

  it("shows the Sign button only when the current user's signature is pending", async () => {
    const pending = await openEdit(apiRequest({ osfarequestuser_set: [link(me)] }));
    expect($(pending.document, 'cmdSignRequest').style.display).toBe('');

    const signed = await openEdit(apiRequest({ osfarequestuser_set: [link(me, '2026-01-01T12:00:00Z')] }));
    expect($(signed.document, 'cmdSignRequest').style.display).toBe('none');
  });

  it('renders requestor checkboxes: self locked on, linked users checked, others unchecked', async () => {
    const { document } = await openEdit(apiRequest({ osfarequestuser_set: [link(me), link(alice)] }));

    const box = (u) => $(document, `requestorCheck_${u.id}`);
    expect([box(me).checked, box(me).disabled]).toEqual([true, true]);
    expect([box(alice).checked, box(alice).disabled]).toEqual([true, false]);
    expect([box(bob).checked, box(bob).disabled]).toEqual([false, false]);
  });

  it('does not lock the box for a user who is not a requestor', async () => {
    const { document } = await openEdit(apiRequest(), { variant: 'form_edit_non_requestor' });
    expect($(document, `requestorCheck_${me.id}`).disabled).toBe(false);
  });

  it('PATCHes changes including checked users and removed attachments', async () => {
    const { document, fetch, navigations } = await openEdit(apiRequest({
      osfarequestuser_set: [link(me), link(alice)],
      requests_attachments: [
        { id: 31, original_name: 'keep.pdf', file: '/media/keep.pdf' },
        { id: 32, original_name: 'drop.pdf', file: '/media/drop.pdf' },
      ],
    }));

    const links = [...document.querySelectorAll('#fileList a')];
    expect(links.map((a) => [a.textContent, a.getAttribute('href')])).toEqual([
      ['keep.pdf', '/media/keep.pdf'],
      ['drop.pdf', '/media/drop.pdf'],
    ]);

    document.querySelectorAll('#fileList li button')[1].click(); // remove drop.pdf
    $(document, `requestorCheck_${alice.id}`).checked = false;
    $(document, `requestorCheck_${bob.id}`).checked = true;
    $(document, 'inputSubject').value = 'Changed';
    submit(document);
    await flush();

    const call = lastCall(fetch, 'PATCH');
    expect(call.url).toBe('/api/requests/5');
    expect(call.body.get('subject')).toBe('Changed');
    expect(call.body.get('number')).toBe('20260005');
    expect(JSON.parse(call.body.get('requesting_user_ids')).sort()).toEqual([me.id, bob.id].sort());
    expect(JSON.parse(call.body.get('remove_attachment_ids'))).toEqual([32]);
    expect(navigations).toEqual(['/requests/']);
  });

  it('signs, then reloads the request and hides the Sign button', async () => {
    let signedAt = null;
    const { document, fetch } = await openEdit(null, {
      routes: {
        'GET /api/requests/5': () => ({ body: apiRequest({ osfarequestuser_set: [link(me, signedAt)] }) }),
        [`POST /api/requests/signature/5/${CURRENT_USER.id}`]: () => {
          signedAt = '2026-05-06T12:00:00Z';
          return { body: { status: 'ok' } };
        },
      },
    });
    const sign = $(document, 'cmdSignRequest');
    expect(sign.style.display).toBe('');

    sign.click();
    await flush();

    expect(lastCall(fetch, 'POST').headers['X-CSRFToken']).toBeTruthy();
    expect(sign.style.display).toBe('none');
    expect($(document, 'inputRequestingUsersView').textContent).toContain('[Signed: 05/06/2026]');
    expect(lastCall(fetch, 'PATCH')).toBeUndefined(); // sign click must not submit the form
  });

  it('restores the Sign button when signing fails', async () => {
    const { document } = await openEdit(apiRequest({ osfarequestuser_set: [link(me)] }), {
      routes: { [`POST /api/requests/signature/5/${CURRENT_USER.id}`]: { status: 500 } },
    });
    const sign = $(document, 'cmdSignRequest');

    sign.click();
    await flush();

    expect(sign.disabled).toBe(false);
    expect(sign.textContent.trim()).toBe('Sign');
  });
});

// --------------------------------------------------------------- view mode

describe('view mode', () => {
  it('is read-only with no Save button and no requestor picker', async () => {
    const { document } = loadPage('form_view', {
      routes: { 'GET /api/requests/5': { body: apiRequest() }, 'GET /api/users/requestors': { body: [] } },
    });
    await flush();

    for (const id of ['inputSubject', 'inputProgram', 'inputSynopsis', 'inputDeadline']) {
      expect($(document, id).readOnly, id).toBe(true);
    }
    for (const id of ['inputStatus', 'inputPriority', 'inputSource', 'inputDepartment', 'inputRequestDate']) {
      expect($(document, id).disabled, id).toBe(true);
    }
    expect($(document, 'cmdSaveRequest').style.display).toBe('none');
    expect($(document, 'checkRequestingUsers').style.display).toBe('none');
    expect($(document, 'main_container').classList.contains('col-md-12')).toBe(true);
    expect($(document, 'inputSubject').value).toBe('Fix the report');
  });
});
