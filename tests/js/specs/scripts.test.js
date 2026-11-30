// static/js/scripts.js — loaded on every page by base.html: clock, the
// home-page live-status board, and its hover cards.
import { afterEach, describe, expect, it } from 'vitest';
import { closeAll, flush, loadPage, readStatic } from '../harness.js';
import { apiUser } from '../fixtures.js';

afterEach(closeAll);

const SCRIPT = readStatic('js/scripts.js');

async function open({ path = '/', departments = [], status = 200 } = {}) {
  const page = loadPage('home', {
    url: `http://localhost${path}`,
    routes: { 'GET /api/users/by-department': { status, body: departments } },
  });
  page.run(SCRIPT);
  await flush();
  return page;
}

const withStatus = (status_text, extra = {}) =>
  apiUser({ live_status_record: { id: 1, status_text, status_icon: 'bi-circle-fill' }, ...extra });

describe('escapeHtml', () => {
  it('escapes HTML-significant characters', async () => {
    const { window } = await open({ path: '/links/' });
    expect(window.escapeHtml(`<a href="x" title='y'>&</a>`))
      .toBe('&lt;a href=&quot;x&quot; title=&#39;y&#39;&gt;&amp;&lt;/a&gt;');
  });

  it('treats null/undefined as empty and stringifies other values', async () => {
    const { window } = await open({ path: '/links/' });
    expect(window.escapeHtml(null)).toBe('');
    expect(window.escapeHtml(undefined)).toBe('');
    expect(window.escapeHtml(42)).toBe('42');
  });
});

it('writes the current date and time into the header', async () => {
  const { document } = await open({ path: '/links/' });
  expect(document.getElementById('current-time').textContent).toMatch(/^\d{2}\/\d{2}\/\d{4}, \d{2}:\d{2} (AM|PM)$/);
});

describe('live status board', () => {
  it('only loads on the home page', async () => {
    const { fetch } = await open({ path: '/links/' });
    expect(fetch.calls).toHaveLength(0);
  });

  it('renders a card per department listing its people', async () => {
    const { document } = await open({
      departments: [
        { department_name: 'Loans', users: [withStatus('Available', { first_name: 'Ann' }), apiUser({ first_name: 'Bo' })] },
        { department_name: 'Records', users: [apiUser({ first_name: 'Cy' })] },
      ],
    });

    const cards = [...document.querySelectorAll('#live-status > div')];
    expect(cards.map((c) => c.querySelector('.card-header').textContent.trim())).toEqual(['Loans', 'Records']);
    expect(cards.map((c) => c.style.width)).toEqual(['50%', '50%']);
    expect(cards[0].querySelectorAll('li')).toHaveLength(2);
  });

  it.each([
    ['Available', 'live-status-green'],
    ['Working From Home', 'live-status-green'],
    ['At Desk', 'live-status-blue'],
    ['Reception', 'live-status-blue'],
    ['Out of Office', 'live-status-gray'],
    ['In Meeting', 'live-status-red'],
    ['With Student', 'live-status-red'],
    ['Tate Center', 'live-status-orange'],
    ['  Available  ', 'live-status-green'],
    ['Something new', 'live-status-gray'],
  ])('status "%s" gets colour class %s', async (statusText, colour) => {
    const { document } = await open({ departments: [{ department_name: 'D', users: [withStatus(statusText)] }] });
    const icon = document.querySelector('.status-trigger i');
    expect(icon.classList.contains(colour)).toBe(true);
    expect(icon.classList.contains('bi-circle-fill')).toBe(true);
  });

  it('puts status, email, phone and username in the hover card', async () => {
    const { document } = await open({
      departments: [{ department_name: 'D', users: [withStatus('At Desk', { email: 'a@x.edu', phone_number: '555', username: 'ann' })] }],
    });
    const card = document.querySelector('.status-hover-card');
    expect(card.querySelector('th').textContent.trim()).toBe('At Desk');
    expect(card.querySelector('a[href="mailto:a@x.edu"]')).not.toBeNull();
    expect(card.textContent).toContain('555');
    expect(card.textContent).toContain('ann');
  });

  it('people without a status get a plain entry with no hover card', async () => {
    const { document } = await open({ departments: [{ department_name: 'D', users: [apiUser({ first_name: 'Bo' })] }] });
    const li = document.querySelector('#live-status li');
    expect(li.textContent.trim()).toBe('Bo');
    expect(li.querySelector('.status-hover-card')).toBeNull();
  });

  it('escapes department, name and status text', async () => {
    const { document } = await open({
      departments: [{ department_name: '<img src=x>', users: [withStatus('<b>x</b>', { first_name: '<i>n</i>' })] }],
    });
    const board = document.getElementById('live-status');
    expect(board.querySelector('img, b, .col i')).toBeNull();
    expect(board.textContent).toContain('<img src=x>');
  });

  it('shows the hover card on mouseenter and hides it shortly after mouseleave', async () => {
    const { window, document } = await open({ departments: [{ department_name: 'D', users: [withStatus('At Desk')] }] });
    const trigger = document.querySelector('.status-trigger');
    const card = document.querySelector('.status-hover-card');

    trigger.dispatchEvent(new window.Event('mouseenter'));
    expect(card.classList.contains('show')).toBe(true);

    trigger.dispatchEvent(new window.Event('mouseleave'));
    expect(card.classList.contains('show')).toBe(true); // grace period
    await new Promise((r) => setTimeout(r, 160));
    expect(card.classList.contains('show')).toBe(false);
  });

  it('re-entering the card during the grace period keeps it open', async () => {
    const { window, document } = await open({ departments: [{ department_name: 'D', users: [withStatus('At Desk')] }] });
    const trigger = document.querySelector('.status-trigger');
    const card = document.querySelector('.status-hover-card');

    trigger.dispatchEvent(new window.Event('mouseenter'));
    trigger.dispatchEvent(new window.Event('mouseleave'));
    card.dispatchEvent(new window.Event('mouseenter'));
    await new Promise((r) => setTimeout(r, 160));

    expect(card.classList.contains('show')).toBe(true);
  });

  it('shows a message when employees cannot be loaded', async () => {
    const { document } = await open({ status: 500 });
    expect(document.getElementById('live-status').textContent).toBe('Could not load employees at this time.');
  });
});
