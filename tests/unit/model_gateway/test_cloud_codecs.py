import pytest

from nina.integrations.ai.providers.cloud import cloud_reply, cloud_request

MESSAGES = [
    {"role": "system", "content": "You are Nina."},
    {"role": "user", "content": "First question"},
    {"role": "assistant", "content": "First answer"},
    {"role": "user", "content": "Follow-up"},
]
KEY = "test-credential-not-a-real-key"


@pytest.mark.parametrize(
    ("provider", "base"),
    [
        ("openai", "https://api.openai.com/v1"),
        ("groq", "https://api.groq.com/openai/v1"),
        ("openrouter", "https://openrouter.ai/api/v1"),
        ("together", "https://api.together.ai/v1"),
        ("deepseek", "https://api.deepseek.com"),
        ("mistral", "https://api.mistral.ai/v1"),
    ],
)
def test_openai_compatible_request_uses_verified_vendor_origin(provider, base):
    url, headers, payload = cloud_request(provider, "", "vendor/model", KEY, MESSAGES)
    assert url == base + "/chat/completions"
    assert headers["Authorization"] == "Bearer " + KEY
    assert payload == {"model": "vendor/model", "messages": MESSAGES, "stream": False}


@pytest.mark.parametrize(
    "provider",
    [
        "openai",
        "groq",
        "openrouter",
        "together",
        "deepseek",
        "mistral",
        "anthropic",
        "google_gemini",
    ],
)
def test_builtin_rejects_any_cross_origin_endpoint_without_exposing_secret(provider):
    with pytest.raises(ValueError, match="official") as caught:
        cloud_request(provider, f"https://untrusted.example/{KEY}", "model", KEY, MESSAGES)
    assert KEY not in str(caught.value)
    assert "untrusted.example" not in str(caught.value)


def test_custom_endpoint_may_use_https_base_or_complete_route():
    base = "https://models.example:8443/api/v1"
    expected_url = base + "/chat/completions"
    for endpoint in (base, base + "/", expected_url):
        url, headers, payload = cloud_request(
            "custom_openai_compatible", endpoint, "my-model", "", MESSAGES
        )
        assert url == expected_url
        assert "Authorization" not in headers
        assert payload["model"] == "my-model"


@pytest.mark.parametrize(
    "endpoint",
    [
        "",
        "http://example.test/v1",
        "https://user:pass@example.test/v1",
        "https://trusted.example\\@untrusted.example/v1",
        "https://example.test/v1?key=private",
        "https://example.test/v1#fragment",
        "https://example.test/v1?",
        "https://example.test/v1/../v2",
        "https://example.test:99999/v1",
        "https://example.test:0/v1",
        "https://example.test/%2E%2E/v1",
        "https://example.test/v1\n",
        "https:///v1",
    ],
)
def test_custom_route_rejects_unsafe_endpoints(endpoint):
    with pytest.raises(ValueError, match="HTTPS") as caught:
        cloud_request("custom_openai_compatible", endpoint, "model", KEY, MESSAGES)
    assert KEY not in str(caught.value)


@pytest.mark.parametrize("key", ["", "foo\r\nX-Extra: injected", "foo\tbar"])
def test_builtin_rejects_missing_or_unsafe_header_value(key):
    with pytest.raises(ValueError, match="API key"):
        cloud_request("openai", "", "model", key, MESSAGES)


def test_anthropic_request_maps_system_and_uses_vendor_api_key_header():
    url, headers, payload = cloud_request("anthropic", "", "claude-model", KEY, MESSAGES)
    assert url == "https://api.anthropic.com/v1/messages"
    assert headers["x-api-key"] == KEY
    assert headers["anthropic-version"] == "2023-06-01"
    assert payload["system"] == "You are Nina."
    assert payload["messages"] == MESSAGES[1:]
    assert payload["max_tokens"] > 0


def test_gemini_request_maps_assistant_to_model_and_keeps_key_out_of_url():
    url, headers, payload = cloud_request("google_gemini", "", "models/gemini-model", KEY, MESSAGES)
    assert url == (
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-model:generateContent"
    )
    assert headers["x-goog-api-key"] == KEY
    assert KEY not in url
    assert payload["systemInstruction"] == {"parts": [{"text": "You are Nina."}]}
    assert payload["contents"] == [
        {"role": "user", "parts": [{"text": "First question"}]},
        {"role": "model", "parts": [{"text": "First answer"}]},
        {"role": "user", "parts": [{"text": "Follow-up"}]},
    ]


@pytest.mark.parametrize("model", ["../other", "some-model:countTokens", "model?key=other"])
def test_gemini_model_cannot_change_api_path(model):
    with pytest.raises(ValueError, match="model"):
        cloud_request("google_gemini", "", model, KEY, MESSAGES)


@pytest.mark.parametrize(
    ("provider", "response", "expected"),
    [
        (
            "openai",
            {
                "choices": [
                    {"message": {"content": "First choice"}},
                    {
                        "message": {"content": "Second choice"},
                    },
                ]
            },
            "First choice",
        ),
        (
            "groq",
            {
                "choices": [
                    {
                        "message": {
                            "content": [
                                {"type": "text", "text": "one"},
                                {"type": "text", "text": "two"},
                            ]
                        }
                    }
                ]
            },
            "one\ntwo",
        ),
        (
            "anthropic",
            {
                "content": [
                    {"type": "thinking", "thinking": "not shown"},
                    {"type": "text", "text": "Hello"},
                ]
            },
            "Hello",
        ),
        (
            "google_gemini",
            {
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"thought": True, "text": "not shown"},
                                {"text": "public reply"},
                            ]
                        }
                    }
                ]
            },
            "public reply",
        ),
    ],
)
def test_reply_extracts_public_text_only(provider, response, expected):
    assert cloud_reply(provider, response) == expected


@pytest.mark.parametrize("provider", ["openai", "anthropic", "google_gemini"])
def test_malformed_provider_payload_does_not_echo_upstream_error(provider):
    with pytest.raises(ValueError, match="text reply") as caught:
        cloud_reply(provider, {"error": {"message": KEY}})
    assert KEY not in str(caught.value)


@pytest.mark.parametrize("provider", ["openai", "anthropic", "google_gemini"])
def test_rejects_requests_without_a_user_message(provider):
    with pytest.raises(ValueError, match="user message"):
        cloud_request(provider, "", "model", KEY, MESSAGES[:1])
