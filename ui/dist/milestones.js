import {renderCode} from './code-glossary.js';
import {formatReplayValue, renderReplayCards, replayRuns} from './milestone-replay-chart.js';

export function renderMilestone(root, data, number, active, select, {element, button, panel, openLiveExample, showRecorded}) {
  const milestone = data.milestones[number];
  const lesson = milestone.criteria.find(item => item.id === active);
  const nav = element('nav', undefined, 'panel criteria');
  nav.setAttribute('aria-label', 'Milestone ' + number + ' criteria');
  for (const item of milestone.criteria) {
    if (item.id === 'C1' || item.id === 'A1') {
      nav.append(element('p', item.id === 'C1' ? 'Core criteria' : 'Advanced',
        'caption' + (item.id === 'A1' ? ' advanced' : '')));
    }
    const tab = button(undefined, () => select(item.id));
    tab.dataset.criterion = item.id;
    tab.setAttribute('aria-pressed', String(item === lesson));
    tab.append(element('b', item.id), element('span', item.title));
    nav.append(tab);
  }

  const [walkthrough, body] = panel(lesson.title, lesson.note);
  const [source, sourceBody] = panel('Repository source', 'Implementation and test evidence', 'source');
  const sourceTabs = element('div', undefined, 'files');
  const codeSlot = element('div');
  const filePath = element('p', undefined, 'note source-path');
  sourceBody.append(sourceTabs, codeSlot, filePath);

  function showFiles(example) {
    const ids = [...lesson.files];
    const testFile = example?.test?.split('::')[0];
    if (testFile && !ids.includes(testFile)) ids.push(testFile);
    sourceTabs.replaceChildren();
    if (!ids.length) {
      codeSlot.replaceChildren();
      filePath.textContent = 'No repository evidence is recorded for this criterion.';
      return;
    }
    function open(id) {
      const file = data.sources[id];
      filePath.textContent = file.path;
      const focus = id === testFile ? example.test.split('::')[1]?.split('[')[0] : null;
      const {view, code} = renderCode(file.text.trimEnd(), file.path, element, {
        highlight: line => Boolean(focus && line.includes('def ' + focus + '(')),
      });
      codeSlot.replaceChildren(view);
      requestAnimationFrame(() => {
        const target = code.querySelector('.focus');
        code.scrollTop = target ? target.getBoundingClientRect().top - code.getBoundingClientRect().top + code.scrollTop - 32 : 0;
      });
      for (const tab of sourceTabs.children) {
        tab.setAttribute('aria-pressed', String(tab.dataset.file === id));
        tab.classList.toggle('active', tab.dataset.file === id);
      }
    }
    for (const id of ids) {
      const name = data.sources[id].path.split('/').at(-1);
      const tab = button(name, () => open(id), 'pill');
      tab.dataset.file = id;
      sourceTabs.append(tab);
    }
    open(ids[0]);
  }

  const rubric = element('details');
  rubric.append(element('summary', 'Evaluation criterion'), element('p', lesson.rubric));
  body.append(rubric);
  const recorded = element('div');
  const supported = lesson.examples.length || replayRuns(data, number, lesson).length;
  if (supported) {
    const options = element('div', undefined, 'examples');
    const variants = element('select');
    variants.setAttribute('aria-label', 'Recorded test case');
    const input = element('p', undefined, 'example-input');
    const chart = element('section', undefined, 'replay-chart');
    const provenance = element('p', undefined, 'note source-path');
    const trace = element('ol', undefined, 'replay-chain');
    chart.append(element('h3', 'Input → result'), provenance, trace);
    chart.hidden = true;
    const result = element('div', undefined, 'replay-result');
    result.setAttribute('role', 'status');
    let example;
    let runs;
    const selectedRun = () => runs[Number(variants.value)];

    const play = button('Run example', () => {
      showRecorded(recorded);
      const run = selectedRun();
      chart.hidden = false;
      provenance.textContent = run.description + ' ' + run.source;
      renderReplayCards(trace, run.cards, run.cards.length, element);
      result.replaceChildren(element('strong', 'Recorded outcome'),
        element('pre', formatReplayValue(run.cards.at(-1).value)));
      if (example) result.append(element('p', example.outcome, 'note'));
    }, 'action');

    function reset() {
      showRecorded(recorded);
      chart.hidden = true;
      trace.replaceChildren();
      result.replaceChildren();
      play.disabled = !runs.length;
    }

    function load(id) {
      example = id ? data.examples[id] : undefined;
      runs = replayRuns(data, number, lesson, example);
      input.textContent = example?.input ?? lesson.note;
      variants.replaceChildren(...runs.map((run, index) => {
        const option = element('option', run.name);
        option.value = index;
        return option;
      }));
      variants.hidden = runs.length < 2;
      reset();
      if (!runs.length) result.append(element('p', 'This example has no captured intermediate values.', 'note'));
      for (const option of options.children) {
        const isSelected = option.dataset.example === id;
        option.setAttribute('aria-pressed', String(isSelected));
        option.classList.toggle('active', isSelected);
      }
      showFiles(example);
    }

    variants.addEventListener('change', reset);
    for (const id of lesson.examples) {
      const option = button(data.examples[id].title, () => load(id), 'pill');
      option.dataset.example = id;
      options.append(option);
    }
    const actions = element('div', undefined, 'actions');
    actions.append(play, button('Live example', () => {
      const cards = selectedRun()?.cards ?? [];
      const message = lesson.extra === 'golden' ? cards[0]?.value
        : cards.find(card => typeof card.value?.message === 'string')?.value.message;
      openLiveExample(body, recorded, message);
    }, 'pill'));
    recorded.append(input, chart, result);
    body.append(options, variants, actions, recorded);
    load(lesson.examples[0]);
  } else {
    showFiles();
    recorded.append(element('p', 'No recorded run is available for this criterion.', 'note'));
    body.append(button('Live example', () => openLiveExample(body, recorded), 'pill'), recorded);
  }

  if (lesson.extra === 'golden') {
    const selector = element('select');
    selector.id = 'golden-question';
    const label = element('label', 'Golden policy question');
    label.htmlFor = selector.id;
    const result = element('div', undefined, 'replay-result');
    for (const record of data.golden) {
      const option = element('option', record.question);
      option.value = record.id;
      selector.append(option);
    }
    function showGolden() {
      const selected = data.golden.find(record => record.id === selector.value);
      const references = element('ul');
      for (const {source, section} of selected.expected_evidence) {
        references.append(element('li', source + ' · ' + section));
      }
      result.replaceChildren(element('strong', 'Expected answer'), element('p', selected.expected_answer), references);
    }
    selector.addEventListener('change', showGolden);
    body.append(label, selector, result);
    showGolden();
  }

  if (lesson.extra === 'metrics') {
    const {summary, dense_baseline: baseline, question_count: count} = data.evaluation;
    const table = element('table', undefined, 'metrics');
    table.append(element('caption', 'Saved retrieval results · ' + count + ' golden questions'));
    const head = element('thead');
    const names = element('tr');
    for (const value of ['Metric', 'Dense', 'Hybrid + rerank']) names.append(element('th', value));
    head.append(names);
    const rows = element('tbody');
    for (const [key, label] of [
      ['precision_at_5', 'Precision@5'], ['recall_at_5', 'Recall@5'], ['mrr_at_5', 'MRR@5'],
      ['cases_with_all_evidence_at_5', 'All evidence found']
    ]) {
      const row = element('tr');
      const heading = element('th', label);
      heading.scope = 'row';
      row.append(heading);
      for (const method of [baseline, summary]) {
        const raw = method[key];
        const coverage = key === 'cases_with_all_evidence_at_5';
        const value = coverage ? raw / count : raw;
        const cell = element('td', coverage ? raw + ' / ' + count : (value * 100).toFixed(1) + '%');
        const bar = element('progress');
        bar.max = 1;
        bar.value = value;
        bar.setAttribute('aria-hidden', 'true');
        cell.append(bar);
        row.append(cell);
      }
      rows.append(row);
    }
    table.append(head, rows);
    body.append(table);
  }

  const layout = element('div', undefined, 'lab');
  layout.append(walkthrough, source);
  root.replaceChildren(nav, layout);
}
