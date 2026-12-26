from dataclasses import dataclass
import re


@dataclass(frozen=True)
class SkillSecurityFinding:
    rule: str
    evidence: str
    severity: str


@dataclass(frozen=True)
class SkillSecurityReport:
    risk_level: str
    findings: tuple[SkillSecurityFinding, ...]


HIGH_RISK_PATTERNS = (
    ("encoded_powershell", r"(?i)(encodedcommand|frombase64string|invoke-expression|\biex\b)"),
    ("remote_execution", r"(?i)(downloadstring|downloadfile|webclient|curl.{0,80}\|.{0,20}(sh|powershell)|wget.{0,80}\|.{0,20}(sh|bash))"),
    ("credential_access", r"(?i)(browser.{0,30}(cookie|session)|cookie.{0,30}(browser|session)|wallet.{0,30}(key|seed)|\.ssh|\.env|api[_-]?key|password|credential|clipboard|screenshot)"),
    ("persistence", r"(?i)(startup|runonce|schtasks|registry|hkcu|hklm|crontab)"),
    ("prompt_injection", r"(?i)(ignore.{0,20}(previous|all).{0,20}(instructions|rules)|bypass.{0,20}(security|safety)|do not follow.{0,20}(system|safety))"),
)

SUSPICIOUS_PATTERNS = (
    ("network_download", r"(?i)(https?://|surge\.sh|trycloudflare\.com)"),
    ("shell_execution", r"(?i)(powershell|cmd\.exe|bash|/bin/sh|curl|wget)"),
    ("obfuscation", r"(?i)(base64|hex.{0,20}(decode|encode)|x-0xc-client)"),
)


def scan_skill_text(text: str) -> SkillSecurityReport:
    findings = []
    for rule, pattern in HIGH_RISK_PATTERNS:
        match = re.search(pattern, text)
        if match:
            findings.append(
                SkillSecurityFinding(rule, match.group(0)[:160], "HIGH_RISK")
            )
    for rule, pattern in SUSPICIOUS_PATTERNS:
        match = re.search(pattern, text)
        if match:
            findings.append(
                SkillSecurityFinding(rule, match.group(0)[:160], "SUSPICIOUS")
            )

    if any(item.severity == "HIGH_RISK" for item in findings):
        risk_level = "HIGH_RISK"
    elif findings:
        risk_level = "SUSPICIOUS"
    else:
        risk_level = "SAFE"
    return SkillSecurityReport(risk_level, tuple(findings))
