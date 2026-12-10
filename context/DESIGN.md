# CAMPUSGUARD Design Reference

Version 1.1. Status: proposed, pending team sign-off. Owner: frontend lead.
Save as: `docs/design/DESIGN.md`
Derived from: "Fluid Signal" style reference, adapted for a campus emergency coordination tool.

Precedence, highest first:
1. Charter guardrails G1 to G12 (implementation plan, Section 2).
2. ADR-001 (stack) and any later ADR.
3. This file.
4. Defaults in the P5 prompt (superseded by this file where they differ).

---

## 1. Verdict and design intent

The Fluid Signal style is bold, high-contrast and easy to read at a glance. That suits an emergency tool: one clear message, one clear action, nothing decorative competing with a severity label. The style is kept, with changes that come from three facts about CAMPUSGUARD:

- The product is a workflow tool with three roles (Student, Staff, Authorised Operator), not a consumer app. Most screens are forms, queues and lists.
- The core safety argument depends on honesty. The UI must never imply that the app delivers every notification, contacts emergency services or prevents incidents (G10).
- The MVP is local and in-app only. The UI must not claim SMS, email or push delivery, and must not claim offline capability the build does not have.

### Design principles

1. **Clear under stress.** Someone reading an alert may be rushed. Each alert states what is happening, what to do, and when it was issued, in that order.
2. **Text first, colour second.** Severity and status always show a word and a shape. Colour reinforces meaning and never carries it alone (plan, Section 5, P5 item 6).
3. **Honest copy.** Say "in-app alert". Never claim delivery to every person, safety outcomes or emergency-service contact (G10).
4. **Calm, institutional tone.** Dark, quiet surfaces. One brand colour. Motion only for feedback.
5. **Self-contained.** No remote fonts, scripts, icons or images at runtime. The demo runs offline on a laptop.

---

## 2. What we keep, change and drop from the reference

| Reference element | Decision | Reason |
|---|---|---|
| Cyber Yellow `#FDE047` as the single shout colour on a near-black void | **Keep**, as brand chrome only | Strong identity and high contrast for the demo |
| Massive hero headline | **Keep on the Login screen only** | The rest of the app is working screens; a giant headline there would slow every task |
| Yellow block hero with asymmetric bottom curve | **Keep, simplified**: a yellow block with CSS radii, no SVG wave | Performance and robustness on mid-range Android (reference section 7) |
| Frosted-glass cards | **Keep for at most 3 surfaces per screen**: login card, alert detail card, response summary card | Blur is costly; most list content sits on solid surfaces for readability |
| Pill buttons, extreme radii | **Keep for primary actions**; forms and tables use a 6px radius | Pills are good for big single actions; dense forms need tighter shapes |
| Elastic entrance motion, float, squish | **Keep only press feedback and a short fade on route change** | An emergency tool should not move things on its own |
| Premium fintech tone, "Add Money" language | **Drop** | Wrong domain; no money language |
| Body 14px, labels 10px | **Body 16px minimum, labels 12px minimum** | Long-form instructions and small screens |
| Google Fonts from a CDN | **Drop.** System font stack | Plan rule: no remote assets; demo must run offline |
| Devanagari font and Hindi copy | **Drop for the MVP.** Log as an open question | Not in the plan's requirements or copy rules. Add only if the campus confirms a bilingual need |
| Tailwind utility classes only | **Keep Tailwind (ADR-001)**. Expose these tokens as CSS variables and as a Tailwind theme extension | The stack is locked. Tokens stay the single source |
| Voice input, mic button, Listening and Verify screens | **Drop** | Not in the screen inventory (P5 section C). Adding them breaks the rule against inventing screens |
| Trust row with "Works offline", "Assists never diagnoses" | **Replace** with a plain line: "Shown in this app. Local demo build." | "Works offline" is an unverified claim for the browser app |
| Partner logo ticker | **Drop** | No partners. Must not imply any |
| Yellow for status colours | **Never.** Yellow is brand only | Amber status would clash with brand yellow |
| "Pakka / Galat?" status wording | **Replace** with plain status words (section 6) | Matches the plan's status enums |
| Danger screen | **Keep as a red alert banner** on CRITICAL alerts | Maps to severity CRITICAL |
| Saved screen | **Keep as an inline success message** | No separate screen in the inventory |

---

## 3. Colour tokens

Define these in `frontend/src/styles/tokens.css`, then mirror them in `tailwind.config.js` under `theme.extend.colors` so both stay in sync.

### 3.1 Brand and surfaces

| Token | Hex | Use | Contrast note |
|---|---|---|---|
| `--shout` | `#FDE047` | Login hero, primary buttons on dark screens, wordmark accent | Black text on it: about 16:1 |
| `--on-shout` | `#000000` | Text and icons on `--shout` | |
| `--void` | `#0A0A0A` | App background (dark theme, default) | |
| `--surface` | `#171717` | Cards and panels | |
| `--surface-raised` | `#222222` | Hover state, inputs on dark | |
| `--line` | `#2E2E2E` | Dividers and 1px borders | Decorative only, not text |
| `--text` | `#FFFFFF` | Primary text | About 19:1 on void |
| `--text-muted` | `#A3A3A3` | Secondary text, helper text, meta | About 7.8:1 on void |
| `--glass-bg` | `rgba(255,255,255,0.08)` | Glass surfaces (max 3 per screen) | Text on glass must be white and tested on `--void` behind it |
| `--glass-border` | `rgba(255,255,255,0.18)` | Glass border | |
| `--glass-fallback` | `rgba(23,23,23,0.96)` | Solid fallback when `backdrop-filter` is unsupported | |

### 3.2 Severity

Severity is shown as an icon shape plus an uppercase word. Yellow is never used for severity.

| Level | Word | Icon shape | Text colour | Background | Notes |
|---|---|---|---|---|---|
| LOW | LOW | Circle | `#7DD3FC` | `#0C4A6E` | Sky blue |
| MEDIUM | MEDIUM | Triangle | `#FDBA74` | `#431407` | Orange, distinct from brand yellow |
| HIGH | HIGH | Diamond | `#FCA5A5` | `#450A0A` | Light red |
| CRITICAL | CRITICAL | Octagon | `#FFFFFF` | `#B91C1C` | Solid red. Used for the only full-width banner style |

Contrast: all text pairs are 4.5:1 or higher against their background. Verify with the contrast script in P7 and record results in the phase report.

### 3.3 Status (records and workflow)

| Status | Word | Icon | Text | Background | Border |
|---|---|---|---|---|---|
| pending | PENDING | Clock | `#E5E5E5` | `#262626` | 1px `#525252` |
| approved | APPROVED | Check | `#4ADE80` | `#052E16` | none |
| rejected | REJECTED | Cross | `#A3A3A3` | `#171717` | 1px `#525252` |
| duplicate | DUPLICATE | Copy | `#A3A3A3` | transparent | 1px dashed `#737373` |

Pending is neutral grey, not amber, so the queue does not look like a warning list.

### 3.4 Feedback messages

| Type | Text | Background | Left border | Role |
|---|---|---|---|---|
| Success | `#4ADE80` | `#052E16` | 4px `#4ADE80` | `status` |
| Error | `#FCA5A5` | `#450A0A` | 4px `#F87171` | `alert` |
| Info | `#7DD3FC` | `#0C4A6E` | 4px `#7DD3FC` | `status` |
| Danger (CRITICAL alert) | `#FFFFFF` | `#B91C1C` | none | `alert` |

### 3.5 Light theme (optional)

Default is dark. If the team wants a light theme for printing or projectors, define it in a `[data-theme="light"]` block with: background `#FAFAFA`, surface `#FFFFFF`, text `#171717`, muted text `#525252`, border `#E5E5E5`, and the same severity and status icons. Do not invert the yellow brand block; keep it yellow with black text. Light theme is out of scope for the MVP unless time allows.

---

## 4. Typography

- **Font stack (UI):** `system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`
- **No remote or bundled web fonts in the MVP.** Adding Inter or another font requires an ADR, because it adds a dependency.
- **Base size:** 16px, line height 1.5.
- **Minimum size anywhere:** 12px (captions and badges only). Body and form text is 16px or more.

| Role | Size | Weight | Line height | Use |
|---|---|---|---|---|
| Hero | clamp(40px, 10vw, 80px) | 800 | 1.0 | Login hero headline only |
| H1 | 28px | 700 | 1.2 | Page titles |
| H2 | 22px | 700 | 1.25 | Card titles, section headings |
| H3 | 18px | 600 | 1.35 | Sub-sections, field group labels |
| Lead | 20px | 500 | 1.4 | Tagline, short introductions. Solid `--text-muted` (not opacity) |
| Body | 16px | 400 | 1.5 | Instructions, descriptions |
| Small | 14px | 400 | 1.45 | Helper text, meta |
| Caption | 12px | 600 | 1.3 | Badges, counters, table headers |

Rules:
- Instruction text line length: max 70 characters.
- Uppercase only for severity and status badges and table headers.
- Use solid muted colour for secondary text. Do not use opacity on text, because it drops contrast unpredictably.
- Support 200% zoom without clipping or horizontal scrolling.

---

## 5. Shape, spacing and layout

- **Spacing:** 4px grid. Steps: 4, 8, 12, 16, 24, 32, 48.
- **Radius:**
  - Primary pill buttons: `999px`
  - Glass cards and login card: `24px`
  - Standard cards: `8px`
  - Inputs, secondary buttons, tables: `6px`
  - Badges: `999px`
- **Borders:** 1px `--line`. Shadows only on the login card and floating menus.
- **Breakpoints:** mobile below 640px, tablet 640 to 1023px, desktop 1024px and up. The layout must work at 360px width.
- **Content max width:** 1100px, centred.

### 5.1 Login hero shape

- Yellow block, full width, at most 55% of viewport height on mobile.
- `border-bottom-left-radius: 32px; border-bottom-right-radius: 96px;` on screens 640px and wider.
- `border-bottom-left-radius: 24px; border-bottom-right-radius: 56px;` on screens below 640px.
- Content is left-aligned, black text on yellow.
- The hero is the only curved shape in the app. No curves on working screens.

### 5.2 App shell

- **Top bar (all breakpoints):** left wordmark "CAMPUSGUARD" (H2, bold, with a small yellow square mark). Right side: role label ("Student", "Staff", "Operator") and a "Log out" secondary button. Height 64px.
- **Desktop (1024px and up):** left sidebar 220px listing the role's screens. Active item has a 3px left yellow bar and bold text.
- **Tablet and mobile (below 1024px):** bottom tab bar with icon and text label, maximum 4 items. Operator screens with more than 4 items group the rest under "More".
- The shell never shows a screen the role cannot use. Hidden is cosmetic only (G3); the API still enforces access.

### 5.3 Screen patterns

| Pattern | Layout |
|---|---|
| Student and staff | Single column. Report form on its own page. Alerts as stacked cards. |
| Operator verification | Desktop: queue list (40%) on the left, decision panel (60%) on the right. Mobile: queue, then the decision panel below the selected item. |
| Operator alert view | Single column: alert summary card, response summary card, updates list, actions. Section headings H2. |
| Audit log | Full-width table with filters above. Horizontal scroll inside the table container only. |

---

## 6. Screens and copy

Only the screens in P5 section C are built. Each row gives the layout and the required strings.

| Screen | Layout and key rule | Required strings |
|---|---|---|
| **Login** | Yellow hero on top with the wordmark and tagline. Glass login card below (email, password, submit). Hero stays above the fold on 360px width. A line below the card: "Local demo build. Alerts appear in this app." | Tagline: "Beyond Alerts. Towards Coordinated Safety." Error: "Email or password is not correct." Submit: "Sign in". |
| **Report form** (student, staff) | Single column. Zone field pre-filled and locked to the user's zone (cosmetic, G3). Length counters on description (max 1000) and location detail (max 200). Severity suggestion as a segmented control with words. | Submit: "Submit report". Success: "Report submitted. It is waiting for review." Helper: "Your report goes to an operator first. It does not create an alert." |
| **My reports** | Card list. Each card: type, zone, submitted time, status badge, one-line status note. No reporter names. | Empty: "You have not submitted any reports yet." Pending note: "Waiting for review by an operator." Approved note: "Reviewed. An operator can now decide whether to create an alert." |
| **Active alerts** (student, staff) | Cards sorted by severity, then newest. Each card: severity badge, title (type), zone or "Campus-wide", instructions, issued time, Acknowledge button. CRITICAL cards use the danger banner style. | Empty: "No active alerts for your zone right now." Scope line: "Shown in this app to people in your zone and to campus-wide alerts." Acknowledge: "Acknowledge". Success: "Acknowledged". |
| **Verification queue** (operator) | Table or list: type, zone, suggested severity, reporter name, submitted time. Pending items only by default. | Empty: "No reports are waiting for review." |
| **Decision panel** (operator) | Incident summary, Approve and Reject buttons, optional note (max 500) with counter. | Approve: "Approve report". Reject: "Reject report". Confirm: "Report approved." / "Report rejected." |
| **Alert composer** (operator) | Disabled until the selected incident is approved. Disabled reason shown as text. Fields: severity (segmented control), instructions (max 1000 with counter), scope (radio: "This zone" or "Campus-wide"). | Disabled reason: "Alerts can only be created from an approved report." Submit: "Create in-app alert". Success: "In-app alert created." |
| **Operator active alerts** | Cards with severity, scope, status, update and resolve actions. Update text max 500 with counter. | Update: "Post update". Resolve: "Mark resolved". Reactivate: "Reactivate alert". |
| **Response summary** (operator) | Glass summary card. Counts of deliveries by status (queued, delivered_local, failed) and acknowledgement count. Operators only. | Heading: "Responses". Note: "Delivery counts show in-app records only." |
| **Audit log** (operator) | Filters: entity, action. Table: time, actor, action, entity, entity ID. Paginated, 25 per page. | Empty: "No audit records match these filters." |

### 6.1 Stretch screens (P6 only, if built)

These are not in the MVP screen inventory. Build them only after the team logs the item in the decision log.

- **Assistance requests:** button "Request assistance" on an alert card, with a note field (max 300). Operator list shows open requests per alert.
- **Duplicate grouping:** an operator action "Mark as duplicate of" with a picker of incidents in the same zone. Status badge DUPLICATE.
- **Zone filter:** a select control at the top of operator lists. Students and staff do not see it.
- **Safety updates:** a separate panel titled "Safety updates", visually distinct from alerts (outline card, no severity badge).

---

## 7. Components

### 7.1 Buttons

| Variant | Style | Use |
|---|---|---|
| Primary (on dark) | Yellow background, black text, pill, min height 56px | Main action on a screen: Sign in, Submit report, Acknowledge |
| Primary (on yellow) | Black background, yellow text, pill | Main action on the login hero, if any |
| Secondary | Transparent, 2px border at `--glass-border`, white text, 6px radius, min height 44px | Cancel, Log out, filters |
| Destructive | Transparent, 1px `#F87171` border, `#FCA5A5` text, min height 44px | Reject, Resolve. Never the main action in a flow |
| Disabled | 40% opacity, `cursor: not-allowed`, reason text shown beside or below | Alert composer before approval |
| Loading | Label changes to "Sending…" or "Saving…", inline SVG spinner, `aria-busy="true"`, disabled | All async actions. Blocks duplicate taps |

Interaction: hover brightens by 6% (desktop only). Press scales to 0.97 for 100ms. Focus ring is always visible (section 9).

### 7.2 Inputs

- Visible label above every field. No placeholder-only labels.
- Single-line input height 44px. Text area minimum height 96px.
- Helper text in `--text-muted` below the label, linked with `aria-describedby`.
- Error text in `#FCA5A5` with an icon, below the field, linked with `aria-describedby`, announced with `role="alert"`.
- **Length counter:** under text areas, "412 / 1000 characters". At 90%, the text turns `#FDBA74`. At 100%, it turns `#FCA5A5` and the field stops accepting input with a message. The counter is read as "412 of 1000 characters used".

### 7.3 Severity and status badges

- Pill shape, 12px caption, uppercase, icon on the left, 4px gap.
- Minimum touch area is not required (badges are not interactive). Badges that are interactive must meet 44px.

### 7.4 Cards

- **Standard card:** `--surface` background, 1px `--line` border, 8px radius, 24px padding (16px below 640px).
- **Glass card:** `--glass-bg`, `backdrop-filter: blur(20px)`, 1px `--glass-border`, 24px radius, 24px padding. Fallback with `@supports not (backdrop-filter: blur(1px))` to `--glass-fallback`. Maximum 3 glass elements per screen (DS6).
- **Alert card:** standard card with a 4px left border in the severity text colour. CRITICAL alerts use the danger banner (below) at the top of the card instead.

### 7.5 Danger banner (CRITICAL alerts)

- Full width of its container, `--danger-bg` background, white text, 16px padding.
- Starts with the octagon icon and the word "CRITICAL".
- Role `alert`, placed first in the list of alerts.
- Never yellow. Never animated in a flashing or pulsing way (see section 8).

### 7.6 Inline messages

- Full-width of container, 12px to 16px padding, 4px left border in the feedback colour, icon and one sentence.
- Role `status` for success and info, `alert` for errors.
- Messages stay on screen until the user acts again or navigates. They are not auto-dismissed.

### 7.7 Empty and loading states

- **Empty:** dashed `--line` border box, centred, one sentence on the situation, one sentence on the next step. No illustrations.
- **Loading:** text "Loading…" with an inline SVG spinner. Under reduced motion, the spinner is replaced by the static word.
- **Network error:** "Could not reach the app server. Check that the local backend is running." with a "Try again" secondary button. Do not claim offline capability.

### 7.8 Acknowledge control

| State | Display |
|---|---|
| Idle | Primary button "Acknowledge" |
| Sending | Disabled, "Sending…", `aria-busy="true"` |
| Acknowledged (200) | Non-interactive text with a check icon, "Acknowledged", and the time. Colour `#4ADE80` plus the icon and word |
| Not visible (404) | Inline error: "This alert is not available to you." |
| Already resolved (409) | Inline message with the API reason text |

Duplicate taps must not create a second request. The button is disabled from the first tap until the response arrives.

---

## 8. Motion

- **Allowed:**
  - Colour change on hover and focus, 150ms ease.
  - Press scale 0.97, 100ms.
  - Route change: fade in, 150ms.
  - Spinner rotation (static word under reduced motion).
- **Not allowed:**
  - Entrance animations, slide-ins, floats, parallax, auto-playing or pulsing alerts.
  - Any animation that signals severity. Severity is never shown through movement.
- `prefers-reduced-motion: reduce` disables all transitions and the spinner rotation. Replace the spinner with the static word "Loading…".

---

## 9. Accessibility

Target: WCAG 2.2 AA for all text and controls.

- **Contrast:** body text 4.5:1 or more; large text (24px or bold 18.66px+) 3:1 or more. Record the contrast check in the P5 phase report.
- **Focus:** 3px visible ring. On dark surfaces: white ring with a 2px offset. On yellow: black ring. Never remove the outline without a replacement.
- **Keyboard:** every control reachable; tab order matches visual order; no keyboard traps; Escape closes any dialog.
- **Touch targets:** 44px minimum on desktop, 56px for primary actions on mobile, with 8px or more spacing.
- **Live regions:**
  - `role="status"` (polite) for success and info.
  - `role="alert"` (assertive) for errors and CRITICAL alerts.
- **Icons:** decorative icons `aria-hidden="true"`. Status and severity icons always sit next to their text, so they are never the only signal.
- **Forms:** every field has a label. Error messages are linked to their field. The first invalid field receives focus on submit.
- **Zoom:** 200% without horizontal scroll, except inside the audit table container.
- **Language:** `<html lang="en">`. Add `lang` attributes to any text in another language.

---

## 10. Copy rules (G10)

Voice: short sentences, active voice, plain words. Address the user as "you". Do not use "we" for the product.

### 10.1 Approved terms
- "in-app alert" for the delivery channel.
- "shown in this app" for where alerts appear.
- "Local demo build" for the demo state.
- "Waiting for review" for pending reports.
- "Reviewed" or "Approved" for approved reports.

### 10.2 Banned terms (a test in P5 checks these)
- Any percentage, statistic, count presented as a claim, or figure not traced to the reference list.
- "guarantee", "guaranteed", "ensure your safety", "prevents", "prevent emergencies", "every person will receive", "reach everyone".
- "SMS", "text message", "email notification", "push notification", "WhatsApp".
- "emergency services have been contacted", "dispatched", "police notified", "ambulance on the way".
- "saves", "savings", "carbon", "competitor", named competitor products.
- "AWS", "Amazon", "cloud" in user-facing UI. AWS items appear only in `docs/aws/`, labelled PROPOSED.
- "offline", "works offline" in the browser app.

Counts shown in the response summary are counts of in-app records. Label them that way so no reader takes them as a reach figure.

---

## 11. Screen-level content rules

| Screen | Rule |
|---|---|
| Login | Role-neutral. Do not reveal which field was wrong. |
| Report form | The zone field is shown as locked text, not a disabled select, so screen readers announce it. |
| My reports | Status badge plus note. Never show reporter identity (G11). |
| Active alerts | Sorted by severity then time. Scope line always visible. |
| Verification queue | Reporter name shown to operators only (G11). |
| Alert composer | Scope radio group must have a default of "This zone". Campus-wide needs an explicit choice. |
| Response summary | Operators only (G2). Students never see counts. |
| Audit log | Operators only. No edit or delete controls (append-only). |

---

## 12. Implementation notes

### 12.1 File layout

```
frontend/src/styles/
  tokens.css        CSS variables from sections 3 to 5
  base.css          reset, body, headings, focus, reduced-motion rules
  components.css    .btn, .card, .glass, .badge, .banner, .field, .counter, .hero
frontend/tailwind.config.js
                    theme.extend.colors mirrors the tokens; do not add new colours here without updating tokens.css
```

### 12.2 Naming
- Use semantic HTML: `header`, `nav`, `main`, `section`, `h1`, `button`, `form`, `table`.
- Class names per component: `.btn`, `.btn--primary`, `.card`, `.glass`, `.badge`, `.badge--critical`, `.banner`, `.field`, `.counter`, `.hero`.
- Keep Tailwind utilities for layout (flex, grid, spacing). Put colours and radii in the tokens, not inline.

### 12.3 Build order if time is short
1. Tokens, base styles and focus rules.
2. Login hero and card.
3. Buttons, inputs, length counters.
4. Severity and status badges (text and shape).
5. Standard cards, alert cards, danger banner.
6. Empty, loading and error states.
7. App shell (top bar, sidebar, tab bar).
8. Glass cards (drop first if performance is poor).

### 12.4 Performance
- CSS only. No images beyond inline SVG icons.
- Blur on at most 3 elements per screen, with the solid fallback.
- No layout animation. Only colour, opacity and transform.
- Test on one real mid-range Android phone and on a laptop browser. Record the result in the P7 report.

---

## 13. Design acceptance checks

These extend the acceptance matrix in the plan (Section 9.1). Record each result in the P5 or P7 phase report.

- [ ] **DS1** Login at 360px width shows the wordmark, tagline and sign-in form without horizontal scroll.
- [ ] **DS2** Every text and control pair passes the contrast rules in section 3 and section 9. Record the check.
- [ ] **DS3** Severity and status are conveyed by icon and word, verified with a greyscale screenshot.
- [ ] **DS4** The app uses no remote fonts, icons or images. Verified with the network off after the first build.
- [ ] **DS5** `prefers-reduced-motion` disables transitions and spinner rotation.
- [ ] **DS6** No more than 3 blurred elements on any screen; the solid fallback works when `backdrop-filter` is unsupported.
- [ ] **DS7** The CRITICAL danger banner is red with white text and never yellow.
- [ ] **DS8** Every screen in section 6 matches its layout and required strings.
- [ ] **DS9** The banned-terms test (section 10.2) passes on all UI strings.
- [ ] **DS10** Focus ring is visible on every interactive element in both dark surfaces and the yellow hero.
- [ ] **DS11** Operator screens show reporter identity only in the queue and audit view (G11).

---

## 14. Open items

- [ ] Confirm the brand colour (default: Cyber Yellow `#FDE047`).
- [ ] Confirm the wordmark. Default: text "CAMPUSGUARD" with a yellow square mark.
- [ ] Confirm zone names are illustrative until the campus confirms them (ADR-005).
- [ ] Decide whether a Hindi or bilingual UI is needed. Default: English only for the MVP. Adding Devanagari needs a new ADR for the font.
- [ ] Decide whether a light theme is needed. Default: dark only.
- [ ] Confirm whether the operator queue needs the zone filter before P6 item 3.
- [ ] Confirm the stretch screens in section 6.1 are approved in the decision log before they are built.
