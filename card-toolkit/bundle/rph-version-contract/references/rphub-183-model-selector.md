# RP-Hub 1.8.3 Model Selector

Use this reference for the redesigned RP-Hub 1.8.3 chat-model UI. It gives the state contract, deterministic runtime annotation, parent-theme CSS pattern, blocker integration, responsive geometry, and acceptance gates needed to work without reopening host source.

## Contents

1. What changed from 1.8.1
2. State contract
3. Chat quick-popup DOM contract
4. Settings entry and full-modal contract
5. Deterministic annotation algorithm
6. Parent-theme CSS recipe
7. Preserve host behavior
8. Global-tool blocking integration
9. Desktop and mobile geometry
10. Functional and visual acceptance
11. Blocking issue keys
12. Drift and failure tree
13. Completion checklist

## 1. What Changed From 1.8.1

RP-Hub 1.8.1 exposed three static mode buttons named quality, balanced, and fast in the chat popup.

RP-Hub 1.8.3 exposes three configurable **slots** instead:

```text
slot 1 -> mode quality  -> settings.qualityModel
slot 2 -> mode balanced -> settings.balancedModel
slot 3 -> mode fast     -> settings.fastModel
```

The chat popup also contains:

- a reasoning-effort range;
- a temperature range;
- a header and shortcut subtitle;
- explicit disabled empty slots;
- an icon-only round toggle.

The settings page now opens a full `quickModels` modal where each of the three slots can be assigned or cleared.

Never retain old selectors that search for quality/balanced/fast button text. Do not style both systems in one theme.

## 2. State Contract

### Chat slot array

The live root proxy exposes `chatModelSlots` in fixed order:

```js
[
  { mode: 'quality', model: settings.qualityModel },
  { mode: 'balanced', model: settings.balancedModel },
  { mode: 'fast', model: settings.fastModel }
]
```

The active visual state is:

```text
modelMode === slot.mode AND slot.model is non-empty
```

An empty slot:

- displays `未配置`;
- has a native `disabled` attribute;
- must not change model state when clicked.

An effective slot click:

```text
currentModelMode = slot.mode
settings.model = slot.model
```

The quick popup remains open after a valid slot click. Do not add CSS or controller logic that closes it.

### Reasoning effort

The range is `min=0`, `max=5`, `step=1`. Its index mapping is exact:

| Index | Stored value | Visible label |
|---:|---|---|
| 0 | `none` | 关闭 |
| 1 | `low` | 低 |
| 2 | `medium` | 中 |
| 3 | `high` | 高 |
| 4 | `xhigh` | 超高 |
| 5 | empty string | 默认 |

The default stored value is an empty string and therefore appears at index 5, not index 0.

### Temperature

The range is `min=0`, `max=1`, `step=0.01`. The visible value uses two decimal places. The default is `1.0`.

### Quick-model modal writeback

The full modal owns:

```text
activeSlot: 0..2
draftSlotModels: ['', '', '']
```

When it opens for `quickModels`:

1. `activeSlot` resets to 0.
2. The draft array is copied from the three settings slots.
3. Clicking a model toggles that model in the active draft slot.
4. Every click immediately emits all three draft values.
5. The parent writes all three slot settings.

After writeback:

- preserve the current slot if it still has a model;
- otherwise choose the first configured slot in quality/balanced/fast order;
- if all slots are empty, preserve the previous `settings.model` value.

These are behavior assertions, not styling suggestions.

## 3. Chat Quick-Popup DOM Contract

### Toggle

The toggle is found from the semantic input island:

```css
.input-island button[title="切换模型"]
```

Require exactly one. Its audited host geometry is `32x32`; it contains one `16x16` current-color SVG and has no visible text label.

The toggle's direct parent is the positioning wrapper. The conditional popup is another direct element child of that wrapper.

### Popup geometry

The popup outer node is:

```text
position absolute
bottom: 100%
right: 0
mobile width: min(22rem, calc(100vw - 1rem))
desktop width: min(24rem, calc(100vw - 2rem))
bottom margin: 0.75rem mobile / 1rem desktop
z-index: 50
origin: bottom right
```

Its direct panel contains, in order:

1. header row: `聊天模型` and `快捷切换`;
2. three vertically stacked slot buttons;
3. a divided controls block containing reasoning and temperature.

The panel stops click propagation. Clicking inside must not close it. Clicking the chat message container closes it.

### Slot DOM

Each slot button:

- has `type="button"`;
- contains a leading label `槽位 1`, `槽位 2`, or `槽位 3`;
- contains a trailing monospace model name, or `未配置`;
- truncates long model text and preserves the full value in `title` when configured;
- has a native disabled state for an empty model.

Do not infer slot identity from model text. Slot index is structural and fixed.

### Range DOM

Reasoning is uniquely identified inside the popup by:

```css
input[type="range"][aria-label="推理强度"][min="0"][max="5"][step="1"]
```

Temperature is uniquely identified inside the same popup by:

```css
input[type="range"][min="0"][max="1"][step="0.01"]
```

Do not use `.compact-range` alone because settings, memory, and world-book pages use it too.

## 4. Settings Entry and Full-Modal Contract

### Settings entry

The active settings view is a `.management-view`. Its model configuration grid contains a label whose normalized text is exactly `聊天模型`.

The same group contains the clickable entry with visible text matching:

```text
已配置 N / 3 个槽位
```

where `N` is 0 through 3.

The settings page also exposes:

```text
temperature range: min=0 max=1 step=0.01
reasoning range: aria-label=推理强度 min=0 max=5 step=1
```

Locate these ranges inside their exact labeled groups, not globally.

### Modal shell

The reusable host modal shell renders:

```html
<div class="fixed inset-0 flex items-center justify-center ...">
  <div class="...panel classes...">...</div>
</div>
```

For `quickModels`, the model modal has:

```text
overlay: fixed full viewport, z-index 50, dark backdrop, 1rem padding
panel: full width, max-width 42rem, height/max-height 90vh
panel background: white
heading: 聊天模型
slot band: three columns
search placeholder: 检索模型...
tag band: wrapping chips, independently scrollable up to 160px
model list: flexible vertical scroll area, minimum height 300px
```

The panel children are:

1. header with heading and close button;
2. three-column draft-slot band;
3. search and tag controls;
4. model list/empty state.

For non-quick model targets, the same modal uses heading `选择模型` and omits the draft-slot band. A full parent theme should mark and style the common modal while applying slot rules only to `quickModels`.

### Draft slots

The three quick-modal slot buttons are always present. Their active state is the slot currently receiving model clicks, not necessarily the chat's active generation model.

This distinction is mandatory:

```text
chat popup active slot = current generation mode
full modal active slot = draft edit target
```

Do not style them from one shared state variable.

## 5. Deterministic Annotation Algorithm

The model UI has no stable semantic classes of its own. Add namespaced data markers only after verifying the exact structure.

Use this implementation pattern in the parent controller. Adapt `namespace` and integrate diagnostics with the project's logger; do not change the structural assertions.

```js
const RPH183_MODEL_ATTRS = Object.freeze({
  owner: 'data-rphub183-marker-owner',
  state: 'data-rphub183-model-state',
  target: 'data-rphub183-model-target',
  toggle: 'data-rphub183-chat-model-toggle',
  popup: 'data-rphub183-chat-model-popup',
  popupPanel: 'data-rphub183-chat-model-popup-panel',
  popupHeader: 'data-rphub183-chat-model-popup-header',
  slot: 'data-rphub183-chat-model-slot',
  reasoning: 'data-rphub183-chat-reasoning-range',
  temperature: 'data-rphub183-chat-temperature-range',
  settingsEntry: 'data-rphub183-settings-model-entry',
  settingsReasoning: 'data-rphub183-settings-reasoning-range',
  settingsTemperature: 'data-rphub183-settings-temperature-range',
  modal: 'data-rphub183-model-modal',
  modalPanel: 'data-rphub183-model-modal-panel',
  modalHeader: 'data-rphub183-model-modal-header',
  modalClose: 'data-rphub183-model-modal-close',
  modalSlotBand: 'data-rphub183-model-modal-slot-band',
  modalSlot: 'data-rphub183-model-modal-slot',
  modalControls: 'data-rphub183-model-modal-controls',
  modalSearch: 'data-rphub183-model-modal-search',
  modalTags: 'data-rphub183-model-modal-tags',
  modalList: 'data-rphub183-model-modal-list',
  modalRow: 'data-rphub183-model-modal-row'
});

const RPH183_OWNED_MARKERS = Object.freeze(
  Object.values(RPH183_MODEL_ATTRS).filter(name =>
    name !== RPH183_MODEL_ATTRS.owner &&
    name !== RPH183_MODEL_ATTRS.state &&
    name !== RPH183_MODEL_ATTRS.target
  )
);

function normalizedText(node) {
  return String(node?.textContent || '').replace(/\s+/g, ' ').trim();
}

function setAttrIfChanged(node, name, value) {
  const next = String(value);
  if (node.getAttribute(name) !== next) node.setAttribute(name, next);
}

function markOwned(node, marker, namespace) {
  if (!node) throw new Error(`cannot mark missing node: ${marker}`);
  const owner = node.getAttribute(RPH183_MODEL_ATTRS.owner);
  if (owner && owner !== namespace) {
    throw new Error(`model marker collision: ${marker}`);
  }
  if (node.hasAttribute(marker) && owner !== namespace) {
    throw new Error(`unowned model marker collision: ${marker}`);
  }
  setAttrIfChanged(node, RPH183_MODEL_ATTRS.owner, namespace);
  setAttrIfChanged(node, marker, namespace);
  return node;
}

function isRange(input, min, max, step) {
  return input?.matches?.('input[type="range"]') &&
    input.getAttribute('min') === min &&
    input.getAttribute('max') === max &&
    input.getAttribute('step') === step;
}

function isReasoningRange(input) {
  return isRange(input, '0', '5', '1') &&
    input.getAttribute('aria-label') === '推理强度';
}

function isTemperatureRange(input) {
  return isRange(input, '0', '1', '0.01');
}

function directPanelFor(outer, descendant) {
  let node = descendant;
  while (node?.parentElement && node.parentElement !== outer) {
    node = node.parentElement;
  }
  return node?.parentElement === outer ? node : null;
}

function getRootProxy(doc) {
  return doc.getElementById('app')?.__vue_app__?._instance?.proxy || null;
}

function annotateRphub183ModelUi(doc, namespace) {
  const report = {
    failures: [],
    toggleCount: 0,
    popupCount: 0,
    popupSlotCount: 0,
    settingsEntryCount: 0,
    modalCount: 0,
    modalSlotCount: 0
  };

  const proxy = getRootProxy(doc);
  if (!proxy) {
    report.failures.push('missingVueProxy');
    return report;
  }

  try {
    const toggles = [...doc.querySelectorAll(
      '.input-island button[title="切换模型"]'
    )];
    report.toggleCount = toggles.length;
    if (toggles.length !== 1) {
      report.failures.push('chatModelToggleCount');
    } else {
      const toggle = markOwned(
        toggles[0],
        RPH183_MODEL_ATTRS.toggle,
        namespace
      );
      const wrapper = toggle.parentElement;
      const popupCandidates = [...(wrapper?.children || [])].filter(node => {
        if (node === toggle) return false;
        const inputs = [...node.querySelectorAll('input[type="range"]')];
        return inputs.filter(isReasoningRange).length === 1 &&
          inputs.filter(isTemperatureRange).length === 1;
      });

      report.popupCount = popupCandidates.length;
      if (popupCandidates.length > 1) {
        report.failures.push('chatModelPopupAmbiguous');
      }
      if (proxy.showChatModelSelector && popupCandidates.length !== 1) {
        report.failures.push('chatModelPopupMissingWhileOpen');
      }

      if (popupCandidates.length === 1) {
        const popup = markOwned(
          popupCandidates[0],
          RPH183_MODEL_ATTRS.popup,
          namespace
        );
        const reasoning = [...popup.querySelectorAll('input[type="range"]')]
          .find(isReasoningRange);
        const temperature = [...popup.querySelectorAll('input[type="range"]')]
          .find(isTemperatureRange);
        const panel = directPanelFor(popup, reasoning);
        if (!panel || !panel.contains(temperature)) {
          report.failures.push('chatModelPopupPanelStructure');
        } else {
          markOwned(panel, RPH183_MODEL_ATTRS.popupPanel, namespace);
          markOwned(panel.firstElementChild, RPH183_MODEL_ATTRS.popupHeader, namespace);
          markOwned(reasoning, RPH183_MODEL_ATTRS.reasoning, namespace);
          markOwned(temperature, RPH183_MODEL_ATTRS.temperature, namespace);

          const slots = [...panel.querySelectorAll('button[type="button"]')];
          report.popupSlotCount = slots.length;
          const liveSlots = Array.isArray(proxy.chatModelSlots)
            ? proxy.chatModelSlots
            : [];
          if (slots.length !== 3 || liveSlots.length !== 3) {
            report.failures.push('chatModelSlotCount');
          } else {
            slots.forEach((button, index) => {
              const live = liveSlots[index];
              const expectedDisabled = !live?.model;
              if (button.disabled !== expectedDisabled) {
                report.failures.push(`chatModelSlotDisabledMismatch:${index}`);
              }
              markOwned(button, RPH183_MODEL_ATTRS.slot, namespace);
              const state = expectedDisabled
                ? 'disabled'
                : proxy.modelMode === live.mode
                  ? 'active'
                  : 'idle';
              setAttrIfChanged(button, RPH183_MODEL_ATTRS.state, state);
            });
          }
        }
      }
    }

    if (proxy.currentView === 'settings') {
      const views = [...doc.querySelectorAll('.management-view')]
        .filter(node => doc.defaultView?.getComputedStyle(node).display !== 'none');
      const settingsView = views.find(view =>
        [...view.querySelectorAll('label')].some(label =>
          normalizedText(label) === '聊天模型'
        )
      );
      if (!settingsView) {
        report.failures.push('settingsViewModelGroupMissing');
      } else {
        const modelLabels = [...settingsView.querySelectorAll('label')]
          .filter(label => normalizedText(label) === '聊天模型');
        const candidates = modelLabels.flatMap(label => {
          const group = label.parentElement;
          return [...(group?.children || [])].filter(node =>
            node !== label && /已配置\s+[0-3]\s*\/\s*3\s*个槽位/.test(normalizedText(node))
          );
        });
        report.settingsEntryCount = candidates.length;
        if (candidates.length !== 1) {
          report.failures.push('settingsModelEntryCount');
        } else {
          markOwned(candidates[0], RPH183_MODEL_ATTRS.settingsEntry, namespace);
        }

        const labeledGroups = [...settingsView.querySelectorAll('label')];
        const findGroupRange = (labelText, predicate) => {
          const label = labeledGroups.find(item => normalizedText(item) === labelText);
          const group = label?.parentElement;
          return [...(group?.querySelectorAll('input[type="range"]') || [])]
            .find(predicate) || null;
        };
        const settingsReasoning = findGroupRange('推理强度', isReasoningRange);
        const settingsTemperature = findGroupRange('温度', isTemperatureRange);
        if (!settingsReasoning) report.failures.push('settingsReasoningRangeMissing');
        else markOwned(
          settingsReasoning,
          RPH183_MODEL_ATTRS.settingsReasoning,
          namespace
        );
        if (!settingsTemperature) report.failures.push('settingsTemperatureRangeMissing');
        else markOwned(
          settingsTemperature,
          RPH183_MODEL_ATTRS.settingsTemperature,
          namespace
        );
      }
    }

    const modalOverlays = [...doc.querySelectorAll(
      'div.fixed.inset-0.flex.items-center.justify-center'
    )].filter(overlay => {
      const panel = overlay.firstElementChild;
      const heading = panel?.querySelector('h3');
      const search = panel?.querySelector(
        'input[placeholder="检索模型..."],input[placeholder="已锁定：embedding"]'
      );
      return search && ['聊天模型', '选择模型'].includes(normalizedText(heading));
    });

    report.modalCount = modalOverlays.length;
    if (modalOverlays.length > 1) report.failures.push('modelModalAmbiguous');
    if (proxy.showModelSelector && modalOverlays.length !== 1) {
      report.failures.push('modelModalMissingWhileOpen');
    }

    if (modalOverlays.length === 1) {
      const overlay = markOwned(
        modalOverlays[0],
        RPH183_MODEL_ATTRS.modal,
        namespace
      );
      const panel = markOwned(
        overlay.firstElementChild,
        RPH183_MODEL_ATTRS.modalPanel,
        namespace
      );
      const target = String(proxy.modelSelectionTarget || 'unknown');
      setAttrIfChanged(overlay, RPH183_MODEL_ATTRS.target, target);
      setAttrIfChanged(panel, RPH183_MODEL_ATTRS.target, target);

      const heading = panel.querySelector('h3');
      const header = heading?.parentElement;
      markOwned(header, RPH183_MODEL_ATTRS.modalHeader, namespace);
      const close = header?.querySelector('button');
      markOwned(close, RPH183_MODEL_ATTRS.modalClose, namespace);

      const search = panel.querySelector(
        'input[placeholder="检索模型..."],input[placeholder="已锁定：embedding"]'
      );
      markOwned(search, RPH183_MODEL_ATTRS.modalSearch, namespace);
      const controls = search.parentElement;
      markOwned(controls, RPH183_MODEL_ATTRS.modalControls, namespace);
      if (search.nextElementSibling) {
        markOwned(search.nextElementSibling, RPH183_MODEL_ATTRS.modalTags, namespace);
      }
      const list = controls.nextElementSibling;
      markOwned(list, RPH183_MODEL_ATTRS.modalList, namespace);
      [...list.querySelectorAll('button')]
        .filter(button => button.querySelector('span.font-mono'))
        .forEach(button => {
          markOwned(button, RPH183_MODEL_ATTRS.modalRow, namespace);
          setAttrIfChanged(
            button,
            RPH183_MODEL_ATTRS.state,
            button.querySelector('span.text-primary-600') ? 'selected' : 'idle'
          );
        });

      if (target === 'quickModels') {
        const slotBands = [...panel.children].filter(node => {
          const buttons = [...node.querySelectorAll(':scope > button')];
          return buttons.length === 3 && buttons.every((button, index) =>
            normalizedText(button).startsWith(`槽位 ${index + 1}`)
          );
        });
        if (slotBands.length !== 1) {
          report.failures.push('modelModalSlotBandCount');
        } else {
          const band = markOwned(
            slotBands[0],
            RPH183_MODEL_ATTRS.modalSlotBand,
            namespace
          );
          const slots = [...band.querySelectorAll(':scope > button')];
          report.modalSlotCount = slots.length;
          slots.forEach(button => {
            markOwned(button, RPH183_MODEL_ATTRS.modalSlot, namespace);
            const active = button.classList.contains('border-primary-300') &&
              button.classList.contains('bg-primary-50');
            setAttrIfChanged(
              button,
              RPH183_MODEL_ATTRS.state,
              active ? 'active' : 'idle'
            );
          });
        }
      }
    }
  } catch (error) {
    report.failures.push(`annotationException:${error.message}`);
  }

  return report;
}

function clearRphub183ModelUiMarks(doc, namespace) {
  doc.querySelectorAll(`[${RPH183_MODEL_ATTRS.owner}]`).forEach(node => {
    if (node.getAttribute(RPH183_MODEL_ATTRS.owner) !== namespace) return;
    RPH183_OWNED_MARKERS.forEach(marker => node.removeAttribute(marker));
    node.removeAttribute(RPH183_MODEL_ATTRS.state);
    node.removeAttribute(RPH183_MODEL_ATTRS.target);
    node.removeAttribute(RPH183_MODEL_ATTRS.owner);
  });
}
```

### Integration rules

- Call annotation from the controller's bounded refresh after verifying character ownership.
- Schedule refresh through one retained `MutationObserver` and one `requestAnimationFrame` gate.
- Set attributes only when values change; the observer must settle after one follow-up refresh.
- Treat “missing while open” as blocking only after Vue's next tick and transition settle.
- Keep a diagnostic copy of the last report.
- On controller destroy, call the clear function before deleting the controller global.
- Never mark another namespace's nodes.

## 6. Parent-Theme CSS Recipe

Use theme tokens and root scope. This sample is deliberately complete enough to adapt; replace only the token values and namespace, not the state coverage.

```css
/* ⚠️ 下面是"主题变量该怎么组织"的骨架示范，**色值不是推荐配色**——
   它只是为了让 demo 能跑起来；实际做卡片主题请从该卡自己的视觉基调取色。 */
html[data-rphub-demo-theme="demo-theme"] {
  /* ★变量【名】是要学的（token 分层），变量【值】不是推荐配色——请填该卡自己的色 */
  --demo-panel: <该卡面板底色>;
  --demo-panel-soft: <面板次色>;
  --demo-text: <正文色>;
  --demo-muted: <次要文字色>;
  --demo-border: <描边色>;
  --demo-accent: <强调色>;
  --demo-accent-soft: <强调色浅版>;
  --demo-disabled-bg: <禁用底>;
  --demo-disabled-text: <禁用字>;
  --demo-focus: <聚焦环>;
  --demo-danger: <危险色>;
  --demo-shadow: <阴影>;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-toggle="demo-theme"] {
  width: 32px;
  height: 32px;
  flex: 0 0 32px;
  color: var(--demo-text) !important;
  background: var(--demo-panel) !important;
  border: 1px solid var(--demo-border) !important;
  box-shadow: var(--demo-shadow-sm) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-toggle="demo-theme"]:hover {
  color: var(--demo-accent) !important;
  background: var(--demo-accent-soft) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-toggle="demo-theme"]:focus-visible,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-slot="demo-theme"]:focus-visible,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-slot="demo-theme"]:focus-visible,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-row="demo-theme"]:focus-visible {
  outline: 3px solid var(--demo-focus) !important;
  outline-offset: 2px !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-popup="demo-theme"] {
  width: min(24rem, calc(100vw - 1rem)) !important;
  max-width: calc(100vw - 1rem) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-popup-panel="demo-theme"] {
  color: var(--demo-text) !important;
  background: var(--demo-panel) !important;
  border: 1px solid var(--demo-border) !important;
  box-shadow: var(--demo-shadow) !important;
  backdrop-filter: none !important;
  max-height: min(32rem, calc(100dvh - 8rem));
  overflow-y: auto !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-popup-header="demo-theme"] span:first-child {
  color: var(--demo-text) !important;
  font-size: 14px !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-popup-header="demo-theme"] span:last-child {
  color: var(--demo-muted) !important;
  font-size: 13px !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-slot="demo-theme"] {
  min-height: 44px;
  opacity: 1 !important;
  color: var(--demo-muted) !important;
  background: var(--demo-panel) !important;
  border: 1px solid var(--demo-border) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-slot="demo-theme"] > span {
  font-size: 13px !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-slot="demo-theme"]
  > span:last-child {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-slot="demo-theme"][data-rphub183-model-state="active"] {
  color: var(--demo-accent) !important;
  background: var(--demo-accent-soft) !important;
  border-color: var(--demo-accent) !important;
  box-shadow: 0 0 0 1px var(--demo-accent) inset !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-slot="demo-theme"][data-rphub183-model-state="idle"]:hover {
  color: var(--demo-text) !important;
  background: var(--demo-panel-soft) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-model-slot="demo-theme"][data-rphub183-model-state="disabled"] {
  opacity: 1 !important;
  color: var(--demo-disabled-text) !important;
  background: var(--demo-disabled-bg) !important;
  border-style: dashed !important;
  cursor: not-allowed !important;
  box-shadow: none !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-reasoning-range="demo-theme"],
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-temperature-range="demo-theme"],
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-settings-reasoning-range="demo-theme"],
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-settings-temperature-range="demo-theme"] {
  width: 100%;
  height: 6px !important;
  appearance: none;
  accent-color: var(--demo-accent) !important;
  background: var(--demo-border) !important;
  border-radius: 999px;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-reasoning-range="demo-theme"]::-webkit-slider-thumb,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-temperature-range="demo-theme"]::-webkit-slider-thumb,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-settings-reasoning-range="demo-theme"]::-webkit-slider-thumb,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-settings-temperature-range="demo-theme"]::-webkit-slider-thumb {
  width: 16px;
  height: 16px;
  appearance: none;
  background: var(--demo-accent) !important;
  border: 2px solid var(--demo-panel) !important;
  border-radius: 999px;
  box-shadow: 0 0 0 1px var(--demo-accent);
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-reasoning-range="demo-theme"]::-moz-range-thumb,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-temperature-range="demo-theme"]::-moz-range-thumb,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-settings-reasoning-range="demo-theme"]::-moz-range-thumb,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-settings-temperature-range="demo-theme"]::-moz-range-thumb {
  width: 16px;
  height: 16px;
  background: var(--demo-accent) !important;
  border: 2px solid var(--demo-panel) !important;
  border-radius: 999px;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-reasoning-range="demo-theme"]:focus-visible,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-chat-temperature-range="demo-theme"]:focus-visible,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-settings-reasoning-range="demo-theme"]:focus-visible,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-settings-temperature-range="demo-theme"]:focus-visible {
  outline: 3px solid var(--demo-focus) !important;
  outline-offset: 4px !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-settings-model-entry="demo-theme"] > div:last-child {
  color: var(--demo-text) !important;
  background: var(--demo-panel-soft) !important;
  border-color: var(--demo-border) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal="demo-theme"] {
  padding: 16px !important;
  background: var(--demo-scrim) !important;
  backdrop-filter: none !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-panel="demo-theme"] {
  width: min(42rem, calc(100vw - 2rem)) !important;
  height: min(90dvh, 50rem) !important;
  max-height: calc(100dvh - 2rem) !important;
  color: var(--demo-text) !important;
  background: var(--demo-panel) !important;
  border: 1px solid var(--demo-border) !important;
  box-shadow: var(--demo-shadow) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-header="demo-theme"] {
  color: var(--demo-text) !important;
  background: var(--demo-panel) !important;
  border-color: var(--demo-border) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-close="demo-theme"] {
  width: 40px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--demo-text) !important;
  border-radius: 6px;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-slot="demo-theme"] {
  min-width: 0;
  min-height: 56px;
  opacity: 1 !important;
  color: var(--demo-muted) !important;
  background: var(--demo-panel) !important;
  border-color: var(--demo-border) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-slot="demo-theme"][data-rphub183-model-state="active"] {
  color: var(--demo-accent) !important;
  background: var(--demo-accent-soft) !important;
  border-color: var(--demo-accent) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-search="demo-theme"] {
  color: var(--demo-text) !important;
  background: var(--demo-panel-soft) !important;
  border-color: var(--demo-border) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-search="demo-theme"]::placeholder {
  color: var(--demo-muted) !important;
  opacity: 1;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-tags="demo-theme"] button {
  color: var(--demo-muted) !important;
  background: var(--demo-panel) !important;
  border-color: var(--demo-border) !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-row="demo-theme"] {
  min-height: 44px;
  color: var(--demo-text) !important;
  background: var(--demo-panel) !important;
  border: 1px solid transparent !important;
}

html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-row="demo-theme"]:hover,
html[data-rphub-demo-theme="demo-theme"]
  [data-rphub183-model-modal-row="demo-theme"][data-rphub183-model-state="selected"] {
  color: var(--demo-accent) !important;
  background: var(--demo-accent-soft) !important;
  border-color: var(--demo-accent) !important;
}

@media (max-width: 767px) {
  html[data-rphub-demo-theme="demo-theme"]
    [data-rphub183-chat-model-popup="demo-theme"] {
    width: min(22rem, calc(100vw - 1rem)) !important;
  }

  html[data-rphub-demo-theme="demo-theme"]
    [data-rphub183-model-modal="demo-theme"] {
    padding: 8px !important;
  }

  html[data-rphub-demo-theme="demo-theme"]
    [data-rphub183-model-modal-panel="demo-theme"] {
    width: calc(100vw - 1rem) !important;
    height: calc(100dvh - 1rem) !important;
    max-height: calc(100dvh - 1rem) !important;
  }

  html[data-rphub-demo-theme="demo-theme"]
    [data-rphub183-model-modal-slot-band="demo-theme"] {
    grid-template-columns: repeat(3, minmax(0, 1fr)) !important;
    gap: 6px !important;
    padding-inline: 10px !important;
  }

  html[data-rphub-demo-theme="demo-theme"]
    [data-rphub183-model-modal-slot="demo-theme"] {
    padding: 8px !important;
  }

  html[data-rphub-demo-theme="demo-theme"]
    [data-rphub183-model-modal-slot="demo-theme"] span:last-child {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}
```

## 7. Preserve Host Behavior

Parent theming may change presentation, never model semantics.

Do not:

- synthesize clicks from the controller;
- write `settings.model` during annotation;
- remove the native `disabled` attribute;
- close the quick popup after slot selection;
- convert ranges into decorative divs;
- suppress keyboard events;
- replace the full modal's draft array;
- add a second model list;
- persist model IDs in theme source or reports.

The annotation pass is read-only except for namespaced data markers.

## 8. Global-Tool Blocking Integration

Treat these as blockers for a docked card tool:

```text
[data-rphub183-chat-model-popup="<namespace>"] exists
[data-rphub183-model-modal="<namespace>"] exists
settings provider dropdown is visible
any other audited host modal/backdrop is visible
```

While blocked:

- hide the launcher;
- remove or disable its `40x40` reserved slot so no gap remains;
- keep the host popup/modal unobstructed;
- retain controller ownership and theme styles.

After the blocker disappears:

- re-evaluate generation and ownership state;
- redock only when `.input-island` is visible;
- prove the launcher does not intersect the model toggle or send/stop control.

Do not close a host model surface merely to restore the tool.

## 9. Desktop and Mobile Geometry

### Desktop `1280x900`

Quick popup:

```text
width <= 384px
right edge <= viewport right edge
bottom edge stays above the input toggle
panel content scrolls internally if height is constrained
three slot rows remain at least 44px high
long model IDs truncate without widening the popup
```

Full modal:

```text
panel width <= 672px
panel height <= 90vh
three draft slots remain one row
header and close remain visible
model list owns remaining vertical scroll
```

### Mobile `390x844`

Quick popup:

```text
left >= 0 within tolerance
right <= 390 within tolerance
width <= 374px
no horizontal page overflow
both range thumbs remain usable
popup does not cover the toggle itself
```

Full modal:

```text
8px outer inset on each side
three equal minmax(0,1fr) slots
slot model names truncate
close button remains visible
search and tags stay inside panel
model list scrolls vertically
body does not scroll horizontally
```

Do not scale the modal down. Keep text at readable fixed sizes and allow truncation/scrolling where intended.

## 10. Functional and Visual Acceptance

Use neutral local model IDs such as:

```text
demo-slot-alpha
demo-slot-beta-with-a-long-name
demo-slot-gamma
```

Never use or screenshot a private model list.

### Quick popup sequence

For each card format and viewport:

1. Configure two slots and leave one empty.
2. Open the popup through the icon toggle.
3. Wait for Vue transition settle and run annotation.
4. Assert one toggle, one popup, one panel, three slots, two ranges, and zero annotation failures.
5. Assert the empty slot is native-disabled, visibly disabled, and does not change `settings.model`.
6. Click each configured slot and verify the matching `modelMode` and `settings.model`.
7. Verify the popup remains open after slot clicks.
8. Click inside the popup and verify it remains open.
9. Click the chat container and verify it closes.
10. Reopen it and drive reasoning through all six indices; verify every stored value and label.
11. Drive temperature to 0, a middle value, and 1; verify two-decimal display and proxy value.
12. Use keyboard focus and arrow keys on both ranges.
13. Measure base, hover, focus, active, idle, and disabled states.
14. Confirm the docked global tool and slot are absent while the popup is open and restored afterward.

### Settings and full modal sequence

1. Open settings and find the annotated “configured N / 3” entry.
2. Verify its panel, label, icon, border, and focus state are readable.
3. Verify settings reasoning and temperature ranges use the same theme treatment.
4. Open the chat-model modal and assert `modelSelectionTarget === 'quickModels'`.
5. Assert one overlay, panel, header, close, slot band, three slots, search, tag band, and list.
6. Switch the draft target between all three slots; exactly one modal slot is active.
7. Select a model row, verify only the active draft slot changes, and verify immediate parent writeback.
8. Click the same model again and verify that slot clears.
9. Clear the currently active generation slot while another slot remains; verify fallback to the first configured slot.
10. Clear all slots; verify the previous `settings.model` is preserved.
11. Reconfigure all three and verify the chat popup reflects the result.
12. Test search, tag chips, selected check, empty/loading state, and close button.
13. Confirm the global tool and reserved slot remain absent for the full modal.

### Computed-style evidence

Collect for each inspected state:

```text
foreground color
effective background color and alpha
border color
opacity
outline/focus ring
SVG currentColor/stroke
range track color
range thumb color and dimensions
bounding rectangle
scrollWidth/clientWidth
disabled property
data-rphub183-model-state
```

Require normal text contrast near 4.5:1 and icons/borders/range boundaries at least 3:1. A disabled state may be quieter but must remain readable and clearly unavailable.

### Screenshot set

At minimum retain:

```text
json-desktop-chat-model-popup.png
json-desktop-chat-model-popup-disabled.png
json-desktop-quick-model-modal.png
json-mobile-chat-model-popup.png
json-mobile-quick-model-modal.png
png-desktop-chat-model-popup.png
png-desktop-quick-model-modal.png
png-mobile-chat-model-popup.png
png-mobile-quick-model-modal.png
```

Pair screenshots with numeric and state assertions; screenshots alone do not prove slot behavior.

## 11. Blocking Issue Keys

Add these exact booleans to the acceptance report and require every value to be `false`:

```text
chatModelToggleLowContrast
chatQuickModelPopupMissing
chatQuickModelPopupTransparent
chatQuickModelPopupOverflow
chatQuickModelSlotCountWrong
chatQuickModelSlotLowContrast
chatQuickModelActiveStateAmbiguous
chatQuickModelDisabledStateAmbiguous
chatQuickModelDisabledSlotInteractive
chatQuickModelLongNameOverflow
chatReasoningSliderLowContrast
chatReasoningSliderMappingWrong
chatTemperatureSliderLowContrast
chatTemperatureSliderMappingWrong
chatSettingsModelEntryLowContrast
chatSettingsModelRangeLowContrast
modelSelectorQuickSlotsUnreadable
modelSelectorQuickSlotStateAmbiguous
modelSelectorSearchUnreadable
modelSelectorTagsUnreadable
modelSelectorRowsUnreadable
modelSelectorCloseLowContrast
modelSelectorModalTransparent
modelSelectorModalOverflow
modelSelectorWritebackBroken
modelSelectorFallbackBroken
modelSelectorAnnotationsAmbiguous
globalToolVisibleOverChatModelPopup
globalToolVisibleOverModelSelectorModal
```

Do not collapse these into one generic `chatModelSelectorLowContrast` flag. Separate keys identify which surface and state regressed.

## 12. Drift and Failure Tree

### Toggle missing

Check in order:

1. Current view is chat.
2. `.input-island` exists and is visible.
3. Target host is exact 1.8.3.
4. `button[title="切换模型"]` count.
5. Whether a parent theme removed or replaced the host button.

Do not fall back to “the last round button in the toolbar.”

### Popup open in Vue state but annotation cannot find it

Wait one Vue tick and transition frame, then check:

```text
toggle direct parent
exact reasoning range
exact temperature range
one direct popup candidate
one direct panel ancestor
three type=button slot controls
```

If the settled structure differs, classify host drift.

### All three slots look active

Cause: state CSS used a broad parent selector or inherited accent color.

Repair: use the same-element marker plus `data-rphub183-model-state="active"`; require exactly one active configured chat slot.

### Disabled slot is invisible

Cause: host `opacity-45` combined with a transparent theme panel.

Repair: set opacity to 1 under the exact disabled marker, then communicate disabled state with readable muted text, a distinct solid background, dashed/bounded border, and native disabled semantics.

### Reasoning shows “关闭” for the default empty value

Cause: a theme/test assumed empty means slider index 0.

Repair: use the exact mapping; empty string is index 5 and label `默认`.

### Quick modal slot and chat slot disagree visually

Cause: one shared “active slot” marker was used.

Repair: chat state comes from `proxy.modelMode`; modal state comes from the active draft-slot classes in the audited child component.

### Popup or modal is still transparent

Inspect outside to inside:

```text
popup/modal outer
panel
header
slot band
control band
list
row/control
text/icon
```

Do not patch `.bg-white` globally. Confirm annotations exist and CSS namespace/value matches.

### Tool launcher covers model UI

Cause: blocker detection knows only full-screen modals or only generation state.

Repair: use both popup and modal annotation existence as explicit blockers and remove the toolbar slot while blocked.

### Annotation causes continuous mutations

Cause: attributes are rewritten every refresh or state is toggled from stale data.

Repair: use `setAttrIfChanged`, one animation-frame scheduler, live proxy state, and zero post-settle mutation assertions.

## 13. Completion Checklist

- [ ] No 1.8.1 static-mode selector remains in the active 1.8.3 theme.
- [ ] Toggle, popup, panel, three chat slots, and two ranges annotate without failure.
- [ ] Settings entry and both settings ranges annotate when settings is open.
- [ ] Full model modal common surfaces annotate for all targets.
- [ ] `quickModels` modal has exactly three separately marked draft slots.
- [ ] Chat active state, modal edit-target state, and disabled state are not conflated.
- [ ] Reasoning index 0..5 mapping is exact.
- [ ] Temperature range and two-decimal display are exact.
- [ ] Empty slots remain native-disabled and readable.
- [ ] Popup stays open for internal and slot clicks, and closes from chat click.
- [ ] Modal writeback, fallback, and all-empty preservation pass.
- [ ] Popup/modal panels are solid enough over the character background.
- [ ] Toggle, close, ranges, slots, tags, rows, and focus states meet contrast gates.
- [ ] Desktop and mobile geometry pass with long model IDs.
- [ ] Global tool and slot are absent over both model blockers and restore afterward.
- [ ] All 29 model-specific blocking issue keys are false.
- [ ] Owned annotations produce zero settled churn and disappear on controller destroy.
- [ ] JSON/PNG x desktop/mobile evidence exists without private model names or credentials.
