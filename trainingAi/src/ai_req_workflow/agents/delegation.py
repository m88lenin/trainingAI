from dataclasses import dataclass


@dataclass(frozen=True)
class SubagentContract:
    name: str
    input_fields: tuple[str, ...]
    output_fields: tuple[str, ...]
    allowed_tools: tuple[str, ...]


SUBAGENT_CONTRACTS = {
    "requirement_analyst": SubagentContract(
        name="requirement_analyst",
        input_fields=("requirement_path",),
        output_fields=("functional_requirements", "ambiguities", "evidence"),
        allowed_tools=("read", "rag"),
    ),
    "coder": SubagentContract(
        name="coder",
        input_fields=("proposal", "feedback", "requirement"),
        output_fields=("files", "change_rationale"),
        allowed_tools=("read", "write"),
    ),
    "reviewer": SubagentContract(
        name="reviewer",
        input_fields=("files", "requirement"),
        output_fields=("passed", "issues", "evidence"),
        allowed_tools=("read", "execute"),
    ),
}


def validate_subagent_contract(
    contract_name: str,
    input_data: dict,
    output_data: dict | None = None,
) -> None:
    try:
        contract = SUBAGENT_CONTRACTS[contract_name]
    except KeyError as exc:
        raise ValueError(f"Unknown subagent contract: {contract_name}") from exc
    missing_input = set(contract.input_fields) - set(input_data)
    if missing_input:
        raise ValueError(
            f"{contract_name} input missing fields: "
            f"{', '.join(sorted(missing_input))}"
        )
    if output_data is None:
        return
    missing_output = set(contract.output_fields) - set(output_data)
    if missing_output:
        raise ValueError(
            f"{contract_name} output missing fields: "
            f"{', '.join(sorted(missing_output))}"
        )
