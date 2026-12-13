import os
from unittest.mock import Mock, call, patch

import pytest
from google.genai import errors

os.environ.setdefault("GEMINI_API_KEY", "test-key")
from app.services import gemini_fallback


def api_error(code):
    return errors.APIError(code, {"error": {"code": code, "message": "test"}})


@pytest.mark.parametrize("code", [429, 503])
def test_falls_back_for_quota_or_unavailability(code):
    client = Mock()
    response = object()
    client.models.generate_content.side_effect = [api_error(code), response]
    with patch.object(gemini_fallback, "GEMINI_MODEL", "primary"), patch.object(
        gemini_fallback, "GEMINI_MODEL2", "secondary"
    ):
        result, model = gemini_fallback.generate_content(client, contents="prompt", config="config")
    assert (result, model) == (response, "secondary")
    assert client.models.generate_content.call_args_list == [
        call(model="primary", contents="prompt", config="config"),
        call(model="secondary", contents="prompt", config="config"),
    ]


@pytest.mark.parametrize("code,fallback", [(400, "secondary"), (429, ""), (503, "primary")])
def test_does_not_retry_other_errors_or_missing_fallback(code, fallback):
    client = Mock()
    client.models.generate_content.side_effect = api_error(code)
    with patch.object(gemini_fallback, "GEMINI_MODEL", "primary"), patch.object(
        gemini_fallback, "GEMINI_MODEL2", fallback
    ), pytest.raises(errors.APIError):
        gemini_fallback.generate_content(client, contents="prompt")
    assert client.models.generate_content.call_count == 1


def test_primary_success_does_not_call_fallback():
    client = Mock()
    with patch.object(gemini_fallback, "GEMINI_MODEL", "primary"), patch.object(
        gemini_fallback, "GEMINI_MODEL2", "secondary"
    ):
        response, model = gemini_fallback.generate_content(client, contents="prompt")
    assert response is client.models.generate_content.return_value
    assert model == "primary"
    assert client.models.generate_content.call_count == 1


def test_fallback_failure_propagates():
    client = Mock()
    fallback_error = api_error(503)
    client.models.generate_content.side_effect = [api_error(429), fallback_error]
    with patch.object(gemini_fallback, "GEMINI_MODEL", "primary"), patch.object(
        gemini_fallback, "GEMINI_MODEL2", "secondary"
    ), pytest.raises(errors.APIError) as exc:
        gemini_fallback.generate_content(client, contents="prompt")
    assert exc.value is fallback_error
    assert client.models.generate_content.call_count == 2
