from dataclasses import dataclass
from pathlib import Path
import re
from ai_req_workflow.skills.security import scan_skill_text


@dataclass(frozen=True)
class Skill:
    name: str
    trigger: str
    body: str
    contract: str
    few_shot: str
    path: Path
    source: str
    allowed_tools: tuple[str, ...]
    workflow: tuple[str, ...]
    output_fields: tuple[str, ...]
    version: str
    release: str


def load_skill(path: Path) -> Skill:
    text = path.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not match:
        raise ValueError(f"SKILL.md must contain YAML frontmatter: {path}")
    frontmatter = match.group(1)
    name_match = re.search(r"^name:\s*(.+)$", frontmatter, re.M)
    trigger_match = re.search(r"^trigger:\s*(.+)$", frontmatter, re.M)
    if not name_match or not trigger_match:
        raise ValueError(f"SKILL.md requires name and trigger: {path}")
    source_match = re.search(r"^source:\s*(.+)$", frontmatter, re.M)
    tools_match = re.search(r"^allowed-tools:\s*(.+)$", frontmatter, re.M)
    version_match = re.search(r"^version:\s*(.+)$", frontmatter, re.M)
    release_match = re.search(r"^release:\s*(.+)$", frontmatter, re.M)
    source = source_match.group(1).strip() if source_match else "unknown"
    allowed_tools = tuple(
        item.strip()
        for item in (tools_match.group(1).strip() if tools_match else "").split(",")
        if item.strip()
    )
    workflow = tuple(
        line.strip()[2:].strip()
        for line in match.group(2).splitlines()
        if re.match(r"^\d+\.\s+", line.strip())
    )
    schema_match = re.search(
        r"(?ms)^## Output schema\s*\n(.*?)(?=^## |\Z)",
        match.group(2),
    )
    output_fields = tuple(
        re.findall(r"`([a-z_]+)`", schema_match.group(1))
    ) if schema_match else ()
    few_shot_match = re.search(
        r"(?ms)^## Few-shot\s*\n(.*?)(?=^## |\Z)",
        match.group(2),
    )
    if few_shot_match:
        few_shot = few_shot_match.group(1).strip()
        contract = match.group(2)[: few_shot_match.start()].strip()
    else:
        few_shot = ""
        contract = match.group(2).strip()
    security = scan_skill_text(text)
    if security.risk_level != "SAFE":
        evidence = "; ".join(
            f"{item.rule}:{item.evidence}" for item in security.findings
        )
        raise ValueError(
            f"Skill failed static security check ({security.risk_level}): "
            f"{path} [{evidence}]"
        )
    return Skill(
        name=name_match.group(1).strip(),
        trigger=trigger_match.group(1).strip(),
        body=match.group(2).strip(),
        contract=contract,
        few_shot=few_shot,
        path=path,
        source=source,
        allowed_tools=allowed_tools,
        workflow=workflow,
        output_fields=output_fields,
        version=version_match.group(1).strip() if version_match else "0.0.0",
        release=release_match.group(1).strip() if release_match else "unknown",
    )


def skill_triggered(skill: Skill, intent: str) -> bool:
    return any(token in intent.lower() for token in skill.trigger.lower().split("|"))


def enforce_allowed_tools(skill: Skill, requested_tools: tuple[str, ...]) -> None:
    denied = set(requested_tools) - set(skill.allowed_tools)
    if denied:
        raise PermissionError(
            f"Skill {skill.name} is not allowed to use tools: {', '.join(sorted(denied))}"
        )

