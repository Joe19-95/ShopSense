function reportCards(data, number, lesson) {
  const file = key => data.sources['final-' + key];
  const report = key => JSON.parse(file(key).text);
  const rows = (key, first, last) => file(key).text.split('\n').slice(first, last).join('\n').trim();
  const table = key => file(key).text.split('\n')
    .filter(line => line.startsWith('| ') && !line.startsWith('|---'))
    .map(line => line.split('|').slice(1, -1).map(cell => cell.trim()));
  const card = (title, value) => ({title, value});
  let source;
  let cards;

  if (number === 7) {
    const saved = report('report7');
    const fault = saved.fault_evaluation;
    const degradation = saved.degradation_demo;
    source = file('report7').path;
    switch (lesson.id) {
      case 'C1':
        cards = [card('Refund workflow verification', saved.live_refund_demo)];
        break;
      case 'C2':
      case 'C4':
      case 'A2':
        source = file('kpi').path;
        cards = [card('Recorded Langfuse observations', table('kpi'))];
        if (lesson.id !== 'C2') {
          cards.push(card('Defined warning and critical thresholds', table('threshold')));
          cards.push(card('Recorded reference values', rows('threshold', 22, 27)));
          source += ' · ' + file('threshold').path;
        } else {
          cards.push(card('Recorded total request', file('kpi').text.split('\n').find(line => line.startsWith('| Total request'))));
        }
        break;
      case 'C3':
        cards = [card('Recorded request IDs and HTTP statuses', saved.live_api_demo.scenarios),
          card('API demonstration totals', {passed: saved.live_api_demo.passed, total: saved.live_api_demo.total})];
        break;
      case 'C5':
      case 'A1':
        cards = [card('Provider attempts per request', degradation.provider_attempts),
          card('Recorded degradation result', degradation)];
        break;
      case 'C6':
        cards = [card('Seeded fault workload', {seed: fault.seed, requests: fault.requests}),
          card('Baseline dependency success rate', fault.baseline_success_rate),
          card('Recorded fault comparison', fault)];
        break;
      default:
        cards = [card('Recorded criterion status', saved.advanced_criteria[lesson.id])];
    }
  } else if (number === 8) {
    const saved = report('report8');
    const metrics = saved.evaluation;
    source = file('report8').path;
    switch (lesson.id) {
      case 'C1':
        cards = [card('Defined golden scenarios', saved.golden_cases),
          card('Public API contracts passed', metrics.public_api_contracts)];
        break;
      case 'C2':
        cards = [card('Tool selection before changes', metrics.tool_selection_before),
          card('Tool selection after changes', metrics.tool_selection_after),
          card('Recorded component scores', {routing: metrics.routing, hybrid_retrieval: metrics.hybrid_retrieval,
            policy_citations: metrics.policy_citations, llm_judge: metrics.llm_judge})];
        break;
      case 'C3': {
        const guard = report('guard-report');
        source = file('guard-report').path;
        cards = [card('Recorded guardrail decisions', guard.guardrail_case_results),
          card('Scored guardrail outcomes', guard.guardrail_metrics)];
        break;
      }
      case 'C4':
      case 'A4':
        cards = [card('Health check', saved.live_http_verification.health),
          card('Recorded HTTP verification', saved.live_http_verification)];
        break;
      case 'C5':
      case 'A2':
        cards = [card('Clean-clone setup', {python_version: saved.clean_clone.python_version,
          fresh_environment: saved.clean_clone.fresh_environment, fresh_index_points: saved.clean_clone.fresh_index_points}),
        card('Recorded clean-clone run', saved.clean_clone)];
        break;
      case 'C6':
      case 'A1':
        cards = [card('Recorded local HTTP verification', saved.live_http_verification),
          card('Recorded deployment and verification limits', saved.limitations)];
        break;
      case 'A3': {
        const refund = report('domain');
        source = file('domain').path;
        cards = [card('Refund authorization outcomes', refund.results),
          card('Recorded breach metric', {metric: refund.metric, cases: refund.cases, breaches: refund.breaches, breach_rate: refund.breach_rate})];
        break;
      }
    }
  } else if (lesson.extra === 'golden') {
    return;
  } else if (lesson.extra === 'metrics') {
    source = 'data/shopsense/eval/m4_hybrid_reranked.json';
    const {question_count, dense_baseline, summary} = data.evaluation;
    cards = [card('Questions scored', question_count), card('Dense baseline', dense_baseline),
      card('Hybrid and reranked scores', summary)];
  }

  return cards && {cards, source};
}

export function replayRuns(data, number, lesson, example) {
  if (example?.runs) return example.runs.map(run => ({
    ...run,
    cards: [{title: 'Fixture scenario', value: example.input}, ...run.cards],
    source: example.test.split('::')[0],
    description: 'Values captured from the repository test fixture.',
  }));
  if (lesson.extra === 'golden') return data.golden.map(record => ({
    name: record.id,
    source: 'data/shopsense/eval/m4_golden_questions.json',
    description: 'Saved evaluation fixture. The final box is the expected answer and evidence.',
    cards: [{title: 'Saved evaluation question', value: record.question},
      {title: 'Expected answer and evidence', value: {answer: record.expected_answer, evidence: record.expected_evidence}}],
  }));
  const report = reportCards(data, number, lesson);
  if (report) return [{...report, description: 'Saved evidence. Each box shows a value recorded in the source.'}];
  return [];
}

export function renderReplayCards(chain, cards, count, element) {
  chain.replaceChildren();
  for (const [index, {title, value}] of cards.slice(0, count).entries()) {
    const final = index === cards.length - 1;
    const node = element('li', undefined, 'replay-card' + (final ? ' replay-final' : ''));
    const header = element('div', undefined, 'replay-card-header');
    header.append(element('strong', title));
    if (final) header.append(element('span', 'Final output'));
    node.append(header, element('pre', formatReplayValue(value)));
    chain.append(node);
  }
}

export function formatReplayValue(value) {
  return typeof value === 'string' ? value : JSON.stringify(value, null, 2);
}
