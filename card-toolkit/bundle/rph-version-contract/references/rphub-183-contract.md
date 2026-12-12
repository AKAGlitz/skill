# RP-Hub 1.8.3 Host Contract

Use this as the default host profile for exact RP-Hub 1.8.3 parent-theme work. It contains the audited facts needed to produce and validate a theme without rereading host source on every task.

## Contents

1. Profile identity and drift rule
2. Runtime signature
3. Script and application topology
4. Card import and maintenance fields
5. Three-document topology
6. Executable HTML and iframe contract
7. Parent button chain
8. Current character and message identity
9. Audited semantic surfaces
10. Parent styling and annotation ownership
11. Background and responsive behavior
12. Source-first synchronization
13. JSON and PNG parity
14. Network and credential boundary
15. When source inspection becomes mandatory
16. Contract checklist

## 1. Profile Identity and Drift Rule

This profile was audited from an RP-Hub 1.8.3 distribution with these fingerprints:

| File | SHA-256 |
|---|---|
| distribution ZIP used for the audit | `546696323447a5db6d59200fcb337b5d9a81ac6aba4dcc52993e87d3ad9e5fea` |
| `index.html` | `4846f74321b9a0d7e935111e4309a0c3992fa3d9444bd50c1bc09c5f80cfc051` |
| `assets/js/app.js` | `ea525ad4c8c3d67f668d22eff6cfdba70cadd5959ad9ac32913c2f1e68e656de` |
| `assets/js/data-services.js` | `54dc97737d43f9325e002bea7cac886f8420830bd27bd0c3d828964de2231785` |
| `assets/js/ui-components.js` | `1760d40b8dd6969ed01cd22120f7c4576d9a32df166f3287b12174b3fc694b9e` |
| `assets/css/styles.css` | `4f0bb121c2af2a96d7fccc4cfad84f0f5dba9c96754c3f80ecfea2cd0874bcc2` |

If the key file hashes match, use this contract directly. The outer ZIP hash may differ after harmless recompression; key extracted file hashes take priority.

The audited distribution declares CC BY-NC 4.0 and explicitly prohibits commercial use without separate authorization. This skill is a technical compatibility guide, not a license override. Preserve required attribution and check the host distribution's license before sharing a derived theme or integration.

If source is unavailable, use the runtime signature in the next section. A matching runtime signature is enough to start normal production. It is not permission to ignore a later contradiction.

Stop and classify build drift when:

- a key extracted file hash differs;
- a required runtime signature is missing;
- a selector or state count contradicts this contract;
- the model popup uses the 1.8.1 static three-mode structure;
- sandbox or button-chain behavior differs.

Do not silently weaken an assertion to make a drifted build pass.

## 2. Runtime Signature

### Base application signature

After the app mounts, require:

```text
#app exists
#app.__vue_app__ exists
#app.__vue_app__._instance.proxy exists
.app-main exists
.chat-view-root exists
window.triggerSlash is a function
```

When the chat view and input are available, additionally require:

```text
.input-area-mobile exists exactly once
.input-island exists exactly once
.input-island button[title="切换模型"] exists exactly once
```

When at least one rendered message exists, require each inspected row to expose both `data-role` and `data-chat-index`.

When the chat model popup is open, require:

```text
one popup under the toggle wrapper
three slot buttons
one range input [aria-label="推理强度"][min="0"][max="5"][step="1"]
one range input [min="0"][max="1"][step="0.01"]
```

When the settings quick-model modal is open, require:

```text
one fixed full-screen overlay
one direct panel with heading text 聊天模型
three draft slot buttons labeled 槽位 1, 槽位 2, 槽位 3
one search input with placeholder 检索模型...
```

Do not require conditionally rendered nodes while their view or popup is closed.

### Defensive probe

Use a probe shaped like this in diagnostics:

```js
function getRphub183Proxy(doc) {
  const app = doc.getElementById('app');
  return app?.__vue_app__?._instance?.proxy || null;
}

function assertRphub183Base(doc, win) {
  const failures = [];
  if (!doc.getElementById('app')) failures.push('missingApp');
  if (!getRphub183Proxy(doc)) failures.push('missingVueProxy');
  if (doc.querySelectorAll('.app-main').length !== 1) failures.push('appMainCount');
  if (doc.querySelectorAll('.chat-view-root').length !== 1) failures.push('chatRootCount');
  if (typeof win.triggerSlash !== 'function') failures.push('missingTriggerSlash');
  return failures;
}
```

Run the conditional model checks only after opening the corresponding surface.

## 3. Script and Application Topology

The audited page loads browser libraries first:

```text
Tailwind CDN
Vue 3 global production build
marked
DOMPurify 3.0.6
```

It then loads local application scripts in this order:

```text
assets/js/built-in-content.js
assets/js/core-utils.js
assets/js/data-services.js
assets/js/runtime-services.js
assets/js/ui-components.js
assets/js/app.js
```

The application is a Vue root mounted on `#app`. The live root proxy exposes state used by theme diagnostics, including:

```text
currentView
currentCharacter
currentCharacterIndex
chatHistory
displayedChatMessages
settings
isGenerating
showChatModelSelector
showModelSelector
modelSelectionTarget
chatModelSlots
modelMode
reasoningEffortSlider
reasoningEffortLabel
```

Treat these as an audited 1.8.3 diagnostic contract, not as a universal public API. Read them; do not replace host methods or mutate them during ordinary theme operation.

## 4. Card Import and Maintenance Fields

RP-Hub 1.8.3 chooses `source.data` as the character object when it exists; otherwise it uses the source object itself.

Regex scripts are resolved in this exact priority order:

```text
character.extensions.regex_scripts
source.extensions.regex_scripts
character.regex_scripts
source.regex_scripts
[]
```

UI templates are resolved in this exact priority order:

```text
character.uiTemplates
character.ui_templates
source.uiTemplates
source.ui_templates
character.extensions.ui_templates
character.extensions.rp_hub_ui_templates
source.extensions.ui_templates
source.extensions.rp_hub_ui_templates
[]
```

The importer also resolves the character book from `character.character_book` and then `source.character_book`. Its `entries` may be an array or object.

For a maintained card, use canonical files outside the generated JSON. When a project intentionally mirrors regex arrays, require exact deep equality:

```js
assert.deepStrictEqual(
  card.data.regex_scripts,
  card.data.extensions.regex_scripts
);
```

Do the same for duplicated UI-template fields. A matching count is not parity. Require the same order, values, enabled state, flags, metadata, patterns, and replacement strings.

### Recommended maintenance surfaces

Keep at least these independently editable:

```text
theme token/config source
parent controller source
parent CSS source
host annotation source
opening/owner replacement source
variable UI source
regex manifest
deterministic sync/build script
static assertions
real-browser acceptance runner
```

The card JSON and PNG are generated outputs, not the only editable source.

## 5. Three-Document Topology

### Parent document

The parent owns:

- `.app-sidebar` and `.app-main`;
- `.chat-view-root` and chat background layers;
- message rows and native Thinking;
- `.input-area-mobile` and `.input-island`;
- the 1.8.3 model popup and settings/model modals;
- description, editor, memory, tool, world-book, and manager surfaces;
- full-screen modal overlays.

Only a same-origin script that reaches this document can add the root theme attribute, parent style, host annotations, toolbar slot, or global tool.

### Message executable HTML iframe

A rich HTML replacement can become `iframe.executable-html-frame` inside `.html-card-container.ui-template-frame-container`. It is appropriate for:

- opening UI;
- rich status panels;
- a stable owner loader;
- card-local controls;
- buttons delegated to the parent.

Its own CSS cannot style the parent.

### Variable UI iframe

Variable UI is generated from a UI template and variable state. It may be another executable frame and may add one more nesting level between its script and the real host.

It needs:

- local responsive CSS;
- local detail/modal sizing;
- the same parent-controller `claim/release` protocol;
- clean release on close or rerender.

Do not assume an opening iframe selector exists in the variable iframe.

### Diagnosis map

| Symptom | Inspect first |
|---|---|
| Sidebar, chat model UI, Thinking, manager | parent |
| Opening panel narrow or clipped | opening iframe |
| Variable detail text tiny | variable iframe inner panel |
| Background disappears after variable UI | parent owner and transparent chain |
| Button animates but no response | iframe bridge and parent pipeline |
| Streamed prose recreates frames | message renderer and runtime placement |

## 6. Executable HTML and Iframe Contract

The exact sandbox string is:

```text
allow-scripts allow-forms allow-popups allow-popups-to-escape-sandbox allow-modals allow-same-origin allow-downloads allow-pointer-lock allow-presentation allow-top-navigation-by-user-activation
```

Both `allow-scripts` and `allow-same-origin` are present. This enables the audited same-origin parent walk. If either is missing at runtime, stop; do not weaken the host sandbox.

The host-created iframe has:

```text
class includes executable-html-frame
width 100% through host classes
height auto initially
overflow hidden
height transition 0.2s ease-out
scrolling=no
srcdoc built by the host
```

The host injects a viewport meta tag, a reset style, a jQuery script, the button shim, and height management into `srcdoc`.

### Height behavior

The injected script:

- measures non-fixed direct body children and document scroll height;
- adds 4px;
- updates through `requestAnimationFrame`;
- runs on load, after 200ms, after 1000ms, resize, click, DOMContentLoaded, and `ResizeObserver`;
- falls back to a one-second interval when `ResizeObserver` is unavailable.

Therefore keep child height content-driven. Avoid:

- square fixed-height shells for non-square content;
- child/parent resize feedback loops;
- fixed-position content as the only height contributor;
- replacing parent style or root attributes on every child resize;
- large hidden bottom spacers.

Test both `iframeHeight + tolerance >= contentHeight` and a maximum allowed bottom gap.

### Sanitized message attributes

The audited message renderer explicitly adds `data-slash` to its DOMPurify attribute allowlist. Do not assume unrelated custom data attributes survive message sanitization; owner diagnostics should be created by executable code after the iframe loads when necessary.

## 7. Parent Button Chain

Inside executable HTML, the injected function is equivalent to:

```js
window.triggerSlash = function (text) {
  if (window.parent && window.parent.triggerSlash) {
    window.parent.triggerSlash(text);
  }
};
```

The iframe click shim finds the closest `[data-slash]`, prevents the local default, reads the attribute, and forwards only a non-empty command.

The parent `window.triggerSlash(text)`:

1. returns for empty text;
2. refuses a new action while `isGenerating` is true;
3. creates a user message with `role:'user'`, `content:text`, `isSelf:true`, `isTriggered:true`, `shouldAnimate:true`, and `skipReveal:true`;
4. appends it reactively to `chatHistory`;
5. waits for the next tick;
6. calls `generateResponse(startTime)`.

Proof requires the complete chain through a local completion/SSE fixture. A click animation or new user row alone is incomplete.

## 8. Current Character and Message Identity

### Current character

The root proxy exposes an unwrapped `currentCharacter` computed from `currentCharacterIndex` and `characters`.

Derive the controller identity in this order:

```text
uuid -> id -> _id -> name
```

Prefix the key type, for example `uuid:demo-card-id`. Re-read the live key during refresh. Destroy the old runtime immediately when it changes, even if an old iframe remains connected.

Do not infer the active character from a visible heading or avatar alt text.

### Message identity

RP-Hub renders chat rows with:

```html
data-role="<message role>"
data-chat-index="<index in chatHistory>"
```

For a deterministic target:

1. Put a unique neutral marker in the intended local-fixture response.
2. Read live `chatHistory` from the root proxy.
3. Find the exact assistant item containing the marker.
4. Record its array index.
5. Select `[data-role="assistant"][data-chat-index="<index>"]`.
6. Find the intended content root within that row.

Never target the page-wide first or last assistant row.

## 9. Audited Semantic Surfaces

These are audited 1.8.3 host facts:

```text
#app
.app-sidebar
.app-main
.chat-view-root
.management-view
.input-area-mobile
.input-island
.desc-panel-overlay
.desc-panel
.desc-close-btn
.editor-modal-header
.modal-close-button
.native-thinking-wrapper
.native-thinking-card
.native-thinking-header
.native-thinking-body
.html-card-container
.ui-template-frame-container
.executable-html-frame
.ui-template-message-block
[data-role][data-chat-index]
```

Use semantic classes before utility classes. Utility classes such as `.bg-white`, `.text-gray-500`, `.group`, `.fixed`, or `.rounded-xl` are not unique host APIs.

The redesigned model surfaces intentionally need runtime annotation because the audited markup does not provide unique semantic classes. Use the exact algorithm in [RP-Hub 1.8.3 Model Selector](rphub-183-model-selector.md).

## 10. Parent Styling and Annotation Ownership

Scope every parent CSS rule under one root attribute:

```css
html[data-rphub-demo-theme="demo-theme"] .native-thinking-card {
  background: var(--demo-panel);
}
```

Forbidden patterns include:

```css
.bg-white { /* global override */ }
button { /* global override */ }
body * { /* global override */ }
```

### Annotation rules

When the controller adds semantic data attributes to host nodes:

1. Verify the complete structural signature before marking.
2. Mark idempotently; an unchanged refresh must produce zero attribute churn.
3. Record the namespace in a companion attribute or controller-owned set.
4. Never adopt a marker owned by another namespace.
5. Remove only owned markers during destroy.
6. Treat zero, duplicate, or ambiguous required targets as a blocking diagnostic.

The annotation pass may run after a bounded `MutationObserver` schedules refresh because popups and modals are conditional Vue nodes. Do not scan and rewrite every utility-class element.

## 11. Background and Responsive Behavior

### Transparent chain

Character backgrounds sit behind multiple layout layers. Preserve transparency only on layout wrappers and give actual reading surfaces deliberate backgrounds.

Inspect:

```text
body/app background
.app-main
.chat-view-root
chat scroll layer
message row
message content surface
iframe document body
variable UI inner panel
```

Do not make all layers transparent and do not make all layers opaque. A white page after variable UI opens is usually an ownership, duplicate-runtime, or transparent-chain bug, not evidence that the world book is too large.

### Audited chat input geometry

The input area is a bottom absolute wrapper, and `.input-island` is a centered floating panel with a host maximum width around 30rem. An injected `40x40` tool slot must join the real toolbar without intersecting the model toggle or send/stop control.

### Viewports

Validate exact desktop `1280x900` and mobile `390x844`. Do not infer mobile behavior from a resized component screenshot.

## 12. Source-First Synchronization

Use this sequence:

1. Read canonical maintenance source and current card values.
2. Patch controller/CSS/UI/regex sources.
3. Parse JavaScript, JSON, HTML, CSS, and regex metadata.
4. Run check or dry-run sync.
5. Synchronize deterministically.
6. Re-read the card from disk.
7. Deep-compare mirrored arrays and templates.
8. Search for old namespace, global key, style ID, runtime version, and replacement fragments.
9. Confirm one active controller and one active tool runtime.

If a compatibility regex must remain but render nothing, keep it disabled and no-op rather than leaving a second hidden runtime.

## 13. JSON and PNG Parity

For each candidate:

1. Parse final JSON.
2. Build PNG with the intended builder.
3. Read PNG text chunks.
4. Locate `chara`.
5. Base64-decode it.
6. Compare it with final JSON using the project's canonical encoding rule.
7. Import JSON and PNG independently into clean sessions.

For a PNG-only failure inspect payload parity, normalized duplicate fields, character identity, owner count, style/controller count, background preservation, timers, observers, and iframe churn before blaming image size.

## 14. Network and Credential Boundary

Parent-theme and model-selector visual tests do not require a real API. Use neutral local model IDs and a local `/models` plus `/chat/completions` fixture or route interception.

Never persist:

- API keys;
- Authorization or Cookie values;
- a user's model list;
- real request/response bodies;
- private service errors;
- screenshots of populated API settings.

After testing, scan maintained text and inspect screenshots. Report a suspected credential path and classification without printing the full value.

## 15. When Source Inspection Becomes Mandatory

Inspect source only when at least one of these is true:

- target version is not 1.8.3;
- key file fingerprint differs;
- runtime signature contradicts this contract;
- same-origin parent traversal fails;
- model popup or modal structure/count differs;
- `data-slash` does not survive or the parent chain differs;
- current-character or message identity paths are absent;
- browser behavior cannot be explained by card/runtime code.

For a drifted build, copy it into a new version/build directory, audit it, create a new reference, and retain this 1.8.3 profile unchanged for reproducibility.

## 16. Contract Checklist

- [ ] Exact 1.8.3 build proven by key hashes or runtime signature.
- [ ] Parent, message iframe, and variable iframe distinguished.
- [ ] `allow-scripts` and `allow-same-origin` present at runtime.
- [ ] Current character derived from live root proxy.
- [ ] Stream evidence mapped through `chatHistory` and `data-chat-index`.
- [ ] Semantic host selectors used where available.
- [ ] 1.8.3 model surfaces annotated only after structural validation.
- [ ] Every parent rule is root- and namespace-scoped.
- [ ] Owner/controller/tool lifecycle is character-bound and reversible.
- [ ] Regex and UI mirrors are deeply equal.
- [ ] Exactly one active controller and tool runtime remain.
- [ ] PNG `chara` payload equals final JSON.
- [ ] Local fixtures replace real API calls.
- [ ] No credential, private model list, or raw response persists.
- [ ] Any contract drift stops production and creates a new profile.
