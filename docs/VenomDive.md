# VenomDive

VenomDive works inside the Venom Agent dashboard. It also ships as an optional extension for one ordinary browser tab at a time. It does not take over your operating system.

## First 60 seconds

1. Launch Venom Agent from the extracted folder. Open the private address printed by the launcher.
2. Select **VenomDive** in the sidebar, then **Open controller**. On a narrow screen, open the menu first.
3. Enter the following line in the controller and press Enter.

    Type Launch plan into Title then Click Save note

4. Review the text and choose **Replace text**. Review the highlighted button and choose **Click once**. Check **Files → Dive notes → Launch plan.md**.
5. Try **Run /brief**. Confirm **Start mission** and open Activity to inspect the output.

The practice note writes a real Markdown file to your project. Reusing its title creates another revision. Unsaved practice drafts last until you reload the dashboard.

## Commands

| Input | Effect |
| --- | --- |
| Show Title | Highlight the matching control |
| Find my settings | Try the local label matcher first, then page text |
| Where are my files? | Highlight a unique match when available |
| Targets | List up to 150 named, rendered controls |
| Show #3 | Highlight the third item in the current list |
| Click Save note | Preview one click on that control |
| Type Launch plan into Title | Preview replacing the current field value |
| Undo text | Review restoring the last edit while the field still matches |
| Find product tour | Search headings, labels, buttons and other page text |
| Scroll down | Scroll the page by part of a screen. Up, top and bottom also work |
| Read selection | Read up to 2,500 selected characters on supported browsers |
| Run /calc 6 * 7 | Start a separate Agent mission in the dashboard after review |
| Pause | Clear pending steps and stop processing until Resume |
| Stop | Close this controller and clear its action history |

Use **then** as a separator for up to eight commands. Do not use it for literal prose inside an edit. Text commands normalize whitespace. Enter formatting manually in the actual field. The extension cannot address cross-origin frames or closed shadow roots. Some web applications ignore programmatic button presses or changes. Check the result on the page. Ordinary text and search fields and text areas are supported. Passwords and recognized sensitive controls are excluded. Never dictate or type secrets into the controller.

Drag the header to move it. **Esc** clears a pending step. A second press within 0.7 seconds ends the controller. A different tab, a new command or a changed target can invalidate a pending action. After confirming a separate mission, use **Activity → Cancel** to stop it. Already completed actions remain in effect. No global undo is provided.

## Voice and model guidance

The microphone starts one recognition session per command. Dictation uses the browser's speech service and may send speech online. If unavailable, type or use a keyboard microphone. Watch the proposed action, especially after a voice command.

Common label matches work locally. For questions that do not match, select a model on the VenomDive page and use **Guide**. Read the preview, including up to 45 labels and your question, before choosing **Ask for guidance**. Control names can contain personal text. Only the reviewed question and names are included in the guidance prompt. The guidance mission is saved in Activity. No project memory, attachments, other turns, field values or screenshot are added by the guidance handler. A numeric model suggestion can highlight a control and may be incorrect. It cannot click, edit or invoke a tool. Pick a specific model to use a single endpoint.

## Screen and screenshots

Select **Share screen** to choose a surface using your browser. Preview is local. **Freeze frame** ends the stream. Leaving VenomDive, closing its active controller or clicking **Stop sharing** also ends it. If your browser lacks screen sharing, choose **Open image** and select a screenshot. PNG, JPEG and WebP are accepted up to 8 MiB.

Tap the image to add numbered pins. Use **Undo marker** or **Clear marks** to adjust them. **Save frame** stores a JPEG with its longest edge at most 1,920 pixels in the project. **Attach to Vision** saves that marked frame and opens an unsent draft. Check the frame and provider before starting a request. A compatible vision model is required to analyze the image. The normal Vision context can also include relevant project memory. Nothing automatically acts on the model's description.

## Optional desktop extension

1. Keep the extracted VenomDive-Extension folder in place.
2. In desktop Chromium open chrome://extensions and enable Developer mode.
3. Choose **Load unpacked** and select **VenomDive-Extension**, the folder containing manifest.json.
4. Visit an ordinary webpage and use the toolbar icon or **Alt Shift V**. If a shortcut conflicts, assign another in the browser's extension shortcuts page.
5. Start with **Targets**. Use the toolbar again or **Stop** to close. Reactivate after full navigation.

The manifest requests activeTab and scripting. No permanent site list, history permission, workspace endpoint or model API key is needed. The standalone extension supports local tab commands only. Guidance, missions, notes and screen capture are dashboard features. Use the built-in controller on the dashboard to avoid two overlays. Browser-internal pages, PDFs, extension stores and some restricted documents may refuse activation.

## New in 1.2

- **Hide area** is available after you freeze a frame or load a still. Select opposite corners of a rectangle. The pixels are replaced in the working frame. Clearing markers does not remove the mask. Finish or cancel a selection before saving.
- **Record** starts a fresh in-memory sequence. Perform and approve up to eight text edits or clicks, then run **End record** and **Replay**. Each edit still needs review. The commands refer to current page labels. Closing the session or navigating to a different page clears the sequence.
- Run `Fill {"Title":"Release checklist","Note":"Review first draft"}` on the practice form. Review the proposed fields, then confirm each replacement. Use the page's actual field labels. Up to eight edits are supported. Sensitive fields stay excluded.
- **Translate es**, **Translate fr** and **Translate hi** change supported page text. A compatible local browser translator can handle more words. Without it, a small built-in UI dictionary handles common English controls. **Original** reverts unchanged translated text.
- Type **Tabs** in the optional desktop extension or open the extension options. Grant the optional tabs permission to save sessions and tabGroups permission to group tabs. Groups are made by host for unpinned tabs in the current window. The session manager stores web URLs locally, including their query strings. Avoid saving sensitive URLs. Delete sessions in the same panel. Restoring a session opens the saved addresses in new tabs.
## New in 1.3

Try `Ghost Title then Save note` with the practice note controls. The path preview makes no edits. Use `Wait for Title` before typing, or use `Teach Publish`, choose the visible control, and confirm the name with Remember. If it moves or changes labels, select and confirm a proposed replacement. Teaching is session-only.

Use `Landmarks` or `Next heading` for keyboard focus and `Export table 1` for an XLSX download. See the [1.3 guide](Version13.md) for limits.

The desktop Chromium extension supports cross-tab steps. Activate VenomDive in each tab. Open the extension's options page in a full browser tab, choose Personal, Research or Development, then List tabs. Add one command per step. Start workflow switches to each selected tab and requests review before running the step. Cancel or a changed URL stops the chain. The options tab must stay open. Each profile keeps a separate list of saved sessions and steps. Saved sessions persist locally, steps last until this page closes and browser account cookies remain shared.
