import provider_bank


class _Choice:
    finish_reason = "stop"
    class message:
        content = '{"ok":true}'


class _Response:
    choices = [_Choice()]
    class usage:
        completion_tokens = 12


class _Completions:
    def create(self, **kwargs):
        return _Response()


class _Chat:
    completions = _Completions()


class _Client:
    chat = _Chat()


class _Core:
    groq_client = _Client()


def test_groq_sdk_output_is_marked_as_extracted_not_wire():
    output = provider_bank._groq(_Core(), "model-x", [{"role":"user","content":"test"}], 128)
    receipt = output.transport_receipt
    receipt.validate(receipt.attempt)
    assert receipt.evidence_kind == "sdk_extracted_response"
    assert receipt.raw_body == b""
    assert receipt.sdk_response_type == "_Response"
    assert str(output) == '{"ok":true}'
