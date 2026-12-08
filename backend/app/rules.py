"""Rôles, permissions, statuts et transitions (cahier des charges §5, §7.4, §8)."""

OPERATOR_PERMS = {"report.read", "report.qualify", "report.status", "report.message", "assign.propose",
                  "map.read", "team.read", "notif.read", "report.create"}
PERMISSIONS = {
    "operator": OPERATOR_PERMS,
    "supervisor": OPERATOR_PERMS | {"assign.confirm", "assign.reassign", "report.close", "dashboard.read",
                                    "export", "team.manage"},
    "team_leader": {"mission.read", "mission.update", "map.read", "notif.read"},
    "team_member": {"mission.read", "map.read", "notif.read"},
    "admin": {"admin.users", "admin.settings", "admin.reference", "team.read", "team.manage", "audit.read",
              "dashboard.read", "notif.read"},
    "auditor": {"report.read_masked", "audit.read", "dashboard.read", "map.read", "notif.read"},
}
ROLES = list(PERMISSIONS)
PRIVILEGED = {"admin", "supervisor"}  # MFA obligatoire si OR_REQUIRE_MFA_PRIVILEGED

STATUSES = ["new", "verifying", "qualified", "assigned", "in_progress", "awaiting_info",
            "resolved", "closed", "cancelled"]
PRIORITIES = ["P1", "P2", "P3", "P4"]
PROGRESS = ["received", "en_route", "on_site", "done", "unavailable"]
ACTIVE_ASSIGNMENT_STATES = ("sent", "accepted")

# statuts positionnables manuellement, par rôle ('assigned' et 'in_progress' découlent du workflow d'affectation)
MANUAL_TARGETS = {
    "operator": {"verifying", "qualified", "awaiting_info", "cancelled"},
    "supervisor": {"verifying", "qualified", "awaiting_info", "cancelled", "resolved", "closed"},
}
TRANSITIONS = {
    "new": {"verifying", "cancelled"},
    "verifying": {"qualified", "awaiting_info", "cancelled"},
    "awaiting_info": {"verifying", "qualified", "cancelled"},
    "qualified": {"verifying", "awaiting_info", "cancelled"},
    "assigned": {"awaiting_info", "cancelled", "resolved"},
    "in_progress": {"awaiting_info", "cancelled", "resolved"},
    "resolved": {"closed", "verifying"},   # verifying = réouverture contrôlée (superviseur)
    "closed": {"verifying"},               # réouverture contrôlée (superviseur + motif)
    "cancelled": {"verifying"},
}
REASON_REQUIRED = {"cancelled", "resolved", "closed"}  # RG-03 ; la réouverture exige aussi un motif
REOPEN_FROM = {"resolved", "closed", "cancelled"}

# Statut simplifié montré au déclarant
PUBLIC_STATUS = {"new": "received", "verifying": "checking", "qualified": "checking", "assigned": "handling",
                 "in_progress": "handling", "awaiting_info": "need_info", "resolved": "resolved",
                 "closed": "closed", "cancelled": "not_confirmed"}


def has(role: str, perm: str) -> bool:
    return perm in PERMISSIONS.get(role, set())


def allowed_transitions(role: str, status: str) -> list[str]:
    targets = MANUAL_TARGETS.get(role, set())
    out = []
    for t in TRANSITIONS.get(status, set()):
        if status in REOPEN_FROM and t == "verifying":
            if role == "supervisor":
                out.append(t)
        elif t in targets:
            out.append(t)
    return sorted(out)
