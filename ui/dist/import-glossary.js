const modules = {
  asyncio: 'Python’s asynchronous runtime. ShopSense tests use it to run workflows and MCP calls that contain await.',
  json: 'Python’s JSON reader and writer. ShopSense uses it for structured model replies, tool arguments, and test data.',
  os: 'Python’s operating-system interface. This project uses it to read or forward environment variables.',
  pytest: 'The test framework used to run ShopSense tests, supply fixtures, and check expected exceptions.',
  re: 'Python’s regular-expression module. The policy retriever uses it to split text into keyword tokens.',
  shutil: 'Python’s file and directory utilities. Integration tests use it to create an isolated project fixture.',
  sqlite3: 'Python’s SQLite interface. ShopSense uses local database files for durable records and checkpoints.',
  subprocess: 'Python’s interface for running another process. The restart tests use it to verify recovery in a new Python process.',
  sys: 'Python runtime information and controls. ShopSense uses sys.executable to start another process with the same interpreter.',
  time: 'Python’s time utilities. Tests use it when waiting for another process to reach a checkpoint.',
  anyio: 'An asynchronous Python library. The MCP client uses its timeout context to bound the subprocess session.',
  capstone: 'The ShopSense Python package containing its API, agents, tools, memory, retrieval, and workflows.',
  'capstone.agents': 'The ShopSense package for intake, action, retrieval, and reviewer logic.',
  'capstone.agents.action_agent': 'Runs the model-and-tool loop for general customer care.',
  'capstone.agents.intake_agent': 'Classifies messages and checks whether a ticket can enter the refund workflow.',
  'capstone.agents.rag_agent': 'Adapts policy-answer citations into state the refund workflow can use.',
  'capstone.agents.reviewer_agent': 'Determines whether policy evidence needs another attempt or can proceed to human review.',
  'capstone.api': 'The package exposing the ShopSense backend over HTTP.',
  'capstone.api.main': 'Contains the FastAPI application and its intake endpoints.',
  'capstone.llm': 'ShopSense’s layer for interacting with a configured language model.',
  'capstone.llm.client': 'Wraps LiteLLM to provide plain text replies and model-requested tool calls.',
  'capstone.mcp': 'Contains ShopSense’s MCP client and server integration.',
  'capstone.mcp.client': 'Opens the MCP subprocess connection and calls ShopSense tools or resources through it.',
  'capstone.mcp.resources': 'Defines the URI and typed response for MCP policy resources.',
  'capstone.memory': 'Contains recent conversation history, persisted memory, and policy procedures.',
  'capstone.memory.long_term': 'Stores and retrieves refund review events and resolution preferences in SQLite.',
  'capstone.memory.procedures': 'Loads structured procedures and selects policy clauses used as procedure evidence.',
  'capstone.memory.session': 'Keeps a bounded record of the current conversation’s completed exchanges.',
  'capstone.rag': 'The ingestion, indexing, retrieval, reranking, and answer-generation package.',
  'capstone.rag.answer': 'Builds an answer from retrieved policy evidence and validates its citation IDs.',
  'capstone.rag.chunking': 'Splits Markdown and PDF content into policy passages with source metadata.',
  'capstone.rag.embeddings': 'Converts chunks and queries into vectors with the configured embedding approach.',
  'capstone.rag.index': 'Creates the policy index and stores vectors and citation metadata in Qdrant.',
  'capstone.rag.ingestion': 'Reads source policy material such as PDF text and its page numbers.',
  'capstone.rag.reranking': 'Asks the model to reorder candidate passages and validates the returned ranking.',
  'capstone.rag.retrieval': 'Combines vector search and keyword search before reranking the policy candidates.',
  'capstone.schemas': 'The typed structures and validation models used by the backend.',
  'capstone.schemas.intake': 'Defines the API’s intake message and the validated support ticket.',
  'capstone.schemas.tools': 'Defines the schemas used to validate tool inputs and scoped MCP results or requests.',
  'capstone.settings': 'Defines project configuration and the root path used by the backend.',
  'capstone.tools': 'The package implementing ShopSense backend actions, lookups, checks, and dispatch.',
  'capstone.tools.actions': 'Implements refund and replacement assessment, execution, and related queries.',
  'capstone.tools.calculators': 'Calculates refund amounts using the project’s refund rules.',
  'capstone.tools.definitions': 'Describes the tools and their input contracts for the model.',
  'capstone.tools.executor': 'Validates and dispatches the model’s selected tool to application code.',
  'capstone.tools.lookups': 'Looks up mock order and policy data by identifiers such as the order reference or SKU.',
  'capstone.tools.refund_checks': 'Holds deterministic checks for refund eligibility, ownership, evidence, and authority.',
  'capstone.tools.repository': 'Reads the project’s mock data tables used by ShopSense lookups and tests.',
  'capstone.tools.review_cases': 'Persists and reads refund or replacement records that the application has created.',
  'capstone.workflows': 'The package containing ShopSense’s graph-based refund workflow.',
  'capstone.workflows.graph': 'Defines the refund state, nodes, and routing for a LangGraph workflow.',
  collections: 'Python’s standard library of specialized containers, including deque for bounded session history.',
  'collections.abc': 'Interfaces for standard Python collections and related protocols, including Callable and AsyncIterator.',
  contextlib: 'Python utilities for context managers that handle resource setup and cleanup.',
  dataclasses: 'Python’s standard library for declaring data classes and deriving methods from their fields.',
  datetime: 'Python’s standard library for calendar dates and times. ShopSense represents delivery and claim dates with date.',
  decimal: 'Python’s decimal arithmetic module. ShopSense uses it for money calculations.',
  eval_m4_dense: 'The dense baseline evaluation script. The hybrid run reuses its ranking scorer so both runs use the same measurement.',
  fastapi: 'The web framework that exposes the ShopSense HTTP API.',
  'fastapi.testclient': 'FastAPI’s HTTP test helper for exercising routes directly in tests.',
  functools: 'Python utilities for adapting functions, including partial for fixing some arguments in advance.',
  langgraph: 'The framework that runs the refund workflow as nodes, decisions, and checkpoints.',
  'langgraph.checkpoint': 'The LangGraph package for saving and loading workflow state.',
  'langgraph.checkpoint.base': 'The interface that lets ShopSense accept a compatible checkpointer.',
  'langgraph.checkpoint.memory': 'Contains LangGraph’s in-process checkpoint storage for sessions that live within one process.',
  'langgraph.graph': 'LangGraph’s workflow builder and the markers for its entry and exit.',
  'langgraph.runtime': 'LangGraph’s runtime helpers for passing trusted context to a run.',
  'langgraph.types': 'Types and functions for controlling a LangGraph run, including pausing and resuming it.',
  litellm: 'The model interface ShopSense uses to call a configured provider through the same completion function.',
  mcp: 'The Python MCP SDK used to connect to and expose the Model Context Protocol server.',
  'mcp.client': 'The client-side part of the MCP SDK.',
  'mcp.client.stdio': 'Connects to an MCP server process using its standard input and output.',
  'mcp.server': 'The part of the MCP SDK for building a server.',
  'mcp.server.fastmcp': 'Contains FastMCP, which registers Python functions as MCP tools or resources.',
  'mcp.types': 'The MCP SDK’s typed protocol messages and content objects.',
  operator: 'Python functions for common operators. LangGraph can use add as a reducer for list updates.',
  pathlib: 'Python’s standard library for working with filesystem paths as objects. ShopSense uses it for policy, database, and fixture paths.',
  pydantic: 'The framework that validates ShopSense’s tickets, tool arguments, and other typed data.',
  pydantic_settings: 'Loads environment-based settings and validates them through Pydantic.',
  pypdf: 'The PDF library ShopSense uses to extract text from policy documents.',
  qdrant_client: 'The SDK ShopSense uses to store and search policy embeddings and their metadata in Qdrant.',
  rank_bm25: 'The keyword-ranking library used in the BM25 half of hybrid retrieval.',
  scripts: 'The project’s command-line scripts, including policy indexing and retrieval evaluation.',
  'scripts.eval_m4_dense': 'The dense retrieval evaluation script and the scorer shared across evaluations.',
  statistics: 'Python’s statistical helpers. The evaluation script uses mean to summarize per-question scores.',
  tempfile: 'Python’s utilities for temporary files and directories.',
  types: 'Python helpers for object and type behavior, including SimpleNamespace for small test doubles.',
  typing: 'Tools for annotating Python types and documenting data contracts.',
  typing_extensions: 'Typing features that can be used across Python versions, such as NotRequired for TypedDict keys.',
  unittest: 'Python’s standard library package for tests and mocks.',
  'unittest.mock': 'Python test utilities for replacing dependencies and checking how the code called them.',
  uuid: 'Python’s standard library for UUIDs. ShopSense uses name-based IDs to identify chunks consistently.',
};

const symbols = {
  'anyio.fail_after': 'Sets a deadline on an asynchronous block. ShopSense uses it to bound the MCP session.',
  'collections.deque': 'A double-ended queue. SessionMemory sets its maximum size so old exchanges are dropped automatically.',
  'collections.abc.AsyncIterator': 'Annotates a value that can be consumed asynchronously. The MCP session context manager yields its session through this interface.',
  'collections.abc.Callable': 'Annotates a function passed into another function, such as the RAG answerer handed to the refund workflow.',
  'contextlib.asynccontextmanager': 'Turns an async generator into an async with context manager. The MCP client uses it to keep the subprocess open only for the session.',
  'contextlib.closing': 'Wraps an object in a context manager that calls its close method when the block exits.',
  'dataclasses.dataclass': 'Generates a constructor and other methods from a class’s annotated fields. ShopSense uses it for structured context and metadata.',
  'datetime.date': 'Represents a calendar day without a time. Refund checks compare delivery and reported dates.',
  'decimal.Decimal': 'Represents decimal numbers without binary floating-point rounding. ShopSense uses it for refund amounts.',
  'eval_m4_dense.TOP_K': 'The number of top-ranked policy passages scored per query in the dense baseline and hybrid evaluation.',
  'eval_m4_dense.score_ranking': 'Compares the retrieved passage order with the expected evidence to calculate ranking metrics.',
  'fastapi.testclient.TestClient': 'Makes test HTTP requests directly to the FastAPI app without starting a live server.',
  'functools.partial': 'Builds a callable with some arguments already supplied, so the caller can provide the remaining ones later.',
  'langgraph.checkpoint.base.BaseCheckpointSaver': 'The common checkpointer interface used so the refund graph can work with a supplied compatible state store.',
  'langgraph.graph.START': 'The special graph entry marker. An outgoing edge determines the first refund node.',
  'langgraph.graph.END': 'The special graph exit marker. Routing here finishes the workflow.',
  'litellm.RateLimitError': 'Signals a provider refused the request because a quota or rate limit was hit. M1 maps it to HTTP 503.',
  'litellm.Timeout': 'Signals the configured model call timed out. M1 maps it to HTTP 504.',
  'mcp.types.TextResourceContents': 'The SDK type for text returned from an MCP resource. The client checks it before using the policy excerpt.',
  'operator.add': 'Adds two values. With the workflow’s list reducer, it combines old and new review-reason lists.',
  'pathlib.Path': 'A filesystem path object. ShopSense joins paths with /, opens files with methods such as read_text(), and passes Path objects for SQLite and fixtures.',
  'pydantic.AnyUrl': 'Validates a URI such as the grocery policy resource identifier used by the MCP client.',
  'pydantic.ConfigDict': 'Holds settings for a Pydantic model, including whether extra fields are forbidden and how strict validation should be.',
  'pydantic.TypeAdapter': 'Validates data against a type annotation without needing to define another Pydantic model class.',
  'pydantic_settings.SettingsConfigDict': 'Configures settings loading, such as the local .env path and how to handle extra keys.',
  'pydantic.SecretStr': 'Wraps a secret string so ordinary display masks it. The LiteLLM client unwraps its key only when making the provider call.',
  'pypdf.PdfReader': 'Opens a PDF and makes its pages available for text extraction. ShopSense keeps the page number for citations.',
  'qdrant_client.models': 'Contains the record, search, and collection configuration types accepted by the Qdrant SDK.',
  'statistics.mean': 'Calculates the arithmetic average. The evaluator uses it to aggregate per-query retrieval scores.',
  'tempfile.gettempdir': 'Returns the system’s temporary directory, where ShopSense can place its local demo index.',
  'types.SimpleNamespace': 'Creates a small object with named attributes. Tests use it to mimic provider reply objects.',
  'typing.Annotated': 'Attaches metadata to a type. LangGraph uses that metadata to choose how updates to a state field are combined.',
  'typing.Any': 'Leaves a type unconstrained for static type checking. ShopSense uses it for flexible payloads whose fields vary.',
  'unittest.mock.Mock': 'Creates a substitute for a real dependency and records how the code called it.',
  'unittest.mock.patch': 'Temporarily swaps a dependency in a test, such as a provider call or data lookup.',
  'uuid.NAMESPACE_URL': 'A fixed namespace value used as the base for deterministic UUIDs derived from names.',
  'uuid.uuid5': 'Generates the same UUID whenever it receives the same namespace and name. ShopSense uses it for stable IDs.',
  'capstone.agents.reviewer_agent.PolicyReviewRoute': 'A literal type that describes the allowed policy-review routes, including retrying policy retrieval and proceeding to a human.',
  'capstone.api.main.app': 'The FastAPI application instance tested through HTTP requests and served by the backend.',
  'capstone.rag.index.POLICY_COLLECTION': 'The Qdrant collection name shared by policy indexing and retrieval so queries read the matching corpus.',
  'capstone.schemas.intake.Sentiment': 'The allowed labels for customer tone. Refund triage uses the angry label as a reason for review.',
  'capstone.schemas.tools.GetOrderArguments': 'Validates the exact order reference used for order and shipment tool calls.',
  'capstone.schemas.tools.GetProcedureArguments': 'Validates the procedure identifier before the application performs a procedure lookup.',
  'capstone.schemas.tools.RefundReviewEventArguments': 'Validates the refund review case ID used to look up a stored event.',
  'capstone.schemas.tools.SetResolutionPreferenceArguments': 'Restricts the preference passed to the tool to refund or replacement.',
  'capstone.settings.PROJECT_ROOT': 'The absolute root of the ShopSense project, used to locate its .env file, source, prompts, and policy data.',
  'capstone.tools.calculators.calculate_refund_amount': 'Computes the refund amount from the order value and its applicable refund percentage.',
  'capstone.tools.definitions.ESTIMATE_DAMAGED_REFUND_TOOL': 'Defines the model-facing tool for estimating an amount before a damaged-order refund proceeds.',
  'capstone.tools.definitions.GET_REFUND_REVIEW_EVENT_TOOL': 'Defines the tool contract for reading a saved refund review event by case ID.',
  'capstone.tools.definitions.GET_REPLACEMENT_HISTORY_TOOL': 'Defines the model-facing tool for looking up replacement requests on an order.',
  'capstone.tools.definitions.REQUEST_DAMAGED_REFUND_TOOL': 'Defines the model-facing entry to the damaged-refund action, which can save a mock refund or open a review.',
  'capstone.tools.definitions.REQUEST_REPLACEMENT_TOOL': 'Defines the tool contract for requesting a replacement for an eligible order.',
  'capstone.tools.definitions.SET_RESOLUTION_PREFERENCE_TOOL': 'Defines the tool that saves the customer’s chosen refund or replacement preference.',
  'capstone.tools.lookups.can_approve_refund': 'Checks whether a reviewer role has enough authority to approve the proposed refund amount.',
  'capstone.tools.lookups.get_auto_refund_authority': 'Reads the automatic refund authority record used to determine when human approval is required.',
  'capstone.tools.lookups.get_category_policy': 'Finds the policy settings for a product category, such as its applicable claim window.',
  'capstone.tools.lookups.get_customer_profile': 'Reads the customer profile used in refund eligibility and risk checks.',
  'capstone.tools.lookups.get_order': 'Reads the mock order record matching an exact order reference.',
  'capstone.tools.lookups.get_product': 'Finds the product record for a SKU so the action can apply the product category policy.',
  'capstone.tools.lookups.get_refund_rule': 'Finds the configured refund rule for the claim’s reason code.',
  'capstone.tools.lookups.get_refunds': 'Reads prior refund records for this order so the action can check existing activity.',
  'capstone.tools.lookups.get_replacements': 'Reads replacement records already associated with the order.',
  'capstone.tools.lookups.get_shipments': 'Finds tracking records associated with an exact order reference.',
  'capstone.tools.refund_checks.check_auto_refund_limit': 'Compares the proposed amount with the automatic refund authority limit.',
  'capstone.tools.refund_checks.check_damaged_grocery_requirements': 'Checks the evidence and timing requirements for damaged grocery claims.',
  'capstone.tools.refund_checks.check_existing_refunds': 'Reviews past order refunds before allowing another refund attempt.',
  'capstone.tools.refund_checks.check_order_ownership': 'Compares the order’s customer reference with the authenticated customer supplied by the application.',
  'capstone.tools.review_cases.MockRefundAlreadyRecordedError': 'Signals a duplicate mock refund request so the caller can report the existing state safely.',
  'capstone.tools.review_cases.ReplacementRequestAlreadyOpenError': 'Signals that an open replacement request already exists for the applicable order.',
  'capstone.tools.review_cases.load_saved_replacement_requests': 'Reads replacement requests already saved for this order in SQLite.',
  'capstone.tools.review_cases.save_mock_refund': 'Writes a mock refund result and uses the request ID to detect repeats or conflicts.',
  'capstone.tools.review_cases.save_refund_review_case': 'Stores a refund case that needs review and returns its case ID.',
  'capstone.tools.review_cases.save_replacement_request': 'Persists a replacement request so its status can be returned or looked up later.',
};

export function importGlossary(source, lexicalTokens, resolveLocal) {
  const usableOffsets = new Set(lexicalTokens.map(token => token.index));
  const positions = new Map();
  const bindings = new Map();
  const statements = /^[ \t]*(?:from[ \t]+([\w.]+)[ \t]+)?import[ \t]+(\([^)]*\)|[^\n#]+)/gmd;
  function moduleParts(name, offset) {
    let prefix = '';
    for (const part of name.split('.')) {
      prefix += (prefix ? '.' : '') + part;
      if (Object.hasOwn(modules, prefix)) positions.set(offset, modules[prefix]);
      offset += part.length + 1;
    }
  }
  for (const statement of source.matchAll(statements)) {
    const [, module, imports] = statement;
    if (!usableOffsets.has(statement.index + statement[0].search(/\S/))) continue;
    if (module) moduleParts(module, statement.indices[1][0]);
    const importsOffset = statement.indices[2][0];
    const entries = /\b([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)(?:[ \t]+as[ \t]+([A-Za-z_]\w*))?/gd;
    for (const entry of imports.matchAll(entries)) {
      const [, name, alias] = entry;
      const offset = importsOffset + entry.indices[1][0];
      if (!usableOffsets.has(offset)) continue;
      if (!module) moduleParts(name, offset);
      const qualified = module ? module + '.' + name : name;
      const symbolKey = qualified.startsWith('scripts.') ? qualified.slice('scripts.'.length) : qualified;
      const definition = Object.hasOwn(symbols, symbolKey) ? symbols[symbolKey] :
        Object.hasOwn(modules, qualified) ? modules[qualified] : resolveLocal(module, name);
      if (!definition) continue;
      positions.set(offset, definition);
      if (alias) positions.set(importsOffset + entry.indices[2][0], 'This file imports ' + name + ' under the name ' + alias + '. ' + definition);
      bindings.set(alias ?? name, alias ? 'Local name for ' + name + ' from ' + module + '. ' + definition : definition);
    }
  }
  return {positions, bindings};
}
