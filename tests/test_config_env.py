"""The .env reader must accept what Windows tools actually write."""

from __future__ import annotations

from sketch2sim import config


def test_load_dotenv_accepts_bom_utf16_quotes_and_comments(tmp_path, monkeypatch):
    cases = {
        "ascii.env": b"OPENAI_API_KEY=sk-ascii\n",
        "bom.env": "OPENAI_API_KEY=sk-bom\n".encode("utf-8-sig"),  # Notepad
        "utf16.env": "OPENAI_API_KEY=sk-utf16\n".encode(
            "utf-16"
        ),  # PowerShell 5.1 echo
        "quoted.env": b'export OPENAI_API_KEY="sk-quoted"  # trailing comment\n',
        "comment.env": b"# only a comment\nOPENAI_API_KEY=sk-inline # note\n",
    }
    expected = {
        "ascii.env": "sk-ascii",
        "bom.env": "sk-bom",
        "utf16.env": "sk-utf16",
        "quoted.env": "sk-quoted",
        "comment.env": "sk-inline",
    }
    for name, data in cases.items():
        path = tmp_path / name
        path.write_bytes(data)
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        loaded = config.load_dotenv(path)
        assert loaded == {"OPENAI_API_KEY": expected[name]}, name
    # an existing variable is never overridden
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env")
    assert config.load_dotenv(tmp_path / "ascii.env") == {}
    assert config.load_dotenv(tmp_path / "missing.env") == {}


def test_default_models_and_effort():
    """Haochen's table of 5 December 2026: GPT-6.2 Astra for the sketch readers and the
    harder code, GPT-6.2 Sol for the simpler code and the description validator, effort
    high; the embedding model is separate."""
    import re
    from pathlib import Path

    assert config.DEFAULT_VISION_MODEL == "gpt-6.2-astra"
    assert config.DEFAULT_CODE_MODEL == "gpt-6.2-sol"
    assert config.DEFAULT_REASONING_CODE_MODEL == "gpt-6.2-astra"
    assert config.DEFAULT_LIGHT_MODEL == "gpt-6.2-sol"
    assert config.DEFAULT_EMBEDDING_MODEL == "text-embedding-3-small"
    source = Path(config.__file__).read_text(encoding="utf-8")
    assert re.search(r'_env_str\("S2S_LLM_REASONING_EFFORT", "high"\)', source)


MODEL_VARIABLES = (
    "S2S_DESCRIPTOR_MODEL",
    "S2S_DESCRIPTION_VALIDATOR_MODEL",
    "S2S_EXTRACTOR_MODEL",
    "S2S_BASIS_MODEL",
    "S2S_INSTANTIATION_MODEL",
    "S2S_CONFIGURATION_MODEL",
    "S2S_FIXER_MODEL",
    "S2S_EMBEDDING_MODEL",
    "S2S_LLM_REASONING_EFFORT",
)


def test_the_fork_table_under_the_defaults(monkeypatch):
    """With no model or effort variable set and no .env file, the fork's seven roles run on
    two ids: four on gpt-6.2-astra and three on gpt-6.2-sol, at effort high (Haochen's table
    of 5 December 2026). The module is loaded afresh under its own name, so the imported
    ``config`` stays as it is."""
    import importlib.util
    from pathlib import Path

    for name in MODEL_VARIABLES:
        monkeypatch.delenv(name, raising=False)
    # load_dotenv reads no file
    monkeypatch.setattr(Path, "is_file", lambda self: False)
    spec = importlib.util.spec_from_file_location(
        "_config_under_the_defaults", config.__file__
    )
    fresh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fresh)
    assert fresh.model_table() == {
        "descriptor": "gpt-6.2-astra",
        "description_validator": "gpt-6.2-sol",
        "extractor": "gpt-6.2-astra",
        "basis": "gpt-6.2-sol",
        "instantiation": "gpt-6.2-sol",
        "configuration": "gpt-6.2-astra",
        "fixer": "gpt-6.2-astra",
        "embeddings": "text-embedding-3-small",
    }
    assert fresh.LLM_REASONING_EFFORT == "high"


def test_default_caps_and_timeout_fit_reasoning_effort_max():
    """At effort "max" the reasoning tokens count against the per-agent caps,
    so every cap leaves room for a long think, and a call may run long."""
    caps = {
        "descriptor": config.DESCRIPTOR_MAX_OUTPUT_TOKENS,
        "description_validator": config.DESCRIPTION_VALIDATOR_MAX_OUTPUT_TOKENS,
        "extractor": config.EXTRACTOR_MAX_OUTPUT_TOKENS,
        "basis": config.BASIS_MAX_OUTPUT_TOKENS,
        "instantiation": config.INSTANTIATION_MAX_OUTPUT_TOKENS,
        "configuration": config.CONFIGURATION_MAX_OUTPUT_TOKENS,
        "fixer": config.FIXER_MAX_OUTPUT_TOKENS,
    }
    assert all(cap >= 32000 for cap in caps.values()), caps
    # the cs7 descriptor used 27 325 output tokens (25 863 of them reasoning)
    assert caps["descriptor"] >= 2 * 27325
    assert caps["fixer"] == max(caps.values())  # it echoes the whole script
    assert config.LLM_TIMEOUT >= 3600
    assert config.LLM_MAX_RETRIES >= 3
