# Button and Stream Validation

Use this reference when creating `data-slash` actions, debugging iframe bridges, proving generation, building a local completion/SSE fixture, measuring stream stability, or taking message-specific screenshots.

## Contents

1. Separate local and narrative controls
2. Build safe non-empty commands
3. Understand the selected host bridge
4. Prove the host generation chain
5. Use a local completion fixture
6. Use a deterministic SSE stream
7. Identify the exact assistant message
8. Measure stream stability
9. Verify the global tool across two rounds
10. Capture reliable evidence
11. Button-chain failure tree
12. Stream failure tree
13. Acceptance checklist

## 1. Separate Local and Narrative Controls

Classify every interactive element before implementation.

### Local UI control

Examples:

- tab switch;
- accordion/details toggle;
- filter or sort;
- open/close detail;
- change local display mode;
- close a tool overlay.

Use a button and local event listener. Do not add `data-slash`.

### Narrative action

Examples:

- choose an opening route;
- select an in-story action;
- send a prepared roleplay command;
- advance a scene.

Use a real button with a non-empty `data-slash` value. Keep its visible label separate from the command text.

Do not put `data-slash` on an ancestor container that also contains local controls; the closest-match click shim may send unintended commands.

## 2. Build Safe Non-Empty Commands

The command must be present when the final iframe DOM is rendered.

Preferred construction:

```js
const button = document.createElement('button');
button.type = 'button';
button.className = 'demo-action';
button.textContent = 'Continue';
button.setAttribute('data-slash', buildCommand(state));
```

Assert:

```js
const command = button.getAttribute('data-slash');
if (!command || !command.trim()) throw new Error('empty data-slash');
```

### Dynamic command rules

- Derive the command from parsed structured state.
- Keep markup out of the attribute value.
- Normalize whitespace deliberately.
- Avoid embedding raw capture text that can close quotes or tags.
- Use the platform's capture escaping facility, such as `data-rp-escape-captures`, when a replacement inserts untrusted regex captures into executable HTML.
- Test payloads containing quotes, angle brackets, closing tags, fake `data-slash`, and script-looking text.

Do not build a command by concatenating unescaped `innerHTML`.

## 3. Understand the Selected Host Bridge

The default RP-Hub 1.8.3 profile's executable HTML document includes a shim that forwards to the immediate parent. The isolated 1.8.1 legacy profile uses the same basic shape:

```js
window.triggerSlash = function (text) {
  if (window.parent && window.parent.triggerSlash) {
    window.parent.triggerSlash(text);
  }
};
```

Its click handler resolves the closest `[data-slash]`, prevents the local default, reads the command, and calls the shim only when the command is non-empty.

The RP-Hub 1.8.3 message sanitizer's audited attribute allowlist explicitly includes `data-slash`. Re-audit only when the host profile or runtime signature differs.

### Nested iframe consideration

A variable UI may add another iframe level. Test the actual nesting used by RP-Hub. The correct bridge may require forwarding through more than one parent until the host's `triggerSlash` is reached.

Do not replace the host method. The child should delegate to it.

## 4. Prove the Host Generation Chain

The RP-Hub 1.8.3 host `triggerSlash(text)` performs meaningful work:

1. Reject an empty command.
2. Reject a new command while `isGenerating` is true.
3. Create a user message containing the command.
4. Mark it with `isTriggered: true` and user/self semantics.
5. Append it to `chatHistory` reactively.
6. Wait for the next render tick.
7. Call `generateResponse(startTime)`.

Therefore a complete test must observe all of these stages:

```text
click target had non-empty data-slash
child click shim fired exactly once
parent triggerSlash received the exact command
one triggered user message appeared
generateResponse began exactly once
completion/SSE fixture received one request
assistant response rendered and completed
```

A console log from the child proves only the first portion. A user message without a completion request proves only the middle portion.

### Prevent duplicate generation

Inspect for:

- both inline `onclick` and delegated click listeners;
- nested elements each carrying `data-slash`;
- child and parent listeners both manually invoking `generateResponse`;
- duplicated runtime injection;
- a test click retry that fires after the first click succeeded.

Require one click, one triggered user message, one generation start, and one fixture request.

## 5. Use a Local Completion Fixture

Do not use a real model API to test theme buttons. Use one of:

- a local HTTP server bound to loopback;
- browser route interception;
- a project-provided local completion stub.

The fixture should:

1. Accept the same request shape the host sends.
2. Record a small neutral request summary, not private prompt bodies.
3. Return deterministic content with a unique marker.
4. Support both non-stream and stream modes when the host uses both.
5. Never proxy the request to an external service.

Example neutral response concept:

```json
{
  "choices": [
    {
      "message": {
        "role": "assistant",
        "content": "DEMO_RESPONSE_MARKER completed"
      }
    }
  ]
}
```

Use a fixture-specific model name such as `demo-local-model`. Do not preserve a user's real model list in reports or screenshots.

### Request audit

Record:

```text
request count
method
loopback URL classification
stream flag
response status
completion marker
```

Avoid logging Authorization, Cookie, full messages, or full response bodies.

## 6. Use a Deterministic SSE Stream

For stream stability, return at least eight visible chunks per response. Nine chunks is a useful default.

Each chunk should add enough text to measure but remain deterministic. Example conceptual sequence:

```text
data: {delta: "DEMO_STREAM_"}
data: {delta: "ROUND_1_"}
data: {delta: "PART_01 "}
...
data: [DONE]
```

Space chunks far enough apart for browser sampling, but keep the test bounded. Record:

- expected chunk count;
- delivered chunk count;
- first-content timestamp;
- completion timestamp;
- stream request count;
- aborted/error state.

Run two consecutive responses in the same session. A runtime that leaks an observer or loses its slot may pass the first round and fail the second.

## 7. Identify the Exact Assistant Message

Use a unique marker per format, viewport, and round, for example:

```text
DEMO_JSON_DESKTOP_R1
DEMO_JSON_DESKTOP_R2
DEMO_PNG_MOBILE_R1
```

Then:

1. Read the host Vue proxy's `chatHistory`.
2. Find the assistant message containing the marker.
3. Save its array index and optional message ID.
4. Select `[data-role="assistant"][data-chat-index="<index>"]`.
5. Confirm that the selected row's visible text contains the same marker.
6. Resolve the message content root from within that row.

Fail the test if any step is ambiguous.

### Why `.last()` is insufficient

The last DOM row may be:

- a provisional generating row;
- a system message;
- a hidden or transitioning row;
- a regenerated branch;
- a different assistant response after a timing race.

Identity must come from application state plus DOM index, not visual order alone.

## 8. Measure Stream Stability

Start sampling immediately before the request and continue until the response settles.

### Per-sample fields

Record at least:

```text
timestamp
generation active/settled state
target row connected
row identity token
bubble identity token
wrapper identity token
markdown root identity token
visible text length
row height
body/content height
iframe count inside target message
tool visible
tool docked
slot present
tool blocked
```

Use a `WeakMap`-backed ID allocator or retained element handles to detect replacement, rather than comparing only selectors.

### Mutation observer

Attach a scoped observer to the target row or stable chat container. Count iframe additions and removals within the target message.

### Blocking assertions

Require:

```text
blank samples after first content = 0
ordinary prose executable iframe count = 0
iframe additions in target message = 0
iframe removals in target message = 0
large unexplained height drops = 0
row/bubble/wrapper/root identity replacements = 0, unless the audited host itself documents one
page errors = 0
console errors = 0
unclassified requests = 0
```

Define a large height drop numerically in the runner. Avoid thresholds so lax that a message can collapse almost completely.

### Stable owner rule

Do not place the parent controller or global-tool runtime in ordinary assistant prose that is reprocessed during streaming. Use a stable complete owner, such as a retained opening/owner block or variable UI owner. Ordinary prose should remain display-only HTML.

Do not hide stream flicker with a longer CSS transition. Eliminate the runtime/frame churn.

## 9. Verify the Global Tool Across Two Rounds

For each round, assert this timeline:

```text
before generation:
  visible=true, docked=true, slotPresent=true, blocked=false

during generation:
  visible=false, slotPresent=false

after generation:
  visible=true, docked=true, slotPresent=true, blocked=false, selfOpen=false
```

If the launcher is absent during generation, that is expected. A bug exists when it remains absent after the host leaves generation state.

Also test:

- open and close automatic-image confirmation;
- open and close regeneration confirmation;
- open and close host details/editor;
- open and close the tool itself;
- close variable UI while another owner remains;
- remove the final owner.

## 10. Capture Reliable Evidence

### Evidence pair

Capture both:

1. A full viewport image showing the real RP-Hub host, viewport, generation/stop state, and target area.
2. A component-only image showing readable text, geometry, and control state.

Neither replaces the other.

### Mid-stream proof

For a mid-stream screenshot, record before and after:

- `isGenerating` or equivalent state;
- stop-control visibility;
- delivered chunk count less than final count;
- target marker and chat index.

If generation ended before capture, label the screenshot final-state evidence instead of claiming it is mid-stream.

### Compositing-layer contamination

An input island or fixed overlay can appear over a component screenshot because of browser compositing, even when DOM rectangles do not overlap.

For a component-only capture:

1. Identify the exact contaminating host node.
2. Save its inline property value and priority.
3. Temporarily set `visibility:hidden` rather than altering layout.
4. Capture the target.
5. Restore value and priority in `finally`.
6. Assert that the node is restored.

Do not hide host controls in the full viewport screenshot.

### Screenshot retry policy

Retry only transient `detached`, `not stable`, or short timeout failures. Use a bounded retry count, such as five attempts. Re-resolve the exact marker/index target on each attempt.

Do not retry through a real row-replacement bug until it eventually passes.

### Toast cleanup

Wait for transient toasts to disappear or remove only test-created fixture toasts. Assert the toast DOM count returns to zero before the next evidence capture.

## 11. Button-Chain Failure Tree

```text
button click produced no generation
  |
  +-- data-slash missing or empty?
  |     +-- yes: fix final rendered attribute and capture escaping
  |
  +-- closest [data-slash] resolves to intended button?
  |     +-- no: fix nesting/delegation
  |
  +-- child window.triggerSlash called once with exact command?
  |     +-- no: inspect executable-document shim and listeners
  |
  +-- host window.triggerSlash reached?
  |     +-- no: inspect iframe nesting/same-origin bridge
  |
  +-- host already generating?
  |     +-- yes: wait; rejection is expected
  |
  +-- triggered user message appended?
  |     +-- no: inspect host method/state
  |
  +-- generateResponse began?
  |     +-- no: inspect host exception after nextTick
  |
  +-- local fixture received request?
        +-- no: inspect provider/test routing, not button CSS
```

## 12. Stream Failure Tree

```text
streamed message flashes or collapses
  |
  +-- target identity came from marker + chatHistory index?
  |     +-- no: the test may be watching the wrong row
  |
  +-- executable iframe appears inside ordinary prose?
  |     +-- yes: move runtime to a stable owner
  |
  +-- iframe added/removed count > 0?
  |     +-- yes: replacement is rebuilding a full document per chunk
  |
  +-- row/bubble/wrapper/root identity changes?
  |     +-- yes: locate host or replacement remount cause
  |
  +-- visible text length returns to zero?
  |     +-- yes: content root is cleared and recreated
  |
  +-- only screenshot fails as detached?
        +-- yes: bounded retry; still fail if identity metrics show replacement
```

## 13. Acceptance Checklist

- [ ] Local controls have no `data-slash`.
- [ ] Narrative buttons have non-empty escaped `data-slash`.
- [ ] Opening and variable/detail actions each reach the full chain.
- [ ] One click creates one triggered user message and one request.
- [ ] The fixture is loopback/local and does not proxy externally.
- [ ] Each stream uses at least eight deterministic chunks.
- [ ] Two consecutive rounds run per format/viewport session.
- [ ] Target message uses marker -> `chatHistory` index -> `data-chat-index`.
- [ ] Blank, iframe-add, iframe-remove, and large-height-drop counts are zero.
- [ ] Ordinary prose contains no executable iframe.
- [ ] Tool hides during both rounds and restores after both rounds.
- [ ] Full viewport and component evidence both exist.
- [ ] Temporary screenshot changes restore in `finally`.
- [ ] Page errors, console errors, and unclassified requests are zero.
