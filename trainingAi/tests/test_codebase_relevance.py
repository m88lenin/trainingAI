from ai_req_workflow.agents.codebase_relevance import (
    extract_relevant_segments,
    rank_codebase_items,
    relevant_codebase_context,
)


def test_rank_codebase_items_prefers_query_relevant_file():
    contents = [
        {"path": "README.md", "text": "General project notes"},
        {"path": "auth_service.py", "text": "def login(user): return user"},
        {"path": "calculator.py", "text": "def add(left, right): return left + right"},
    ]
    ranked = rank_codebase_items(contents, "login authentication user", max_files=2)
    assert ranked[0].path == "auth_service.py"


def test_extract_relevant_segments_uses_middle_and_end_context():
    text = "\n".join([
        "imports",
        "class Other:",
        "    pass",
        "class AuthService:",
        "    def login(self, user):",
        "        return user",
        "class Last:",
        "    def final_method(self):",
        "        return 'important end'",
    ])
    result = extract_relevant_segments(
        text,
        "login user",
        max_chars=120,
    )
    assert "login" in result
    assert "important end" not in result


def test_extract_relevant_segments_can_use_relevant_middle_and_end():
    text = "\n".join([
        "imports",
        "class Other:",
        "    pass",
        "class AuthService:",
        "    def login(self, user):",
        "        return user",
        "class Last:",
        "    def final_method(self):",
        "        return 'important end'",
    ])
    result = extract_relevant_segments(
        text,
        "final_method important end",
        max_chars=120,
    )
    assert "final_method" in result
    assert "important end" in result


def test_relevant_codebase_context_returns_top_files_and_segments():
    contents = [
        {"path": "README.md", "text": "General project notes"},
        {"path": "auth_service.py", "text": "def login(user):\n    return user"},
        {"path": "calculator.py", "text": "def add(left, right):\n    return left + right"},
    ]
    kept, details = relevant_codebase_context(
        contents,
        "login authentication user",
        max_files=1,
        max_chars_per_file=100,
    )
    assert kept[0]["path"] == "auth_service.py"
    assert kept[0]["relevance_score"] > 0
    assert details["ranked_files"] == ["auth_service.py"]
