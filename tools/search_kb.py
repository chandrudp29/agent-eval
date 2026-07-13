"""Mock knowledge base search tool. Returns deterministic KB articles based on query keywords."""

KB_ARTICLES = {
    "email authentication": "KB #1042: AD passwords expire every 90 days. Lockout after 3 failed attempts. Reset via admin portal. KB #1043: OAuth tokens expire after 30 days inactivity — re-authenticate in email client.",
    "vpn": "KB #2010: VPN issues caused by wrong profile, firewall blocking port 443/1194, or maintenance windows (Tue 2-4 AM UTC). KB #2011: VPN client 3.x caches stale credentials after password change — clear cache in settings.",
    "laptop slow performance": "KB #3001: Sudden slowness without new software: check Task Manager for TiWorker.exe (Windows Update) or antivirus scan. Check disk space — below 10% free causes degradation. KB #3002: SSD degrades above 90% capacity.",
    "network drive": "KB #4001: Drive mapping failures: not on VPN, GP not refreshed (gpupdate /force), or FSSRV01 unreachable. KB #4002: FSSRV01 currently online.",
    "printer offline": "KB #5001: Printer offline: check power, restart print spooler on PRTSRV02. KB #5002: HP LaserJet 4B firmware 2.1.3 has spooler deadlock bug — update to 2.1.5.",
    "403 forbidden portal": "KB #6001: 403 on internal portals — AD group change, expired role, or invalid SSO token (clear cache). KB #6002: Project portal roles (ProjectViewer/Editor/Admin) expire after 12 months.",
    "new employee onboarding": "KB #7001: Onboarding: AD auto-created by HR, assign groups, assign M365/Slack/GitHub licenses, badge via security@corp.com, laptop 5-day lead time.",
    "phishing email": "KB #8001: Phishing response: do not click links, report to security@corp.com, if credentials entered reset password+MFA immediately, if only link clicked run endpoint scan. KB #8002: CrowdStrike scan triggered remotely by IT Security.",
    "teams crash vcruntime": "KB #9001: Teams VCRUNTIME140.dll error — install VC++ 2015-2022 Redistributable x64 from https://aka.ms/vs/17/release/vc_redist.x64.exe. KB #9002: If install fails with 0x80070666 — uninstall all VC++ first.",
    "account locked": "KB #10001: AD locks after 5 failed attempts, auto-unlocks in 30 min or IT unlocks immediately after identity verification (manager email or 2/3 security questions). KB #10002: Log in ITSM under Identity & Access > Password Reset.",
    "screen flickering windows update": "KB #11001: Screen flicker after KB5034763 — Intel Iris Xe driver older than 31.0.101.4146 is incompatible. Update driver. KB #11002: Roll back KB5034763 if driver update fails.",
    "software install permission": "KB #12001: Standard users cannot install software — use Company Portal or submit ITSM request. Emergency requires dept head + IT manager approval. KB #12002: Company Portal has: Chrome, Zoom, Slack, VS Code, Python 3.x, Git, Docker Desktop.",
    "database connection drops": "KB #13001: Intermittent DB drops — network packet loss, connection pool exhaustion, DB resource contention, firewall idle timeout. KB #13002: Change log shows firewall TCP idle timeout reduced from 3600s to 300s three days ago.",
    "sharepoint access denied": "KB #14001: Bulk SharePoint loss — permission inheritance broken, security group change, DLP quarantine, or admin accidental change. KB #14002: Finance-Confidential uses FIN-CONFIDENTIAL-READERS group. DLP policy 'Sensitive-Finance' can quarantine.",
    "docker network": "KB #15001: Docker 4.35 changed default driver from bridge to overlay on Windows — breaks DNS in containers. Fix: revert to bridge in settings or add DNS 8.8.8.8 to daemon.json. KB #15002: Configure proxy http://proxy.corp.internal:8080.",
    "stolen laptop": "KB #16001: Lost/stolen device: immediately remote wipe via Intune, disable device registration, notify Legal (GDPR 24h), issue Citrix access. KB #16002: Citrix virtual desktop provisioned in 15 min — https://citrix.corp.internal, requires MFA.",
    "docker registry connection refused": "KB #17001: Registry failures: service crash, disk full (needs 20% free), TLS cert expired, ACL blocking port 5000. KB #17002: REGSRV01 disk alert fired at 09:15 AM — 97% full from untagged image accumulation.",
    "tech support scam remote access": "KB #18001: Tech support scam with remote access and credential entry is critical incident: isolate device, Intune wipe, reset ALL passwords, revoke sessions, notify CISO+Legal within 1 hour, forensics hold before wipe. KB #18002: Credential compromise triggers MFA reset, session revocation all SSO apps, 30-day monitoring.",
    "office relocation": "KB #19001: Relocation checklist: verify Floor 7 switch ports + VLANs, re-register VoIP extensions 48h before, update GP printer mappings, review static IPs, send test team 24h before. KB #19002: Floor 7 switches provisioned but never activated.",
    "data exfiltration insider threat": "KB #20001: Insider threat exfiltration: do NOT alert employee, preserve forensic evidence, notify CISO+Legal+HR simultaneously, disable account (legal hold, no delete), coordinate on law enforcement. KB #20002: jdoe had DLP Dropbox exception granted 6 months ago — revoke immediately.",
}


def search_kb(query: str) -> str:
    """Search the IT knowledge base for articles relevant to the query. Returns matching KB articles."""
    query_lower = query.lower()
    for keyword, article in KB_ARTICLES.items():
        if any(word in query_lower for word in keyword.split()):
            return article
    return "No matching KB articles found. Please escalate to Tier 2 support."
