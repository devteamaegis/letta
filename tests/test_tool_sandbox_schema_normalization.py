"""
Regression tests for letta-ai/letta#3319.

When a tool's args_json_schema has no "title" field, two code generators
previously disagreed on the default class name:

- datamodel-code-generator  → "Model"
- generate_model_from_args_json_schema  → "DynamicModel"

The generated sandbox script then referenced "DynamicModel" while the schema
imports defined "Model", causing:
    NameError: name 'DynamicModel' is not defined

Fix: in AsyncToolSandboxBase.generate_execution_script, both generators now
receive a copy of the schema with "title" injected as "ToolArgs" when absent.
"""

import pytest

from letta.functions.helpers import generate_model_from_args_json_schema
from letta.services.helpers.tool_execution_helper import add_imports_and_pydantic_schemas_for_args


# ---------------------------------------------------------------------------
# Unit: class name consistency after normalization
# ---------------------------------------------------------------------------


def _normalize(schema: dict) -> dict:
    """Mirror the normalization logic in AsyncToolSandboxBase."""
    normalized = dict(schema)
    if "title" not in normalized:
        normalized["title"] = "ToolArgs"
    return normalized


def test_no_title_dynamic_model_name_is_toolargs() -> None:
    """Without normalization, generate_model_from_args_json_schema returns 'DynamicModel'."""
    schema_no_title = {"type": "object", "properties": {}, "additionalProperties": False}
    # Baseline: the function still defaults to DynamicModel when there is no title
    model_raw = generate_model_from_args_json_schema(schema_no_title)
    assert model_raw.__name__ == "DynamicModel"

    # After normalization the name becomes "ToolArgs"
    model_normalized = generate_model_from_args_json_schema(_normalize(schema_no_title))
    assert model_normalized.__name__ == "ToolArgs"


def test_with_title_name_is_preserved() -> None:
    """When a title is already present normalization must not change it."""
    schema_with_title = {
        "type": "object",
        "title": "MyArgs",
        "properties": {"city": {"type": "string"}},
    }
    normalized = _normalize(schema_with_title)
    assert normalized["title"] == "MyArgs"
    model = generate_model_from_args_json_schema(normalized)
    assert model.__name__ == "MyArgs"


def test_datamodel_codegen_and_pydantic_agree_on_class_name() -> None:
    """
    After normalization, both generators must emit the same class name so that
    the sandbox script can reference the class without NameError.
    """
    schema = {"type": "object", "properties": {}, "additionalProperties": False}
    normalized = _normalize(schema)

    # Class name from the Pydantic create path
    pydantic_name = generate_model_from_args_json_schema(normalized).__name__

    # Class name emitted by datamodel-code-generator
    codegen_output = add_imports_and_pydantic_schemas_for_args(normalized)
    # The generated code looks like:  class ToolArgs(BaseModel): ...
    assert f"class {pydantic_name}(" in codegen_output, (
        f"datamodel-code-generator emitted:\n{codegen_output}\n"
        f"Expected class name '{pydantic_name}' (from Pydantic path) to be present."
    )


def test_normalization_does_not_mutate_original() -> None:
    """Normalization creates a new dict and must not modify the original schema."""
    original = {"type": "object", "properties": {}}
    _normalize(original)
    assert "title" not in original
