const base = 'src/capstone/';
const byFile = {
  'memory/procedures.py': {
    ELECTRONICS_RETURN_CLAUSES: 'Selects the policy sections ShopSense loads when the electronics return procedure is requested.',
    Procedure: 'The typed catalog entry for a procedure, including its steps and the source references used as evidence.',
  },
  'memory/long_term.py': {
    authenticated_customer_ref: 'Scopes the saved event or preference to the signed-in customer across sessions.',
    preference: 'The saved resolution preference, such as refund or replacement, which the agent can use when constructing its instructions.',
    session_id: 'Identifies the conversation where the refund event was recorded. It remains part of the persisted event.',
  },
  'memory/session.py': {
    maxlen: 'The deque keeps up to three user and assistant exchanges. Adding a fourth drops the oldest exchange.',
    history: 'Returns the recent messages as role-and-content records that the action agent can insert into its next prompt.',
    record_exchange: 'Stores a user message and the final assistant reply together after an agent turn finishes.',
  },
  'schemas/intake.py': {
    IssueType: 'The allowed classifications for customer requests. A model-generated category outside this list fails validation.',
    Sentiment: 'The allowed customer tone labels. Refund triage can use the angry label as a reason for human review.',
    Urgency: 'The allowed priority labels for the support ticket. M1 evaluates this classification against labeled examples.',
  },
  'llm/client.py': {
    litellm: 'ShopSense uses LiteLLM as one interface for supported model providers. The configured model name determines which provider receives the request.',
    completion: 'Sends a chat request to the model through LiteLLM. M1 reads the reply as text. The action agent also accepts structured tool requests.',
    model: 'Selects the provider and model using settings.llm_model, supplied through LLM_MODEL. Changing the setting does not require editing this call.',
    messages: 'The ordered conversation sent to the model. Each message has a role and content. Intake sends its instructions and the customer message. The action agent can also send prior turns and tool results.',
    api_key: 'Authenticates the server-side call to the configured model provider. ShopSense reads the credential from LLM_API_KEY.',
    get_secret_value: 'Unwraps the Pydantic SecretStr so LiteLLM can authenticate. The actual key is supplied at runtime.',
    max_tokens: 'Caps how many tokens the model can generate for this response. ShopSense defaults to 500 through LLM_MAX_TOKENS. The cap applies to output, including M1’s JSON, and does not limit the input messages.',
    timeout: 'Sets how long the model request may wait, in seconds. ShopSense defaults to 30 through LLM_TIMEOUT_SECONDS. In M1, a LiteLLM timeout becomes HTTP 504.',
    stream: 'ShopSense sets this to False to receive the response as a single object. M1 can then validate the complete JSON, and the action agent can inspect complete tool calls.',
    num_retries: 'ShopSense passes 0, so this LiteLLM call is configured to make no automatic retries. A separate M4 reranker loop can make a fresh call if its first ranking cannot be parsed.',
    tools: 'The function definitions available to the model for this request. They describe names, arguments, and usage. ShopSense executes any requested tool in its own code.',
    tool_choice: 'Set to auto so the model may reply directly or request one of the supplied tools. The action agent validates and dispatches the tool request.',
    choices: 'The list of model replies. ShopSense checks that it contains a choice, then reads the first one.',
    message: 'The first returned assistant message. It may carry text, tool requests, or both.',
    content: 'The assistant’s generated text. M1 passes this text to the SupportTicket JSON validator.',
    tool_calls: 'Structured tool requests produced by the model. The action agent inspects their names and arguments before dispatching.',
    EmptyModelResponseError: 'Raised when the model produces no usable answer. For M1 that means no nonblank text. For the tool wrapper it means neither text nor tool calls.',
    model_dump: 'Converts the provider’s response message into a Python dictionary for the action agent to process.',
    exclude_none: 'Drops fields whose value is None when converting the message into a dictionary.',
  },
  'settings.py': {
    SecretStr: 'Wraps the configured credential and masks it when the settings object is displayed. The LiteLLM wrapper unwraps it when making the provider call.',
    SettingsConfigDict: 'Configures how the Settings class reads values. ShopSense reads its project .env file and ignores extra keys.',
    env_file: 'The project .env file from which local model settings can be loaded.',
  },
  'agents/intake_agent.py': {
    role: 'Separates the intake instructions from the customer message in the model request.',
    content: 'Contains either the instruction text or the customer message, depending on the message role.',
    messages: 'M1 sends two messages: the system instructions from prompts/intake.md and the customer text in its own user message.',
    instructions: 'The ShopSense intake prompt read from prompts/intake.md. It tells the model which fields and values to return.',
    response_text: 'The raw model reply. ShopSense validates it with SupportTicket.model_validate_json before returning a ticket.',
    order_id: 'The order ID extracted from the message. Refund triage checks that it agrees with the expected order reference.',
    sentiment: 'The typed customer tone extracted by M1. Refund triage flags angry sentiment as a reason for review.',
  },
  'agents/action_agent.py': {
    role: 'Identifies who supplied the message. The conversation includes system rules, user input, assistant replies, and tool results.',
    content: 'Contains the message text. For a tool message, ShopSense serializes the backend result to JSON here.',
    function: 'The part of the model tool request containing the function name and the supplied arguments.',
    arguments: 'The JSON arguments made by the model. ShopSense passes them to execute_tool for validation.',
    refund_context: 'Trusted application input supplied to refund handlers. The model tool call does not establish refund authority.',
    MAX_AGENT_ITERATIONS: 'The action agent allows up to four model rounds. It stops rather than executing a tool on the last round when another model call would be needed to read the result.',
    messages: 'The context for the next model call. The agent adds system instructions, recent session history, the user message, and any assistant tool calls and tool results.',
    assistant_message: 'The assistant response returned by generate_tool_message. It can contain final text or a tool request.',
    tool_calls: 'The model’s calls for this round. ShopSense allows one tool call per iteration and returns an error if the model requests more.',
    tool_call: 'One selected function call, including the requested tool name, arguments, and the ID used to correlate its result.',
    tool_call_id: 'Correlates the tool result with the model’s request. The next model turn can use that result to answer the customer.',
    tools: 'The tool definitions passed to the model. The agent adds certain refund and replacement tools only when the required application context is available.',
    result: 'The backend tool result. It is sent back to the model as structured JSON so the model can report the real outcome.',
  },
  'tools/definitions.py': {
    GetOrderArguments: 'The Pydantic argument model used to produce the schema for order and shipment lookups.',
    GET_SHIPMENTS_TOOL: 'Tells the model how to ask for saved shipment records and which order-reference argument to provide.',
    GET_ORDER_TOOL: 'Tells the model how to ask for an order lookup using its order reference.',
  },
  'tools/executor.py': {
    arguments_json: 'The arguments supplied by the model as JSON text. The dispatcher validates them before handing them to an application tool.',
    authenticated_customer_ref: 'The customer identity supplied by the application context. The model does not choose whose order it may access.',
  },
  'rag/index.py': {
    VECTOR_SIZE: 'The expected embedding size for this index: 3,072 numeric values per policy passage. ShopSense verifies each vector before writing it to Qdrant.',
    EMBEDDING_BATCH_SIZE: 'How many policy passages ShopSense embeds per batch. This indexer uses batches of eight.',
    PointStruct: 'One Qdrant record containing the chunk ID, its embedding vector, and the policy text and metadata as payload.',
    COSINE: 'The vector similarity metric configured for this collection. It compares the direction of the query and passage vectors.',
    upsert: 'Inserts a Qdrant record or updates the record with the same chunk ID.',
    payload: 'The actual text and citation metadata stored alongside the vector. ShopSense uses those fields in retrieval and answers.',
  },
  'rag/retrieval.py': {
    with_payload: 'Controls whether Qdrant returns stored text and metadata. Dense search starts with IDs, then the corpus scan loads the payloads for BM25 and citations.',
    with_vectors: 'Controls whether Qdrant returns stored embeddings. The BM25 corpus scan requests the text and metadata without the vectors.',
    distance: 'The similarity or distance metric that a Qdrant collection uses to rank its vectors.',
    query_vector: 'The numerical embedding of the user’s question. Qdrant uses it to find semantically similar policy chunks.',
    query_points: 'Runs a dense vector search in Qdrant. The first pass retrieves matching IDs without the policy payload.',
    candidate_limit: 'The number of top hits taken separately from dense search and BM25. It defaults to five per search, before combining and reranking.',
    dense_hits: 'The Qdrant results ordered by vector similarity to the query. Dense matching can find related text with different wording.',
    keyword_hits: 'The passages ranked by BM25 using the query’s words. This can recover exact terms or clause numbers that dense search missed.',
    tokenize: 'Splits the text into lowercased tokens for BM25 while keeping dotted policy numbers such as 4.2.3 together.',
    scroll: 'Reads policy payloads from Qdrant in pages so BM25 can search the full indexed corpus.',
    get_scores: 'Computes the BM25 keyword-relevance score for each policy passage against the tokenized question.',
    fused_scores: 'Merges the dense and BM25 rankings using reciprocal rank fusion. A passage gets 1 / (60 + rank) from each list where it appears.',
    fused_ids: 'The combined passage IDs ordered by their reciprocal rank fusion scores.',
    candidates: 'The policy passages selected from the merged dense and keyword results. The reranker receives these candidates.',
  },
  'rag/reranking.py': {
    parse_ranking: 'Parses the model’s JSON list and verifies that every supplied candidate ID appears exactly once.',
    ordered_ids: 'The passage IDs in the order selected by the reranker model. ShopSense maps the 1-based IDs back to the original passage objects.',
    candidates: 'The passages sent to the reranker, each with a numeric ID and its source, section, and text.',
    invalid_replies: 'Records invalid ranking outputs. ShopSense tries one more prompt with stricter JSON instructions, then raises an error if both rankings are invalid.',
    instructions: 'The reranking prompt. It asks for the most relevant policy passages first and requires the model to return all supplied IDs as a JSON array.',
  },
  'rag/answer.py': {
    evidence: 'The numbered policy passages sent to the model. Each entry includes its source, section, and text so the model can cite its answer.',
    abstention: 'The fallback result: ShopSense says it could not find enough policy evidence and returns no citations.',
    citation_ids: 'The 1-based evidence IDs the answer model cites. ShopSense rejects missing, non-integer, or out-of-range IDs and converts valid IDs back to source references.',
    citations: 'The source, section, and page references ShopSense returns with the answer after validating the model’s IDs.',
  },
  'workflows/graph.py': {
    START: 'The LangGraph entry marker. ShopSense connects it to the first refund node for the configured mode.',
    END: 'The LangGraph terminal marker. Routing here ends the refund flow.',
    MAX_INVALID_APPROVAL_ATTEMPTS: 'The graph permits two invalid approval responses in total before ending with an approval error.',
    REFUND_RECURSION_LIMIT: 'ShopSense caps a refund graph run at 12 LangGraph steps to prevent unbounded execution.',
    context_schema: 'Declares ReviewerContext as the type of trusted per-run data that nodes can read through LangGraph Runtime.',
    compile: 'Builds the runnable graph with the given checkpointer. ShopSense can then invoke it or resume a paused run.',
    with_config: 'Attaches execution settings to the compiled graph. ShopSense sets the recursion limit here.',
    Command: 'A LangGraph instruction used to resume a paused workflow with a reviewer decision.',
    approval_decision: 'The reviewer decision stored in the workflow state after resumption. The routing function reads it to decide the next step.',
    review_reasons: 'The reasons that explain why the workflow needs review, such as refund amount or angry sentiment.',
    use_mcp_orders: 'Enables the MCP-backed order lookup node before the refund assessment.',
    use_mcp_refunds: 'Selects MCP for the refund execution node. The refund still follows the domain approval and authorization logic.',
    use_mcp_policy: 'Adds a node that reads the grocery policy through MCP and includes it in the approval payload.',
    policy_answerer: 'The optional policy-answer function passed to the workflow. It enables a node to retrieve policy evidence before review.',
    add_node: 'Registers a named function as a step in the LangGraph refund workflow.',
    add_edge: 'Connects nodes in a fixed order. ShopSense uses fixed edges where the next step does not depend on a decision.',
    add_conditional_edges: 'Chooses the next node using a routing function. ShopSense uses this to route assessment and human approval results.',
    recursion_limit: 'An extra limit on graph steps so the workflow stops if it cycles too many times. Approval and policy retries also have their own business limits.',
    policy_retry_count: 'Tracks whether the policy reviewer has already asked the policy agent to try again.',
  },
  'agents/reviewer_agent.py': {
    MAX_POLICY_RETRIES: 'ShopSense allows one extra policy attempt when citations are missing. If the second attempt still has no citations, the workflow sends that reason to the human reviewer.',
    has_citations: 'Indicates whether policy retrieval supplied any citations. The review rule uses this Boolean to decide whether to retry or hand off to a human.',
  },
  'mcp/client.py': {
    mcp: 'Model Context Protocol. ShopSense uses it to call tools and retrieve resources from its own server process.',
    StdioServerParameters: 'Describes how the MCP client starts the server subprocess, including the Python command, module, and scoped environment.',
    stdio_client: 'Starts the MCP server subprocess and creates the input and output streams the client uses to exchange protocol messages.',
    ClientSession: 'Wraps the server streams as an MCP connection. ShopSense initializes it before sending any tool or resource request.',
    isError: 'A flag from the MCP tool result. The ShopSense client checks it and raises an error if the tool reports failure.',
    fail_after: 'Sets a 15-second deadline around opening and using the MCP session in this implementation.',
    AnyUrl: 'Parses the policy resource URI before it is sent to the server and compared with the URI returned.',
    TextResourceContents: 'The MCP response type for text resources. ShopSense checks this type before using the grocery policy.',
    contents: 'The resource contents returned by MCP. The client checks that exactly one matching text resource came back.',
    refund_context: 'The serialized, typed refund input that the application passes to the scoped MCP server subprocess.',
    initialize: 'Performs the MCP handshake before the client calls a tool or reads a resource.',
    read_resource: 'Reads the policy resource by URI. Unlike a tool call, this request retrieves registered information, in this case the grocery policy excerpt.',
  },
  'mcp/server.py': {
    transport: 'The channel used for MCP messages. ShopSense runs this server over stdio for a client-managed subprocess.',
    stdio: 'Uses the subprocess standard input and standard output streams to exchange MCP protocol messages.',
    model_validate_json: 'Reconstructs the typed RefundExecution context from JSON passed to the MCP server process.',
    mime_type: 'Declares the grocery policy resource as Markdown text.',
    SHOPSENSE_MCP_CUSTOMER_REF: 'The subprocess environment setting that binds this MCP server instance to the authenticated customer.',
    SHOPSENSE_MCP_REFUND_CONTEXT: 'The subprocess environment setting that carries the already-typed refund context for this operation.',
    resource: 'Registers the grocery policy excerpt under an MCP URI so the client can read it for a reviewer.',
    tool: 'Registers a server-side function as an MCP tool. ShopSense runs the Python handler after a client requests it over MCP.',
  },
};

const shared = {
  llm_model: 'The model name supplied through LLM_MODEL. It selects the provider and model LiteLLM calls.',
  llm_api_key: 'The credential supplied through LLM_API_KEY. ShopSense stores it in a Pydantic SecretStr and only unwraps it for the provider call.',
  llm_max_tokens: 'The generation limit supplied through LLM_MAX_TOKENS. The default is 500 output tokens per call.',
  llm_timeout_seconds: 'The provider-call timeout supplied through LLM_TIMEOUT_SECONDS. The default is 30 seconds.',
  embed_texts: 'Converts text into numeric vectors. ShopSense uses the same embedding function for policy chunks and retrieval queries.',
  EMBEDDING_MODEL: 'The embedding model used to make policy and query vectors. The index records its name with each passage.',
  retrieve_passages: 'Runs ShopSense’s dense and keyword searches, fuses their rankings, and reranks the combined policy candidates.',
  answer_policy_question: 'Retrieves passages, asks the model for an evidence-backed answer, and validates its citation IDs before returning the answer.',
  structuredContent: 'The structured data payload returned by a successful MCP tool call.',
};

const messageRoles = {
  system: 'Instructions to the model. ShopSense uses this role for rules such as the intake schema or grounding requirements.',
  user: 'The model input for this turn. It can be a customer message or a JSON payload containing the question and evidence.',
  assistant: 'A previous or current model response, which can contain text or a request to run a tool.',
  tool: 'A tool’s output returned to the model. The action agent sets tool_call_id so the model can associate it with its request.',
};

export function aiDefinition(path, token) {
  const file = path.startsWith(base) ? path.slice(base.length) : path;
  const definitions = byFile[file];
  const key = token.match(/^["']([A-Za-z_]\w*)["']$/)?.[1] ?? token;
  if (definitions && Object.hasOwn(definitions, key)) return definitions[key];
  if (Object.hasOwn(shared, token)) return shared[token];
  if (token === '"auto"' && file === 'llm/client.py') {
    return 'Allows the model to answer directly or choose an available tool. ShopSense still controls validation and execution.';
  }
  if (/^(agents\/(intake_agent|action_agent)|rag\/(answer|reranking))\.py$/.test(file)) {
    const role = token.match(/^["'](system|user|assistant|tool)["']$/)?.[1];
    if (role) return messageRoles[role];
  }
  return undefined;
}
