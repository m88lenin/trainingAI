def reconcile_results(requirement: dict, codebase: dict) -> dict:
    conflicts = []
    if requirement.get("ambiguities"):
        conflicts.append("Requirement ambiguities require user clarification")
    if codebase.get("risks"):
        conflicts.extend(codebase["risks"])
    return {
        "requirement": requirement,
        "codebase": codebase,
        "conflicts": conflicts,
        "clarifying_questions": requirement.get("clarifying_questions", []),
    }
