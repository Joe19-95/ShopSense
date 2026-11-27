const form = document.querySelector('#support-form');
const message = document.querySelector('#message');
const hint = document.querySelector('#hint');
const submit = document.querySelector('#submit');
const reset = document.querySelector('#reset');
const status = document.querySelector('#status');
const summary = document.querySelector('#summary');
const summaryTitle = document.querySelector('#summary-title');
const answer = document.querySelector('#answer');
const sources = document.querySelector('#policy-sources');
const citations = document.querySelector('#citations');
const demo = document.querySelector('#demo-account');
const demoSession = document.querySelector('#demo-session');
const demoDescription = document.querySelector('#demo-description');
const demoOrders = document.querySelector('#demo-orders');
const demoStatus = document.querySelector('#demo-status');
let signedIn = false;

if (['/support', '/support/', '/support/index.html'].includes(location.pathname)) {
  const learnLink = document.createElement('a');
  learnLink.href = '/';
  learnLink.textContent = 'Back to Learn Mode';
  learnLink.className = 'learn-link';
  document.querySelector('.brand').append(learnLink);
}

const errors = {
  422: 'Check your message and try again.',
  502: 'ShopSense couldn’t process that question. Please try again.',
  503: 'Customer support is temporarily unavailable. Please try again shortly.',
  504: 'The request took too long. Please try again.',
};

function showAnswer(title, text, references = []) {
  summaryTitle.textContent = title;
  answer.textContent = text;
  citations.replaceChildren();
  for (const citation of references) {
    const item = document.createElement('li');
    const page = citation.page_number ? `Page ${citation.page_number}` : null;
    item.textContent = [citation.source, citation.section, page].filter(Boolean).join(' · ');
    citations.append(item);
  }
  sources.hidden = references.length === 0;
  summary.hidden = false;
  reset.hidden = false;
  status.textContent = '';
  summaryTitle.focus();
}

async function refreshDemoSession() {
  const response = await fetch('/api/demo/session', {cache: 'no-store'});
  if (!response.ok) return;
  const session = await response.json();
  signedIn = session.signed_in;
  demo.hidden = false;
  demoSession.textContent = signedIn ? 'Sign out' : 'Sign in as demo customer';
  demoDescription.textContent = signedIn ? 'Signed in · Select Track or ask about a demo order below.' : 'Sign in to try tracking a sample order.';
  const sampleOrder = session.orders?.[0]?.order_ref;
  hint.textContent = sampleOrder
    ? `Try “Where is my order ${sampleOrder}?” The demo supports shipment tracking.`
    : 'For example, ask what fees apply when returning opened headphones.';
  demoOrders.replaceChildren();

  for (const order of session.orders ?? []) {
    const row = document.createElement('li');
    const label = document.createElement('span');
    label.textContent = `${order.order_ref} · ${order.status}`;
    const track = document.createElement('button');
    track.type = 'button';
    track.textContent = 'Track';
    track.setAttribute('aria-label', `Track order ${order.order_ref}`);
    track.addEventListener('click', async () => {
      if (demoSession.disabled) return;
      demoSession.disabled = true;
      track.disabled = true;
      demoStatus.textContent = 'Looking up the shipment…';
      try {
        const response = await fetch(`/api/demo/orders/${encodeURIComponent(order.order_ref)}/tracking`, {cache: 'no-store'});
        const result = await response.json();
        if (!response.ok) {
          demoStatus.textContent = result.detail?.message ?? result.detail;
          if (response.status === 401) await refreshDemoSession();
          return;
        }
        const shipments = result.shipments.map(shipment => [
          shipment.carrier, shipment.last_scan, shipment.tracking_id, shipment.last_scan_at,
        ].filter(Boolean).join(' · '));
        demoStatus.textContent = '';
        status.textContent = '';
        showAnswer(`Tracking ${order.order_ref}`, shipments.join('\n') || 'No shipment has been recorded yet.');
      } catch {
        demoStatus.textContent = 'Could not load tracking. Try again.';
      } finally {
        demoSession.disabled = false;
        track.disabled = false;
      }
    });
    row.append(label, track);
    demoOrders.append(row);
  }
}

demoSession.addEventListener('click', async () => {
  demoSession.disabled = true;
  demoStatus.textContent = '';
  try {
    const response = await fetch('/api/demo/session', {method: signedIn ? 'DELETE' : 'POST'});
    if (!response.ok) throw new Error();
    summary.hidden = true;
    await refreshDemoSession();
  } catch {
    demoStatus.textContent = 'Could not switch the demo account. Try again.';
  } finally {
    demoSession.disabled = false;
  }
});

async function connect() {
  try {
    const response = await fetch('/health', {signal: AbortSignal.timeout(4000)});
    if (!response.ok || (await response.json()).status !== 'ok') throw new Error();
    submit.disabled = false;
    status.textContent = '';
  } catch {
    status.textContent = 'Customer support is currently unavailable. Please try again later.';
  }
}

message.addEventListener('input', () => {
  message.setCustomValidity('');
  summary.hidden = true;
});

form.addEventListener('reset', () => {
  message.setCustomValidity('');
  summary.hidden = true;
  reset.hidden = true;
  status.textContent = '';
  message.focus();
});

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (submit.disabled) return;
  const input = message.value.trim();
  if (!input) {
    message.setCustomValidity('Please describe your issue.');
    message.reportValidity();
    return;
  }

  summary.hidden = true;
  submit.disabled = true;
  reset.disabled = true;
  message.readOnly = true;
  status.textContent = 'Reviewing your request…';
  try {
    const response = await fetch(signedIn ? '/api/demo/chat' : '/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({message: input}),
    });
    const jsonResponse = response.headers.get('content-type')?.includes('application/json');
    if (response.status === 405 || (response.status === 404 && !jsonResponse)) {
      status.textContent = 'This server does not have customer chat enabled. Restart ShopSense UI from the updated project, then refresh this page.';
      return;
    }
    if (!jsonResponse) {
      status.textContent = `The support server returned an unexpected response (HTTP ${response.status}). Check the server terminal and try again.`;
      return;
    }
    const result = await response.json();
    if (response.ok) {
      const title = {policy: 'Policy answer', tracking: 'Order tracking', review: 'Support guidance'}[result.route]
        ?? 'ShopSense response';
      showAnswer(title, result.answer, result.citations);
    } else if (response.status === 401 && result.detail?.code === 'authentication_required') {
      showAnswer('Authentication required', result.detail.message);
    } else if (response.status === 403 && result.detail?.code === 'demo_action_unavailable') {
      showAnswer('Action unavailable in the demo', result.detail.message);
    } else if (response.status === 404 && result.detail?.code === 'order_not_found') {
      showAnswer('Order not found', result.detail.message);
    } else if (response.status === 422 && result.detail?.code === 'prompt_injection_detected') {
      showAnswer('Request refused', 'ShopSense couldn’t accept this message. Try asking a policy or support question directly.');
    } else if (result.detail?.code === 'policy_index_unavailable') {
      status.textContent = 'Policy search is unavailable. Build the policy index and restart ShopSense UI using the same temporary directory.';
    } else {
      status.textContent = errors[response.status] ?? errors[503];
    }
  } catch {
    status.textContent = 'We couldn’t connect to customer support. Please try again.';
  } finally {
    submit.disabled = false;
    reset.disabled = false;
    message.readOnly = false;
  }
});

connect();
refreshDemoSession().catch(() => {});
