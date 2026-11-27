import {importGlossary} from './import-glossary.js';
import {codePurpose} from './code-purposes.js';
import {aiDefinition} from './ai-code-glossary.js';
import {workflowTerms} from './workflow-data.js';

const definitions = {
  dict: 'A Python dictionary maps keys to values, like a JavaScript object. dict[str, str] describes a dictionary with string keys and string values.',
  list: 'A Python list is an ordered, mutable collection, like a JavaScript array. list[str] describes a list of strings.',
  tuple: 'A tuple is a fixed sequence. The position of each value can carry meaning, such as (source, section).',
  set: 'A set stores unique values, like JavaScript Set. It works well for membership checks and removing duplicates.',
  str: 'Python’s string type. In a function signature it describes a text argument or return value.',
  int: 'Python’s integer type. It represents whole numbers, such as a retry count or limit.',
  bool: 'Python’s Boolean type. Its two values are True and False.',
  None: 'Python’s null value. A type such as str | None accepts either text or no value.',
  True: 'Python’s true Boolean value.',
  False: 'Python’s false Boolean value.',
  def: 'Defines a Python function. The indented block below it is the function body.',
  async: 'Marks a coroutine function or an asynchronous context. Calling an async function produces work that can be awaited.',
  await: 'Waits for an asynchronous result while letting the event loop run other work.',
  return: 'Exits the function and gives a value back to its caller.',
  raise: 'Raises an exception. A caller can handle it with try and except.',
  except: 'Handles the named exception raised by the preceding try block.',
  yield: 'Hands a value to the caller and suspends the function. In an async context manager it exposes a resource before cleanup.',
  with: 'Enters a context manager, which handles cleanup when the block finishes. It is used here for resources such as databases or MCP connections.',
  self: 'Refers to the current instance inside a Python class method, similar to this in JavaScript.',
  class: 'Defines a named type and its behavior. Subclassing lets a project reuse framework functionality.',
  import: 'Loads definitions from another Python module so this file can use them.',
  TypeError: 'An exception Python raises when an operation receives an incompatible type.',
  ValueError: 'An exception for a value of the right general type that cannot be used, such as an empty string.',
  Literal: 'Restricts a type annotation to exact values, like a TypeScript union of string literals.',
  TypedDict: 'Describes the expected keys and value types of a Python dictionary, like a TypeScript interface. It does not validate a plain dictionary at runtime.',
  NotRequired: 'Marks a TypedDict key as optional. That key may be missing from the dictionary.',
  dataclass: 'Creates methods such as __init__ for a Python class from its declared fields.',
  BaseModel: 'A Pydantic base class that parses and validates data against the fields declared by a model.',
  BaseSettings: 'A Pydantic base class for configuration. ShopSense derives Settings from it to read and validate environment values.',
  Field: 'Adds Pydantic field metadata and validation rules such as minimum length.',
  ValidationError: 'Pydantic raises this when incoming data fails to match the declared model.',
  model_validate_json: 'A Pydantic method that parses JSON and validates it against a model. M1 uses it to turn model text into a SupportTicket.',
  model_json_schema: 'Exports a Pydantic model as JSON Schema. ShopSense uses this to tell the model which tool arguments it can send.',
  model_dump_json: 'Serializes a Pydantic model as JSON. The MCP client uses it to pass typed refund context to the server process.',
  FastAPI: 'The Python web framework that hosts the ShopSense HTTP endpoints.',
  HTTPException: 'Tells FastAPI to return an HTTP error status and an error payload to the caller.',
  Settings: 'The ShopSense configuration class in settings.py. It supplies the model, credentials, token limit, and timeout.',
  SupportTicket: 'The validated Pydantic type M1 creates from the customer’s message. It carries issue type, order ID, sentiment, and urgency.',
  ClassifyTicketRequest: 'The Pydantic schema for the classification endpoint’s input. It validates the message before the route calls the classifier.',
  RefundTriageUpdate: 'The typed result of refund intake. It tells the graph whether the message is ready for assessment and can carry sentiment or review reasons.',
  classify_ticket: 'The M1 entry point that builds the intake prompt, calls the model, and validates the result as a SupportTicket.',
  generate_text: 'The shared LiteLLM wrapper for text-generation calls, including intake and policy answers.',
  generate_tool_message: 'The LiteLLM wrapper that gives a model available tool definitions and returns its assistant message or tool calls.',
  run_action_agent: 'The action-agent loop. It sends messages to the model, runs allowed tool calls, and feeds their results back until it can answer or must stop.',
  execute_tool: 'The ShopSense tool dispatcher. It checks a tool name and arguments before invoking the matching application function.',
  SessionMemory: 'The in-process conversation history for the latest user and assistant exchanges in one session.',
  PolicyChunk: 'A piece of policy text with source and section metadata, plus a page reference where available.',
  QdrantClient: 'The client that stores and queries ShopSense policy vectors together with citation metadata.',
  BM25Okapi: 'Ranks text passages by keyword relevance. ShopSense combines this ranking with dense-vector results.',
  rerank_passages: 'Reorders the fused retrieval candidates so the strongest evidence appears first in the answer context.',
  RefundState: 'ShopSense’s TypedDict for LangGraph refund state. Nodes read or update keys such as the order reference, assessment, policy citations, and approval decision.',
  ReviewerContext: 'The trusted reviewer context passed to the refund graph. It includes the reviewer’s role for authorization checks.',
  StateGraph: 'LangGraph’s workflow builder. ShopSense uses it to register named nodes and the rules for which node runs next.',
  Runtime: 'LangGraph’s per-run runtime object. The refund node uses it to read the trusted reviewer context.',
  interrupt: 'Pauses the LangGraph run for input. In ShopSense the reviewer receives a payload and can resume the same thread with a decision.',
  Command: 'A LangGraph instruction. Command(resume=...) provides a decision to a paused graph.',
  InMemorySaver: 'An in-process LangGraph checkpointer. It stores graph state while the process runs.',
  SqliteSaver: 'A LangGraph checkpointer that persists graph state in SQLite so the same thread can be resumed later.',
  thread_id: 'The identifier LangGraph uses to find the right conversation or workflow checkpoint when resuming.',
  await_refund_approval: 'The graph node that prepares the reviewer payload and pauses for a human decision.',
  route_after_approval: 'The graph’s routing function for a reviewer decision. It chooses execution, retry, or stop.',
  FastMCP: 'The MCP server framework used to register ShopSense tools and resources.',
  ClientSession: 'The MCP client connection. After initialization it can call a registered tool or read a resource by URI.',
  StdioServerParameters: 'Describes the subprocess command, arguments, and environment used to start the MCP server over stdin and stdout.',
  stdio_client: 'Starts and connects to the MCP server through the subprocess’s standard input and standard output streams.',
  build_server: 'Creates the configured MCP server and registers the handlers available to that customer or refund operation.',
  call_tool: 'Sends an MCP request naming a registered tool and its arguments, then receives its result.',
  read_resource: 'Requests a registered MCP resource by URI. ShopSense uses this to fetch policy text for a reviewer.',
  GROCERY_POLICY_URI: 'The shared MCP identifier for the grocery-policy excerpt, used by both client and server.',
  RefundExecution: 'The Pydantic schema for a refund operation passed from the graph to the MCP server, including trusted request and approval context.',
  ShipmentLookup: 'The typed result of an MCP shipment lookup, with a status and a list of shipments.',
  structuredContent: 'The structured data payload returned by a successful MCP tool call.',
};

const graphPath = 'src/capstone/workflows/graph.py';
const scopedDefinitions = {
  [graphPath]: {
    state: 'The current refund workflow data. Each node reads the state accumulated so far and returns a dictionary of updates.',
    runtime: 'The current LangGraph run context. Here it provides the reviewer information separately from the workflow state.',
    checkpointer: 'The component LangGraph uses to save or load state for a thread. A SQLite checkpointer can persist it across processes.',
  },
  'src/capstone/mcp/client.py': {
    session: 'The active MCP client session for this subprocess. The caller uses it to send tool or resource requests.',
  },
};

export function glossaryMatches(source, path) {
  if (!path.endsWith('.py')) return [];
  const tokens = /#[^\n]*|"""(?:\\[\s\S]|(?!""")[\s\S])*(?:"""|$)|'''(?:\\[\s\S]|(?!''')[\s\S])*(?:'''|$)|"(?:\\[^\n]|[^"\\\n])*"|'(?:\\[^\n]|[^'\\\n])*'|[A-Za-z_]\w*/g;
  const lexicalTokens = [...source.matchAll(tokens)];
  const imports = importGlossary(source, lexicalTokens, (module, name) => {
    const original = module?.startsWith('capstone.') ? 'src/' + module.replaceAll('.', '/') + '.py' : path;
    return aiDefinition(original, name) ?? codePurpose(original, name) ??
      (Object.hasOwn(definitions, name) ? definitions[name] : undefined);
  });
  const matches = [];
  for (const match of lexicalTokens) {
    const word = match[0];
    const context = scopedDefinitions[path];
    const pythonDefinition = Object.hasOwn(definitions, word) ? definitions[word] : undefined;
    const scoped = context && Object.hasOwn(context, word) ? context[word] : undefined;
    const definition = imports.positions.get(match.index) ?? aiDefinition(path, word) ??
      codePurpose(path, word) ?? scoped ?? pythonDefinition ??
      workflowTerms.get(path + ':' + word) ?? imports.bindings.get(word);
    if (definition) matches.push({word, definition, offset: match.index});
  }
  return matches;
}

let nextTooltipId = 0;

function annotateExcerpt(source, path, code, glossary, element) {
  const matches = glossaryMatches(source, path);
  const tokens = new Map();
  const tooltip = element('div', undefined, 'code-tip');
  tooltip.id = 'code-tooltip-' + ++nextTooltipId;
  tooltip.role = 'tooltip';
  tooltip.hidden = true;
  glossary.append(tooltip);

  let active;
  let timer;
  let pinned = false;
  function hide() {
    clearTimeout(timer);
    active?.removeAttribute('aria-describedby');
    active = null;
    pinned = false;
    tooltip.hidden = true;
  }
  function deferHide() {
    if (!pinned) timer = setTimeout(hide, 140);
  }
  function show(token) {
    clearTimeout(timer);
    if (active === token) return;
    hide();
    active = token;
    tooltip.replaceChildren(element('strong', token.textContent), element('span', tokens.get(token)));
    tooltip.hidden = false;
    active.setAttribute('aria-describedby', tooltip.id);
  }
  for (const [enter, leave] of [['pointerover', 'pointerout'], ['focusin', 'focusout']]) {
    code.addEventListener(enter, event => {
      if (tokens.has(event.target)) show(event.target);
    });
    code.addEventListener(leave, event => {
      if (tokens.has(event.target)) deferHide();
    });
  }
  code.addEventListener('click', event => {
    if (!tokens.has(event.target)) return;
    if (pinned && active === event.target) hide();
    else {
      show(event.target);
      pinned = true;
    }
  });
  code.addEventListener('keydown', event => {
    if (event.key === 'Escape') hide();
  });
  tooltip.addEventListener('pointerenter', () => clearTimeout(timer));
  tooltip.addEventListener('pointerleave', deferHide);

  let next = 0;
  return (row, line, offset) => {
    while (next < matches.length && matches[next].offset < offset) next++;
    let cursor = 0;
    while (next < matches.length && matches[next].offset < offset + line.length) {
      const {word, definition, offset: position} = matches[next++];
      const column = position - offset;
      row.append(document.createTextNode(line.slice(cursor, column)));
      const token = element('button', word, 'code-term');
      token.type = 'button';
      tokens.set(token, definition);
      row.append(token);
      cursor = column + word.length;
    }
    row.append(document.createTextNode(line.slice(cursor)));
  };
}


export function renderCode(source, path, element, options = {}) {
  const {start = 0, end, highlight, label = path, className = 'code'} = options;
  const view = element('div');
  const code = element('pre', undefined, className);
  code.tabIndex = 0;
  code.setAttribute('aria-label', label);
  const glossary = element('div', undefined, 'code-glossary');
  glossary.append(element('p', 'Hover, focus, or tap an underlined name for its purpose.', 'note glossary-hint'));
  const appendCode = annotateExcerpt(source, path, code, glossary, element);
  const lines = source.split('\n');
  let offset = lines.slice(0, start).reduce((total, line) => total + line.length + 1, 0);
  for (let index = start; index < (end ?? lines.length); index++) {
    const line = lines[index];
    const row = element('span', undefined, 'line' + (highlight?.(line, index) ? ' focus' : ''));
    const lineNumber = element('mark', index + 1);
    lineNumber.setAttribute('aria-hidden', 'true');
    row.append(lineNumber);
    appendCode(row, line, offset);
    offset += line.length + 1;
    code.append(row);
  }
  if (code.querySelector('.code-term')) view.append(glossary);
  view.append(code);
  return {view, code};
}
