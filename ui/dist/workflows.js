import {renderCode} from './code-glossary.js';
import {workflowFor} from './workflow-data.js';

export function sourceLine(lines, symbol) {
  const declaration = lines.findIndex(line =>
    ['def ', 'async def ', 'class '].some(prefix => line.trimStart().startsWith(prefix + symbol + '(') ||
      line.trimStart() === prefix + symbol + ':'));
  return declaration >= 0 ? declaration : lines.findIndex(line => line.includes(symbol));
}

export function workflowPanel(milestone, criterion, sources, {element, button, panel}) {
  const flow = workflowFor(milestone, criterion);
  if (!flow) return null;
  const [frame, body] = panel('Workflow chart', 'Follow the call order. Select a step to see its file, function, and role.', 'workflow');
  if (flow.note) body.append(element('p', flow.note, 'workflow-note'));

  const paths = element('div', undefined, 'files workflow-paths');
  paths.setAttribute('aria-label', 'Workflow paths');
  paths.hidden = flow.paths.length < 2;
  const layout = element('div', undefined, 'workflow-layout');
  const chart = element('ol', undefined, 'workflow-chart');
  chart.setAttribute('aria-label', 'Calls in execution order');
  const inspector = element('section', undefined, 'workflow-inspector');
  inspector.setAttribute('aria-label', 'Selected workflow step');
  layout.append(chart, inspector);
  body.append(paths, layout);

  function selectStep(step, active) {
    const {path, symbol, label, description} = step;
    const pathLabel = element('p', path, 'note source-path');
    inspector.replaceChildren(element('h3', label), element('p', description), pathLabel);
    const source = sources[path];
    if (source === undefined) return;
    const lines = source.split('\n');
    const index = sourceLine(lines, symbol);
    if (index < 0) return;
    pathLabel.textContent += ' · line ' + (index + 1);
    const sourceKey = element('code', symbol, 'workflow-symbol');
    const {view} = renderCode(source, path, element, {
      start: Math.max(0, index - 2),
      end: Math.min(index + 19, lines.length),
      highlight: (_, line) => line === index,
      label: path + ' near ' + symbol,
      className: 'code workflow-code',
    });
    inspector.append(sourceKey, view);
    for (const tab of chart.querySelectorAll('button')) {
      tab.setAttribute('aria-pressed', String(tab === active));
    }
  }

  function selectPath(path, active) {
    chart.replaceChildren();
    for (const step of path.steps) {
      const item = element('li');
      const tab = button(undefined, () => selectStep(step, tab), 'workflow-node');
      tab.append(element('strong', step.label), element('code', step.path.split('/').at(-1) + ' · ' + step.symbol));
      item.append(tab);
      chart.append(item);
    }
    for (const tab of paths.children) tab.setAttribute('aria-pressed', String(tab === active));
    selectStep(path.steps[0], chart.querySelector('button'));
  }

  for (const path of flow.paths) {
    const tab = button(path.title, () => selectPath(path, tab), 'pill');
    paths.append(tab);
  }
  selectPath(flow.paths[0], paths.firstElementChild);
  return frame;
}
