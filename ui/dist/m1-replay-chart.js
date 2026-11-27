export function replayChart(record, element, detail) {
  const report = !record.capture;
  const outcome = record.status ? 'HTTP ' + record.status : report ? 'Evaluation result' : 'Refund triage result';
  const chart = element('section', undefined, 'replay-chart');
  const heading = element('h3', 'Message → result');
  heading.id = 'm1-replay-chart-title';
  chart.setAttribute('aria-labelledby', heading.id);
  const chain = element('ol', undefined, 'replay-chain');
  chart.append(heading, element('p', report
    ? 'Recorded evaluation. The report contains the displayed fields.'
    : 'Recorded fixture run · 0 live model calls', 'note'), chain);

  function step(title, value, type, className = '') {
    const card = element('li', undefined, 'replay-card ' + className);
    const header = element('div', undefined, 'replay-card-header');
    header.append(element('strong', title), element('span', type));
    card.append(header);
    if (value !== undefined) {
      card.append(element('pre', typeof value === 'string' ? value : JSON.stringify(value, null, 2)));
    }
    chain.append(card);
    return card;
  }

  step('Customer message', record.message, 'Text');
  if (report) {
    step('Expected urgency', record.expected_urgency, record.id);
    if (record.result.error_type) {
      step('Did classification return a ticket?', 'No · scoring skipped', 'Decision', 'replay-branch');
    } else {
      step('Observed fields', {
        urgency: record.result.predicted_urgency, sentiment: record.result.predicted_sentiment,
      }, 'Recorded ticket fields');
      step('Does observed urgency match expected urgency?', record.result.match ? 'Yes' : 'No', 'Decision', 'replay-branch');
    }
  } else {
    const {validated_request, messages, model_text, ticket, validation_errors, expected_order_ref} = record.capture;
    if (validated_request) step('Validate the request', validated_request, 'ClassifyTicketRequest');
    else step('Call refund triage', {message: record.message, expected_order_ref}, 'Function arguments');
    const input = step('Prepare messages for LiteLLM', undefined, 'Model input');
    for (const message of messages) input.append(detail(message.role + ' message', message));
    input.lastElementChild.open = true;
    input.append(detail('Captured LiteLLM settings', record.config));
    step('Read the raw model response', model_text, 'JSON text or invalid text');
    const validation = step('Does Pydantic accept the response?', ticket ? 'Yes · create a SupportTicket' : 'No · return an HTTP error', 'Decision', 'replay-branch');
    if (validation_errors) validation.append(detail('Pydantic validation errors', validation_errors));
    if (ticket) step('Validated ticket', ticket, 'SupportTicket');
    if (expected_order_ref) {
      step('Is the issue type a refund request?', {
        issue_type: ticket.issue_type, is_refund_request: ticket.issue_type === 'refund_request',
      }, 'Decision', 'replay-branch');
    }
  }
  step('Final output', record.result, outcome, 'replay-final');
  chart.append(element('p', record.source, 'note source-path'));
  return chart;
}
