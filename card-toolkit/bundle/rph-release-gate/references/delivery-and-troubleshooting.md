# Delivery and Troubleshooting

Use this reference when repairing visual symptoms, planning desktop/mobile acceptance, capturing evidence, scanning for credentials, freezing a baseline, or preparing the final JSON/PNG delivery.

## Contents

1. Reproduction before repair
2. Four-way acceptance matrix
3. Symptom-to-layer map
4. Detailed repair guidance
5. Contrast and stable-state checks
6. Responsive dimensions
7. Screenshot and computed-style evidence
8. Errors, requests, and credential scans
9. Baseline and final delivery
10. Windows and PowerShell pitfalls
11. Recommended blocking issue matrix
12. Final release gate
13. Work-log template
14. Stop conditions

## 1. Reproduction Before Repair

Do not start by appending CSS. Capture a baseline for the exact target.

For each reported symptom:

1. Verify the selected host profile, then import the unchanged JSON in a clean matching session. The default profile is exact RP-Hub 1.8.3.
2. Reproduce at `1280x900`.
3. Reproduce at `390x844`.
4. Repeat the same two sessions with the PNG.
5. Capture a full-host screenshot containing the problem.
6. Capture a component screenshot.
7. Record computed style, rectangle, relevant parent rectangles, runtime owner state, generation state, and request state.
8. Map the symptom to the parent document, message iframe, or variable UI iframe.
9. Trace the generated card fragment back to its maintenance source.

If a symptom cannot be reproduced, do not call it fixed. Record the exact import path, viewport, card format, and state that was tried.

## 2. Four-Way Acceptance Matrix

Run four independent sessions:

| Session | Card | Viewport | Required |
|---|---|---|---|
| A | JSON | `1280x900` | yes |
| B | JSON | `390x844` | yes |
| C | PNG | `1280x900` | yes |
| D | PNG | `390x844` | yes |

Do not resize one session and count it as both desktop and mobile. Import the artifact independently so initialization, normalization, background loading, and owner bootstrap all run under the intended viewport.

### Per-session sequence

1. Start the verified host profile. For exact RP-Hub 1.8.3, a matching key-file fingerprint or runtime signature is sufficient; do not reread source.
2. Install local completion/SSE routing before any generation.
3. Import the card.
4. Select it as current character.
5. Wait for the opening UI, background, and parent controller to settle.
6. Record controller/style/owner/tool state.
7. Exercise the opening action button.
8. Open the variable UI and verify owner increment.
9. Open every distinct detail type.
10. Exercise one variable/detail narrative action.
11. Close the variable UI and verify only its owner releases.
12. Exercise host details, editors, all three 1.8.3 model surfaces, memory/tools, Thinking, manager, and add controls.
13. Run two streamed generations.
14. Switch to another character or remove the final owner and verify complete unload.
15. Capture final state, errors, requests, and screenshots.

## 3. Symptom-to-Layer Map

| Symptom | Likely layer | First measurement | Common wrong fix |
|---|---|---|---|
| PNG + variable UI makes background white and page slow | parent ownership/transparent chain/duplicate runtime | controller, owner, style, iframe, timer counts | remove variable UI or shorten world-book text |
| Two visual themes appear mixed | card/source parity and runtime identity | namespace/global/style/version occurrences | change only a visible version label |
| Opening UI too narrow, short, or clipped | opening iframe inner CSS and height observer | shell/content/frame rectangles | enlarge only outer iframe |
| Variable UI desktop remains phone-sized | variable iframe inner layout | inner panel and detail rectangles | set parent iframe width only |
| Variable detail text is tiny | detail/modal inside variable iframe | detail font and width by type | test only one detail type |
| Assistant avatar/name remains visible | parent assistant row scope | role, chat index, avatar/name selectors | hide shared avatar wrapper globally |
| Native Thinking looks unthemed or tiny | parent native Thinking DOM | card/body/code/pre styles | style a custom message iframe only |
| Send/stop/world-book controls are faint | parent control states | icon, background, border, pseudo-elements | inspect only text color |
| Character name has a white rectangular glow | parent name and ancestors | box-shadow/filter/text-shadow | remove all shadows globally |
| Timestamp is far below or above body | message replacement spacing | margins and adjacent breaks/nodes | hide every `br` in chat |
| 1.8.3 chat model popup is transparent or low contrast | parent quick-popup nodes without semantic host classes | annotation report, panel/slot/range states | style `.bg-white` or old quality/balanced/fast buttons |
| Full quick-model modal is unreadable | parent modal shell and `quickModels` child structure | overlay/panel/three draft slots/search/tags/rows | style only the settings entry |
| Character detail/editor is translucent | parent panel/header/body/control | each load-bearing layer | style only the outer backdrop |
| Memory/tool/editor text is unreadable | parent host panels and state colors | title, status, chevron, body, cards | add one broad `.bg-white` rule |
| Character manager names are dark/low contrast | parent manager card text | all cards and states | test current card only |
| Add control is indistinct | parent desktop and mobile entry points | label/SVG/background/border states | test desktop text only |
| Docked tool covers controls or modal | tool docking/block state | rectangles, slot, blockers | increase z-index |
| Tool desktop layout looks like mobile | tool overlay responsive layout | width, columns, scroll body | center a fixed 480px panel |
| Tool disappears during second generation | possibly correct generation block | during and post-generation state | force it visible while generating |
| Streamed body flashes below content | runtime placement/message remount | identity, blank, iframe, height metrics | add longer transitions |

## 4. Detailed Repair Guidance

### 4.1 Background white or severe slowdown

Collect this state before changing CSS:

```text
current character key
controller protocol/namespace/version/key
owner count
style count
root theme attribute
tool runtime count
executable iframe count
style text mutation count
root attribute mutation count
observer/timer creation count
computed backgrounds through chat layers
```

Expected owner flow while variable UI opens and closes:

```text
stable owner only = 1
stable + variable owner = 2
rerender = still 2
close variable UI = 1
remove final stable owner = 0
```

Repair duplicate runtime first. Then restore the transparent chain only on layout layers. Keep message bubbles and long-text panels readable.

### 4.2 Competing old and new themes

Search source and generated card for:

```text
old and new namespace
old and new global key
old and new style ID
old and new root attribute
old and new runtime version
duplicate owner loader
duplicate tool runtime
duplicate localStorage key
```

Require one active source. If a historical regex index must remain for compatibility, disable it and make the replacement no-op. Synchronize both card mirrors and verify the generated card again.

### 4.3 Opening UI sizing

Inspect three rectangles:

```text
outer iframe
first child/root inside iframe
main content panel
```

On desktop, give the main panel a useful responsive max width and enough vertical space for the complete opening. On mobile, use the viewport width, one column, content-driven height, and no nested scrolling unless the content is genuinely modal.

Reject:

- fixed square aspect ratio for long prose;
- a low fixed height with clipped overflow;
- text below readable size to make it fit;
- a wide iframe containing a narrow fixed inner card;
- unnecessary inner scrollbars while the host iframe itself auto-resizes.

### 4.4 Variable UI and detail sizing

Repair the iframe's internal shell, grid, and every detail type. Desktop should make meaningful use of available width. Mobile should collapse to one column.

Measure separately:

- main variable panel;
- navigation/sidebar if present;
- NPC/person detail;
- item detail;
- route/ability detail;
- settings/editor detail;
- long text body;
- close/back controls.

Use a minimum readable body font, reasonable line height, and a viewport-constrained modal width. Do not shrink type to compensate for side gutters.

### 4.5 Assistant avatar and name hiding

Scope rules to assistant messages with role and chat index. Example shape:

```css
html[data-rphub-demo-theme="demo-theme"]
  [data-role="assistant"][data-chat-index]
  .assistant-avatar {
  display: none !important;
}
```

Use the actual descendant selectors from the selected host profile. Verify:

- assistant avatar hidden;
- assistant name hidden when required;
- user identity remains visible;
- manager/detail avatars remain visible;
- layout gap collapses cleanly;
- regenerated and streamed messages behave the same.

Do not hide a shared `.avatar`, `.flex-shrink-0`, or generic image class across the app.

### 4.6 Native Thinking

Inspect the real `.native-thinking-card` hierarchy while collapsed and expanded. Style:

- outer card;
- header and disclosure control;
- active/collapsed state;
- body background and text;
- inline code;
- `pre` and code blocks;
- scrollbar and borders.

Require body/code/pre computed font sizes of at least 13px. Verify long lines wrap or scroll without covering adjacent content.

### 4.7 Character-name glow

Inspect the exact text and each ancestor for:

```text
text-shadow
box-shadow
filter: drop-shadow(...)
backdrop-filter
background alpha
pseudo-element rectangles
focus ring
```

Remove or narrow only the rule that creates the rectangular glow. Preserve legitimate focus rings and panel shadows elsewhere.

### 4.8 Timestamp spacing

Measure the bottom of the timestamp and top of the first visible body line. Set an explicit acceptance threshold; `<=20px` is a useful default unless the design calls for tighter spacing.

Inspect:

- timestamp bottom margin;
- body top margin;
- empty paragraphs;
- leading/trailing `br` elements;
- whitespace-only nodes;
- replacement wrapper padding.

Repair the specific replacement and sibling structure. Do not globally hide line breaks.

### 4.9 Solid load-bearing host panels

For model selectors, character details, editors, memory, tools, and Teleport panels, style from outside to inside:

```text
backdrop
panel
header
body/scroll region
content card or row
button/control
icon and text
```

Every load-bearing text layer should be opaque or near-opaque enough that the character background cannot reduce readability. Avoid nested decorative cards; use a solid panel with clear internal sections.

### 4.10 RP-Hub 1.8.3 model surfaces

Read `rphub-183-model-selector.md` and run its exact annotation algorithm. Theme and test separately:

```text
chat input quick popup
settings “configured N / 3 slots” entry and two ranges
full model-selector modal, including quickModels draft slots
```

Require one toggle, three chat slots, one reasoning range, one temperature range, and distinct active/idle/disabled states while the quick popup is open. Require one modal overlay/panel, three draft slots, search, tags, model rows, selected state, empty state, and close control while `modelSelectionTarget === 'quickModels'`.

Do not use old 1.8.1 static-mode selectors, raw `.bg-white` overrides, model-name text as identity, or `.compact-range` without its exact attributes and structural scope.

### 4.11 Manager names and add controls

Test all visible cards, not just the active one. Include:

- base;
- hover;
- focus-visible;
- selected/current;
- disabled where applicable.

Test both desktop “Add” entry and mobile icon entry. Measure SVG/icon contrast separately from label contrast.

### 4.12 Docked tool blockers

The tool should be absent, with no blank toolbar slot, while a blocking surface is active. Test automatic-image prompt, regeneration prompt, details, editors, API provider selector, the annotated 1.8.3 chat model popup, the annotated full model modal, generation, and the tool's own overlay.

After each close, assert:

```text
visible=true
docked=true
slotPresent=true
blocked=false
```

Do not solve overlap by raising the tool above every modal.

### 4.13 Stream body flicker

Use the exact marker/index target. Measure element identity, blank samples, iframe churn, and height drops.

If ordinary streaming prose contains an executable iframe, move the global runtime to a stable owner. Keep the prose replacement display-only. Do not mask reconstruction with opacity or height transitions.

## 5. Contrast and Stable-State Checks

### 5.1 Measure the final state

Transitions can produce an intermediate low-contrast frame. Disable animation in the test or wait until computed transition duration has elapsed before measuring.

For each control state, collect:

```text
foreground color
background color and alpha
effective background behind transparency
border color
SVG fill/stroke/currentColor
pseudo-element content/color
opacity
filter
outline/focus ring
```

### 5.2 Thresholds

Use these practical minimums unless the project has stricter accessibility rules:

- normal text: 4.5:1;
- large text: 3:1;
- icons, borders, toggles, and state boundaries: 3:1;
- disabled state may be lower but must remain distinguishable and should not look enabled.

Compute contrast against the effective composited background. A semi-transparent panel over an image does not have one fixed background color; sample representative worst-case pixels or make the panel solid enough to avoid ambiguity.

### 5.3 State matrix

Test:

```text
base
hover
focus-visible
active/pressed
checked/on
unchecked/off
disabled
generating/stop
blocked
```

Do not declare a toggle fixed because only its on state is readable.

## 6. Responsive Dimensions

### Desktop `1280x900`

Check:

- opening panel uses available width without becoming an oversized wall of text;
- variable UI and details are not constrained to phone width;
- tool overlay is wide enough for two useful columns;
- input toolbar controls remain in one coherent row;
- fixed overlays fit within viewport height with internal scrolling;
- no component is hidden behind the input island.
- the chat model popup stays above the toggle and within 384px width;
- the full model modal stays within 672px width and owns its internal scroll.

### Mobile `390x844`

Check:

- no horizontal page overflow;
- main content width fits the viewport;
- detail overlays fit with safe insets;
- touch controls are usable;
- text does not shrink with viewport width;
- tool overlay becomes one column;
- headers and close controls remain visible while content scrolls;
- long unbroken text wraps.
- the chat model popup fits within 390px without horizontal overflow;
- the full model modal keeps 8px insets, three minmax draft slots, and a visible close control.

### Geometry assertions

Use numeric checks, for example:

```text
element.left >= -tolerance
element.right <= viewport.width + tolerance
contentWidth <= viewport.width + tolerance
iframeHeight + 3 >= contentHeight
iframeHeight - contentHeight <= allowedBottomGap
toolRect does not intersect send/stop rect
timestamp-to-body gap <= threshold
```

Document every chosen tolerance in the runner.

## 7. Screenshot and Computed-Style Evidence

### Required evidence

For each format/viewport session retain:

- full host viewport after import;
- opening component;
- variable UI main panel;
- each detail category or a montage with explicit labels;
- native Thinking expanded;
- chat model quick popup, settings entry/ranges, and full quick-model modal;
- detail/memory/tool surfaces;
- manager name and add control;
- docked tool desktop/mobile layout;
- one mid-stream viewport per round or a representative set with state proof;
- exact streamed message component.

### Naming

Use deterministic neutral names:

```text
json-desktop-opening.png
json-desktop-variable-detail-item.png
png-mobile-thinking-expanded.png
png-mobile-stream-round2-midpoint.png
```

### Screenshot target identity

Record beside each message screenshot:

```text
marker
chatHistory index
data-chat-index
message role
generation state before/after
chunk count at capture
bounding rectangle
```

### Temporary hiding

Only component screenshots may temporarily hide a contaminating fixed/composited host node. Save and restore the inline property value and CSS priority in `finally`. Full viewport evidence must remain truthful.

### Retry discipline

Retry only transient detached/not-stable/timeout errors, up to a fixed small count. Re-identify the target each attempt. If element identities actually change during streaming, fail the stability test.

## 8. Errors, Requests, and Credential Scans

### Browser error gate

Collect:

```text
pageerror events
console error events
request failures
HTTP 4xx/5xx responses
all non-static network origins
local fixture request count
unexpected model API request count
```

Classify every request failure. A failed font or CDN request may be a fixture/environment issue, but it still needs classification and should not be hidden.

### Core credential scan

Scan maintained text assets while excluding known binary files and, when appropriate, frozen third-party vendor trees. Look separately for:

- long key-shaped strings;
- named Bearer or Authorization values;
- Cookie header literals;
- `document.cookie` assignments;
- non-empty `apiKey`, `authorization`, or `cookie` fields;
- persisted model lists;
- persisted request/response bodies.

For a key-shape scan, a pattern such as this can flag candidates:

```text
sk-[A-Za-z0-9_-]{16,}
```

Treat a hit as a candidate, not automatic proof of a secret. Report the file path and classification without copying the full value into logs.

### Full-workspace classification

Third-party CSS or minified libraries may contain accidental key-like shapes. Classify them by context:

1. Is the hit in frozen vendor code?
2. Does it appear near Bearer, Authorization, API key labels, URL, request headers, or assignment?
3. Is it merely a CSS/utility identifier?
4. Does the core maintained-asset scan still return zero?

Do not edit frozen vendor code to erase a harmless shape.

### Screenshot review

Text scanning does not cover images. Inspect screenshots for:

- real model names;
- API settings;
- Authorization or Cookie values;
- server response text;
- DevTools headers;
- private character or conversation content not required by the evidence.

## 9. Baseline and Final Delivery

### New baseline only

Use a new baseline ID for every frozen candidate. A creator must refuse to overwrite an existing manifest.

Recommended flow:

1. Confirm the new manifest path and temporary path do not exist.
2. Build the candidate.
3. Run the full acceptance suite.
4. Create a temporary manifest containing asset paths, sizes, and SHA-256 values.
5. Re-read and validate the temporary manifest.
6. Atomically rename it to the final new path.
7. Run the creator a second time and verify that it refuses overwrite.
8. Independently recompute every listed asset and evidence hash.

Do not delete an old manifest to make the new run succeed.

### Baseline contents

Record at least:

```text
baseline ID
host version
theme version/build ID
source card hash
target JSON hash
target PNG hash
world-book object/array hash when protected
maintenance-source hashes
sync/build/test script hashes
four acceptance report hashes
evidence screenshot hashes or directories
known intentional drift
superseded baseline ID
```

### Final delivery directory

Create a new directory only after validation. Require:

- exactly one JSON;
- exactly one PNG;
- same basename;
- no subdirectories;
- JSON hash equals the validated target JSON;
- PNG hash equals the validated target PNG;
- PNG `chara` payload equals the delivered JSON.

Do not place reports, source files, logs, keys, or screenshots in the final-card directory.

## 10. Windows and PowerShell Pitfalls

### Fail immediately during multi-step writes

PowerShell errors can be non-terminating. For a multi-step artifact operation, begin with:

```powershell
$ErrorActionPreference = 'Stop'
```

Write all temporary files first, re-read and validate them, then rename. Never truncate the only source before all replacement pieces exist.

### `rg` exit codes

Interpret:

```text
0 = matches found
1 = no matches, command succeeded
>1 = command error
```

A credential scan expecting zero matches should accept exit 1 and reject exit greater than 1.

### Windows glob behavior

Do not pass a literal wildcard path and assume PowerShell or `rg` expands it:

```powershell
rg -n 'triggerSlash' 'vendor\RP-Hub-1.8.3\assets\js' -g '*.js'
```

### Literal function names

Use `rg -F 'destroy('` for a literal function string. An unescaped `(` in a regex pattern can produce an unclosed-group error.

### Preserve exit status during cleanup

Save a test process exit code before clearing temporary environment variables:

```powershell
node .\scripts\verify.mjs
$verifyExit = $LASTEXITCODE
Remove-Item Env:RPHUB_DEMO_FIXTURE -ErrorAction SilentlyContinue
exit $verifyExit
```

### Validate destructive targets

Before deleting a temporary directory, resolve and print its exact absolute path, verify that it is inside the intended test-output root, and avoid broad variables or globs. Prefer new unique output paths so cleanup is unnecessary.

## 11. Recommended Blocking Issue Matrix

Represent visual and behavioral gates as explicit booleans and require every value to be `false`. A reusable runner should cover at least these categories:

```text
backgroundOccludedByVariableUi
competingThemeVersions
themeLostAfterVariableUiRemoval
openingSquareLocked
openingHasTinyText
openingRequiresNestedScroll
openingDesktopUnderfilled
variableUiDesktopUnderfilled
variableUiHorizontalOverflow
variableDetailPopupUnreadable
currentCharacterNameHasBoxGlow
timestampTooFarFromBody
descriptionPanelTransparent
descriptionEditControlIndistinct
globalToolVisibleOverHostSurface
hostProfileDrifted
modelSelectorAnnotationsAmbiguous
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
globalToolVisibleOverChatModelPopup
globalToolVisibleOverModelSelectorModal
memorySettingsLowContrast
toolSettingsLowContrast
toolEditorTransparent
assistantAvatarStillVisible
assistantNameStillVisible
nativeThinkingNotThemeSpecific
nativeThinkingBodyCollapsed
nativeThinkingBodyTooSmall
sendIconLowContrast
stopIconLowContrast
worldbookOffTrackLowContrast
globalToolOverlapsInput
globalToolVisibleOverBlockingHostState
globalToolLauncherVisibleWhenOpen
globalToolDesktopLayoutUnderfilled
globalToolMobileLayoutOverflow
characterCardNamesLowContrast
characterAddButtonLowContrast
streamBodyContainerFlicker
globalToolTwoTurnLifecycleBroken
globalToolOwnerLifecycleBroken
worldbookEvidenceObscured
```

Add project-specific gates when new symptoms appear. Do not remove a gate merely because a fix made it inconvenient to test.

## 12. Final Release Gate

### Source and structure

- [ ] Uploaded source and previous delivery hashes recorded.
- [ ] Host version is exactly the audited version.
- [ ] Host key-file fingerprint or runtime signature matches the selected profile.
- [ ] Maintenance sources, not card blobs, contain the edits.
- [ ] JSON/HTML/JS/CSS parse successfully.
- [ ] Regex mirrors are deeply equal.
- [ ] UI-template mirrors are deeply equal.
- [ ] Protected world-book objects/text remain unchanged unless explicitly authorized.
- [ ] Exactly one active controller and one active tool runtime remain.
- [ ] No old namespace, global key, style ID, or runtime version remains active.
- [ ] No 1.8.1 static-mode selector remains in an active 1.8.3 theme.
- [ ] 1.8.3 host annotations settle with correct counts and zero ambiguity.

### Lifecycle

- [ ] Owner flow `1 -> 2 -> 2 -> 1 -> 0` passes.
- [ ] Style count never exceeds one.
- [ ] Post-bootstrap style/root mutation count is zero.
- [ ] Removing one owner does not unload early.
- [ ] Character switch unloads the old runtime.
- [ ] Last-owner removal cleans controller, style, root attributes, tool, slot, listeners, observers, and timers.

### Visual and responsive

- [ ] JSON desktop passes.
- [ ] JSON mobile passes.
- [ ] PNG desktop passes.
- [ ] PNG mobile passes.
- [ ] Opening and variable UI use appropriate desktop dimensions.
- [ ] Mobile has no horizontal overflow.
- [ ] Every detail type is readable.
- [ ] Assistant-only identity hiding is correctly scoped.
- [ ] Native Thinking body/code/pre is at least 13px.
- [ ] Text and control contrast thresholds pass in all states.
- [ ] Timestamp gap stays within the declared threshold.
- [ ] Host panels are solid enough for their content.
- [ ] Manager names and desktop/mobile add controls pass.
- [ ] Chat model toggle, popup panel, three slot states, and both ranges pass.
- [ ] Settings model entry/ranges and full quick-model modal pass.
- [ ] Model modal writeback, active-slot fallback, and all-empty preservation pass.

### Tool and buttons

- [ ] Tool uses a real stable `40x40` input slot.
- [ ] Tool does not intersect send/stop controls.
- [ ] Tool hides and removes its slot for every blocker.
- [ ] Tool and slot are absent over both the chat model popup and full model modal.
- [ ] Tool overlay is desktop two-column where appropriate and mobile one-column.
- [ ] Opening and variable/detail actions reach the full generation chain.
- [ ] Only local fixtures are used.

### Streaming and evidence

- [ ] Two rounds run per session.
- [ ] Each stream has at least eight chunks.
- [ ] Marker -> `chatHistory` index -> `data-chat-index` targeting passes.
- [ ] Blank samples are zero.
- [ ] Ordinary prose iframe count and iframe churn are zero.
- [ ] Large height drops are zero.
- [ ] Tool hides during and restores after both rounds.
- [ ] All blocking issue booleans are false.
- [ ] Full viewport and component evidence exist.
- [ ] Screenshot temporary styles restore in `finally`.
- [ ] Page errors and console errors are zero.
- [ ] Every request is classified; external model API requests are zero.

### Freeze and delivery

- [ ] Core credential scan is zero after classification.
- [ ] Screenshots contain no credential or private model list.
- [ ] New baseline ID does not overwrite an old file.
- [ ] Baseline independently recomputes with zero mismatch.
- [ ] Final directory contains exactly the JSON/PNG pair.
- [ ] Final hashes equal validated target hashes.
- [ ] Delivered PNG payload equals delivered JSON.
- [ ] Work log records failures, corrections, reruns, reports, hashes, and baseline ID.

## 13. Work-Log Template

Write throughout the work, not only at the end.

```markdown
## YYYY-MM-DD RP-Hub 1.8.3 parent theme: <title>

User prompt:
> <verbatim prompt>

Scope:
1. Change: <maintenance source and behavior>.
2. Do not change: <vendor/world-book/old baseline/old delivery>.

Facts checked:
1. Target: <path and hash>.
2. Sources: <paths>.
3. Host: RP-Hub 1.8.3 <key hashes or runtime signature>.
4. Tests: <runner/report>.

Progress:
1. <diagnosis>.
2. <source edit>.
3. <sync result>.
4. <failed command, impact, correction, rerun>.

Validation:
1. JSON desktop 1280x900: <result>.
2. JSON mobile 390x844: <result>.
3. PNG desktop 1280x900: <result>.
4. PNG mobile 390x844: <result>.
5. Owners: <1 -> 2 -> 2 -> 1 -> 0>.
6. Two-round streams/tool: <result>.
7. Two data-slash chains: <result>.
8. Blocking issues: <count, all false>.
9. Model UI: <annotation counts, slots/ranges/modal/writeback/blockers>.
10. Errors/requests/credentials: <result>.

Freeze and delivery:
1. Target JSON SHA-256: <value>.
2. Target PNG SHA-256: <value>.
3. Baseline ID and SHA-256: <value>.
4. Final directory: <path, exactly two files>.
```

## 14. Stop Conditions

Stop and do not ship when:

- the host is not the audited version;
- the selected host fingerprint/runtime signature drifted;
- 1.8.1 and 1.8.3 model-selector assumptions are mixed;
- required 1.8.3 model annotations are missing, duplicated, or ambiguous after settling;
- source or protected world-book content drifted without authorization;
- duplicated fields differ;
- multiple controllers or tools compete;
- variable UI breaks owner/background lifecycle;
- ordinary stream prose creates executable iframes;
- the full button chain is unproven;
- one format/viewport session is missing;
- any blocking issue is true or missing;
- model slot/range/modal behavior or global-tool blocking is unproven;
- page/console errors remain;
- a network request is unclassified;
- a suspected credential remains unresolved;
- the new baseline would overwrite an existing one;
- the final directory contains extra files.

Time pressure, a visually plausible screenshot, or a desktop-only pass is not a reason to waive a stop condition.
