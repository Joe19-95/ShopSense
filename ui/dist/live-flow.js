const stepContent = {
  request_validated: ['Pydantic request validation', 'Customer message', 'Validated chat request'],
  classify_intake: ['LangGraph intake', 'Validated chat request', 'Intake workflow entered'],
  input_guard: ['Prompt injection check', 'Customer message', 'Guardrail decision'],
  model: ['Gemini via LiteLLM', 'Instructions and task input', 'Model response'],
  ticket_validation: ['Pydantic ticket validation', 'Model response as JSON', 'Validated support ticket'],
  answer_policy: ['LangGraph policy route', 'Validated ticket classified as a policy question', 'Policy retrieval and answer workflow entered'],
  hybrid_retrieval: ['Hybrid policy search', 'Policy question', 'Candidates from vector and keyword search'],
  embedding: ['Question embedding', 'Policy question', 'Query vector for Qdrant'],
  rerank: ['Policy reranking', 'Retrieved policy passages', 'Passages ranked for relevance'],
  resolve_citations: ['Resolve citations', 'Numeric IDs from the model', 'Policy sources and sections'],
  evidence_guard: ['Policy evidence guardrail', 'Source, section and text of retrieved passages', 'Evidence cleared for use'],
  protected: ['Authentication required', 'Ticket requesting an order or account operation', 'HTTP 401 · No business action ran'],
  review: ['Human review', 'Ticket requiring support review', 'Review guidance returned'],
  refused: ['Request refused', 'Message flagged by the guardrail', 'HTTP 422 · No model call'],
};

function jsonDetails(label, value) {
  const details = document.createElement('details');
  const summary = document.createElement('summary');
  const pre = document.createElement('pre');
  summary.textContent = label;
  pre.textContent = JSON.stringify(value, null, 2);
  details.className = 'flow-details';
  details.append(summary, pre);
  return details;
}

function guardrailDetails({checks, matched}) {
  const details = document.createElement('details');
  const summary = document.createElement('summary');
  summary.textContent = `Checks performed (${checks.length})`;
  const list = document.createElement('ul');
  for (const check of checks) {
    const item = document.createElement('li');
    item.textContent = check.replaceAll('_', ' ') + (check === matched ? ' — matched' : ' — no match');
    list.append(item);
  }
  details.className = 'flow-details';
  details.append(summary, list);
  return details;
}

function flowCard(title, input, output, detail, {failed = false, inputData, outputData} = {}) {
  const item = document.createElement('li');
  item.className = failed ? 'flow-card flow-failed' : 'flow-card';
  const heading = document.createElement('h3');
  heading.textContent = title;
  const meta = document.createElement('p');
  meta.className = 'flow-meta';
  meta.textContent = detail;
  const data = document.createElement('dl');
  for (const [name, value, captured] of [['Input', input, inputData], ['Output', output, outputData]]) {
    const group = document.createElement('div');
    const term = document.createElement('dt');
    term.textContent = name;
    const description = document.createElement('dd');
    description.textContent = value;
    if (captured) description.append(captured);
    group.append(term, description);
    data.append(group);
  }
  item.append(heading, meta, data);
  return item;
}

export function enableLiveFlow() {
  const panel = document.querySelector('#live-flow');
  const form = panel.querySelector('form');
  const message = form.elements.message;
  const submit = form.querySelector('button');
  const steps = panel.querySelector('#live-flow-steps');
  const status = panel.querySelector('#live-flow-status');
  const meter = document.querySelector('#calls');
  let totalCalls = 0;
  submit.disabled = false;
  status.textContent = '';
  for (const example of form.querySelectorAll('[data-example]')) {
    example.addEventListener('click', () => {
      message.value = example.dataset.example;
      message.focus();
    });
  }

  form.addEventListener('submit', async event => {
    event.preventDefault();
    const input = message.value.trim();
    if (submit.disabled || !input) return;
    submit.disabled = true;
    form.setAttribute('aria-busy', 'true');
    steps.replaceChildren();
    status.textContent = 'Running the ShopSense workflow…';
    try {
      const response = await fetch('/api/ui/chat-flow', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({message: input}),
      });
      const reportedCalls = response.headers.get('x-llm-calls');
      if (reportedCalls && /^\d+$/.test(reportedCalls)) {
        totalCalls += Number(reportedCalls);
        meter.textContent = totalCalls;
      }
      const payload = await response.json();
      const flow = JSON.parse(response.headers.get('x-shopsense-flow') ?? '[]');
      let modelTicket;
      let validatedTicket;
      let citationDraft;
      for (const step of flow) {
        const failed = step.outcome === 'failed';
        const [title, description, expectedOutput] = stepContent[step.name] ?? [step.name, 'Workflow data', 'Step complete'];
        const received = step.name === 'request_validated' ? input : description;
        const produced = failed ? 'Step failed before producing a result' : step.output ?? expectedOutput;
        let inputData;
        let outputData;
        if (step.name === 'ticket_validation' && modelTicket) {
          inputData = jsonDetails('Ticket JSON from Gemini', modelTicket);
        }
        if (['answer_policy', 'protected', 'review'].includes(step.name) && validatedTicket) {
          inputData = jsonDetails('Validated ticket', validatedTicket);
        }
        if (step.name === 'resolve_citations' && citationDraft) {
          inputData = jsonDetails('Citation IDs from Gemini', citationDraft);
          outputData = jsonDetails('Resolved citations', payload.citations);
        }
        if (step.details) {
          if (step.name === 'model' && 'citation_ids' in step.details) {
            citationDraft = step.details;
            outputData = jsonDetails('Draft preview and citation IDs', step.details);
          } else if (step.name === 'model') {
            modelTicket = step.details;
            outputData = jsonDetails('Generated ticket fields', step.details);
          } else if (step.name === 'input_guard') {
            outputData = guardrailDetails(step.details);
          } else {
            if (step.name === 'ticket_validation') validatedTicket = step.details;
            outputData = jsonDetails('View output', step.details);
          }
        }
        steps.append(flowCard(title, received, produced, `${step.outcome} · ${step.duration_ms} ms`, {
          failed, inputData, outputData,
        }));
      }
      const calls = Number(reportedCalls ?? 0);
      const callSummary = `${calls} model ${calls === 1 ? 'call' : 'calls'}`;
      status.textContent = response.status === 422 && flow.length === 0
        ? 'HTTP 422 · Request validation stopped the flow.'
        : `HTTP ${response.status} · ${callSummary}`;
      const answer = payload.answer ?? payload.detail?.message ?? payload.detail?.code
        ?? (response.ok ? 'Workflow complete.' : 'The request could not be completed.');
      steps.append(flowCard('FastAPI response', flow.length ? 'Workflow result' : 'Request validation result',
        answer, `HTTP ${response.status}`, {outputData: jsonDetails('Response JSON', payload)}));
    } catch {
      status.textContent = 'Could not read the live flow. Check that the local Learn Mode server is running.';
    } finally {
      submit.disabled = false;
      form.removeAttribute('aria-busy');
    }
  });
}
