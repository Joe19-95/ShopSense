const files = {
  'src/capstone/llm/client.py': {
    generate_text: 'Calls the configured model through LiteLLM, reads the first assistant reply, and returns its nonblank text. M1 uses this text as the input to ticket validation.',
    generate_tool_message: 'Asks the model to reply or select a tool, then returns the assistant message as a dictionary. The action agent reads the tool request from this result.',
    EmptyModelResponseError: 'Signals that a provider response has no usable answer. The text wrapper needs text, while the tool wrapper can also accept tool calls.',
  },
  'src/capstone/settings.py': {
    Settings: 'Validates the server configuration for model calls and reads values such as the model name, API key, output limit, and timeout from the environment.',
  },
  'src/capstone/schemas/intake.py': {
    SupportTicket: 'Defines the structured result of classifying customer text: issue type, optional order ID, sentiment, and urgency. Pydantic enforces the allowed fields and values.',
    ClassifyTicketRequest: 'Defines the request body accepted by the classification endpoint and checks that its message has a valid length.',
  },
  'src/capstone/api/main.py': {
    health: 'Returns a simple status so a client can check whether the FastAPI service is reachable.',
    classify: 'Handles the classify-ticket endpoint. It loads settings, delegates to classify_ticket, and translates known configuration and model failures into HTTP errors.',
  },
  'src/capstone/agents/intake_agent.py': {
    classify_ticket: 'Turns one customer message into a validated SupportTicket. It builds a prompt, calls the model, and validates the returned JSON before using it.',
    triage_refund_ticket: 'Decides whether a message should enter the refund workflow. It classifies the message, checks for refund intent and the expected order, then returns the triage status and flags angry sentiment for review.',
    RefundTriageUpdate: 'Describes the typed dictionary returned by refund intake. It contains a triage status and can include sentiment and review reasons.',
  },
  'src/capstone/agents/action_agent.py': {
    run_action_agent: 'Coordinates the customer-care tool loop. It supplies the model with conversation context and tool definitions, executes permitted requests, and returns an answer or a bounded-stop result.',
  },
  'src/capstone/tools/definitions.py': {
    build_get_procedure_tool: 'Builds a model-facing procedure tool definition from the catalog entry so the model knows what the available procedure does and how to request it.',
  },
  'src/capstone/tools/executor.py': {
    RefundRequestContext: 'Carries trusted application context for a damaged refund request, including the order, customer, evidence, request ID, and database path.',
    ReplacementRequestContext: 'Carries the application data needed to evaluate and save a replacement request safely.',
    execute_tool: 'Dispatches one model-requested tool after checking the tool name, argument schema, and any required application context. It returns a structured success or error.',
  },
  'src/capstone/tools/actions.py': {
    RefundApproval: 'Carries the reviewed refund details and reviewer role so execution can verify that the approval applies to the same request and amount.',
    assess_damaged_refund: 'Looks up order and policy data, checks eligibility and evidence, and computes the refund amount and required review status.',
    request_damaged_refund: 'Applies the current assessment and verifies any approval. It records the eligible mock refund or opens a review case using the request ID.',
    get_replacement_history: 'Returns replacement records for an order after verifying the customer owns it. It can include saved replacement requests.',
    estimate_damaged_refund: 'Calculates an estimated refund amount using the order value and refund rule after verifying ownership.',
    assess_replacement_request: 'Checks whether a damaged order qualifies to be considered for a replacement and returns the assessment.',
    request_replacement: 'Uses the replacement assessment to decide whether to save a replacement request and return its recorded details.',
  },
  'src/capstone/memory/session.py': {
    SessionMemory: 'Stores the latest three completed user and assistant exchanges in memory so the agent can include recent turns on the next model call.',
    __init__: 'Creates the bounded deque that will hold up to three completed exchanges for this session.',
    record_exchange: 'Saves the user message and assistant reply as one exchange. The deque discards the oldest exchange once it is full.',
    history: 'Flattens stored exchanges into role-and-content messages in conversation order for the next model call.',
  },
  'src/capstone/memory/long_term.py': {
    record_refund_review_opened: 'Records a refund review event with the case, customer, order, and session so it can be looked up later.',
    load_refund_review_event: 'Reads a saved event by case ID and authenticated customer. If no event belongs to that customer, it returns None.',
    save_resolution_preference: 'Stores or updates the signed-in customer’s preferred kind of resolution.',
    load_resolution_preference: 'Fetches the signed-in customer’s latest resolution preference for use in a later interaction.',
  },
  'src/capstone/memory/procedures.py': {
    ProcedureSource: 'Defines the citation metadata that identifies where a procedure came from.',
    ProcedureStep: 'Defines one typed instruction in an ordered procedure.',
    Procedure: 'Groups a procedure’s identity, description, instructions, and source references as a Pydantic model.',
    load_procedure_catalog: 'Reads the saved procedure catalog, validates each entry, and indexes the procedures by ID for lookup.',
    load_electronics_return_procedure: 'Reads the latest electronics policy and selects the specific return clauses used as procedure evidence.',
  },
  'src/capstone/rag/index.py': {
    index_policy_chunks: 'Embeds policy chunks in batches and writes the vectors with their text and citation metadata to Qdrant.',
  },
  'src/capstone/rag/ingestion.py': {
    PolicyPage: 'Pairs the extracted policy text with its original PDF page number.',
    read_policy_pages: 'Extracts text from PDF pages and keeps page numbers so indexed evidence can cite its original location.',
  },
  'src/capstone/rag/chunking.py': {
    PolicyChunk: 'Represents a retrievable policy passage with its text, stable ID, document source, section, and page where available.',
    split_markdown: 'Splits Markdown policy text at headings and retains each passage’s section and source metadata.',
    split_pdf: 'Splits extracted PDF text at clause boundaries and preserves the PDF page reference in each chunk.',
  },
  'scripts/build_index.py': {
    load_corpus_chunks: 'Loads one source per policy document, preferring Markdown and falling back to PDF, then hands each source to its chunker.',
    main: 'Loads the corpus, opens the vector store, and rebuilds the ShopSense policy index using the configured model settings.',
  },
  'src/capstone/rag/retrieval.py': {
    tokenize: 'Normalizes policy text and query terms for BM25 while keeping dotted clause identifiers together.',
    retrieve_passages: 'Runs semantic vector search and BM25 keyword search, fuses their ranked results, and reranks the combined policy evidence.',
  },
  'src/capstone/rag/reranking.py': {
    parse_ranking: 'Parses the model’s ranking and verifies that it returns every supplied candidate ID exactly once.',
    rerank_passages: 'Asks the model to rank the candidate passages by relevance. It makes one extra attempt for malformed output, then maps the valid IDs back to passages.',
  },
  'src/capstone/rag/answer.py': {
    answer_policy_question: 'Retrieves policy evidence, asks the model for an answer with citation IDs, validates those IDs, and returns citations or an abstention.',
  },
  'scripts/eval_m4_hybrid.py': {
    main: 'Runs the hybrid retrieval evaluation against the same golden questions and cutoff as the dense baseline, then saves and compares the metrics.',
  },
  'src/capstone/workflows/graph.py': {
    RefundState: 'Defines the shared keys refund nodes can read or update, including customer and order references, assessment, citations, retries, and approval.',
    ReviewerContext: 'Provides the trusted reviewer role to the current graph run, independently of values inside the customer request or graph state.',
    assess_refund: 'Runs the deterministic refund assessment and turns the result and review reasons into a state update for the routing edge.',
    route_after_assessment: 'Reads the next route already decided by the assessment, such as execution, approval, manual review, or stop.',
    await_refund_approval: 'Builds a reviewer payload and interrupts the graph. After resumption, it records the reviewer decision or increments the invalid-response counter.',
    route_after_approval: 'Uses the resumed decision or validation error to choose execution, another approval attempt, or stopping.',
    route_after_triage: 'Routes ready refund tickets to assessment and stops tickets that fail the refund-intent or order-match checks.',
    build_refund_graph: 'Wires the refund nodes, decision edges, and optional memory, policy, and MCP steps into a runnable LangGraph workflow.',
    refund_arguments: 'Builds the trusted application arguments for the refund action and attaches reviewer approval details when required.',
    missing_reviewer: 'Returns the result used when a refund reaching execution lacks the required reviewer context.',
    execute_refund: 'Runs the in-process refund action with the trusted arguments and records its result in workflow state.',
    execute_mcp_refund: 'Builds a typed RefundExecution request, sends it to the MCP server, and records the returned refund result in state.',
    lookup_order: 'Calls the MCP order tool for the authenticated customer and reports whether a valid matching order was found.',
    triage_refund: 'Calls triage_refund_ticket using the graph’s customer message and expected order, so the graph can make its intake routing decision.',
    load_mcp_policy: 'Reads the grocery policy resource through MCP and adds its content to the reviewer’s workflow state.',
    load_policy_evidence: 'Requests evidence from the policy agent and changes the question if the reviewer has asked for a retry.',
    review_policy: 'Passes whether citations exist and how many retries were used to the policy reviewer, then returns its routing decision to the graph.',
    load_reviewer_context: 'Loads the signed-in customer’s saved resolution preference so the human reviewer can see it.',
  },
  'src/capstone/agents/rag_agent.py': {
    RefundPolicyUpdate: 'Defines the policy citations the RAG agent writes to the refund graph state.',
    get_refund_policy_evidence: 'Calls the configured policy answerer and returns its citations as the state update used for refund review.',
  },
  'src/capstone/agents/reviewer_agent.py': {
    PolicyReviewDecision: 'Defines the review node’s state update. It carries the next route, the number of policy retries counted so far, and any reasons for human review.',
    review_policy_evidence: 'Decides whether to ask for policy evidence again or proceed to human review. Missing citations get at most one retry before the reviewer receives a missing-citations reason.',
    retries_used: 'Counts extra policy-evidence attempts already requested for this refund. It starts at zero. Missing citations increment it to one and trigger the only retry. If that retry still has no citations, review moves to a human.',
    policy_retry_count: 'Stores the updated count of extra policy attempts in graph state so the next reviewer call can enforce the same retry limit.',
  },
  'src/capstone/mcp/resources.py': {
    PolicyResource: 'Defines the URI and text returned by the MCP policy resource so the refund graph can include that evidence in the review.',
  },
  'src/capstone/mcp/client.py': {
    get_order_over_mcp: 'Calls the MCP order tool with an order reference while the subprocess is scoped to the authenticated customer.',
    get_shipments_over_mcp: 'Calls the MCP shipment tool to retrieve saved tracking information for a customer-owned order.',
    execute_refund_over_mcp: 'Serializes the trusted refund context and asks the scoped MCP server to run the mock refund operation.',
    read_grocery_policy_over_mcp: 'Reads the grocery policy by URI and verifies that the server returned the expected text resource.',
    _call_tool: 'Opens a client session, calls the named MCP handler, and checks for a structured successful result.',
    _open_session: 'Starts the MCP subprocess with scoped environment values and yields an initialized client connection over stdio.',
  },
  'src/capstone/mcp/server.py': {
    build_server: 'Creates the customer-scoped MCP server and registers its exposed tools or resource. A refund-context subprocess exposes the scoped refund operation.',
    get_grocery_policy: 'Reads the grocery policy Markdown and returns only the damage and handling clauses needed for review.',
    find_owned_order: 'Looks up an order and checks its ownership against the authenticated customer attached to this server.',
    get_order: 'Returns a structured summary for a customer-owned order or an order-not-found status.',
    get_shipments: 'Returns stored tracking IDs and scan states for an order after checking customer ownership.',
    execute_refund: 'Runs the domain refund action with the typed context already supplied by the workflow.',
  },
  'tests/integration/test_intake_api.py': {
    test_invalid_model_json_returns_502: 'Checks that invalid model JSON becomes an HTTP 502 response.',
    test_blank_message_returns_422_without_classification: 'Checks that FastAPI rejects a blank message before running classification.',
    test_model_timeout_returns_504: 'Checks that an upstream model timeout becomes an HTTP 504 response.',
    test_model_rate_limit_returns_503: 'Checks that the API responds with HTTP 503 when the provider rate-limits the request.',
    test_invalid_configuration_returns_503: 'Checks that invalid model settings produce HTTP 503.',
    test_empty_model_response_returns_502: 'Checks that an empty model reply produces HTTP 502.',
    test_missing_model_choices_returns_502: 'Checks that a provider response with no choices produces HTTP 502.',
    test_classify_returns_validated_ticket: 'Checks that the API returns the structured ticket for a valid model reply.',
  },
  'tests/unit/test_intake_agent.py': {
    test_blank_message_does_not_call_model: 'Checks that empty customer input is rejected before spending a model call.',
    test_classifier_returns_validated_ticket: 'Checks that valid model JSON becomes a typed SupportTicket.',
    test_classifier_rejects_malformed_json: 'Checks that malformed model JSON fails ticket validation.',
  },
  'tests/unit/test_tool_executor.py': {
    test_shipping_tool_returns_lookup_results: 'Checks that the shipment tool passes through verified tracking results.',
    test_invalid_shipping_arguments_do_not_execute_lookup: 'Checks that invalid arguments fail validation before any shipment lookup runs.',
  },
  'tests/unit/test_action_agent.py': {
    test_repeated_tool_requests_stop_at_iteration_limit: 'Checks that repeated model tool requests are stopped by the action agent’s iteration budget.',
  },
  'tests/unit/test_action_agent_session.py': {
    test_m3_c1_follow_up_includes_previous_exchange: 'Checks that the next turn’s prompt includes the earlier user message and reply.',
    test_m3_c1_keeps_only_three_recent_exchanges: 'Checks that session memory keeps only the newest three exchanges.',
    fake_model: 'Records the prompt messages used by the test and returns a fixed reply without calling a model provider.',
  },
  'tests/unit/test_long_term_memory.py': {
    test_m3_c2_refund_event_lookup_is_scoped_to_customer: 'Checks that a saved refund event can be read only by the customer who owns it.',
    test_m3_c2_refund_lookup_tool_returns_event_only_to_owner: 'Checks that the tool layer preserves customer scoping when returning a saved event.',
    test_m3_c3_agent_uses_latest_preference_only_for_its_owner: 'Checks that the prompt includes the latest stored preference for its owner only.',
    fake_model: 'Captures each system prompt and returns a fixed reply so the test can inspect who received the preference.',
  },
  'tests/unit/test_procedures.py': {
    test_m3_c4_loads_current_electronics_return_procedure: 'Checks that procedure lookup reads the current approved electronics return clauses.',
  },
  'tests/unit/test_policy_index.py': {
    test_m3_c6_search_returns_policy_passage_and_source: 'Checks that indexed policy evidence can be retrieved with the right source metadata.',
    fake_embed_texts: 'Supplies predictable vectors for fixture passages without using a live embedding provider.',
  },
  'tests/unit/test_m4_retrieval.py': {
    test_hybrid_retrieval_keeps_keyword_only_hit_and_returns_reranked_order: 'Checks that a BM25-only hit survives fusion and that the final results follow reranker order.',
  },
  'tests/unit/test_m4_reranking.py': {
    test_m4_reranker_accepts_fenced_json: 'Checks that the reranker parser accepts a valid ranking inside a JSON code fence.',
    test_m4_reranker_retries_malformed_response_and_applies_valid_order: 'Checks that an invalid first ranking leads to another attempt and that the valid result determines passage order.',
  },
  'tests/unit/test_m4_answer.py': {
    test_answer_uses_reranked_evidence_order_and_resolves_citation: 'Checks that numbered evidence follows reranker order and that citation IDs resolve to the original passages.',
    test_answer_abstains_when_model_response_has_no_usable_citations: 'Checks that unsupported model replies return the abstention result.',
  },
  'tests/unit/test_m4_eval.py': {
    test_m4_scoring_counts_one_of_two_required_clauses_as_partial_evidence: 'Checks that finding one expected clause out of two counts as partial evidence.',
  },
  'tests/unit/test_m5_refund_graph.py': {
    test_m5_graph_records_refund_decision: 'Runs the parameterized refund graph examples and verifies their decision and execution outcomes.',
  },
  'tests/integration/test_m5_refund_restart.py': {
    test_m5_refund_approval_resumes_in_fresh_python_process: 'Checks that a new process can resume the same paused refund using its checkpoint.',
    test_m5_refund_approval_resumes_after_process_is_killed: 'Checks that a refund workflow paused before execution can be resumed after its original process is killed.',
  },
  'tests/unit/test_m6_policy_review.py': {
    test_m6_policy_review_before_human_approval: 'Checks that the evidence reviewer can request a retry before the refund proceeds to human approval.',
    answer_policy: 'Returns the next fixture citation result so the graph can exercise both missing-evidence and cited-evidence routes.',
  },
  'tests/integration/test_m6_mcp_shipping.py': {
    test_m6_shipping_lookup_over_mcp: 'Checks shipment lookup through a real MCP session using saved, pending, and unauthorized orders.',
    run: 'Executes the asynchronous MCP shipment calls and checks each outcome inside the test.',
  },
  'tests/integration/test_m6_mcp_policy_resource.py': {
    test_m6_approval_receives_grocery_policy_over_mcp: 'Checks that the grocery policy resource fetched through MCP is included in the approval payload.',
  },
  'tests/integration/test_m6_mcp_refund_execution.py': {
    mock_refund_data: 'Creates isolated project and mock table fixtures for the MCP refund tests.',
    test_m6_refund_execution_over_mcp: 'Checks the pause and reviewer decision before the workflow attempts to execute the mock refund through MCP.',
    test_m6_refund_resumes_across_processes: 'Checks that a fresh process can resume a paused MCP-backed refund and handle approval or rejection.',
    run: 'Runs the asynchronous refund graph, asserts the checkpointed pause, and resumes it with the test case’s approval decision.',
    run_worker: 'Executes one stage of the restart test in a separate Python process against the same checkpoint and refund database.',
  },
};

Object.assign(files, {
  "src/capstone/observability/tracing.py": {
    trace_request: "Starts the parent trace and binds it to the current request, session, and user metadata.",
    trace_workflow_node: "Records timing and status for one instrumented workflow node inside its active trace.",
    trace_llm_generation: "Wraps a model call so the project can associate the reply with model, usage, and cost data.",
    should_export_safe_span: "Filters OpenTelemetry spans before export to keep raw private data out of telemetry.",
    mask_trace_io: "Masks observation input and output before it can be exported.",
  },
  "src/capstone/observability/degradation.py": {
    trace_dependency: "Collects retry, breaker, and fallback-related metadata for a model or MCP dependency call.",
    record_fallback: "Marks an intentionally degraded outcome on the current trace.",
  },
  "src/capstone/llm/reliability.py": {
    call_model: "Wraps a provider call with telemetry and bounded recovery from recognized transient failures.",
    _call_model: "Checks the dependency breaker and applies the retry policy, then updates the breaker from the final result.",
  },
  "src/capstone/mcp/reliability.py": {
    protect_mcp_operation: "Decorates a named MCP operation with circuit breaking, dependency telemetry, and bounded retries for eligible reads.",
    read_only: "Allows up to three attempts for ordinary transient read failures. MCP writes and half-open recovery probes use one attempt.",
  },
  "src/capstone/guardrails/evidence.py": {
    validate_retrieved_evidence: "Validates passage structure and rejects instruction patterns in retrieved policy fields before model use.",
  },
  "src/capstone/api/main.py": {
    ...files["src/capstone/api/main.py"],
    observe_ai_request: "Wraps chat and intake HTTP requests in a request trace when Langfuse is configured.",
    chat: "Runs the public chat graph, validates successful responses, and maps refusal and authentication outcomes to HTTP errors.",
  },
});

const parameters = {
  'src/capstone/tools/definitions.py': {
    catalog: 'The set of validated procedure entries. ShopSense uses their IDs to describe which procedures the model can request.',
  },
  'src/capstone/tools/executor.py': {
    name: 'The tool name requested by the model. The dispatcher uses it to select the application handler and its argument schema.',
  },
  'src/capstone/rag/ingestion.py': {
    path: 'The path of the policy PDF whose text and page numbers are being extracted.',
  },
  'src/capstone/rag/retrieval.py': {
    text: 'The input text converted into the lowercased keyword tokens used to compute BM25 scores.',
  },
  'src/capstone/agents/intake_agent.py': {
    expected_order_ref: 'The order the caller expects this message to concern. Triage compares it to the order ID extracted from the customer text to avoid routing the wrong order.',
    message: 'The raw customer text sent into the classifier. The typed result is later used to check refund intent, order match, and sentiment.',
  },
  'src/capstone/agents/reviewer_agent.py': {
    has_citations: 'True when the current policy evidence has citations. With citations, the reviewer can send the case straight to human review without another policy attempt.',
  },
  'src/capstone/workflows/graph.py': {
    policy_retry_count: 'The number of extra policy-evidence requests already counted for this refund. It is passed to review_policy_evidence as retries_used.',
    invalid_approval_attempts: 'Counts invalid human approval responses after a workflow interrupt. It has a separate limit from the policy evidence retry counter.',
    policy_answerer: 'The optional callable the graph uses to answer a policy question and obtain citations for the reviewer.',
    customer_memory_db_path: 'The optional SQLite path used to look up the signed-in customer’s saved resolution preference before approval.',
  },
  'src/capstone/rag/reranking.py': {
    candidate_count: 'The number of passages the model was asked to rank. The parser uses it to require exactly IDs 1 through this number.',
    passages: 'The fused retrieval candidates to be reranked. Each candidate receives a numbered ID so the model can return just its preferred order.',
  },
  'src/capstone/mcp/client.py': {
    authenticated_customer_ref: 'The customer identifier passed to scope the server subprocess. The MCP handler uses it for ownership checks.',
    name: 'The name of the registered MCP tool requested by the client.',
    arguments: 'The JSON-compatible arguments passed to the MCP tool call. For an order query this carries the order reference.',
  },
};

const sharedParameters = {
  settings: 'The validated ShopSense configuration object passed down to model and embedding calls.',

  authenticated_customer_ref: 'The identity of the signed-in customer, supplied by the application so tool lookups can enforce ownership.',
  assistant_reply: 'The completed reply that session memory saves alongside the customer’s message.',
  user_message: 'The customer message for the exchange being stored in session memory.',
  case_id: 'The stored refund-review case identifier used to find its event.',
  customer_ref: 'The customer identifier attached to the record being saved.',
  connection: 'The open SQLite connection used to record the event.',
  db_path: 'The path to the SQLite database used by this operation.',
  order_ref: 'The ShopSense order reference identifying the order for this action.',
  session_id: 'Identifies the conversation that produced a recorded event or request.',
  request_id: 'The identifier of this action request. Reusing it lets the tool recognize a repeated refund or replacement attempt.',
  delivered_on: 'The order delivery date used to check how much time passed before the damage was reported.',
  reported_on: 'The date the damage was reported, compared with the policy’s allowed reporting window.',
  photo_verified: 'Whether the application has confirmed the customer’s photo evidence.',
  approval: 'The trusted reviewer approval details used to authorize the matching refund.',
  preference: 'The saved preferred resolution for the customer, such as refund or replacement.',
  message: 'The customer text that this request classifies or answers.',
  request: 'The entry point’s input object. Its type annotation describes the expected fields.',
  session_memory: 'Optional in-process storage for the most recent conversation exchanges.',
  refund_context: 'Trusted application data for a refund action, such as order identity, evidence, and storage details.',
  replacement_context: 'Trusted application data needed to assess or save a replacement request.',
  customer_memory_db_path: 'The SQLite file containing persisted customer preferences or memory.',
  refund_review_db_path: 'The SQLite file for stored refund review cases and events.',
  refund_db_path: 'The SQLite path used by the workflow to save mock refunds and related review records.',
  replacement_db_path: 'The SQLite path used to read or save replacement requests.',
  procedure_catalog_path: 'The procedure catalog file the agent can use for procedure lookup.',
  catalog_path: 'The procedure catalog file read and validated by the loader.',
  corpus_path: 'The directory containing the policy files to read or index.',
  chunks: 'The policy passages the indexer will embed and store alongside citation metadata.',
  markdown: 'The source policy Markdown text passed into the chunker.',
  pages: 'The extracted PDF page records, including their original page numbers.',
  source: 'The original document identifier attached to chunks for citations.',
  question: 'The question used to retrieve, rerank, or answer from policy passages.',
  client: 'The Qdrant connection used to look up or update the policy index in this operation.',
  raw: 'The reranking model’s unparsed reply before ranking validation.',
  intake_settings: 'The model settings used by the optional typed intake step.',
  answer_policy: 'The callable the policy agent uses to obtain an answer and its citations.',
  refund: 'The typed refund context passed to an MCP subprocess for one scoped operation.',
};

const names = new Map();
for (const definitions of Object.values(files)) {
  for (const [name, description] of Object.entries(definitions)) {
    names.set(name, names.has(name) ? undefined : description);
  }
}

export function codePurpose(path, word) {
  const definitions = files[path];
  if (definitions && Object.hasOwn(definitions, word)) return definitions[word];
  const input = parameters[path];
  if (input && Object.hasOwn(input, word)) return input[word];
  return names.get(word) ?? (path.startsWith('src/capstone/') && Object.hasOwn(sharedParameters, word) ? sharedParameters[word] : undefined);
}
