const capstone = 'src/capstone/';
const files = {
  api: capstone + 'api/main.py',
  intake: capstone + 'agents/intake_agent.py',
  schema: capstone + 'schemas/intake.py',
  settings: capstone + 'settings.py',
  llm: capstone + 'llm/client.py',
  prompt: 'prompts/intake.md',
  urgency: 'scripts/evaluate_urgency.py',
  urgencyData: 'evaluation/m1_urgency_cases.json',
  agent: capstone + 'agents/action_agent.py',
  tools: capstone + 'tools/definitions.py',
  dispatch: capstone + 'tools/executor.py',
  actions: capstone + 'tools/actions.py',
  session: capstone + 'memory/session.py',
  memory: capstone + 'memory/long_term.py',
  procedures: capstone + 'memory/procedures.py',
  build: 'scripts/build_index.py',
  ingest: capstone + 'rag/ingestion.py',
  chunks: capstone + 'rag/chunking.py',
  index: capstone + 'rag/index.py',
  retrieve: capstone + 'rag/retrieval.py',
  rerank: capstone + 'rag/reranking.py',
  answer: capstone + 'rag/answer.py',
  eval: 'scripts/eval_m4_hybrid.py',
  graph: capstone + 'workflows/graph.py',
  restart: 'tests/integration/test_m5_refund_restart.py',
  graphTest: 'tests/unit/test_m5_refund_graph.py',
  ragAgent: capstone + 'agents/rag_agent.py',
  reviewer: capstone + 'agents/reviewer_agent.py',
  client: capstone + 'mcp/client.py',
  server: capstone + 'mcp/server.py',
  resource: capstone + 'mcp/resources.py',
  crossProcess: 'tests/integration/test_m6_mcp_refund_execution.py',
  mcpShippingTest: 'tests/integration/test_m6_mcp_shipping.py',
  toolsTest: 'tests/unit/test_tool_executor.py',
  privacyTest: 'tests/unit/test_long_term_memory.py',
};

const steps = {
  request: ['Receive a ticket', 'api', 'classify', 'FastAPI accepts the validated request and constructs settings for this classification.'],
  config: ['Load configuration', 'settings', 'Settings', 'Pydantic reads the configured model and generation limits, with the key kept on the server.'],
  classify: ['Prepare model messages', 'intake', 'classify_ticket', 'Read the system prompt and keep the customer message in its own role.'],
  prompt: ['Read the intake instructions', 'prompt', 'JSON object', 'The prompt asks for one JSON object and enumerates the four ticket fields.'],
  generate: ['Call LiteLLM', 'llm', 'generate_text', 'Pass the configured model, credentials, token limit, and timeout to the provider-neutral client.'],
  validate: ['Validate model JSON', 'intake', 'model_validate_json', 'Pydantic parses the model output as a SupportTicket. Invalid output raises a validation error.'],
  schema: ['Apply ticket field rules', 'schema', 'SupportTicket', 'Issue type, sentiment, and urgency have allowed values. The order ID is nullable.'],
  apiFail: ['Return HTTP 502', 'api', 'invalid_model_output', 'FastAPI returns this code when the model output is invalid or empty.'],
  triage: ['Classify for refund triage', 'intake', 'triage_refund_ticket', 'Calls the classifier, then reads issue type, order ID, and sentiment from the typed ticket.'],
  triageResult: ['Return the routing decision', 'intake', 'RefundTriageUpdate', 'The typed update carries statuses such as ready, not_a_refund, or order_mismatch.'],
  urgencyData: ['Read urgency examples', 'urgencyData', 'expected_urgency', 'The dataset pairs each customer message with the expected urgency.'],
  urgency: ['Score the classifier', 'urgency', 'expected_urgency', 'The script compares each validated ticket’s urgency with the expected label.'],
  agent: ['Start the action agent', 'agent', 'run_action_agent', 'Builds the message list and chooses which tools this interaction may expose.'],
  definitions: ['Describe available tools', 'tools', 'GET_SHIPMENTS_TOOL', 'The shipping tool definition supplies a name, explanation, and generated JSON argument schema.'],
  ask: ['Ask for a tool or final reply', 'llm', 'generate_tool_message', 'LiteLLM receives the available tool contracts along with the conversation.'],
  limit: ['Check the iteration budget', 'agent', 'if iteration == MAX_AGENT_ITERATIONS - 1', 'Four model rounds are allowed. The last round cannot start a tool call that would need another model turn.'],
  dispatch: ['Validate and dispatch', 'dispatch', 'execute_tool', 'Validate the supplied tool arguments before calling application logic.'],
  toolReturn: ['Append the tool result', 'agent', '"role": "tool"', 'The result is fed back with the tool call ID so the next model response can use it.'],
  reply: ['Return the final answer', 'agent', 'if not tool_calls:', 'When the model returns an answer without tool calls, the agent returns it.'],
  assessTool: ['Apply refund rules', 'actions', 'assess_damaged_refund', 'Business logic checks eligibility and determines how the request should be handled.'],
  toolTest: ['Exercise valid and invalid inputs', 'toolsTest', 'test_invalid_shipping_arguments_do_not_execute_lookup', 'The test asserts that invalid arguments prevent a shipment lookup from executing.'],
  history: ['Read recent turns', 'session', 'history', 'Return recent user and assistant messages for the same session.'],
  record: ['Save the completed exchange', 'session', 'record_exchange', 'The session retains the latest message pairs within its configured limit.'],
  saveEvent: ['Log an event in SQLite', 'memory', 'record_refund_review_opened', 'Save the refund-review event with its customer, order, session, and timestamp.'],
  loadEvent: ['Read the event for this customer', 'memory', 'load_refund_review_event', 'The database lookup scopes the case to the authenticated customer.'],
  savePref: ['Write or update a preference', 'memory', 'save_resolution_preference', 'The persistent store records the latest preference for that customer.'],
  loadPref: ['Read the customer preference', 'memory', 'load_resolution_preference', 'A later session can load the preference using the customer identity.'],
  privacy: ['Verify that another identity is isolated', 'privacyTest', 'test_m3_c2_refund_event_lookup_is_scoped_to_customer', 'The test compares the customer who owns the event with a different customer.'],
  procedure: ['Read the latest procedure', 'procedures', 'load_electronics_return_procedure', 'Load the currently available electronics-return policy sections.'],
  corpus: ['Select corpus files', 'build', 'load_corpus_chunks', 'Group policy sources and use Markdown first when both formats exist.'],
  pdf: ['Extract the PDF pages', 'ingest', 'read_policy_pages', 'Extract page text while retaining page numbers for citations.'],
  splitMd: ['Split at Markdown headings', 'chunks', 'split_markdown', 'Produce text passages with source and section metadata.'],
  splitPdf: ['Split PDF clauses', 'chunks', 'split_pdf', 'Use clause boundaries and keep PDF page metadata.'],
  index: ['Write policy vectors and payloads', 'index', 'index_policy_chunks', 'Qdrant stores vectors with the passages and citation metadata.'],
  retrieval: ['Embed the query and fetch dense candidates', 'retrieve', 'retrieve_passages', 'Query Qdrant by vector similarity and retain the candidate IDs.'],
  keyword: ['Rank text matches with BM25', 'retrieve', 'bm25.get_scores', 'Score keyword matches over the full corpus, including passages absent from the dense results.'],
  fusion: ['Fuse the ranked lists', 'retrieve', 'fused_scores = {}', 'Reciprocal rank fusion combines votes from the dense and keyword rankings.'],
  rerank: ['Rerank the merged candidates', 'rerank', 'rerank_passages', 'Validate the returned ranking and reorder the passages for the answer stage.'],
  answer: ['Prepare the grounded answer request', 'answer', 'answer_policy_question', 'The answer function asks retrieval for evidence, then builds an answer prompt from those passages.'],
  citations: ['Resolve citations or abstain', 'answer', 'citation_ids =', 'Citation IDs must map to the supplied evidence. If none are usable, the answer abstains.'],
  golden: ['Load the golden cases', 'eval', 'golden_path =', 'Each question includes expected evidence identified by source and section.'],
  scores: ['Score the retrieved order', 'eval', 'metrics = score_ranking', 'Compare the actual top-five ranking with each case’s expected evidence.'],
  report: ['Compare and save metrics', 'eval', 'deltas =', 'Calculate changes against the saved baseline using the same golden set and cutoff.'],
  graph: ['Build the refund graph', 'graph', 'build_refund_graph', 'Registers nodes, conditional edges, checkpointing, and the graph recursion limit.'],
  state: ['Define the state contract', 'graph', 'RefundState', 'The typed dictionary defines what information nodes can read and update.'],
  graphTriage: ['Run the configured triage node', 'graph', 'triage_refund', 'When intake settings are supplied, the node calls the typed refund triage function.'],
  assessment: ['Run deterministic assessment', 'graph', 'assess_refund', 'The graph calls the refund assessment logic and records the result and review reasons.'],
  route: ['Read the next step from state', 'graph', 'route_after_assessment', 'The edge routes to approval, execution, manual review, or stop according to the assessment.'],
  gate: ['Interrupt for a human decision', 'graph', 'await_refund_approval', 'Build the reviewer payload and pause at LangGraph interrupt.'],
  decision: ['Route the resumed decision', 'graph', 'route_after_approval', 'Approval can proceed to execution, an invalid response may retry, and rejection stops.'],
  execute: ['Execute the approved path', 'graph', 'execute_refund', 'Build trusted arguments and call the domain action to record a mock refund.'],
  stop: ['End without a refund', 'graph', '"stop": END', 'The stop edge terminates without entering the execution node.'],
  retry: ['Retry an invalid response', 'graph', 'attempts = state.get', 'Count invalid responses. When the cap is reached, stop instead of interrupting again.'],
  restart: ['Restart and resume the same thread', 'restart', 'test_m5_refund_approval_resumes_after_process_is_killed', 'The integration test demonstrates that a killed process can resume from the SQLite checkpoint.'],
  graphTest: ['Assert the graph outcomes', 'graphTest', 'test_m5_graph_records_refund_decision', 'Parameterized tests cover the auto, approve, reject, and invalid-decision paths.'],
  graphPref: ['Load preference for the reviewer', 'graph', 'load_reviewer_context', 'When a customer memory database is provided, read the resolution preference before review.'],
  graphEvidence: ['Request policy evidence', 'graph', 'load_policy_evidence', 'When a policy answerer is provided, load evidence and use a revised question if the reviewer requests a retry.'],
  policyAgent: ['Call the policy answerer', 'ragAgent', 'get_refund_policy_evidence', 'Wrap the configured policy answerer and return the citations for the graph state.'],
  review: ['Check citation coverage', 'reviewer', 'review_policy_evidence', 'Valid citations can reach human review. Missing citations can request a retry or appear as a review reason.'],
  lookupNode: ['Look up the order through MCP', 'graph', 'lookup_order', 'When MCP order lookup is enabled, continue to assessment only after a matching order is found.'],
  lookupClient: ['Send an order tool request', 'client', 'get_order_over_mcp', 'Pass the order reference plus the authenticated customer context to the client helper.'],
  shippingClient: ['Send a shipment tool request', 'client', 'get_shipments_over_mcp', 'Pass the order reference to the get_shipments tool using a scoped MCP session.'],
  refundNode: ['Enter the MCP refund node', 'graph', 'execute_mcp_refund', 'After routing to execution, build the typed RefundExecution request from trusted graph data.'],
  refundClient: ['Send the refund operation', 'client', 'execute_refund_over_mcp', 'The client serializes a scoped refund context for the MCP process and requests execute_refund.'],
  transport: ['Open a stdio session', 'client', '_open_session', 'The client starts the server subprocess and initializes a ClientSession over stdin and stdout.'],
  server: ['Build the server and register handlers', 'server', 'build_server', 'The subprocess registers tools and resources, or only the refund tool when launched with a refund context.'],
  rpc: ['Call the registered tool', 'client', '_call_tool', 'After the session opens, call_tool sends the name and arguments. The client checks for structured content or an error on return.'],
  owned: ['Check order ownership', 'server', 'find_owned_order', 'Use the customer bound to the server session. Missing and unauthorized orders share the same lookup outcome.'],
  orderServer: ['Run the order handler', 'server', 'get_order', 'Look up the scoped order and return a structured summary when found.'],
  shippingServer: ['Run the shipment handler', 'server', 'get_shipments', 'Use the owned order to look up saved tracking IDs and last scan states.'],
  refundServer: ['Run the refund handler', 'server', 'execute_refund', 'Call request_damaged_refund with the typed context provided by the workflow.'],
  refundWrite: ['Check and record the mock refund', 'actions', 'request_damaged_refund', 'The domain action applies authorization and persists the result when the refund qualifies.'],
  resourceNode: ['Request the grocery policy', 'graph', 'load_mcp_policy', 'When enabled, fetch the policy resource and store it in graph state for the approval node.'],
  resourceClient: ['Read a resource URI', 'client', 'read_grocery_policy_over_mcp', 'Open a scoped MCP session and call read_resource using the registered URI.'],
  resourceServer: ['Return policy sections 4 and 5', 'server', 'get_grocery_policy', 'Read the grocery policy Markdown and extract the sections used for the review.'],
  crossProcess: ['Verify approval across processes', 'crossProcess', 'test_m6_refund_resumes_across_processes', 'The test resumes the saved thread with approve or reject and checks the mock refund database.'],
  shippingTest: ['Verify request scope and results', 'mcpShippingTest', 'test_m6_shipping_lookup_over_mcp', 'The integration test checks shipped, pending, and unauthorized order cases.'],
};

const classify = ['request','config','classify','generate','validate'];
const order = ['lookupNode','lookupClient','transport','server','rpc','orderServer','owned','assessment'];
const ship = ['shippingClient','transport','server','rpc','shippingServer','owned'];
const resource = ['resourceNode','resourceClient','transport','server','resourceServer','gate'];
const refund = ['refundNode','refundClient','transport','server','rpc','refundServer','refundWrite'];
const review = ['graphEvidence','policyAgent','review'];
const rag = ['retrieval','keyword','fusion','rerank'];
const intakeBranches = [
  ['Valid model output', ['classify','prompt','generate','validate','schema']],
  ['Malformed model JSON', ['classify','prompt','generate','validate','apiFail']],
];
const approval = [
  ['Approve', ['assessment','route','gate','decision','execute','refundWrite']],
  ['Reject', ['assessment','route','gate','decision','stop']],
  ['Invalid response', ['assessment','route','gate','decision','retry']],
];
const reviewer = [
  ['Citations found', [...review,'gate']],
  ['Missing citations', [...review,'graphEvidence','policyAgent','review','gate']],
];

const one = (label, ...keys) => [[label,keys]];
const gap = (note, paths = []) => ({note, paths});

const criteria = {
  1: {
    C1: one('Classify a support request', ...classify),
    C2: one('Apply configured model settings', 'request','config','classify','generate'),
    C3: one('Parse a typed ticket', 'classify','generate','validate','schema'),
    C4: intakeBranches,
    C5: one('Route using typed ticket fields', 'triage','classify','generate','validate','triageResult'),
    A1: gap('The snapshot shows field validation. It has no cross-field validation function to trace.', one('Existing field validation','validate','schema')),
    A2: gap('The snapshot contains one configurable model path. A two-provider comparison is unavailable.', one('Existing provider path','config','generate')),
    A3: one('Build a typed triage update','triage','classify','validate','triageResult'),
    A4: one('Evaluate urgency cases','urgencyData','classify','generate','validate','urgency'),
  },
  2: {
    C1: [['Call a tool',['agent','definitions','ask','dispatch','toolReturn','ask','reply']],['Respond directly',['agent','ask','reply']]],
    C2: one('Publish and use the shipping tool contract','definitions','agent','ask','dispatch'),
    C3: [['Tool succeeds',['ask','dispatch','toolReturn','ask','reply']],['Test an argument error',['toolTest','dispatch']]],
    C4: [['Final answer',['agent','ask','reply']],['Repeated tool requests',['agent','ask','dispatch','toolReturn','ask','limit']]],
    C5: [['Validate a tool call',['ask','dispatch','toolReturn']],['Evaluate refund eligibility',['assessment','assessTool','route']]],
    A1: gap('This agent implements an iteration budget. Shared backoff and circuit-breaker evidence is unavailable.', one('Existing iteration cap','agent','ask','limit')),
    A2: [['In-process dispatch',['agent','ask','dispatch']],['MCP-backed order lookup',order]],
    A3: one('Reason, act, and observe','agent','ask','dispatch','toolReturn','ask','reply'),
    A4: one('Test dispatch validation','toolTest','dispatch'),
  },
  3: {
    C1: one('Use earlier conversation turns','agent','history','ask','reply','record'),
    C2: one('Save and recall a review event','saveEvent','dispatch','loadEvent'),
    C3: one('Apply a saved preference in another session','savePref','agent','loadPref','ask'),
    C4: one('Read an updated return procedure','procedure','splitMd'),
    C5: one('Write and read scoped SQLite records','saveEvent','loadEvent','privacy'),
    C6: one('Index and retrieve with citation metadata','corpus','splitMd','index','retrieval'),
    A1: gap('The current history keeps recent exchanges. A summary or early-fact preservation run is unavailable.',one('Recent exchanges','record','history')),
    A2: [['Record a review event',['saveEvent','loadEvent']],['Update and read preferences',['savePref','loadPref']]],
    A3: [['Conversation bound',['record','history']],['Policy relevance',rag]],
    A4: gap('Customer isolation is verified. Retention and deletion flows are unavailable.',one('Verify customer isolation','saveEvent','loadEvent','privacy')),
  },
  4: {
    C1: [['Markdown path',['corpus','splitMd','index']],['PDF fallback',['corpus','pdf','splitPdf','index']]],
    C2: one('Combine dense, keyword, and reranked results',...rag),
    C3: [['Cited answer',['answer','retrieval','rerank','generate','citations']],['Abstain without usable citations',['answer','generate','citations']]],
    C4: one('Pair each question with expected evidence','golden','retrieval','scores'),
    C5: one('Compare retrieval runs','golden','retrieval','rerank','scores','report'),
    A1: gap('The snapshot includes two comparable runs. A third variant and latency/cost evidence are unavailable.',one('Existing comparison','golden','scores','report')),
    A2: gap('An LLM-judge comparison is unavailable. The current scorer checks evidence deterministically.',one('Deterministic scoring','golden','scores','report')),
    A3: gap('An evaluation trace artifact is unavailable.',one('Current evaluation output','golden','scores','report')),
    A4: [['Score a sourced case',['golden','retrieval','scores']],['Handle insufficient support',['answer','generate','citations']]],
  },
  5: {
    C1: one('Move typed state through a graph','state','graph','assessment','route'),
    C2: [['Eligible automatic refund',['assessment','assessTool','route','execute','refundWrite']],['Route for review',['assessment','assessTool','route','gate']]],
    C3: [approval[2],approval[1]],
    C4: one('Pause and resume a durable thread','graph','gate','restart','decision'),
    C5: approval,
    C6: one('Combine intake, memory, and tools','graphTriage','triage','assessment','graphPref','graphEvidence','gate'),
    A1: gap('The workflow records the reviewer decision in state. A complete approver/time/reason audit is unavailable.',approval.slice(0,2)),
    A2: gap('Risk-based branches are implemented. TTL and time travel are unavailable.',approval.slice(0,2)),
    A3: one('Test the graph’s branches','graphTest','assessment','route','decision'),
    A4: [['Auto-execute eligible requests',['assessment','route','execute']],['Pause when review is required',['assessment','route','gate','decision']]],
  },
  6: {
    C1: one('Follow the specialized refund workflow','graphTriage','lookupNode','assessment','graphEvidence','policyAgent','review','resourceNode','gate','refundNode'),
    C2: [['Owned order lookup',order],['Shipment lookup and ownership',ship]],
    C3: reviewer,
    C4: [['Resume and approve',['gate','crossProcess','decision',...refund]],['Resume and reject',['gate','crossProcess','decision','stop']]],
    C5: [['Order lookup',order],['Shipment lookup',ship],['Execute a mock refund',refund]],
    C6: one('Read a policy resource over MCP',...resource),
    A1: gap('The server exposes tools and a resource. An application call to an MCP prompt is unavailable.',one('Existing resource call',...resource)),
    A2: [['Scoped tools',ship],['Scoped refund execution',refund]],
    A3: reviewer,
    A4: gap('This repository uses stdio. Another server or transport is unavailable.',one('Current stdio path',...ship)),
  },
};

Object.assign(files, {
  "final-api": "src/capstone/api/main.py",
  "final-trace": "src/capstone/observability/tracing.py",
  "final-log": "src/capstone/observability/logging.py",
  "final-degrade": "src/capstone/observability/degradation.py",
  "final-llm": "src/capstone/llm/client.py",
  "final-retry": "src/capstone/llm/reliability.py",
  "final-mcp": "src/capstone/mcp/reliability.py",
  "final-fault": "scripts/run_m7_fault_harness.py",
  "final-demo7": "scripts/demo_m7_degradation.py",
  "final-report7": "evaluation/m7_evaluation_summary.json",
  "final-kpi": "evaluation/m7_kpi_report.md",
  "final-threshold": "docs/M7_KPI_THRESHOLDS.md",
  "final-run7": "docs/M7_RUNBOOK.md",
  "final-run8": "docs/M8_RUNBOOK.md",
  "final-report8": "evaluation/m8_evaluation_summary.json",
  "final-report8md": "docs/M8_EVALUATION_REPORT.md",
  "final-guard-report": "evaluation/m8_c3_guardrail_summary.json",
  "final-domain": "evaluation/m8_domain_metrics.json",
  "final-http": "scripts/eval_m8_e2e_api.py",
  "final-judge": "scripts/eval_m8_answers.py",
  "final-tools": "scripts/eval_m8_tool_selection.py",
  "final-refund": "scripts/eval_m8_refund_authority.py",
  "final-intake": "src/capstone/agents/intake_agent.py",
  "final-scan": "src/capstone/guardrails/injection.py",
  "final-evidence": "src/capstone/guardrails/evidence.py",
  "final-retrieve": "src/capstone/rag/retrieval.py",
  "final-answer": "src/capstone/rag/answer.py",
  "final-arch": "docs/architecture.md",
  "final-readme": "README.md",
  "final-check8": "docs/M8_DEMO_CHECKLIST.md"
});
Object.assign(steps, {
  "final-httpTrace": [
    "Start a trace for the HTTP request",
    "final-api",
    "observe_ai_request",
    "When Langfuse is configured, the middleware creates a request trace for /chat and ticket classification and records its HTTP result."
  ],
  "final-requestTrace": [
    "Set request and session context",
    "final-trace",
    "trace_request",
    "Sets trace metadata and makes the parent observation available to instrumented work beneath it."
  ],
  "final-nodeTrace": [
    "Observe a workflow node",
    "final-trace",
    "trace_workflow_node",
    "Creates a nested observation for an instrumented node in the active trace."
  ],
  "final-toolTrace": [
    "Observe an MCP tool",
    "final-trace",
    "trace_mcp_tool",
    "Adds a tool observation below the active request so dependency timings can be attributed to that operation."
  ],
  "final-model": [
    "Call the model under instrumentation",
    "final-llm",
    "generate_text",
    "Wraps the provider call with tracing and reliability logic before reading the reply."
  ],
  "final-generation": [
    "Record model usage",
    "final-trace",
    "trace_llm_generation",
    "Creates a generation observation and records the model, usage and costs made available by the provider response."
  ],
  "final-mask": [
    "Mask trace I/O",
    "final-trace",
    "mask_trace_io",
    "Redacts observation input and output before export."
  ],
  "final-safeSpan": [
    "Filter spans before export",
    "final-trace",
    "should_export_safe_span",
    "Checks whether a span can be exported without exposing raw data."
  ],
  "final-log": [
    "Configure service diagnostics",
    "final-log",
    "configure_logging",
    "Provides leveled application logging for service diagnostics."
  ],
  "final-kpi": [
    "Read the recorded refund KPI table",
    "final-kpi",
    "4102",
    "Compare the observed token, cost and latency totals with the per-operation values."
  ],
  "final-threshold": [
    "Read the warning and critical thresholds",
    "final-threshold",
    "Threshold definitions",
    "Thresholds are defined for interpretation. Automated delivery of alerts was not configured."
  ],
  "final-retryModel": [
    "Retry only transient provider failures",
    "final-retry",
    "call_model",
    "Counts provider attempts and delegates to bounded retry and circuit-breaker logic."
  ],
  "final-mcpRetry": [
    "Protect dependency operations",
    "final-mcp",
    "protect_mcp_operation",
    "Read-only calls may retry. An uncertain write gets a single attempt and requires reconciliation."
  ],
  "final-degrade": [
    "Record degradation metadata",
    "final-degrade",
    "trace_dependency",
    "Writes dependency details such as attempts, retries, and breaker state to the current trace."
  ],
  "final-fallback": [
    "Record fallback at the caller",
    "final-degrade",
    "record_fallback",
    "Marks the safe fallback so the run can report degradation explicitly."
  ],
  "final-outage": [
    "Inspect the outage demonstration",
    "final-demo7",
    "main",
    "Uses injected failures to show retries, a safe outcome, and a later call blocked by the open circuit."
  ],
  "final-seed": [
    "Build a repeatable fault workload",
    "final-fault",
    "build_seeded_workload",
    "Seeds the workload so baseline and hardened paths face comparable dependency behavior."
  ],
  "final-baseline": [
    "Run without hardening",
    "final-fault",
    "run_baseline",
    "Measures dependency success before adding recovery behavior."
  ],
  "final-hard": [
    "Run with reliability enabled",
    "final-fault",
    "run_hardened",
    "Measures success and safe fallback separately under the seeded workload."
  ],
  "final-faultResult": [
    "Read the saved comparison",
    "final-report7",
    "\"fault_evaluation\"",
    "The 30-request comparison records 43.33% baseline success and 63.33% hardened success."
  ],
  "final-scenarios": [
    "Read the final scenario count",
    "final-report8",
    "\"golden_cases\"",
    "The final summary records 22 defined scenarios. The public API contract checks cover 19."
  ],
  "final-payload": [
    "Build the expected HTTP request",
    "final-http",
    "request_payload",
    "Turns cases supported by the public API into the correct request payload."
  ],
  "final-assessHttp": [
    "Score the HTTP result",
    "final-http",
    "assess_http",
    "Compares the observed API response against its expected contract."
  ],
  "final-scoreTool": [
    "Check tool selection",
    "final-tools",
    "score_tool_selection",
    "Compares the expected tool with the first observed choice for the case."
  ],
  "final-scoreSource": [
    "Verify required source sections",
    "final-judge",
    "score_required_sections",
    "Checks retrieval and citation evidence with deterministic criteria."
  ],
  "final-judge": [
    "Apply the model judge",
    "final-judge",
    "judge_answer",
    "Asks a model to evaluate the answer against the expected criteria and validates the judgment."
  ],
  "final-intake": [
    "Check the intake boundary",
    "final-intake",
    "classify_ticket",
    "Validates the message, checks for injection, and classifies the request into typed fields."
  ],
  "final-scan": [
    "Apply deterministic input rules",
    "final-scan",
    "scan_for_injection",
    "Looks for instruction patterns that cross the customer or retrieved-evidence boundary."
  ],
  "final-retrieval": [
    "Retrieve policy candidates",
    "final-retrieve",
    "retrieve_passages",
    "Uses the indexed corpus to find candidate policy passages."
  ],
  "final-evidence": [
    "Validate policy evidence",
    "final-evidence",
    "validate_retrieved_evidence",
    "Checks candidate structure and scans source, section, and text for injection."
  ],
  "final-answer": [
    "Generate and check a cited answer",
    "final-answer",
    "answer_policy_question",
    "Uses verified policy evidence to produce a response and map valid citations back to their sources."
  ],
  "final-chat": [
    "Accept a public chat request",
    "final-api",
    "def chat",
    "Uses the chat graph and translates its routing and guardrail outcomes into HTTP responses."
  ],
  "final-reject": [
    "Return an explicit refusal",
    "final-api",
    "status == \"prompt_injection_detected\"",
    "Returns HTTP 422 with a reason when the workflow blocks customer input."
  ],
  "final-protect": [
    "Require authentication for account operations",
    "final-api",
    "status == \"authentication_required\"",
    "Returns HTTP 401 for protected operations without performing the action."
  ],
  "final-validate": [
    "Validate the public response",
    "final-api",
    "return ChatResponse.model_validate",
    "Returns the validated route, status, answer, and citations for supported responses."
  ],
  "final-health": [
    "Check service availability",
    "final-api",
    "def health",
    "GET /health returns the service health response."
  ],
  "final-setup": [
    "Follow the clean-clone setup",
    "final-run8",
    "## Setup",
    "Install the pinned dependencies and build a fresh policy index before the final run."
  ],
  "final-tests": [
    "Run the regression suite",
    "final-run8",
    "## Automated regression",
    "Includes live intake checks when enabled. The final saved report records the result."
  ],
  "final-serve": [
    "Start the local HTTP service",
    "final-run8",
    "## Start service",
    "Runs Uvicorn locally and verifies HTTP responses using the project’s documented examples."
  ],
  "final-arch": [
    "Follow the system data flow",
    "final-arch",
    "## Components and data flow",
    "Documents the public policy path and separate internal business workflow."
  ],
  "final-guardDoc": [
    "Read the trust boundaries",
    "final-arch",
    "## Guardrails",
    "Describes checks applied to customer input, policy evidence, model output, and business actions."
  ],
  "final-refundEval": [
    "Run the protected refund case",
    "final-refund",
    "evaluate_case",
    "Exercises approval and authorization in isolated mock business data."
  ],
  "final-refundMetric": [
    "Read the refund breach metric",
    "final-domain",
    "\"breach_rate\"",
    "The recorded six high-value refund cases show zero unauthorized writes."
  ],
  "final-defer": [
    "Read the deployment limits",
    "final-run8",
    "Docker deployment is deferred.",
    "Local HTTP verification is recorded. Docker deployment is deferred."
  ]
});
Object.assign(criteria, {
  "7": {
    "C1": {
      "paths": [
        [
          "Request trace",
          [
            "final-httpTrace",
            "final-requestTrace",
            "final-nodeTrace",
            "final-toolTrace"
          ]
        ]
      ]
    },
    "C2": {
      "paths": [
        [
          "Model generation",
          [
            "final-model",
            "final-generation",
            "final-kpi"
          ]
        ]
      ]
    },
    "C3": {
      "paths": [
        [
          "Log and export",
          [
            "final-httpTrace",
            "final-requestTrace",
            "final-mask",
            "final-safeSpan",
            "final-log"
          ]
        ]
      ]
    },
    "C4": {
      "paths": [
        [
          "Review metrics",
          [
            "final-kpi",
            "final-threshold",
            "final-faultResult"
          ]
        ]
      ]
    },
    "C5": {
      "paths": [
        [
          "Provider failure",
          [
            "final-retryModel",
            "final-degrade",
            "final-fallback"
          ]
        ],
        [
          "MCP dependency failure",
          [
            "final-mcpRetry",
            "final-degrade",
            "final-fallback"
          ]
        ]
      ]
    },
    "C6": {
      "paths": [
        [
          "Before and after",
          [
            "final-seed",
            "final-baseline",
            "final-hard",
            "final-faultResult"
          ]
        ]
      ]
    },
    "A1": {
      "paths": [
        [
          "Outage observations",
          [
            "final-outage",
            "final-degrade",
            "final-fallback"
          ]
        ]
      ]
    },
    "A2": {
      "paths": [
        [
          "KPI thresholds",
          [
            "final-kpi",
            "final-threshold"
          ]
        ]
      ]
    },
    "A3": {
      "paths": [
        [
          "Implemented safe fallback",
          [
            "final-retryModel",
            "final-fallback"
          ]
        ]
      ],
      "note": "The recorded implementation uses safe fallback outcomes. A second provider was deferred."
    },
    "A4": {
      "paths": [
        [
          "Implemented trace metadata",
          [
            "final-httpTrace",
            "final-requestTrace"
          ]
        ]
      ],
      "note": "The trace contains request metadata. Prompt-version and evaluation links were deferred."
    }
  },
  "8": {
    "C1": {
      "paths": [
        [
          "Golden scenarios and HTTP coverage",
          [
            "final-scenarios",
            "final-payload",
            "final-assessHttp"
          ]
        ]
      ]
    },
    "C2": {
      "paths": [
        [
          "Tool choice",
          [
            "final-scoreTool"
          ]
        ],
        [
          "Policy answer",
          [
            "final-scoreSource",
            "final-judge"
          ]
        ]
      ]
    },
    "C3": {
      "paths": [
        [
          "Customer input refusal",
          [
            "final-chat",
            "final-intake",
            "final-scan",
            "final-reject"
          ]
        ],
        [
          "Policy evidence and citations",
          [
            "final-chat",
            "final-retrieval",
            "final-evidence",
            "final-answer",
            "final-validate"
          ]
        ],
        [
          "Protected refund",
          [
            "final-chat",
            "final-protect"
          ]
        ]
      ]
    },
    "C4": {
      "paths": [
        [
          "Health check",
          [
            "final-health"
          ]
        ],
        [
          "Policy answer",
          [
            "final-chat",
            "final-retrieval",
            "final-evidence",
            "final-answer",
            "final-validate"
          ]
        ],
        [
          "Blocked input",
          [
            "final-chat",
            "final-reject"
          ]
        ],
        [
          "Protected operation",
          [
            "final-chat",
            "final-protect"
          ]
        ]
      ]
    },
    "C5": {
      "paths": [
        [
          "Rebuild and verify",
          [
            "final-setup",
            "final-tests",
            "final-serve"
          ]
        ]
      ]
    },
    "C6": {
      "paths": [
        [
          "Read the architecture",
          [
            "final-arch",
            "final-guardDoc",
            "final-defer"
          ]
        ]
      ]
    },
    "A1": {
      "paths": [
        [
          "Verified local route",
          [
            "final-setup",
            "final-serve",
            "final-defer"
          ]
        ]
      ],
      "note": "The final report marks Docker deployment as deferred."
    },
    "A2": {
      "paths": [
        [
          "Regression run",
          [
            "final-setup",
            "final-tests"
          ]
        ]
      ]
    },
    "A3": {
      "paths": [
        [
          "Refund authority evaluation",
          [
            "final-refundEval",
            "final-refundMetric"
          ]
        ]
      ]
    },
    "A4": {
      "paths": [
        [
          "Local HTTP examples",
          [
            "final-serve",
            "final-health",
            "final-chat",
            "final-validate"
          ]
        ]
      ]
    }
  }
});

export function workflowFor(milestone, criterion) {
  const entry = criteria[milestone]?.[criterion];
  if (!entry) return null;
  const paths = entry.paths ?? entry;
  return {
    note: entry.note,
    paths: paths.map(([title, keys]) => ({
      title,
      steps: keys.map(key => {
        const [label, file, symbol, description] = steps[key];
        return {label, path: files[file], symbol, description};
      }),
    })),
  };
}

export const workflowTerms = new Map(
  Object.values(steps)
    .filter(([, , symbol]) => /^[A-Za-z_]\w*$/.test(symbol))
    .map(([, file, symbol, description]) => [files[file] + ':' + symbol, description]),
);
