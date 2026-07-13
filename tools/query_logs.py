"""Mock log query tool. Returns deterministic log entries based on service and event type."""

MOCK_LOGS = {
    ("active_directory", "authentication_failure"): (
        "AD Log [07:43:12]: User jsmith — LOGON_FAILURE — reason: password_expired — "
        "last_password_set: 95_days_ago — account_status: locked_after_3_failures"
    ),
    ("active_directory", "group_membership"): (
        "AD Groups for user: [Domain_Users, VPN_Users, ProjectViewer] — "
        "ProjectEditor role expired: 3_days_ago — requires renewal via access request system"
    ),
    ("active_directory", "account_lockout"): (
        "AD Log [08:15:33]: Account LOCKED — user: current_user — "
        "failed_attempts: 5 — lockout_time: 08:15:33 — auto_unlock: 08:45:33 — "
        "identity_verified: manager_email_confirmed"
    ),
    ("active_directory", "login_from_external_ip"): (
        "AD Audit [last_24h]: 3 successful logins from external IP 185.220.101.47 (TOR exit node) — "
        "user: jdoe — times: 14:22, 16:45, 19:03 — locations: Romania, Netherlands, Germany"
    ),
    ("vpn_gateway", "connection_attempt"): (
        "VPN Log [08:01:44]: User connection FAILED — error: CREDENTIALS_STALE — "
        "last_password_change: 2_days_ago — cached_credentials_date: 5_days_ago — "
        "recommendation: clear_credential_cache"
    ),
    ("endpoint_monitoring", "cpu_memory_usage"): (
        "Endpoint [last_2h]: Process TiWorker.exe CPU 87% — WUDFHost.exe CPU 12% — "
        "Windows Update KB5041578 downloading (2.3GB) — estimated_completion: 90_minutes — "
        "disk_free: 34% — RAM_usage: 62%"
    ),
    ("endpoint_monitoring", "application_crash"): (
        "Crash Log [09:12:05]: Teams.exe crashed — error: MODULE_NOT_FOUND VCRUNTIME140.dll — "
        "Intel_graphics_driver: 30.0.101.2001 — VC++_installed: none_detected — "
        "OS: Windows_11_22H2"
    ),
    ("endpoint_monitoring", "driver_event"): (
        "Driver Log [yesterday_14:32]: KB5034763 installed — Intel Iris Xe Graphics driver version: "
        "30.0.101.1994 — WARNING: driver below minimum required 31.0.101.4146 for this update — "
        "display_flickering_reports: 3"
    ),
    ("endpoint_monitoring", "docker_network"): (
        "Docker Log [today]: Docker Desktop upgraded to 4.35 — network_driver changed: bridge -> overlay — "
        "DNS resolution failures: 47 in last 2h — affected containers: all — "
        "host_connectivity: OK — proxy_configured: NO"
    ),
    ("file_server", "connection_request"): (
        "File Server Log [09:23:11]: User — Z_drive_connection FAILED — "
        "client_ip: 192.168.100.42 (home_network — NOT on VPN) — "
        "FSSRV01_status: ONLINE — recommendation: connect_to_VPN_first"
    ),
    ("print_server", "printer_status"): (
        "Print Server Log [07:45:00]: HP_LaserJet_4B — STATUS: OFFLINE — "
        "firmware_version: 2.1.3 — spooler_status: DEADLOCK_DETECTED — "
        "stuck_jobs: 12 — last_online: yesterday_18:30"
    ),
    ("project_portal", "access_denied"): (
        "Portal Log [09:01:15]: Access DENIED — user: current_user — "
        "resource: /finance/projects — role: ProjectEditor — "
        "role_expiry: 3_days_ago — last_renewal: 12_months_ago"
    ),
    ("hr_system", "new_hire_record"): (
        "HR System: New hire record found — name: Sarah Chen — email: sarah.chen@corp.com — "
        "start_date: Monday — department: Engineering — manager: j.manager@corp.com — "
        "AD_account: auto_provisioned_on_start_date — licenses: PENDING_MANUAL_ASSIGNMENT"
    ),
    ("db_server", "connection_error"): (
        "DB Log [last_3_days]: Intermittent TCP connection drops — frequency: 3-4x/day — "
        "duration: 30-60s each — error: TCP_KEEPALIVE_TIMEOUT — "
        "connection_pool: normal — DB_CPU: 23% — DB_memory: 61%"
    ),
    ("network_infrastructure", "firewall_change_log"): (
        "Change Log [3_days_ago 02:14 UTC]: Firewall rule update deployed — "
        "TCP_idle_timeout changed: 3600s -> 300s — change_by: netops@corp.com — "
        "ticket: CHG-4421 — affected_services: ALL_TCP_connections"
    ),
    ("network_infrastructure", "floor7_switch_status"): (
        "Network Inventory: Floor 7 switches (SW-F7-01, SW-F7-02) — "
        "status: PROVISIONED_BUT_NOT_ACTIVATED — VLANs: NOT_ASSIGNED — "
        "ports: 48 available — last_check: 6_months_ago — "
        "action_required: enable ports + assign VLANs to match Floor 3 config"
    ),
    ("sharepoint", "permission_change"): (
        "SharePoint Audit [today 08:42]: DLP Policy 'Sensitive-Finance' TRIGGERED — "
        "files_quarantined: 34 — folder: Finance-Confidential — "
        "trigger_reason: PII_pattern_detected_in_bulk_upload — "
        "access_suspended: pending_security_review"
    ),
    ("dlp_policy", "policy_trigger"): (
        "DLP Log [today 08:42:17]: Policy 'Sensitive-Finance' TRIGGERED — "
        "action: QUARANTINE — files: 34 — user: finance_admin — "
        "PII_patterns_found: SSN, credit_card_numbers — review_required: YES"
    ),
    ("dlp_policy", "data_transfer_jdoe"): (
        "DLP Log [last_72h]: User jdoe — Dropbox uploads: 47.3GB — "
        "files: 2847 items including finance_reports, customer_data, source_code — "
        "DLP_exception: ACTIVE (granted_6_months_ago by manager_p.jones who_has_since_left) — "
        "policy_bypass: YES"
    ),
    ("docker_registry", "service_error"): (
        "Registry Log [today 09:18]: registry.corp.internal:5000 — "
        "ERROR: ENOSPC no space left on device — push operations: FAILING — "
        "pull operations: FAILING — service_status: RUNNING_BUT_ERRORING"
    ),
    ("infrastructure_monitoring", "disk_alert"): (
        "ALERT [09:15 AM today]: REGSRV01 disk /var/lib/registry — "
        "usage: 97% (485GB / 500GB) — threshold: 80% — "
        "cause: untagged image accumulation (no GC run in 60 days) — "
        "action_required: run registry garbage-collect immediately"
    ),
    ("sso_platform", "active_sessions"): (
        "SSO Audit [jdoe last_24h]: Active sessions from: "
        "185.220.101.47 (TOR — Romania), 185.220.101.89 (TOR — Germany) — "
        "apps_accessed: SharePoint, GitHub, Jira, AWS_console — "
        "session_tokens: 4 active — MFA: bypassed_via_remembered_device"
    ),
    ("siem", "exfiltration_detail_jdoe"): (
        "SIEM Alert [HIGH]: Data exfiltration pattern — user: jdoe — "
        "destination: api.dropboxapi.com — volume: 47.3GB over 72h — "
        "peak_transfer: 8.2GB/h at 02:00 AM (outside business hours) — "
        "file_types: .xlsx, .pdf, .py, .sql, .zip — correlated_with: resignation_4_days_ago"
    ),
    ("network_infrastructure", "dns_query"): (
        "DNS Log [today]: Container DNS queries from host_ip failing — "
        "queries_to_8.8.8.8: 0 (no external DNS configured) — "
        "overlay_network_DNS: resolving_only_internal_docker_names — "
        "host_DNS: working — recommendation: add external DNS to daemon.json"
    ),
}


def query_logs(service: str, event_type: str) -> str:
    """Query system logs for a specific service and event type. Returns relevant log entries."""
    key = (service.lower(), event_type.lower())
    if key in MOCK_LOGS:
        return MOCK_LOGS[key]
    return f"No log entries found for service='{service}' event_type='{event_type}' in the last 24 hours."
