# Lifecycle and Runtime

Use this reference when implementing a parent controller, character binding, multi-owner support, observers, a docked global tool, blocking-state detection, or complete unload behavior.

## Contents

1. Runtime invariants
2. Namespace configuration
3. Host discovery
4. Character binding
5. Controller negotiation
6. Owner lifecycle
7. Idempotent host mutations
8. Observer and heartbeat discipline
9. Complete destruction
10. Global-tool state machine
11. Docking and responsive overlay
12. Lifecycle test matrix
13. Common failure patterns

## 1. Runtime Invariants

Maintain these invariants at all times:

```text
one namespace + one current character -> at most one controller
one controller -> at most one owned style element
one controller -> zero or more connected owners
one global tool -> same character key as controller
owner count zero -> no controller, style, root attributes, slot, overlay, listeners, observers, or timers
character key changes -> old runtime unloads even if old owners remain connected
```

Treat every violation as a correctness bug, not a cosmetic issue.

## 2. Namespace Configuration

Store runtime identity in a small config object. Use a fresh namespace per produced theme.

```js
const CONFIG = {
  protocol: 'rphub-parent-theme-v1',
  hostProfile: 'rphub-1.8.3',
  namespace: 'demo-theme',
  version: '1.0.0',
  globalKey: '__RPHUB_DEMO_THEME__',
  toolGlobalKey: '__RPHUB_DEMO_TOOL__',
  styleId: 'rphub-demo-theme-style',
  rootThemeAttribute: 'data-rphub-demo-theme',
  rootOwnerAttribute: 'data-rphub-demo-owner',
  heartbeatMs: 250,
  maxParentHops: 5
};
```

Keep these values mutually consistent in the controller, CSS, host annotation pass, owner HTML, tool runtime, sync assertions, and tests. Search for old values before delivery. Never let one controller claim owners from two host profiles.

Do not reuse a generic global such as `window.themeController`; it can collide with another card.

## 3. Host Discovery

Run the owner loader only inside an executable same-origin iframe. Start from its window and walk toward parent windows with a hard hop limit.

At each level:

1. Catch cross-origin access failures.
2. Require a document, body, and document element.
3. Look for host evidence such as `#app` with a Vue application, `.app-sidebar`, or `.app-main`.
4. Stop on the first document that satisfies the audited host signature.

Pseudocode:

```js
function locateHost(startWindow, maxHops) {
  let cursor = startWindow;
  for (let hop = 0; hop < maxHops; hop += 1) {
    try {
      if (cursor.parent && cursor.parent !== cursor) cursor = cursor.parent;
      const doc = cursor.document;
      if (!doc?.body) continue;
      const app = doc.getElementById('app');
      const hasVue = Boolean(app?.__vue_app__);
      if (hasVue || doc.querySelector('.app-sidebar,.app-main')) return cursor;
    } catch {
      break;
    }
  }
  return null;
}
```

Do not use an unbounded `while (window.parent)` loop. Do not assume the immediate parent is the host; variable UI can add another iframe level. For RP-Hub 1.8.3, apply the exact conditional runtime signature in `rphub-183-contract.md` after locating the candidate host.

## 4. Character Binding

Read the host Vue proxy defensively. A practical audited path is derived from the `#app` Vue application container and root component proxy. Wrap it in `try/catch`; an absent proxy means the runtime is not ready.

Build a stable character key:

```js
function characterKey(character) {
  if (!character || typeof character !== 'object') return '';
  if (character.uuid != null && String(character.uuid)) return `uuid:${character.uuid}`;
  if (character.id != null && String(character.id)) return `id:${character.id}`;
  if (character._id != null && String(character._id)) return `_id:${character._id}`;
  if (character.name != null && String(character.name)) return `name:${character.name}`;
  return '';
}
```

At bootstrap:

1. Read the current key.
2. Stop if it is empty.
3. Mark the owner frame with namespace and character attributes for diagnostics.
4. Store the key as an immutable controller identity.

At refresh, compare the live key with the stored key. Destroy on mismatch.

## 5. Controller Negotiation

Before creating a controller, inspect `hostWindow[CONFIG.globalKey]`.

### Matching controller

Reuse it only when all of these match:

```text
protocol
namespace
version
characterKey
required methods
```

Then call `claim(owner, characterKey)`, bind the owner's local release lifecycle, and refresh.

### Stale controller from the same protocol

If it exposes a valid `destroy` method, destroy it before installing the new version. Verify that its destroy logic removes only objects it owns.

### Unknown object or protocol

Do not delete an unknown global. Stop and log the collision. A theme must not destroy another integration merely because the key was poorly chosen.

## 6. Owner Lifecycle

Represent owners as connected iframe elements. An array is sufficient at small scale; a `Set` is also acceptable when serialization is not needed.

### `isConnected(frame)`

Require:

- a non-null element;
- `frame.isConnected !== false`;
- a valid owner document;
- a connected owner document root.

Catch DOM access errors and return false.

### `prune()`

Remove disconnected owners and return the remaining count. Call it before every decision based on owner count.

### `claim(frame, key)`

Return false when:

- the controller is stopped;
- the supplied key differs;
- the live host character differs;
- the frame is not usable.

Add a frame only once, prune, and return true.

### `release(frame)`

Remove exactly that frame and any disconnected frames. Destroy the controller when no owners remain.

### Per-owner release binding

Inside each owner window:

1. Register one-shot `pagehide` and `unload` handlers.
2. Start a small heartbeat.
3. On each heartbeat, release when the owner frame is disconnected or controller stopped.
4. Otherwise call controller refresh.
5. Clear the local timer before releasing.
6. Guard against a double release.

This local binding matters because the parent controller cannot rely on a single parent mutation event to observe every nested iframe lifecycle.

## 7. Idempotent Host Mutations

### Style element

`ensureStyle()` must:

1. Find the exact namespace-specific style ID.
2. Fail if that ID belongs to a non-style element.
3. Create the style once if absent.
4. Set namespace and character diagnostics.
5. Replace text only when CSS actually differs.
6. Set root theme and owner attributes only when values differ.

Do not remove and re-add the style during ordinary refresh. A stable run should show zero style-node churn and zero root-attribute churn after bootstrap.

### Optional signature or host nodes

Create each injected host node once. Mark it with namespace and character. On refresh, update text or position only when necessary.

If a node with the intended ID has the wrong tag or namespace, stop instead of taking it over silently.

### Version-specific host annotations

RP-Hub 1.8.3 model surfaces are conditionally rendered and lack stable semantic classes. Run the exact `annotateRphub183ModelUi` pass from `rphub-183-model-selector.md` during bounded refresh. Retain its last diagnostic report and require zero settled failures.

Annotations follow the same ownership rules as injected nodes:

- write only after the complete structural signature matches;
- set attributes only when values change;
- never take over another namespace's marker;
- remove all owned markers during complete destruction;
- treat wrong counts or ambiguous structures as host drift, not as a reason to add broad fallback selectors.

### CSS scope

Every host CSS rule must begin with the root theme selector. Example:

```css
html[data-rphub-demo-theme="demo-theme"] .native-thinking-card {
  background: var(--demo-panel);
}
```

This makes full unload possible by removing one root attribute and one style element.

## 8. Observer and Heartbeat Discipline

Use observers to schedule refresh, not to perform large synchronous rewrites.

Recommended pattern:

```js
const observer = new MutationObserver(() => {
  if (!stopped) hostWindow.requestAnimationFrame(refresh);
});

observer.observe(hostDocument.body, {
  childList: true,
  subtree: true
});
```

Use `ResizeObserver` only for surfaces whose geometry changes the runtime decision, such as the input island or overlay layout. Observe the smallest stable target.

Use a heartbeat to catch:

- owner disconnection missed by mutation timing;
- character switches;
- input-island replacement;
- a stale tool block state.

Do not create a new observer or interval during each refresh. Track every handle in controller/tool state and disconnect or clear it during destruction.

### Refresh responsibilities

Keep refresh bounded:

```text
prune owners
verify current character
ensure style/root state
ensure optional signature
annotate selected host-profile surfaces
refresh tool state
return
```

Do not scan the entire document repeatedly for every utility class.

## 9. Complete Destruction

Make `destroy(removeStyle = true)` idempotent. Set `stopped=true` before doing cleanup.

Only clean host state when the installed global still points to this controller. Then:

1. Disconnect parent observers and resize observers.
2. Clear parent timers.
3. Destroy the same-character tool runtime.
4. Remove injected signatures and host nodes marked with this namespace.
5. Remove injected classes and namespaced data annotations from host nodes.
6. Remove the style only when its namespace marker matches.
7. Remove root attributes only when the root theme value matches.
8. Delete the global only when it still points to this controller.
9. Empty the owner collection.

The tool's destroy path must additionally remove:

- overlay and backdrop;
- launcher button;
- reserved toolbar slot or spacer;
- document/window event listeners;
- Mutation/Resize observers;
- intervals, timeouts, and animation-frame handles;
- body scroll locks or temporary classes;
- its global key.

After destruction, verify absence from the DOM and global object. A hidden leftover is still a leak.

## 10. Global-Tool State Machine

Model tool visibility explicitly. Do not scatter independent `display:none` assignments.

Suggested state inputs:

```js
const state = {
  characterOwned: true,
  ownerCount: 1,
  inputVisible: true,
  generating: false,
  hostBlocked: false,
  selfOpen: false
};
```

Derived state:

```js
const mayDock =
  state.characterOwned &&
  state.ownerCount > 0 &&
  state.inputVisible &&
  !state.generating &&
  !state.hostBlocked &&
  !state.selfOpen;
```

Apply a single transition:

```text
mayDock=true  -> create/retain slot, dock launcher, show launcher
mayDock=false -> hide launcher and remove/disable slot reservation
selfOpen=true -> keep overlay, hide launcher and slot
```

Expose diagnostic state through namespaced data attributes or a read-only `getState()` method. This makes browser assertions deterministic.

### Host generation state

Read the live host state or stable DOM semantics. In the audited 1.8.3 profile, as in the 1.8.1 legacy profile, `triggerSlash` refuses new commands while `isGenerating` is true. Align the tool with that behavior: hide it while generating and restore it after completion.

### Blocking surfaces

Inspect actual host structures rather than z-index alone. Typical blockers include:

- automatic-image confirmation;
- regeneration confirmation;
- character detail and editor surfaces;
- memory/tool settings;
- API provider selector;
- RP-Hub 1.8.3 chat quick-model popup;
- RP-Hub 1.8.3 full model-selector modal;
- Teleport/listbox overlay;
- any modal with a visible backdrop;
- the tool's own overlay.

When a blocker appears, hide the launcher and remove its slot so the input toolbar does not retain a blank gap.

## 11. Docking and Responsive Overlay

### Real toolbar slot

Reserve a stable `40x40` slot in the actual input toolbar. Match neighboring control geometry:

```css
width: 40px;
height: 40px;
flex: 0 0 40px;
```

Keep the launcher inside or precisely anchored to that slot. Do not overlay it with arbitrary fixed coordinates that can cover send/stop controls.

Assert that the launcher rectangle does not intersect adjacent controls.

### Desktop overlay

Use viewport-aware width such as:

```css
width: min(960px, calc(100vw - 64px));
max-height: min(760px, calc(100vh - 64px));
```

Use two columns when the content supports comparison or parallel tools. Keep header/footer stable and put scrolling in the body.

### Mobile overlay

At the mobile breakpoint:

- reduce outer insets;
- switch to one column;
- preserve at least 44px touch targets where possible;
- use internal vertical scrolling;
- prevent body horizontal overflow;
- keep close/back controls visible;
- avoid desktop-only fixed heights.

Do not scale the entire desktop overlay down with `transform: scale()`; that makes text and hit targets unusable.

## 12. Lifecycle Test Matrix

Run these in a real RP-Hub document or a faithful local fixture that exposes the same Vue/DOM contract.

| Case | Expected result |
|---|---|
| First regular owner | controller 1, style 1, owner 1 |
| Second regular owner | controller 1, style 1, owner 2 |
| Duplicate claim | owner remains 2 |
| Remove one owner | theme remains, owner 1 |
| Add variable owner | same controller, owner increments |
| Close variable UI | only variable owner releases |
| Switch character with old owner connected | old controller/style/tool fully removed |
| Switch back and recreate owner | clean new controller starts |
| Remove last owner | controller/style${HOME}/tool all absent |
| Repeated DOM mutation | style/root mutation count remains 0 after bootstrap |
| Open blocker | launcher hidden, slot absent, overlay unaffected if appropriate |
| Close blocker | launcher visible and redocked |
| Open 1.8.3 chat model popup | launcher hidden, slot absent, popup unobstructed |
| Close 1.8.3 chat model popup | launcher visible and redocked |
| Open 1.8.3 model modal | launcher hidden, slot absent, modal unobstructed |
| Close 1.8.3 model modal | launcher visible and redocked |
| Start generation round 1 | launcher and slot absent |
| End generation round 1 | launcher visible/docked/slot present |
| Start generation round 2 | launcher and slot absent again |
| End generation round 2 | launcher restored again |

## 13. Common Failure Patterns

### Theme disappears when variable UI closes

Cause: variable owner directly calls global destroy instead of releasing itself.

Repair: route every owner through `claim/release`; destroy only after prune returns zero.

### Theme remains after switching cards

Cause: lifecycle checks only DOM connectivity.

Repair: compare the live current-character key on every refresh/heartbeat and destroy on mismatch.

### Background becomes blank and the page slows down

Cause candidates:

```text
two controllers competing
style replaced on every mutation
observer or interval multiplied
layout-only chat layer made opaque
tool runtime attached to every message
PNG payload normalized into duplicate active fields
```

Measure controller count, style count, owner count, observer/timer creation, iframe churn, and computed backgrounds before changing content.

### Tool launcher disappears in the second round

If generation is active, disappearance is expected. Check the final state:

```text
visible=true
docked=true
slotPresent=true
blocked=false
selfOpen=false
```

Repair only when it fails to return after generation ends.

### Tool covers a modal

Cause: visibility is driven only by z-index or generation state.

Repair: detect host blockers and remove both launcher and slot during the blocked state.

### Multiple themes appear mixed

Cause: namespace, style ID, global key, or runtime version from an old implementation still exists.

Repair: search card fields and sources, single-source the runtime, disable/no-op compatibility renderers, sync both mirrors, and rerun lifecycle tests.

### Model popup opens but no nodes are annotated

Cause candidates:

```text
annotation ran before Vue transition settled
controller searched the owner iframe instead of the parent document
old 1.8.1 static-mode assumptions remain
claimed 1.8.3 build has drifted
another namespace owns the same markers
```

Repair: re-run after the next tick and one transition frame, inspect the structured annotation report, and stop on a settled count mismatch. Do not fall back to `.bg-white`, `.group`, or last-button selectors.
