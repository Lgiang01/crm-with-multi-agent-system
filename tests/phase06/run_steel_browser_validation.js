/**
 * Run Playwright E2E Validation over Steel Sandbox Browser (CDP http://localhost:9223)
 * Full scenario execution: IamSALES, Operator, Unauthenticated Relogin, 3 Breakpoints, Zero Mutation.
 */
const { chromium } = require('playwright');
const http = require('http');
const path = require('path');
const fs = require('fs');
const { execSync } = require('child_process');

const ARTIFACT_DIR = '/home/nhattu/.gemini/antigravity/brain/47d8958c-fb70-493c-a675-ddba529a6ca2';
const BASE_HOST_URL = 'http://172.17.0.1:8000'; // Docker container accessing host

async function getCdpEndpoint() {
  return new Promise((resolve, reject) => {
    http.get('http://localhost:9223/json/version', (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const json = JSON.parse(data);
          let wsUrl = json.webSocketDebuggerUrl;
          if (wsUrl.startsWith('ws://localhost/')) {
            wsUrl = wsUrl.replace('ws://localhost/', 'ws://localhost:9223/');
          }
          resolve(wsUrl);
        } catch (e) {
          reject(e);
        }
      });
    }).on('error', reject);
  });
}

function getDatabaseCounts() {
  const pyCode = "from crm.models import Deal, Request, Lead, Contact, Company; from tasks.models import Task; import json; print(json.dumps({'deals': Deal.objects.count(), 'requests': Request.objects.count(), 'leads': Lead.objects.count(), 'contacts': Contact.objects.count(), 'companies': Company.objects.count(), 'tasks': Task.objects.count()}))";
  const output = execSync(`.venv/bin/python manage.py shell -c "${pyCode}"`, { encoding: 'utf-8' });
  const lines = output.trim().split('\n');
  return JSON.parse(lines[lines.length - 1]);
}

async function run() {
  console.log('--- STEP 0: Capturing Baseline Database Row Counts (Zero Mutation Verification) ---');
  const countsBefore = getDatabaseCounts();
  console.log('Counts Before:', countsBefore);

  console.log('\n--- STEP 1: Fetching Steel CDP WebSocket URL ---');
  const wsEndpoint = await getCdpEndpoint();
  console.log('Connecting to CDP:', wsEndpoint);

  const browser = await chromium.connectOverCDP(wsEndpoint);
  console.log('Connected to Steel Browser Chrome successfully!');

  const results = {
    timestamp: new Date().toISOString(),
    browser: 'Steel Sandbox Chrome (CDP :9223)',
    countsBefore,
    scenarios: []
  };

  try {
    // -------------------------------------------------------------
    // SCENARIO 1: Sales My Work & Currency Formatting (250,000,000 VND)
    // -------------------------------------------------------------
    console.log('\n--- SCENARIO 1: IamSALES Login & Sales My Work ---');
    const context1 = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page1 = await context1.newPage();

    const consoleErrors1 = [];
    page1.on('console', msg => {
      if (msg.type() === 'error') consoleErrors1.push(msg.text());
    });

    console.log('Navigating to login page...');
    await page1.goto(`${BASE_HOST_URL}/vi/123/789-login/`, { waitUntil: 'networkidle' });
    await page1.fill('input[name="username"]', 'IamSALES');
    await page1.fill('input[name="password"]', 'TestSalesPass123!');
    await page1.click('input[type="submit"]');
    await page1.waitForLoadState('networkidle');

    console.log('Navigating to /workspace/sales...');
    await page1.goto(`${BASE_HOST_URL}/workspace/sales`, { waitUntil: 'networkidle' });

    // Assert currency & deals
    const bodyContent1 = await page1.content();
    const has250M = bodyContent1.includes('250,000,000') || bodyContent1.includes('250000000');
    const hasUSD = bodyContent1.includes('8,500') || bodyContent1.includes('8500');
    console.log(`Checking Deal 250M VND: ${has250M}, USD 8,500: ${hasUSD}`);

    // Geometrical & Responsive Check
    const geo1 = await page1.evaluate(() => {
      const scrollWidth = document.documentElement.scrollWidth;
      const innerWidth = window.innerWidth;
      const noHorizontalScroll = scrollWidth <= innerWidth;

      // Token leak scan: check sensitive token patterns
      const tokenPattern = /([A-Za-z0-9_-]{32,}\.[A-Za-z0-9_-]{32,})|token_hash|ed25519|bearer/i;
      const localValues = Object.entries(localStorage).map(([k, v]) => `${k}=${v}`).join(' ');
      const sessionValues = Object.entries(sessionStorage).map(([k, v]) => `${k}=${v}`).join(' ');
      const htmlText = document.documentElement.innerHTML;

      const hasSecretTokens = tokenPattern.test(localValues) || tokenPattern.test(sessionValues) || tokenPattern.test(htmlText);

      return {
        scrollWidth,
        innerWidth,
        noHorizontalScroll,
        tokenLeak: hasSecretTokens
      };
    });

    console.log('Geometry 1440x900:', geo1);
    const screenshot1 = path.join(ARTIFACT_DIR, 'sales_verified_250m.png');
    await page1.screenshot({ path: screenshot1, fullPage: true });
    console.log('Captured:', screenshot1);

    results.scenarios.push({
      name: 'Sales My Work (250M VND & 8,500 USD)',
      status: (has250M && hasUSD && geo1.noHorizontalScroll && !geo1.tokenLeak && consoleErrors1.length === 0) ? 'PASS' : 'FAIL',
      has250M,
      hasUSD,
      geometry: geo1,
      consoleErrors: consoleErrors1,
      screenshot: screenshot1
    });

    // -------------------------------------------------------------
    // SCENARIO 2: Search & Filter on Sales Workspace
    // -------------------------------------------------------------
    console.log('\n--- SCENARIO 2: Search Deal by keyword (Cloud ERP) ---');
    await page1.goto(`${BASE_HOST_URL}/workspace/sales?q=Cloud+ERP`, { waitUntil: 'networkidle' });
    const searchBody = await page1.content();
    const searchFound = searchBody.includes('Cloud ERP') && (searchBody.includes('250,000,000') || searchBody.includes('250000000'));
    const screenshotSearch = path.join(ARTIFACT_DIR, 'sales_search_verified.png');
    await page1.screenshot({ path: screenshotSearch, fullPage: false });
    console.log('Search found Cloud ERP with 250M:', searchFound);

    results.scenarios.push({
      name: 'Sales Search (q=Cloud ERP)',
      status: searchFound ? 'PASS' : 'FAIL',
      searchFound,
      screenshot: screenshotSearch
    });

    // -------------------------------------------------------------
    // SCENARIO 3: Deep Link Deal Detail /workspace/detail/deal/2
    // -------------------------------------------------------------
    console.log('\n--- SCENARIO 3: Deep Link Deal Detail /workspace/detail/deal/2 ---');
    await page1.goto(`${BASE_HOST_URL}/workspace/detail/deal/2`, { waitUntil: 'networkidle' });
    const detailBody = await page1.content();
    const hasDetailHandoff = detailBody.includes('Handoff') || detailBody.includes('Chuyển giao');
    const hasDetailShadow = detailBody.includes('Shadow') || detailBody.includes('Đánh giá');
    const hasDeal2Title = detailBody.includes('Hợp đồng Triển khai Cloud ERP');
    const screenshotDetail = path.join(ARTIFACT_DIR, 'deal_detail_verified.png');
    await page1.screenshot({ path: screenshotDetail, fullPage: true });
    console.log('Detail Deal 2 title:', hasDeal2Title);

    results.scenarios.push({
      name: 'Deep Link Deal Detail',
      status: hasDeal2Title ? 'PASS' : 'FAIL',
      hasDeal2Title,
      hasDetailHandoff,
      hasDetailShadow,
      screenshot: screenshotDetail
    });

    await context1.close();

    // -------------------------------------------------------------
    // SCENARIO 4: Operator Workspace /workspace/operator
    // -------------------------------------------------------------
    console.log('\n--- SCENARIO 4: Operator Inbox /workspace/operator ---');
    const context2 = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page2 = await context2.newPage();

    await page2.goto(`${BASE_HOST_URL}/vi/123/789-login/`, { waitUntil: 'networkidle' });
    await page2.fill('input[name="username"]', 'test_operator');
    await page2.fill('input[name="password"]', 'TestOperatorPass123!');
    await page2.click('input[type="submit"]');
    await page2.waitForLoadState('networkidle');

    await page2.goto(`${BASE_HOST_URL}/workspace/operator`, { waitUntil: 'networkidle' });
    const opBody = await page2.content();
    const opHasRequests = opBody.includes('Hộp thư tiếp nhận') || opBody.includes('Operator Inbox') || opBody.includes('Yêu cầu');
    const screenshotOp = path.join(ARTIFACT_DIR, 'operator_verified.png');
    await page2.screenshot({ path: screenshotOp, fullPage: true });
    console.log('Operator inbox rendered:', opHasRequests);

    results.scenarios.push({
      name: 'Operator Inbox',
      status: opHasRequests ? 'PASS' : 'FAIL',
      opHasRequests,
      screenshot: screenshotOp
    });

    await context2.close();

    // -------------------------------------------------------------
    // SCENARIO 5: 401 Unauthenticated & Relogin Button with ?next=
    // -------------------------------------------------------------
    console.log('\n--- SCENARIO 5: Unauthenticated 401 & Relogin Button ---');
    const context3 = await browser.newContext({ viewport: { width: 1440, height: 900 } });
    const page3 = await context3.newPage();

    // Direct access to /workspace/sales without cookies
    const resp401 = await page3.goto(`${BASE_HOST_URL}/workspace/sales`, { waitUntil: 'networkidle' });
    const status401 = resp401.status();
    console.log('HTTP status for unauthenticated access:', status401);

    const reloginBody = await page3.content();
    const hasForbiddenMsg = reloginBody.includes('Yêu cầu đăng nhập hoặc phiên làm việc không hợp lệ');
    const hasReloginBtn = reloginBody.includes('Đăng nhập lại') || reloginBody.includes('login');
    console.log(`401 Forbidden message: ${hasForbiddenMsg}, Relogin button: ${hasReloginBtn}`);

    const screenshot401 = path.join(ARTIFACT_DIR, 'relogin_401_verified.png');
    await page3.screenshot({ path: screenshot401, fullPage: false });

    // Click Relogin button and verify redirect with ?next=
    const loginLink = await page3.$('a[href*="login"]');
    let redirectUrl = '';
    if (loginLink) {
      const href = await loginLink.getAttribute('href');
      console.log('Relogin link href:', href);
      await Promise.all([
        page3.waitForNavigation({ waitUntil: 'networkidle' }),
        loginLink.click()
      ]);
      redirectUrl = page3.url();
      console.log('Redirected to:', redirectUrl);
    }

    const hasNextParam = redirectUrl.includes('next=') || redirectUrl.includes('workspace');
    const screenshotRedirect = path.join(ARTIFACT_DIR, 'relogin_redirect_verified.png');
    await page3.screenshot({ path: screenshotRedirect, fullPage: false });

    results.scenarios.push({
      name: 'Unauthenticated 401 & Relogin Button',
      status: (status401 === 401 && hasForbiddenMsg && hasNextParam) ? 'PASS' : 'FAIL',
      statusCode: status401,
      hasForbiddenMsg,
      hasReloginBtn,
      redirectUrl,
      hasNextParam,
      screenshot401,
      screenshotRedirect
    });

    await context3.close();

    // -------------------------------------------------------------
    // SCENARIO 6: Responsive Verification on 3 Breakpoints
    // -------------------------------------------------------------
    console.log('\n--- SCENARIO 6: Responsive Breakpoints (375x812, 768x1024, 1440x900) ---');
    const breakpoints = [
      { name: 'mobile', width: 375, height: 812, filename: 'sales_mobile_verified.png' },
      { name: 'tablet', width: 768, height: 1024, filename: 'sales_tablet_verified.png' },
      { name: 'desktop', width: 1440, height: 900, filename: 'sales_desktop_verified.png' }
    ];

    const contextResp = await browser.newContext();
    const pageResp = await contextResp.newPage();

    // Login as IamSALES first
    await pageResp.goto(`${BASE_HOST_URL}/vi/123/789-login/`, { waitUntil: 'networkidle' });
    await pageResp.fill('input[name="username"]', 'IamSALES');
    await pageResp.fill('input[name="password"]', 'TestSalesPass123!');
    await pageResp.click('input[type="submit"]');
    await pageResp.waitForLoadState('networkidle');

    for (const bp of breakpoints) {
      await pageResp.setViewportSize({ width: bp.width, height: bp.height });
      await pageResp.goto(`${BASE_HOST_URL}/workspace/sales`, { waitUntil: 'networkidle' });

      const check = await pageResp.evaluate(() => ({
        scrollWidth: document.documentElement.scrollWidth,
        innerWidth: window.innerWidth,
        noHorizontalOverflow: document.documentElement.scrollWidth <= window.innerWidth
      }));

      const bpScreenshot = path.join(ARTIFACT_DIR, bp.filename);
      await pageResp.screenshot({ path: bpScreenshot, fullPage: false });
      console.log(`Breakpoint ${bp.name} (${bp.width}x${bp.height}): scrollWidth=${check.scrollWidth}, innerWidth=${check.innerWidth}, OK=${check.noHorizontalOverflow}`);

      results.scenarios.push({
        name: `Responsive ${bp.name} (${bp.width}x${bp.height})`,
        status: check.noHorizontalOverflow ? 'PASS' : 'FAIL',
        details: check,
        screenshot: bpScreenshot
      });
    }

    await contextResp.close();

  } finally {
    await browser.close();
  }

  // -------------------------------------------------------------
  // SCENARIO 7: Zero Domain Mutation Check
  // -------------------------------------------------------------
  console.log('\n--- SCENARIO 7: Verifying Zero Domain Mutation (INVAR-P06-02) ---');
  const countsAfter = getDatabaseCounts();
  console.log('Counts After:', countsAfter);

  const isZeroMutation = JSON.stringify(countsBefore) === JSON.stringify(countsAfter);
  console.log('Zero Mutation Verified:', isZeroMutation);

  results.countsAfter = countsAfter;
  results.zeroMutation = isZeroMutation;
  results.scenarios.push({
    name: 'Zero Domain Mutation (INVAR-P06-02)',
    status: isZeroMutation ? 'PASS' : 'FAIL',
    countsBefore,
    countsAfter
  });

  // Save results JSON
  const resultsJsonPath = path.join(ARTIFACT_DIR, 'playwright_steel_revalidation_results.json');
  fs.writeFileSync(resultsJsonPath, JSON.stringify(results, null, 2), 'utf-8');
  console.log('\nValidation complete! Results written to:', resultsJsonPath);
}

run().catch(err => {
  console.error('Fatal execution error:', err);
  process.exit(1);
});
