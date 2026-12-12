# RP-Hub 1.8.1 Legacy Contract

Use this reference only when the target host is explicitly RP-Hub 1.8.1. The skill's default profile is RP-Hub 1.8.3. Never mix this legacy model-selector structure or selector assumptions into an active 1.8.3 theme.

This legacy profile remains intact for reproducible maintenance of existing 1.8.1 cards. For a new 1.8.3 theme, return to the main skill and use `rphub-183-contract.md` plus `rphub-183-model-selector.md`.

## Contents

1. Fact priority
2. Card and maintenance surfaces
3. Three-document topology
4. Executable HTML contract
5. Current character and message identity
6. Parent styling contract
7. Source-first synchronization
8. JSON and PNG parity
9. Network and credential boundary
10. Host-upgrade audit
11. Contract checklist

## 1. Fact Priority

Resolve conflicts in this order:

1. The exact target card being edited.
2. The local RP-Hub 1.8.1 source actually used by the test server.
3. Current sync/build scripts and real-browser tests.
4. Current maintenance documentation.
5. Old reports, archived cards, or knowledge from another platform.

Do not infer support from a similar product. Verify the behavior in the 1.8.1 code path.

## 2. Card and Maintenance Surfaces

Expect an imported character to expose compatible data through more than one historical field path. RP-Hub 1.8.1 normalization reads regex scripts from paths including:

```text
data.extensions.regex_scripts
data.regex_scripts
```

Depending on the card envelope and import path, equivalent values may also be discovered through normalized character/source objects. UI templates similarly have compatibility paths such as character-level `ui_templates`, `extensions.ui_templates`, and `extensions.rp_hub_ui_templates` before RP-Hub normalizes them.

For a maintained card, choose canonical source files outside the JSON and make the build deterministic. If the project deliberately stores mirrored arrays, require them to be exactly equal:

```js
assert.deepStrictEqual(
  card.data.regex_scripts,
  card.data.extensions.regex_scripts
);
```

Do the same for duplicated UI-template fields. Equality means:

- same array length;
- same order;
- same enabled state;
- same regex/find pattern;
- same replacement text;
- same metadata and flags.

Do not treat a matching count as parity.

### Recommended maintenance layout

Use the repository's existing layout when one exists. Otherwise separate at least:

```text
theme config
parent controller template
parent theme CSS
message/owner replacement source
variable UI template source
regex manifest
sync or build script
static assertions
real-browser runner
```

Keep card JSON and PNG as generated artifacts, not as the only editable source.

## 3. Three-Document Topology

### 3.1 Parent document

The parent document owns the RP-Hub application shell. Typical targets include:

- sidebar and app navigation;
- chat background and message rows;
- native Thinking cards;
- input island and mobile input area;
- model/provider selectors;
- character details and editors;
- memory and tool panels;
- character manager cards and add controls;
- Teleport/listbox overlays.

Only a same-origin script that reaches this document can add parent styles, root attributes, toolbar slots, or global overlays.

### 3.2 Message executable HTML iframe

RP-Hub 1.8.1 can turn rich HTML into an iframe `srcdoc` document. This iframe is suited to:

- opening screens;
- rich status panels;
- stable owner loader markup;
- card-local interactions;
- buttons bridged to the parent.

Its local CSS affects only its own document. It must explicitly cross to the parent for a parent theme.

### 3.3 Variable UI iframe

The variable UI is another iframe document generated from a UI template and variable state. It may be nested an additional level relative to the RP-Hub host. It needs:

- its own responsive CSS;
- its own detail/modal sizing;
- the same parent-controller ownership protocol;
- clean release when the UI closes or rerenders.

Do not assume a selector that works in a message iframe exists in the variable iframe.

### 3.4 Quick diagnosis table

| Symptom | First document to inspect |
|---|---|
| Sidebar, model selector, Thinking, character manager | parent |
| Opening panel too narrow or clipped | opening iframe |
| Variable details tiny despite wide outer frame | variable UI iframe |
| Whole background disappears when variable UI opens | parent owner/transparent chain |
| Button looks clickable but no generation occurs | iframe-to-parent bridge and parent pipeline |
| Streamed prose flashes or recreates frames | message rendering/runtime placement |

## 4. Executable HTML Contract

RP-Hub 1.8.1's executable HTML path builds a complete document and places it in an iframe. The audited sandbox contains both `allow-scripts` and `allow-same-origin`, plus other capabilities. These two permissions make same-origin parent traversal possible in the audited version.

The generated document also provides behavior equivalent to:

```js
window.triggerSlash = function (text) {
  if (window.parent && window.parent.triggerSlash) {
    window.parent.triggerSlash(text);
  }
};
```

The host click shim searches the closest `[data-slash]`, prevents the local default, reads the command, and forwards a non-empty value.

The executable document updates iframe height using layout measurements and `ResizeObserver`. Therefore:

- keep the child root height content-driven;
- avoid fixed square shells unless the content is truly square;
- avoid infinite resize feedback between child and parent;
- do not repeatedly mutate a parent's style on each child resize;
- test that the frame is not shorter than content and does not leave excessive bottom blank space.

### Security and compatibility rule

Do not assume `allow-same-origin` will exist forever. A host update may intentionally remove it. If it is absent, stop and redesign the integration instead of weakening the host sandbox.

## 5. Current Character and Message Identity

### 5.1 Current character

The live RP-Hub Vue proxy exposes `currentCharacter`. Derive a controller key from the active object, not from visible text elsewhere on the page.

Use this preference order:

```text
uuid -> id -> _id -> name
```

Prefix the type to avoid collisions:

```text
uuid:demo-card-uuid
id:123
name:Demo Card
```

Re-read the live key during refresh. If it no longer equals the controller's key, destroy the runtime even when old owner frames remain connected.

### 5.2 Chat message identity

RP-Hub maintains a live `chatHistory` array and renders message rows with `data-chat-index`. For reliable diagnostics and screenshots:

1. Inject or identify a unique text marker in the intended assistant response.
2. Read the live `chatHistory` from the Vue proxy.
3. Find the assistant item containing the marker.
4. Record its exact array index.
5. Select the assistant row with the same `data-chat-index`.
6. Find the intended content root within that row.

Do not use a page-wide `.first()` or `.last()` because opening messages, regenerated messages, hidden rows, and stream timing can change document order.

## 6. Parent Styling Contract

Scope every parent rule under one root attribute, for example:

```css
html[data-rphub-demo-theme="demo-theme"] .input-island {
  /* audited host surface */
}
```

Use namespace-specific style IDs, data attributes, CSS variables, classes, and globals. Avoid broad unscoped selectors such as:

```css
.bg-white { ... }
button { ... }
body * { ... }
```

They collide with host state variants, Teleport panels, other cards, and future host changes.

### Audited 1.8.1 selector examples

The following names are useful facts for 1.8.1 and must be re-audited for another version:

- `.input-island`
- `.input-area-mobile`
- `.desc-panel`
- `.editor-modal-header`
- `.native-thinking-card`
- `[data-role="assistant"][data-chat-index]`

Treat utility classes as supporting evidence, not primary semantic hooks. When a semantic class exists, prefer it over a generated color or spacing class.

### Transparent-chain rule

Character backgrounds often sit behind layout layers. Keep layout-only chat wrappers transparent and give actual readable content surfaces deliberate backgrounds. When a variable UI causes the page to appear white, inspect:

```text
body/app background
chat root background
scroll layer background
message-row background
actual message bubble background
character background layer
```

Do not make every layer transparent; preserve a readable bubble/panel while leaving only layout layers transparent.

## 7. Source-First Synchronization

Use this edit sequence:

1. Read the current source and generated card values.
2. Patch the maintenance source.
3. Parse JavaScript, JSON, HTML, and CSS before sync.
4. Run a check/dry-run mode if available.
5. Run the deterministic sync.
6. Re-read the card from disk.
7. Compare duplicate arrays and template fields deeply.
8. Search for old namespace, global key, style ID, runtime version, and replacement fragments.
9. Confirm that exactly one active controller/runtime source remains.

If a compatibility regex is intentionally retained but must not render, encode it as disabled and no-op, for example `enabled=false` and replacement `$1`, rather than leaving a second executable runtime hidden in the card.

## 8. JSON and PNG Parity

Do not assume a PNG produced successfully is equivalent to the JSON.

For every candidate:

1. Parse the JSON.
2. Build the PNG through the project's intended builder.
3. Read the PNG text chunks.
4. Locate the `chara` payload.
5. Base64-decode it.
6. Compare the decoded payload with the final JSON using the project's canonical encoding rule.
7. Import JSON and PNG independently into a clean RP-Hub session.

When a bug appears only after PNG import, inspect:

- payload decode and round trip;
- background URL/data preservation;
- duplicated runtime fields after normalization;
- character identity changes;
- owner count after the variable UI opens;
- repeated styles, observers, timers, or iframes.

Do not blame image size or world-book length before checking runtime duplication and ownership.

## 9. Network and Credential Boundary

Parent-theme work does not require a real model API. Use a local HTTP fixture or route interception that returns deterministic completion and SSE responses.

Never store in a card, source, report, screenshot, or skill:

- API keys;
- Authorization values;
- Cookie values;
- a user's model list;
- real request or response bodies;
- real service error text containing private data.

After testing, scan core assets for long key-shaped strings and credential context. Report paths and classifications without printing a suspected full secret.

## 10. Host-Upgrade Audit

Re-audit all of the following for a version other than 1.8.1:

```text
script load order
card normalization paths
regex sanitizer and data-slash allowlist
executable HTML builder
iframe sandbox and srcdoc behavior
height observer behavior
parent triggerSlash implementation
isGenerating guard
isTriggered user-message shape
generateResponse entry point
currentCharacter proxy path
chatHistory and data-chat-index mapping
input island and mobile input DOM
native Thinking DOM
character/editor/memory/tool panels
Teleport/listbox placement
background and PNG import path
owner and character-switch lifecycle
local completion/SSE fixture compatibility
desktop/mobile runner thresholds
```

Create a new host-version reference and new acceptance evidence. Keep the 1.8.1 contract unchanged for historical reproducibility.

## 11. Contract Checklist

- [ ] Exact RP-Hub build/version identified from local source.
- [ ] Parent, message iframe, and variable iframe distinguished.
- [ ] Same-origin sandbox capability verified from source and runtime.
- [ ] Current character derived from live proxy.
- [ ] Message evidence mapped through `chatHistory` index.
- [ ] Parent CSS fully root-scoped and namespace-scoped.
- [ ] Maintenance sources are smaller than generated card payloads.
- [ ] Regex and UI mirrors are deeply equal.
- [ ] Exactly one active controller and one active global-tool runtime remain.
- [ ] PNG `chara` payload equals final JSON.
- [ ] No real API, credential, model list, or raw response is persisted.
- [ ] A host upgrade triggers a new audit rather than a version-string edit.
