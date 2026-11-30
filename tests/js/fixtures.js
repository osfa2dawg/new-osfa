// Shared test data. CURRENT_USER must match render_templates.py.
export const CURRENT_USER = { id: 7, username: 'tester', first_name: 'Tess', last_name: 'Ter' };

export function apiUser(overrides = {}) {
  return {
    id: 1,
    email: 'someone@example.com',
    first_name: 'Some',
    last_name: 'One',
    isRequestor: false,
    isRequestorAdmin: false,
    phone_number: '',
    live_status_record: null,
    username: 'someone',
    ...overrides,
  };
}

/** Shape of GET /api/requests/<id> (OsfaRequestsSerializer). */
export function apiRequest(overrides = {}) {
  return {
    id: 5,
    number: 20260005,
    request_date: '2026-01-15',
    subject: 'Fix the report',
    status: 'P',
    priority: 'H',
    source: 'OSFA',
    program: 'RPT01',
    department: 'Loans',
    deadline: '2026-02-01',
    comment: 'Please hurry',
    complete_date: null,
    delete_date: null,
    approved: false,
    log: null,
    requests_attachments: [],
    osfarequestuser_set: [],
    ...overrides,
  };
}

export function link(user, request_signed = null, id = user.id * 100) {
  return { id, user, request_signed };
}
