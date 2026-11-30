// templates/info_home/employee_directory.html
import { afterEach, describe, expect, it } from 'vitest';
import { closeAll, flush, loadPage } from '../harness.js';
import { apiUser } from '../fixtures.js';

afterEach(closeAll);

const groups = [
  { user_type: 'Staff', users: [{ id: 1, first_name: 'Ann', last_name: 'Lee' }, { id: 2, first_name: 'Bo', last_name: '' }] },
  { user_type: 'Students', users: [{ id: 3, first_name: 'Cy', last_name: 'Day' }] },
];

async function open(routes) {
  const page = loadPage('employee_directory', { url: 'http://localhost/employee-directory/', routes });
  await flush();
  return page;
}

const detailRows = (document) =>
  Object.fromEntries([...document.querySelectorAll('#user-detail tr')].map((tr) => [
    tr.querySelector('th').textContent.replace(':', '').trim(),
    tr.querySelector('td').textContent.trim(),
  ]));

describe('directory columns', () => {
  it('renders an equal-width card per user type with a button per person', async () => {
    const { document } = await open({ 'GET /api/users/by-user-type': { body: groups } });

    const columns = [...document.querySelectorAll('#table-directory > div')];
    expect(columns.map((c) => c.querySelector('.card-header').textContent)).toEqual(['Staff', 'Students']);
    expect(columns.map((c) => c.style.width)).toEqual(['50%', '50%']);
    expect([...columns[0].querySelectorAll('button')].map((b) => b.textContent)).toEqual(['Ann Lee', 'Bo']);
  });

  it('shows an error when the directory cannot be loaded', async () => {
    const { document } = await open({ 'GET /api/users/by-user-type': { status: 500 } });
    expect(document.querySelector('#user-detail').textContent).toContain('Could not load employee contact info');
  });
});

describe('selected user card', () => {
  it('fetches and shows the clicked person', async () => {
    const { document, fetch } = await open({
      'GET /api/users/by-user-type': { body: groups },
      'GET /api/users/3': {
        body: apiUser({ id: 3, username: 'cday', first_name: 'Cy', last_name: 'Day', email: 'cy@x.edu', phone_number: '555', isRequestor: true, live_status: 'At Desk' }),
      },
    });

    [...document.querySelectorAll('#table-directory button')].find((b) => b.textContent === 'Cy Day').click();
    await flush();

    expect(fetch.calls.at(-1).url).toBe('/api/users/3');
    expect(detailRows(document)).toMatchObject({
      ID: '3',
      Name: 'Cy Day',
      Username: 'cday',
      Email: 'cy@x.edu',
      'Phone Number': '555',
      'Is Requestor': 'true',
      'Is Requestor Admin': 'N/A',
      'Live Status': 'At Desk',
    });
  });

  it('shows an error when the person cannot be loaded', async () => {
    const { document } = await open({ 'GET /api/users/by-user-type': { body: groups } });
    document.querySelector('#table-directory button').click();
    await flush();
    expect(document.querySelector('#user-detail').textContent).toContain('Could not load the selected user record.');
  });

  // The page reads `user.department`, but the API field is `department_name`.
  it.fails('KNOWN BUG: shows the department name', async () => {
    const { document } = await open({
      'GET /api/users/by-user-type': { body: groups },
      'GET /api/users/1': { body: apiUser({ id: 1, department_name: 'Loans' }) },
    });
    document.querySelector('#table-directory button').click();
    await flush();
    expect(detailRows(document).Department).toBe('Loans');
  });
});
