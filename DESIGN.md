# Design System — MediaSorter

## Direction

**蓝线选片台 / Cobalt Contact Desk.** A cool, paper-grey sorting desk holding one deep carbon viewing stage. Cobalt is the only accent: it behaves like a blue grease-pencil mark from a contact sheet — active frame, primary action, progress rule, crop marks, and the completion stamp. Supporting slot colours (ochre, vermilion, teal, plum, forest, slate, rose) exist only as destination identities.

- **Scene:** a daylight desk beside a dim viewing monitor; paper and ink dominate, imagery supplies the colour.
- **Mode:** Operate. Familiar tool controls, precise spacing, no decorative motion beyond state transitions.
- **Signature elements:** cut-corner crop marks around the stage, contact-sheet filmstrip, numbered slip buttons for destinations, printed batch receipt with a rotated cobalt stamp.

## Tokens

| Role | Value | Use |
| --- | --- | --- |
| paper | `#E7EAE5` | app ground, welcome, receipts/gaps |
| surfaceHigh | `#FCFCF9` | board, dialog, slot buttons |
| deck | `#F5F6F2` | image deck background |
| ink | `#121719` | primary text, brand tile |
| inkSoft | `#445155` | supporting copy |
| inkFaint | `#748083` | metadata, helper text |
| line / lineStrong | `#CFD6CF` / `#B3BDB6` | hairlines, borders |
| cobalt | `#254FD8` | primary action, active frame, progress |
| cobaltDeep | `#1B3EB2` | pressed/accent text |
| cobaltSoft | `#DCE5FB` | format chip, step keys |
| cobaltBright | `#7E9BFF` | dark-stage accent (seek fill, loading dash) |
| stage | `#0A0D0F` | media stage / video film cell |
| cream | `#F7F3EA` | text and glyphs on cobalt/dark |
| danger | `#BB442E` | delete confirm, destructive states |
| success | `#1F7658` | local-only status dot |

Slot palette: cobalt `#254FD8`, ochre `#A96E18`, vermilion `#C24E2E`, teal `#1B7670`, plum `#6E4DA3`, forest `#3D7349`, slate `#486378`, rose `#AC4767`.

## Type & Shape

- One UI family: system sans stack (PingFang SC / Microsoft YaHei UI / Noto Sans CJK SC), fixed pixel scale: 54/46 display, 20 section, 17–19 titles, 13.5–15 body/buttons, 12 metadata, 10–11 mono micro-labels.
- Data/timecode/mono: Menlo (macOS), Consolas (Windows), DejaVu Sans Mono (Linux).
- Radii: 3–4 thumbnail keys and tags, 5–6 buttons/slots, 8–10 boards/dialogs. Borders are 1 px hairlines; no one-sided accent bars.
- Shadows carry offset + blur (RectangularShadow); welcome board blur 34, offset y 14.

## Components & States

- **AppButton** variants: primary, secondary, ghost, quietDanger, danger, dark, onDark. States: default, hover, pressed, disabled (grey fill/tint, never accent), focus ring 2 px cobalt outside control. Transparent variants (`ghost`, `quietDanger`, `onDark`) use their resting RGB at alpha 0 in disabled state too, while disabled `secondary` uses an opaque `surface` fill (`#F4F5F1`); hover/press changes animate over 110 ms via explicit `ColorAnimation`, whereas `enabled`/`variant` state changes snap before the next frame (`Qt.callLater` + live `bgWatch`/`edgeWatch` bindings) so toggling state never plays dark-smoke or grey/blue crossfade pulses.
- **SlotButton**: 166×48 numbered colour chip + folder name + helper line + kebab. Unbound: white card, “绑定文件夹 / 点击选择目标文件夹”. Unavailable: danger-tinted card with rebind hint. Hover border takes slot colour; the `⋯` menu button shows a 20×20 radius-5 soft ink wash (`rgba(0.07,0.09,0.1,.07)`) held 6 px inside the card's right border (never flush with the edge), paired with ink glyph; hover shows custom tooltip with the shortcut key (`1`–`8`) and destination (“移入「旅行精选」” / “绑定文件夹”). Right-click anywhere opens the bind/change/clear/remove menu.
- **SlotMenu**: 192 px popup above the button, 32 px rows, destructive remove in danger; Esc/outside click closes.
- **Filmstrip**: 112×82 dark film cells (`stage #0A0D0F`), index tag top-left, active cobalt border + wash ring. Photos use `PreserveAspectFit` so ultra-wide panoramas stay whole and light/transparent images sit on a dark mat; a 1 px translucent or 2 px cobalt border is drawn *above* the image so pale images never erase the frame. The list uses 3 px left/right margins and top-aligned frame placement (`y >= 4`) with a +12 px taller bottom deck so neither the blue border nor the outer wash ring nor the filename is clipped. Videos show an asynchronously extracted, disk-cached cover frame with `PreserveAspectFit` (whole frame, black bars, never cropped) under the sprocket-hole treatment, dim scrim and play ring. Centre-on-current.
- **MediaStage**: black stage, PreserveAspectFit, top-left “PHOTO/VIDEO · FORMAT” chip, video transport overlay (timeline, timecodes, mute, volume), loading dash, explicit error state with title + recovery copy. Video load never calls play: the media player stays paused at 0 and the cached cover frame is shown as a still poster until the user deliberately presses 开始 (no autoplay, no audio blip).
- **ShortcutDialog**: modal 440 px sheet with keyboard chip + “设置快捷键” title and current-shortcut keycap, slot label, 86 px capture pad (paper → cobalt focus border; shows the pressed combo in mono 22 px), conflict line in danger color, and a footer with 恢复默认 / 取消 / 保存. Captures single keys and modifier combos, ignores pure modifier presses, Esc cancels; saving is disabled while a key conflicts or none is captured.
- **ConfirmDialog**: modal with dim scrim, configurable title icon, explanation, filename slip when present, footer hint “Esc 取消 · Enter 确认”, secondary cancel + confirm; Return/Enter activates the default confirm action, Esc or clicking outside closes/cancels, and the confirm button carries no tooltip. The delete dialog adds an inline checkbox “删除时不再提示”; checking and confirming turns confirmation off, cancelling discards it. Queue clearing uses the same sheet with a warning icon and no checkbox. Vertical rhythm stays compact: 24 px side padding, 22/16 px top/bottom, 8/12/16 px between title, body, filename, checkbox and divider, 14 px footer padding.
- **Toast**: 40 px dark capsule pinned at the page top centre over the header band (`y: 14`), semantic icon tint, auto-dismiss 2.6 s. All notices use this one spot; the progress-restore notice is wider and stays 4.6 s. Nothing is shown over the stage anymore.
- **ToggleSwitch**: 42×24 paper-grey track with an 18 px surface knob; off track `lineStrong`, on track cobalt, knob slides 130 ms ease-out. Hover lightens/darkens the track, Space/Return/Enter toggles, and focus shows an outer 2 px cobalt ring.
- **SegmentedChoice**: 256×34 paper tray with 3 px inset segments; selected segment is cobalt with cream 12 px DemiBold label, unselected shares inkSoft and reveals a faint wash on hover; keyboard focus draws a 2 px cobalt border on the segment.
- **Settings**: a paper-grey page with the shared brand header, a “返回” ghost button at top-right (Esc also returns), and one surfaceHigh + line sheet with cobalt corner crop marks, centred both horizontally and vertically in the page. Three hairline-separated rows: “记住进度” toggle (default off), “拖入方式” segmented choice (“追加到当前列表” default / “替换当前列表”), “删除前二次确认” toggle (default on). Each row pairs a 16 px DemiBold title and a short 12 px inkSoft explanation with the control at right; no subtitle, cards, or extra copy. The board height hugs its content so the visible top gap above the title and bottom gap below the last row stay equal.
- **Welcome/Welcome & Finished entry**: both surfaces keep the brand-only header and add a single icon-only settings gear at the top-right (36×34 ghost, tooltip “设置”).
- **Workspace top bar**: brand, format chip, filename/meta, counter, then ghost icon actions: 撤销 (`Cmd/Ctrl+Z`), 添加, 清空队列 (`close` icon), 设置 gear. 清空队列 is disabled while scanning or when the list is empty and asks for confirmation before returning to welcome.
- **Workspace drag feedback**: only the media stage and (for a single dragged folder) individual destination buttons stay undimmed and droppable; everything else is covered by a paper-at-86% Canvas mask with 2 px cobalt borders on active zones. Files/multiple items leave only the stage active; buttons are masked. A single folder cutouts every slot button, outlines them cobaltWash, and hovered slot gets a 2 px cobalt ring plus tint. Dark capsule hints sit at the stage bottom (“松手，加入待整理列表” / “松手，替换当前待整理列表”) and above the hovered slot (“松手，绑定到按钮 N”). Dropping on masked space is ignored.
- **Welcome**: one full-page paper mat with cobalt corner crop marks, no illustration or grid motif. Content is horizontally and vertically centred: a bold static instruction (“拖入文件，开始整理。”), a small “照片 · 视频 · 整个文件夹” qualifier, and two real buttons (“选择文件” primary, “选择文件夹” secondary) on one centred row. No paragraphs, footer lists, images, decorative tiles or extra CTA. Global drag veil covers everything with cobalt outline and drop instruction for the welcome and finished surfaces; the workspace uses zone feedback instead.
- **Workspace deck**: four stacked zones, in order — (1) slim header with “待整理 N 项” left and “整理进度” hairline bar + clickable count right; the count toggles between `handled / total` and `Math.round(ratio*100)%` on click (hover wash, underline, tooltip explaining the toggle); (2) filmstrip, 112×82 frames with labels placed clear of the outer ring; (3) fixed action row (上一个, 开始/暂停, 下一个 │ 移除, 删除); (4) custom destination row (slot buttons + `+`/`−` at far right). Rows 3 and 4 never share a line. `−` toggles remove mode (wiggle ±1.6° with staggered phase inside a 60 px slot delegate (button y = 6 so rotated corners never hit the slotsArea clip; deckHeight min 270), top-right 20×20 radius-5 surfaceHigh mini-keycap badge with 1 px lineStrong border and ink minus bar (hover: dangerSoft fill + danger border/bar, matching quietDanger tokens), hover tooltip “移除归档按钮” / “退出移除模式”): clicking a badge removes that slot immediately and remaining slots shift left; body/right-click/menu/slot-shortcuts and `+` are disabled during remove mode; mode exits on cancel, page change, drag start, or when no slots remain.
- **Tooltip (`TipBubble`)**: custom dark capsule `#151D20`, 6 px radius, 1 px `rgba(255,255,255,.14)` border, cream 12 px action label + optional 20 px keycap chip (`rgba(255,255,255,.12)` fill, `#DFE7FF` mono 10 px shortcut). Opens after ~420 ms hover, flips below top-bar buttons, clamps inside the window horizontally; never native tooltips.
- **Slot menu**: right-click or `⋯` opens the same 192 px popup above the button. It opens with a paper-tinted header reading “快捷键” + keycap (the current shortcut display, native symbols like `⌘A` or default digits), separated by a hairline, then the action rows: 绑定/更改文件夹…, 设置快捷键… (keyboard icon), 清除绑定, 移除此按钮.
- **MediaMenu**: 208×44 surfaceHigh popup with 1 px lineStrong border, 8 px radius and 6 px padding; one 32 px action row reveals a folder icon + 12 px ink label (“在访达中显示” / “在文件资源管理器中显示” / “在文件管理器中显示”), paper wash on hover. Opens at the pointer, clamped inside the workspace; Esc or clicking outside closes; right-clicking a filmstrip tile selects it first, right-clicking the stage targets the current file.
- **App icons**: paper card (`#F7F3EA`) with an ink grid (`#121719`) and a cobalt top-left cell (`#254FD8`) filled flush with the inner frame (no paper halo around the blue cell). macOS uses the Big Sur–Sequoia template (824 px body, 100 px margin, 185 px corner radius on 1024 px) with `1.25×` inner grid and the baked drop shadow (y +12 px, Gaussian σ 12 px, 50% black). Windows/Linux draw the body full-bleed (1024 px, margin 0, smaller corner radius, faint rim for light surfaces) with `1.15×` inner grid so the icon fills stock Windows desktop/taskbar footprints. `.icns` comes from the macOS source and `.ico` from the Windows source.

## Motion

110–200 ms color/width transitions, ease-out; loading dash loops while waiting; no entrance choreography. Product loads straight into the task.
- **Finished**: brand-only header with the shared top-right settings gear; vertically centred left column with headline “这一批，归位了。”, one 18 px hint “拖入文件，继续下一批。” and the two primary actions (继续整理 primary, 回到开始页 secondary). A ghost 撤销 action appears between them only when a move/delete/remove can still be undone in this session. Right side holds the rotated batch receipt with numeric rows and cobalt stamp. No paragraphs, privacy footer, status copy or folder picker on this surface.
