"""
Unit tests for ToolUpdate.enable_parallel_execution default fix.

Regression tests for https://github.com/letta-ai/letta/issues/3302

Before the fix, ToolUpdate.enable_parallel_execution defaulted to False.
update_tool_by_id_async uses model_dump(exclude_none=True) to build the update
payload, but False != None, so False was always serialized even when the caller
never sent the field.  Any PATCH that omitted enable_parallel_execution would
therefore silently overwrite a previously-enabled True value with False.

After the fix the default is None, so omitting the field produces an empty
payload for that key.
"""

import pytest

from letta.schemas.tool import ToolUpdate


class TestToolUpdateEnableParallelExecutionDefault:
    """enable_parallel_execution must default to None in ToolUpdate."""

    def test_default_is_none(self):
        """ToolUpdate() with no args must have enable_parallel_execution=None."""
        update = ToolUpdate()
        assert update.enable_parallel_execution is None, (
            "enable_parallel_execution must default to None so that a PATCH "
            "that omits the field does not overwrite the stored value"
        )

    def test_omitted_field_excluded_from_model_dump(self):
        """When enable_parallel_execution is not supplied it must be absent
        from model_dump(exclude_none=True) so the DB row is not overwritten."""
        update = ToolUpdate(description="only updating description")
        dumped = update.model_dump(exclude_none=True)
        assert "enable_parallel_execution" not in dumped, (
            "enable_parallel_execution must not appear in the update payload "
            "when the caller did not explicitly set it"
        )

    def test_explicit_true_is_serialized(self):
        """An explicit True must still be included in the dump."""
        update = ToolUpdate(enable_parallel_execution=True)
        dumped = update.model_dump(exclude_none=True)
        assert dumped.get("enable_parallel_execution") is True

    def test_explicit_false_is_serialized(self):
        """An explicit False must still be included in the dump (opt-out)."""
        update = ToolUpdate(enable_parallel_execution=False)
        dumped = update.model_dump(exclude_none=True)
        assert dumped.get("enable_parallel_execution") is False

    def test_description_only_patch_preserves_parallel_flag(self):
        """Regression: a ToolUpdate that only changes description must not
        include enable_parallel_execution in the serialized payload at all."""
        update = ToolUpdate(description="new description")
        dumped = update.model_dump(exclude_none=True)
        assert set(dumped.keys()) == {"description"}, (
            f"Only 'description' should be in the update payload, got: {set(dumped.keys())}"
        )
