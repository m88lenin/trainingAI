# Skill Release Checklist

1. Update `SKILL.md` version and release metadata.
2. Run `python -m pytest tests/test_skills.py tests/test_skill_security.py tests/test_skill_permissions.py tests/test_skill_feedback_loop.py tests/test_skill_trigger_eval.py tests/test_agent_role_skills.py`.
3. Review static security findings and allowed-tools.
4. Update `skills/manifest.json`.
5. Update `CHANGELOG.md`.
6. Run `python -m pytest tests/test_prompt_roles.py tests/test_sanitizer.py`.
7. Run a full workflow and attach the trace JSON.
8. Only then tag or distribute the release.
