// Loads a Django-rendered page (see render_templates.py) into jsdom and runs
// its inline <script> blocks exactly as written, with:
//   - fetch replaced by a route table that records every call
//   - jQuery 3.6.4 (same version base.html loads) + a bootstrap-datepicker stub
//   - window.confirm stubbed
//   - assignments to `window.location.href` recorded in `navigations`
//     (jsdom can't navigate; this is the only rewrite made to page code)
// External <script src> tags (CDN jQuery, bootstrap, static/js/scripts.js)
// are not executed; scripts.js has its own test that loads it directly.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { JSDOM, VirtualConsole } from 'jsdom';
import jqueryFactory from 'jquery';

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const RENDERED_DIR = path.join(HERE, '.rendered');
export const STATIC_DIR = path.resolve(HERE, '..', '..', 'static');

const openWindows = new Set();

/** Close every window opened by loadPage/loadHtml (clears page timers). */
export function closeAll() {
  for (const w of openWindows) w.close();
  openWindows.clear();
}

/**
 * Route-table fetch mock. Keys are "METHOD /path"; values are either a
 * response spec {status=200, body} or a function (url, init) => spec.
 * Unmatched requests return 404 and are still recorded.
 */
export function createFetch(routes = {}) {
  const calls = [];
  const fetch = async (url, init = {}) => {
    const method = (init.method || 'GET').toUpperCase();
    const call = { method, url: String(url), headers: init.headers || {}, body: init.body };
    calls.push(call);
    let spec = routes[`${method} ${call.url}`];
    if (typeof spec === 'function') spec = await spec(call);
    spec = spec ?? { status: 404, body: { detail: 'Not found (no mock route)' } };
    const status = spec.status ?? 200;
    return {
      ok: status >= 200 && status < 300,
      status,
      json: async () => spec.body,
    };
  };
  fetch.calls = calls;
  fetch.routes = routes;
  return fetch;
}

/** Let pending fetch().then chains and setTimeout(0) callbacks run. */
export async function flush(times = 5) {
  for (let i = 0; i < times; i++) await new Promise((r) => setTimeout(r, 0));
}

function installJQuery(window) {
  const $ = jqueryFactory(window);
  // Minimal bootstrap-datepicker: only 'setDate' affects the DOM.
  $.fn.datepicker = function (cmd, value) {
    if (cmd === 'setDate') this.val(value ?? '');
    return this;
  };
  window.$ = window.jQuery = $;
}

/**
 * Build a jsdom window from an HTML string and run its inline scripts.
 * @returns {{window, document, fetch, navigations, consoleErrors, run}}
 */
export function loadHtml(html, {
  url = 'http://localhost/',
  routes = {},
  confirm = () => true,
  cookie, // string or array of "name=value" strings
  beforeScripts,
} = {}) {
  const consoleErrors = [];
  const virtualConsole = new VirtualConsole();
  virtualConsole.on('error', (...args) => consoleErrors.push(args));
  virtualConsole.on('jsdomError', (e) => consoleErrors.push([e.message]));

  const dom = new JSDOM(html, { url, runScripts: 'outside-only', virtualConsole, pretendToBeVisual: true });
  const { window } = dom;
  openWindows.add(window);

  const fetch = createFetch(routes);
  const navigations = [];
  window.fetch = fetch;
  window.confirm = confirm;
  Object.defineProperty(window, '__navigate', { set: (v) => navigations.push(v) });
  for (const c of [cookie ?? []].flat()) window.document.cookie = c;
  installJQuery(window);
  beforeScripts?.(window);

  const run = (code) => window.eval(code.replace(/window\.location\.href\s*=/g, 'window.__navigate ='));

  for (const script of window.document.querySelectorAll('script:not([src])')) {
    run(script.textContent);
  }
  // jsdom fires DOMContentLoaded itself on the next tick while still
  // 'loading'; only dispatch manually if that has already happened.
  if (window.document.readyState !== 'loading') {
    window.document.dispatchEvent(new window.Event('DOMContentLoaded'));
  }

  return { window, document: window.document, fetch, navigations, consoleErrors, run };
}

/** Load one of the pages written by render_templates.py. */
export function loadPage(name, options = {}) {
  const html = fs.readFileSync(path.join(RENDERED_DIR, `${name}.html`), 'utf8');
  return loadHtml(html, options);
}

/** Read a file from /static (e.g. 'js/scripts.js'). */
export function readStatic(relPath) {
  return fs.readFileSync(path.join(STATIC_DIR, relPath), 'utf8');
}
