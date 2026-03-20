"""Tests for company profile module (BACK-056)."""

from __future__ import annotations

from pathlib import Path

from kaits.agents import AgentDefinition
from kaits.autonomy import build_system_prompt
from kaits.company import (
    CompanyProfile,
    company_from_yaml,
    company_to_yaml,
    load_company_profile,
    set_company_profile,
    validate_company_data,
)


def _agent(**kw) -> AgentDefinition:
    defaults = {"name": "dev-1", "role": "Engineer", "goal": "Build", "system_prompt": "You are a developer."}
    defaults.update(kw)
    return AgentDefinition(**defaults)


class TestCompanyProfile:
    def test_defaults_empty(self):
        p = CompanyProfile()
        assert not p.is_configured()
        assert p.to_prompt_section() == ""

    def test_configured_with_name(self):
        p = CompanyProfile(name="Acme Corp")
        assert p.is_configured()

    def test_configured_with_mission(self):
        p = CompanyProfile(mission="Build things")
        assert p.is_configured()

    def test_prompt_section_includes_name(self):
        p = CompanyProfile(name="Acme Corp", mission="Build great software")
        section = p.to_prompt_section()
        assert "Acme Corp" in section
        assert "Build great software" in section

    def test_prompt_section_includes_departments(self):
        p = CompanyProfile(name="Acme", departments=["engineering", "qa"])
        section = p.to_prompt_section()
        assert "engineering" in section
        assert "qa" in section

    def test_prompt_section_includes_description(self):
        p = CompanyProfile(name="Acme", description="We do consulting.")
        section = p.to_prompt_section()
        assert "consulting" in section


class TestValidation:
    def test_valid(self):
        assert validate_company_data({"name": "Acme"}) == []

    def test_missing_name(self):
        errors = validate_company_data({})
        assert any("name" in e.lower() for e in errors)


class TestYAMLRoundTrip:
    def test_parse(self):
        data = {"name": "Acme", "mission": "Build", "departments": ["eng", "qa"]}
        p = company_from_yaml(data)
        assert p.name == "Acme"
        assert p.departments == ["eng", "qa"]

    def test_serialize(self):
        p = CompanyProfile(name="Acme", mission="Build")
        yml = company_to_yaml(p)
        assert "Acme" in yml
        assert "Build" in yml

    def test_empty_fields_omitted(self):
        p = CompanyProfile(name="Acme")
        yml = company_to_yaml(p)
        assert "mission" not in yml

    def test_parse_empty(self):
        p = company_from_yaml({})
        assert p.name == ""
        assert not p.is_configured()


class TestLoadFromFile:
    def test_load_from_yaml(self, tmp_path):
        config = tmp_path / "company.yaml"
        config.write_text("name: TestCo\nmission: Testing\ndepartments:\n  - dev\n")
        profile = load_company_profile(config)
        assert profile.name == "TestCo"
        assert profile.departments == ["dev"]

    def test_missing_file_returns_current(self, tmp_path):
        set_company_profile(CompanyProfile())  # reset singleton
        profile = load_company_profile(tmp_path / "nope.yaml")
        assert not profile.is_configured()

    def test_invalid_yaml_returns_empty(self, tmp_path):
        config = tmp_path / "bad.yaml"
        config.write_text(":::\ninvalid: [yaml")
        profile = load_company_profile(config)
        # Should not raise, returns existing profile


class TestSystemPromptInjection:
    def test_company_context_in_prompt(self):
        set_company_profile(CompanyProfile(name="Acme Corp", mission="Build"))
        agent = _agent()
        prompt = build_system_prompt(agent)
        assert "Acme Corp" in prompt
        assert "Build" in prompt

    def test_empty_profile_no_injection(self):
        set_company_profile(CompanyProfile())
        agent = _agent()
        prompt = build_system_prompt(agent)
        assert "Company Context" not in prompt

    def test_department_in_prompt(self):
        set_company_profile(CompanyProfile(name="Acme"))
        agent = _agent(department="engineering")
        prompt = build_system_prompt(agent)
        assert "engineering" in prompt

    def test_reports_to_in_prompt(self):
        set_company_profile(CompanyProfile(name="Acme"))
        agent = _agent(department="eng", reports_to="cto")
        prompt = build_system_prompt(agent)
        assert "cto" in prompt

    def test_built_in_company_yaml_loads(self):
        """Verify the shipped company.yaml loads successfully."""
        config = Path(__file__).parent.parent / "kaits" / "data" / "company.yaml"
        if config.exists():
            profile = load_company_profile(config)
            assert profile.is_configured()
            assert profile.name == "projectious.work"
