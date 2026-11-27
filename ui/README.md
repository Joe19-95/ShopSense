# ShopSense UI

The UI is optional. For API-only use, follow [Option A in the main README](../README.md#option-a-run-the-backend-only).

## Add the UI

1. Follow the [Windows setup](../README.md#local-setup-windows-powershell) to
   install the project and configure `.env`.
2. If you downloaded the UI separately, extract the whole `ui/` folder into
   the project root. From that root, `ui/server.py`, `ui/submission.py`,
   `ui/dist/index.html` and `ui/dist/support/index.html` should exist. If the
   checkout already includes them, the UI is ready to run.
3. Use the project's Python environment directly. The assets in `ui/dist/`
   are prebuilt, so there are no additional frontend dependencies to install.

    ```powershell
    $python = (Resolve-Path .\.venv\Scripts\python.exe).Path
    ```

## Customer app (submission)

Build the policy index with `& $python -m scripts.build_index`, then run this
command from the capstone root using the same temp directory.

```powershell
& $python -m uvicorn ui.submission:app --host 127.0.0.1 --port 8090
```

Open [the customer app](http://127.0.0.1:8090/). The form uses the final
`POST /chat` endpoint. Ask about the fees for returning opened headphones
to see a policy answer with citations without signing in. Protected requests,
such as tracking an order, display the authentication requirement.

### Try signed-in order tracking

On localhost, select **Sign in as demo customer**. The page shows the
synthetic account’s orders. Select **Track** beside an order to see its
recorded carrier, tracking ID, and latest scan. Select **Sign out** to
return to the anonymous view.

While signed in, you can also type “Where is my order KW-O-000000?” into
chat to run the regular classification and routing flow before the shipment
lookup. Use an order listed under **My demo orders**.

The demo is read-only and uses a fixed synthetic customer. **Track** calls
the existing shipment tool with that customer’s identity and ownership
checks. Anonymous chat uses `/chat`. Signed-in demo chat delegates to the
same workflow and supplies only a read-only shipment lookup.
If a signed-in demo customer asks to perform another protected action,
the page explains that the action is outside the read-only demo.

## Learning lab

```powershell
& $python -m uvicorn ui.server:app --host 127.0.0.1 --port 8090
```

Open [Learn Mode](http://127.0.0.1:8090/) or the [customer screen](http://127.0.0.1:8090/support/).
This server includes the endpoints used by the UI. Start either UI entry point
on port 8090. To switch, stop the first with Ctrl+C.

Choose a milestone and criterion, then use **Live example** to run the existing public chat workflow and see
its input and output cards after the response. Build the policy index first
and start Learn Mode from the same PowerShell session so it uses the same temp
directory. **Use sample order** fills in a tracking question with order
`KW-O-000950` from the mock order data. It demonstrates the public authentication
boundary. **Use policy example** demonstrates retrieval and citations.
Expand the Input or Output in a card to inspect captured ticket fields,
guardrail checks, or ranking results. The last card shows the actual public
chat response in its Output column.
The cards omit raw prompts, provider metadata, and credentials.
**Run example** plays back the selected criterion’s recorded run when available.
The LLM counter adds the model calls reported by live requests on the current page.

### Verify the UI

- Choose a criterion with a saved run and select **Run example**. The recorded
  workflow should appear. Replays can run without a model key.
- Select **Live example**, load **Use policy example**, and send it. A
  successful run displays HTTP 200, policy citations, and the steps taken.
- If static files fail to load, check that the archive did not create an extra
  nesting level. If live chat reports a missing or locked index, build it and
  use the same temp path from the main setup guide. Stop any other ShopSense
  process using that index before retrying.

M1 examples use captured classifier runs with fixture model responses. M2–M6 examples replay outcomes from the repository’s tests. M4 also shows the saved golden questions and retrieval metrics.

In M1, **Run example** reveals the recorded message-to-result chart. Its final card and chat result share the same response. The urgency examples use the observed fields in the saved evaluation report. Rebuilding urgency replays requires `evaluation/m1_urgency_after_m5_fix.txt` from the capstone export.

In M2–M8, **Run example** reveals the full captured workflow in read-only mode. Where a test has several cases, choose a case to see its own inputs and outputs. M4 golden fixtures show the expected answer, and M7–M8 report replays show the fields that were recorded. **Live example** switches to an editable public chat input in the same criterion.

From the capstone root, run `python -m ui.build_replays` to refresh M1 or `python -m ui.build_milestones` to rerun the M2–M6 example tests and regenerate their evidence. The latter uses the capstone’s existing test dependencies. No live model credentials are required to regenerate these examples.

Use the source panel to read the implementation and tests alongside a recorded example. Hover, focus, or tap an underlined Python or ShopSense term to see its definition. Press Escape to dismiss it.

The **Workflow chart** below the example panel shows the saved code flow for
criteria with a chart. Select a branch or step to inspect the relevant code.

The M7 and M8 lessons use code and recorded verification reports from the final ShopSense export of November 27, 2026 (source commit c67e7a1). Their examples replay recorded evidence. The M1–M6 lessons use their earlier source snapshot.
