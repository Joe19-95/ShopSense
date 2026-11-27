import {renderCode} from './code-glossary.js';
import {renderMilestone} from './milestones.js';
import {workflowPanel} from './workflows.js';
import {replayChart} from './m1-replay-chart.js';
import {enableLiveFlow} from './live-flow.js';

const milestones = fetch('./milestones.json')
  .then(response => response.ok ? response.json() : null)
  .catch(() => null);

const evidence = await fetch('./evidence.json').then(response => {
  if (!response.ok) throw new Error('Evidence could not be loaded.');
  return response.json();
}).catch(() => null);

const files = {
  client: 'src/capstone/llm/client.py', settings: 'src/capstone/settings.py',
  schema: 'src/capstone/schemas/intake.py', agent: 'src/capstone/agents/intake_agent.py',
  api: 'src/capstone/api/main.py', prompt: 'prompts/intake.md',
  cases: 'evaluation/m1_urgency_cases.json', eval: 'scripts/evaluate_urgency.py',
  test: 'tests/integration/test_intake_api.py',
};

const criteria = {
  C1: ['Provider-neutral client', 'Follow the intake request to the shared LiteLLM completion call.', ['client', 'agent'], 'track', ['Customer message', 'Intake agent', 'LiteLLM completion', 'SupportTicket']],
  C2: ['Config-driven model', 'Inspect the model, token limit, and timeout sent by the adapter. The snapshot uses environment settings. It does not expose base URL or temperature settings.', ['settings', 'client'], 'track', ['Environment settings', 'LiteLLM arguments', 'Completion']],
  C3: ['Typed ticket schema', 'See the four required fields. The order ID field accepts null and the labels are constrained to allowed values.', ['schema', 'agent'], 'track', ['Model output', 'Pydantic validation', 'SupportTicket']],
  C4: ['Validate model output', 'The prompt requests JSON. Pydantic rejects malformed output and the API returns an explicit 502. The request does not use a provider-enforced schema or a repair loop.', ['agent', 'prompt', 'api', 'test'], 'invalid', ['JSON prompt', 'Model output', 'Validate JSON', 'HTTP result']],
  C5: ['Use typed fields downstream', 'Refund triage reads issue type, order ID, and sentiment from the validated ticket. The tracking example exits with not_a_refund.', ['agent', 'schema'], 'triage', ['SupportTicket', 'Check issue type', 'Triage decision']],
  A1: ['Cross-field validators', 'This example demonstrates strict field-level validation. The snapshot contains no cross-field validator on the ticket.', ['schema'], 'track', ['SupportTicket']],
  A2: ['Compare providers', 'This replay shows one captured provider configuration. A comparison of latency, tokens, and cost across providers was unavailable.', ['settings', 'client'], 'track', ['Environment settings', 'LiteLLM completion']],
  A3: ['Typed decisions', 'RefundTriageUpdate defines the shape of the downstream decision. Run the example to inspect the actual return value.', ['agent'], 'triage', ['SupportTicket', 'RefundTriageUpdate']],
  A4: ['Edge-case evaluation', 'Use the repo’s urgency cases. In a connected session, the lab compares observed and expected urgency for each selected case.', ['cases', 'eval', 'prompt'], 'urgency', ['Evaluation input', 'SupportTicket', 'Compare urgency']],
};

const expanded = await milestones;
const sourceByPath = entries => Object.fromEntries(entries.map(({path, text}) => [path, text]));
const earlierSources = {
  ...evidence?.sources,
  ...sourceByPath(Object.entries(expanded?.sources ?? {})
    .filter(([id]) => !id.startsWith('final-')).map(([, file]) => file)),
};
const milestoneNames = ['Structured intake', 'Tool calling', 'Memory', 'RAG', 'LangGraph', 'Multi-agent and MCP', 'Observability', 'Evaluation and deployment'];
const root = document.querySelector('#workspace');
let activeMilestone = 1;
let selected = 'C1';

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function button(text, action, className) {
  const node = element('button', text, className);
  node.type = 'button';
  node.addEventListener('click', action);
  return node;
}

const livePanel = document.querySelector('#live-flow');

function openLiveExample(host, recorded, message) {
  if (livePanel.parentElement === host && !livePanel.hidden) return;
  if (livePanel.querySelector('form').getAttribute('aria-busy') === 'true') return;
  recorded.hidden = true;
  host.append(livePanel);
  livePanel.hidden = false;
  const input = livePanel.querySelector('textarea');
  input.value = typeof message === 'string' ? message : '';
  livePanel.querySelector('#live-flow-steps').replaceChildren();
  const submit = livePanel.querySelector('button[type="submit"]');
  livePanel.querySelector('#live-flow-status').textContent = submit.disabled
    ? 'Connect to the local Learn Mode server to send a message.' : '';
  input.focus();
}

function showRecorded(recorded) {
  livePanel.hidden = true;
  recorded.hidden = false;
}

const milestoneTabs = milestoneNames.map((name, index) => {
  const number = index + 1;
  const tab = button('M' + number, () => {
    activeMilestone = number;
    selected = 'C1';
    render();
  });
  tab.disabled = number !== 1 && !expanded?.milestones[number];
  tab.title = tab.disabled ? name + ' · lesson unavailable' : name;
  tab.setAttribute('aria-label', tab.textContent + ' ' + tab.title);
  document.querySelector('#milestones').append(tab);
  return tab;
});

function panel(title, subtitle, className = '') {
  const frame = element('section', undefined, 'panel ' + className);
  const header = element('div', undefined, 'panel-head');
  header.append(element('h2', title));
  if (subtitle) header.append(element('p', subtitle));
  const body = element('div', undefined, 'body');
  frame.append(header, body);
  return [frame, body];
}

function navigation() {
  const nav = element('nav', undefined, 'panel criteria');
  nav.setAttribute('aria-label', 'Milestone 1 criteria');
  for (const [id, [title]] of Object.entries(criteria)) {
    if (id === 'C1' || id === 'A1') nav.append(element('p', id === 'C1' ? 'Core criteria' : 'Advanced', 'caption ' + (id === 'A1' ? 'advanced' : '')));
    const tab = button(undefined, () => {
      selected = id;
      render();
      root.querySelector('[data-criterion="' + id + '"]').focus();
    });
    tab.dataset.criterion = id;
    tab.setAttribute('aria-pressed', String(id === selected));
    tab.append(element('b', id), element('span', title));
    nav.append(tab);
  }
  return nav;
}

const focusPatterns = {
  C1: /def generate_text|response = completion|response_text = generate_text/,
  C2: /llm_model|llm_max_tokens|llm_timeout_seconds/,
  C3: /IssueType|class SupportTicket|issue_type:|order_id:|sentiment:|urgency:|strict=True/,
  C4: /model_validate_json|exactly one JSON|status_code=502|invalid_model_output/,
  C5: /ticket\.(issue_type|order_id|sentiment)|def triage_refund_ticket/,
  A1: /class SupportTicket|model_config|order_id:/,
  A2: /llm_model|response = completion/,
  A3: /class RefundTriageUpdate|triage_status|review_reasons/,
  A4: /expected_urgency|successful|matches/,
};

function sourcePanel(keys) {
  const [frame, body] = panel('Repository source', 'Highlighted lines for ' + selected, 'source');
  const tabs = element('div', undefined, 'files');
  const codeSlot = element('div');
  const pathLabel = element('p', '', 'note');
  pathLabel.style.overflowWrap = 'anywhere';
  function show(key) {
    const path = files[key];
    pathLabel.textContent = path;
    const {view, code} = renderCode(evidence.sources[path].trimEnd(), path, element, {
      highlight: line => focusPatterns[selected].test(line),
    });
    codeSlot.replaceChildren(view);
    for (const tab of tabs.children) {
      const active = tab.dataset.file === key;
      tab.classList.toggle('active', active);
      tab.setAttribute('aria-pressed', String(active));
    }
    const first = code.querySelector('.focus');
    requestAnimationFrame(() => { code.scrollTop = first ? Math.max(0, first.offsetTop - code.offsetTop - 38) : 0; });
  }
  for (const key of keys) {
    const tab = button(files[key].split('/').at(-1), () => show(key), 'pill');
    tab.dataset.file = key;
    tabs.append(tab);
  }
  body.append(tabs, codeSlot, pathLabel);
  show(keys[0]);
  return frame;
}

function detail(label, value) {
  const node = element('details');
  node.append(element('summary', label), element('pre', typeof value === 'string' ? value : JSON.stringify(value, null, 2)));
  return node;
}

function bubble(chat, label, value, user = false) {
  const node = element('div', undefined, 'bubble' + (user ? ' user' : ''));
  node.append(element('strong', label));
  if (typeof value === 'string') node.append(element('div', value));
  else node.append(element('pre', JSON.stringify(value, null, 2)));
  chat.append(node);
  chat.scrollTop = chat.scrollHeight;
}

function lab() {
  const [title, note, , kind] = criteria[selected];
  const [frame, body] = panel(title, note);
  const recorded = element('div');
  const chat = element('div', undefined, 'chat');
  chat.setAttribute('role', 'log');
  const actions = element('div', undefined, 'actions');
  const examples = element('div', undefined, 'examples');
  const trace = element('div');

  let active;
  let replayButton;

  function addExample(key, name, record, replay) {
    const tab = button(name, () => {
      active = {record, replay};
      showRecorded(recorded);
      if (replayButton) replayButton.disabled = !replay;
      chat.replaceChildren(element('p', 'Run the selected recorded example.', 'note'));
      trace.replaceChildren();
      for (const child of examples.children) {
        const chosen = child.dataset.example === key;
        child.setAttribute('aria-pressed', String(chosen));
        child.classList.toggle('active', chosen);
      }
      if (kind === 'urgency') {
        trace.replaceChildren(detail('Expected urgency', record.expected_urgency));
        trace.firstChild.open = true;
      }
    }, 'pill');
    tab.dataset.example = key;
    tab.setAttribute('aria-pressed', 'false');
    examples.append(tab);
  }

  if (kind === 'urgency') {
    for (const record of evidence.urgency) {
      const replay = evidence.urgencyReplays?.[record.id];
      addExample(record.id, record.id, replay ?? record, Boolean(replay));
    }
  } else if (kind) {
    addExample(kind, {track: 'Track an order', invalid: 'Malformed model JSON', triage: 'Tracking through refund triage'}[kind], evidence.replays[kind], true);
    if (kind === 'invalid') addExample('valid', 'Valid model JSON', evidence.replays.track, true);
  }
  if (kind !== 'urgency' || Object.keys(evidence.urgencyReplays ?? {}).length) {
    replayButton = button('Run example', () => {
      if (!active?.replay) return;
      showRecorded(recorded);
      const record = active.record;
      chat.replaceChildren();
      bubble(chat, 'Customer', record.message, true);
      const label = record.status ? 'Replay · HTTP ' + record.status : 'Replay · result';
      bubble(chat, label, record.result);
      trace.replaceChildren(replayChart(record, element, detail));
    }, 'action');
    actions.append(replayButton);
  }
  if (examples.childElementCount) body.append(examples);
  actions.append(button('Live example', () => openLiveExample(body, recorded, active?.record.message), 'pill'));

  chat.append(element('p', 'Choose a recorded example.', 'note'));
  recorded.append(chat, trace);
  body.append(actions, recorded);
  examples.firstElementChild?.click();
  return frame;
}

function render() {
  livePanel.hidden = true;
  if (root.contains(livePanel)) root.after(livePanel);
  const lesson = expanded?.milestones[activeMilestone];
  for (const [index, tab] of milestoneTabs.entries()) {
    if (index + 1 === activeMilestone) tab.setAttribute('aria-current', 'page');
    else tab.removeAttribute('aria-current');
  }
  document.querySelector('.eyebrow').textContent = 'MILESTONE ' + activeMilestone + ' · ' + (lesson?.label ?? 'Structured intake');
  document.querySelector('.hero h1').replaceChildren(
    document.createTextNode(lesson?.title ?? 'From message to support ticket'),
    element('span', '.'),
  );
  document.querySelector('.intro').textContent = lesson?.intro ?? 'Follow a customer message through LiteLLM, Pydantic, and the code that uses the ticket.';
  if (lesson) {
    renderMilestone(root, expanded, activeMilestone, selected, criterion => {
      selected = criterion;
      render();
      root.querySelector('[data-criterion="' + criterion + '"]').focus();
    }, {element, button, panel, openLiveExample, showRecorded});
  } else {
    const layout = element('div', undefined, 'lab');
    layout.append(lab(), sourcePanel(criteria[selected][2]));
    root.replaceChildren(navigation(), layout);
  }

  const sources = lesson?.sourceIds
    ? sourceByPath(lesson.sourceIds.map(id => expanded.sources[id]))
    : earlierSources;
  const workflow = workflowPanel(activeMilestone, selected, sources, {element, button, panel});
  if (workflow) root.append(workflow);
}

if (evidence) {
  render();
  fetch('/api/ui/status', {signal: AbortSignal.timeout(3000)})
    .then(response => response.ok ? response.json() : null)
    .then(status => {
      if (status?.connected) {
        enableLiveFlow();
        document.querySelector("#download").hidden = true;
      }
    }).catch(() => {});
} else {
  root.replaceChildren(element('p', 'The repository evidence could not be loaded. Refresh to try again.'));
}
