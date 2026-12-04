RAIDEN 640-423-20 OTC WIP Dashboard (Sequential ML -> HP/PT + Fail-to-Debug + Weekly Audit Log)
====================================================================================================

Test Sequence & Debug Routing Rules:
1. ML runs FIRST at all times. HP and PT remain locked until ML is marked PASS.
2. Once ML = PASS, HP and PT both unlock and can be run in any order.
3. If either HP or PT is marked FAIL, the remaining test is automatically marked "Not Needed (HP/PT Fail)" because the board goes straight to debug (if it was previously PASS, that PASS result is preserved).
4. If ML is un-passed, HP and PT automatically lock and clear.

How to Start (silent - no CMD / console window):
1. Double-click "RAIDEN WIP Server.lnk"  <- recommended, completely windowless
   or double-click "start_wip_server_silent.vbs"
2. The server starts hidden in the background and the dashboard opens in your browser.
3. If the server is already running, the launcher just opens the dashboard again
   (it never starts a second copy).
4. To stop the server, double-click "stop_wip_server_silent.vbs".
   (The old start_wip_server.bat still works, but a .bat always flashes a console
   window for a split second before handing off to the silent launcher.)

Optional - start automatically when you log in to Windows:
1. Press Win+R, type  shell:startup  and press Enter.
2. Copy a shortcut of "RAIDEN WIP Server.lnk" into that folder.

Files Included:
1. RAIDEN WIP Server.lnk       - Silent launcher shortcut (double-click to run, no console).
2. start_wip_server_silent.vbs - Silent launcher: starts Python hidden, opens dashboard, writes server_console.log.
3. stop_wip_server_silent.vbs  - Stops the server running on port 8080.
4. start_wip_server.bat        - Legacy launcher; hands off to the silent launcher.
5. server.py                   - Python 3 backend + sequential/debug gate validation + smart WIP merge + event logger.
6. index.html                  - Muji Industrial Minimalist WIP board + Outlook Shift Report + Weekly Audit Report.
7. wip_state.json              - Auto-created on first run to store current station states and archived SN history.
8. wip_event_log.jsonl         - Auto-created append-only audit log recording every station click, note, entry, exit, and sync.
9. server_console.log          - Auto-created; only has content if the server prints output or crashes (check here if the page will not open).

Server notes:
- Dashboard: http://localhost:8080 (other PCs on the floor LAN use http://<THIS_PC_IP>:8080)
- If the page does not open, check server_console.log, then make sure Python 3 is installed.
