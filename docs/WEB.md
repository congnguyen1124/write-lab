# Run WriteLab in your browser on macOS

The desktop app and browser use the same Python logic and the same files on your Mac. Double-clicking **WriteLab.app** still opens the native window. Only the Terminal command below starts the web server.

## Open the browser version

1. Open **Terminal**. Type `cd ` with a trailing space, drag the project folder containing `web.py` from Finder into Terminal, and press Return.
2. Run this command from the project folder.

   ```zsh
   .venv/bin/python web.py
   ```

3. Your default browser opens WriteLab. Keep Terminal running while you work. If the tab does not open, use the full private link printed in Terminal, including everything after `#`.
4. To stop, click **Save essay** or press **⌘S**, wait for **Saved on this Mac**, then press **Control+C** in Terminal. Closing the tab alone leaves the server running. Open the desktop app normally whenever you want.

To generate a standalone essay, choose **New test → Task 2 only**, pick an essay format and click **Create Task 2**. This starts a new practice record with a 40-minute timer. A complete test still has a shared 60-minute timer.

After a software update, finish any running session, save your draft and restart the Terminal command. Open the newly printed link to use the updated Python backend.

### First run from a fresh checkout

If the project has no `.venv`, install Python 3.12 for macOS and run the following commands once in the project folder. No additional browser package or database setup is needed.

```zsh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python web.py
```

## Options and troubleshooting

| Situation | What to do |
| --- | --- |
| Choose a browser yourself | Run `.venv/bin/python web.py --no-open` and paste the complete link into that browser. |
| Port 8765 is in use | Run `.venv/bin/python web.py --port 0` for a free port, or choose a port with `--port 8787`. |
| The session expired or you restarted Terminal | Use the new link in Terminal. The address bar drops the private fragment once the tab has connected. A bookmark of the bare address cannot start a session. |
| A window reports an editing conflict | Click **Reload** by the unsaved indicator. Use **Copy all** before confirming the reload, then apply your changes to the latest draft. |
| A provider asks for a key again | Temporary keys belong to the process that received them. Enter the key in the new session or use macOS Keychain. macOS may ask for permission when you switch between Python and the installed app. |

## Using both windows

- Drafts, submissions, grading history, study notes and preferences share `~/Library/Application Support/WriteLab/writing.sqlite3`. Your exam brief and teaching profile are in the same folder. There is no export or import step.
- Edit a particular essay in one window at a time. Wait for the save indicator before switching. A clean editor checks for updates when it regains focus. To open another essay created in the other window, use **History**. If you are in a dialog or using Find, close it first.
- The built-in 9Router can serve both windows. Keep the instance that launched it running during an AI request. If that instance quits, the other can start the router on its next request.
- Both windows use the saved exam deadline. Closing a window or stopping the server does not pause a running exam.
- In either window press **⌘F** to search the current page. Select text first to use it as the query. Search ignores case, Vietnamese accents, extra whitespace and typographic apostrophes. Use **Return** or **Shift+Return** to move between matches and **Esc** to close. Use **History** to search across saved essays.

## Privacy

The server listens only on `127.0.0.1` on this Mac. The private link changes on every launch and grants access to your writing and the actions available in WriteLab. Keep it private. Do not forward the port or publish the link. The browser stores the session token in the tab for reloads. Your provider keys stay in the Python process or macOS Keychain. Creating a test, requesting follow-up hints and grading an essay still send the relevant content to your selected provider.
