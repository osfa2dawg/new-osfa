# Running the Tests

All tests for the project live in this `tests/` folder. There are three kinds:

| Type | What it covers | Tool | Location |
|---|---|---|---|
| **Python unit** | Pure logic: request-number generation, id parsing, audit-log formatting, serializers, settings helpers | pytest | `tests/python/unit/` |
| **Python integration** | Real HTTP requests through URLs → views → database: the REST API, pages, login and access control, handbook, admin, migrations | pytest | `tests/python/integration/` |
| **JavaScript** | The `<script>` code inside the Django templates, plus `static/js/scripts.js` | vitest + jsdom | `tests/js/specs/` |

Tests never touch the MySQL server. They use a temporary in-memory SQLite
database that is thrown away after each run.

All commands below are for **PowerShell** and are run from the **project root**
(`C:\inetpub\new-osfa`) unless noted otherwise.

---

## 1. One-time setup

```powershell
# Python test packages (pytest, pytest-django, pytest-cov)
.venv\Scripts\python -m pip install -r tests\requirements.txt

# JavaScript test packages. Optional: the runner does this for you the first time.
cd tests\js
npm install
cd ..\..
```

The JS tests need Node.js (`node --version` should print v18 or newer).

---

## 2. The quick way: one command for everything

`tests\run_tests.py` is the single entry point.

```powershell
.venv\Scripts\python tests\run_tests.py              # run ALL tests (Python + JS)
.venv\Scripts\python tests\run_tests.py python       # Python tests only (unit + integration)
.venv\Scripts\python tests\run_tests.py js           # JavaScript tests only
.venv\Scripts\python tests\run_tests.py --cov        # all tests + Python coverage report
```

It ends with a one-line summary and exits with code 0 only if everything passed:

```
python: PASS  js: PASS
```

Anything after `--` is passed straight to pytest or vitest:

```powershell
.venv\Scripts\python tests\run_tests.py python -- -k patch -x
.venv\Scripts\python tests\run_tests.py js -- specs/request_form.test.js
```

---

## 3. Python unit tests

```powershell
# All unit tests
.venv\Scripts\python -m pytest tests\python\unit

# Same thing, selected by marker (everything NOT marked integration)
.venv\Scripts\python -m pytest -m "not integration"
```

Examples:

```powershell
# One file
.venv\Scripts\python -m pytest tests\python\unit\test_common.py

# One test class
.venv\Scripts\python -m pytest tests\python\unit\test_common.py::TestParseIds

# One single test
.venv\Scripts\python -m pytest tests\python\unit\test_common.py::TestParseIds::test_json_string_list_from_form_data
```

---

## 4. Python integration tests

```powershell
# All integration tests
.venv\Scripts\python -m pytest tests\python\integration

# Same thing, selected by marker
.venv\Scripts\python -m pytest -m integration
```

Examples:

```powershell
# Only the request API (create / patch / delete / sign)
.venv\Scripts\python -m pytest tests\python\integration\test_api_requests.py

# Only the "who can access what" checks
.venv\Scripts\python -m pytest tests\python\integration\test_access_control.py

# One single test
.venv\Scripts\python -m pytest "tests\python\integration\test_api_requests.py::TestPatch::test_updates_fields"
```

---

## 5. Useful pytest options (unit or integration)

```powershell
.venv\Scripts\python -m pytest -k sign            # only tests whose name contains "sign"
.venv\Scripts\python -m pytest -k "patch and not attachment"
.venv\Scripts\python -m pytest -x                 # stop at the first failure
.venv\Scripts\python -m pytest -v                 # list every test name with its result
.venv\Scripts\python -m pytest -q                 # quiet: dots and a summary only
.venv\Scripts\python -m pytest --lf               # re-run only the tests that failed last time
.venv\Scripts\python -m pytest -s                 # show print() output
.venv\Scripts\python -m pytest --pdb              # open the debugger on failure
```

### Coverage

```powershell
.venv\Scripts\python tests\run_tests.py python --cov
```

This prints a table of the lines no test reaches and writes a browsable
report to `htmlcov\index.html`.

---

## 6. JavaScript tests

Run from the project root with the runner:

```powershell
.venv\Scripts\python tests\run_tests.py js
```

Or run vitest directly from `tests\js`:

```powershell
cd tests\js
npm test                                     # run all JS tests once
npx vitest run specs/notaries.test.js        # one file
npx vitest run -t "edit mode"                # only tests whose name contains "edit mode"
npx vitest                                   # watch mode: re-runs when files change
```

Spec files and the page each one tests:

| Spec file | Page under test |
|---|---|
| `specs/requests_home.test.js` | `templates/info_requests/home.html` (request list, delete, sign) |
| `specs/request_form.test.js` | `templates/info_requests/form.html` (add / edit / view, validation, attachments) |
| `specs/notaries.test.js` | `templates/info_home/notaries.html` |
| `specs/employee_directory.test.js` | `templates/info_home/employee_directory.html` |
| `specs/scripts.test.js` | `static/js/scripts.js` (clock, live-status board) |

**How it works.** The JS is inline in the templates and contains Django
tags such as `{{ user.id }}`, so it only works once Django has rendered it.
Before the specs run, `render_templates.py` renders each page to
`tests/js/.rendered/` (no database needed). Each spec then loads a page into
jsdom, a simulated browser, and runs its scripts with fake API responses.
If you ever need to render the pages by hand:

```powershell
.venv\Scripts\python tests\js\render_templates.py
```

The JS runner uses `.venv\Scripts\python.exe` automatically. To use a
different Python, set the `PYTHON` environment variable first:
`$env:PYTHON = "C:\path\to\python.exe"`.

---

## 7. Reading the results

| Result | Meaning |
|---|---|
| `passed` / `✓` | Works as expected. |
| `failed` / `×` | Something is broken. Read the assertion message under the test name. |
| `XFAIL` (pytest) or a passing test titled `KNOWN BUG: ...` (vitest) | A **known bug** that hasn't been fixed yet. The reason text describes it. This is expected and does not fail the run. |
| `XPASS(strict)` / an `it.fails` test reported as failing | A known bug has been **fixed**. Remove the `@pytest.mark.xfail(...)` or change `it.fails` back to `it`. |

To see a known bug fail for real, with the full error:

```powershell
.venv\Scripts\python -m pytest --runxfail -k first_request_of_year
```

---

## 8. Writing new tests

| To test... | Put it in... | Notes |
|---|---|---|
| A function with no HTTP involved | `tests/python/unit/test_<area>.py` | |
| An API endpoint or page | `tests/python/integration/test_<area>.py` | Add `pytestmark = pytest.mark.integration` at the top of the file. |
| A page's JavaScript | `tests/js/specs/<page>.test.js` | For a new page or context, first add an entry to `VARIANTS` in `tests/js/render_templates.py`. |
| A new login-protected URL | Add it to the lists in `tests/python/integration/test_access_control.py` | |

Shared Python fixtures in `tests/python/conftest.py`:

| Fixture | Gives you |
|---|---|
| `make_user(**fields)` | Creates a user. |
| `make_request(**fields)` | Creates a request. |
| `user` | The default test user ("Tess Ter"). |
| `api` | DRF client logged in as `user`. |
| `anon_api` | DRF client that is not logged in. |
| `logged_in` | Django test client with a real session for `user`. |

Example Python integration test:

```python
import pytest
pytestmark = pytest.mark.integration

def test_delete_removes_request(api, make_request):
    req = make_request(subject="Delete me")
    assert api.delete(f"/api/requests/{req.pk}").status_code == 204
```

Example JS test:

```js
import { afterEach, expect, it } from 'vitest';
import { closeAll, flush, loadPage } from '../harness.js';
import { apiUser } from '../fixtures.js';

afterEach(closeAll);

it('lists notaries', async () => {
  const { document, fetch } = loadPage('notaries', {
    routes: { 'GET /api/notaries': { body: [apiUser({ first_name: 'Ann' })] } },
  });
  await flush();                                  // let fetch().then(...) finish
  expect(document.querySelector('#table-body').textContent).toContain('Ann');
  expect(fetch.calls[0].url).toBe('/api/notaries');
});
```

Useful values returned by `loadPage`: `window`, `document`, `fetch.calls`
(every request the page made, with its method, url, headers and body), and
`navigations` (every value assigned to `window.location.href`).

---

## Folder layout

```
tests/
  README.md              this file
  run_tests.py           single runner for all suites
  settings.py            test-only Django settings (SQLite, temp media)
  requirements.txt       Python test packages
  .coveragerc            coverage settings
  python/
    conftest.py          shared fixtures
    unit/                unit tests
    integration/         integration tests
  js/
    package.json         JS test packages (vitest, jsdom, jquery)
    render_templates.py  renders templates to .rendered/ for the JS tests
    harness.js           loads a rendered page in jsdom with fake fetch
    fixtures.js          API-shaped test data
    specs/               JS test files
```
