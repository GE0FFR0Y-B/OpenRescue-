# OpenRescue — User guide (English)

> **Read first.** OpenRescue is a coordination support tool. It **does not replace** official emergency numbers and **promises no intervention or response time**. If anyone is in immediate danger, call the emergency services first.

*(Version française : [GUIDE_UTILISATEUR.md](GUIDE_UTILISATEUR.md) — it is the most detailed reference.)*

## 1. Quick start
```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt && python -m app.seed --demo
uvicorn app.main:app --reload --port 8000          # API + http://localhost:8000/docs
# second terminal
cd frontend && npm install && npm run dev           # http://localhost:5173
```
Demo accounts (all **fictitious**), password `Demo-Pass-2026`: `operator@`, `supervisor@`, `leader@`, `member@`, `admin@`, `auditor@` + `openrescue.test`.

## 2. Switching language
Use the **FR | EN** switch in the header, on every page. It applies instantly, is remembered on the device and saved in your profile once signed in. Everything is translated: menus, forms, errors, statuses, notifications, PDF exports and category/zone labels (admins enter both languages). Dates follow the chosen language and the configured time zone.

## 3. Reporter (citizen) — no account needed
1. Open **Report**. Read the emergency banner.
2. Choose a **category**, write a factual **description** (≥ 10 characters; no unnecessary personal/medical data).
3. Give a **location**: address/landmark, **Use my location** (explicit browser permission, never tracked), or click the **map** / search an address. The **accuracy** (exact / approximate / unknown) is shown. The map is optional: an address alone is enough.
4. Optionally add a photo/PDF (JPEG, PNG, WebP, PDF; 5 MB by default) and an email contact (consent required).
5. **Send**. The confirmation appears **only after the server has saved the report** and shows your **reference** and a **tracking code** — write it down, it is shown once.
6. **Track a report**: enter reference + code to see a simplified status (Received → Being checked → Being handled → Information requested → Resolved → Closed) and exchange messages with operators. You never see precise location, internal notes or teams.

## 4. Operator
- **Queue**: filter by keyword/status/category/priority/zone, sort by priority then age, auto-refresh every 20 s. `P2 ≈` = *suggested* priority (sorting aid only); `P2 ✔` = *validated* by an operator. No priority triggers an intervention.
- **Enter a received report** (phone etc.) with the same form; you get the tracking code to pass on.
- **Report page**: qualify (vulnerable person → precise coordinates hidden in non-operational views; unconfirmed information), validate priority, change status (reason mandatory for Cancelled / Resolved / Closed / reopening), handle **potential duplicates** (500 m / 3 h): *Link* or *Merge* (reason mandatory; **never automatic**), write 🔒 **internal notes** and ✉ **messages to the reporter** (strictly separate), download attachments (logged), read the full **history**.
- **Propose an assignment** to a team (report must be *Qualified*). The team sees nothing until a supervisor confirms.

## 5. Supervisor
Everything an operator does, plus: **confirm / cancel / reassign** assignments (reason mandatory), **resolve / close / reopen** reports, manage **teams**, **dashboard** (totals, pending, average first-handling and resolution times, by status/category/zone/day, load per team) and **CSV/PDF exports** (minimised: no description, contact or coordinates; logged). **Map**: clustered markers with priority labels, colour **and** text/shape per state group, details panel, and a **List** view that is also the automatic fallback if map tiles fail.

## 6. Team leader / member
You only see missions sent to **your** team. Leaders **Accept** / **Refuse** (reason), then update progress **Received → En route → On site → Done** (or **Unavailable**) and set team availability. Members have read-only access. Opening an unassigned report is denied and logged.

## 7. Administrator
**Administration** tabs: *Accounts* (create, change role, activate/deactivate, unlock, revoke sessions, reset MFA), *Categories* (FR/EN labels, default suggested priority), *Zones*, *Settings* (upload limits, allowed types, retention period, time zone, duplicate detection, email, displayed emergency numbers, anonymisation run), *Audit log* (filter + integrity check). Privilege changes require re-entering **your password** and are audited. Admins have no automatic access to sensitive reports.

## 8. Auditor
Read-only **masked** view (no contact, rounded coordinates, no attachments); every report view is logged. Access to aggregated dashboard, masked map and audit log.

## 9. Account & security
Password: ≥ 10 characters with upper case, lower case and a digit; 5 failures lock the account for 15 min; sessions expire after 30 min of inactivity and can be revoked remotely. **MFA (TOTP)**: *My profile → Enable MFA*, scan/enter the key in an authenticator app, then enter the 6-digit code. Mandatory for supervisors and administrators in production.

## 10. Notifications
Bell icon + *Notifications* page. Messages are neutral (no sensitive data) and de-duplicated; open the report to see details. Optional neutral email if enabled by an administrator.

## 11. Accessibility & degraded mode
WCAG 2.2 AA target: keyboard navigation, skip link, visible focus, high contrast, labelled forms, never colour alone, reduced-motion support, text alternative to the map. If the map or address search is down, reporting by text address still works. See `/status` for service health.

## 12. Rights by role
See the table at the end of the French guide (§13).
