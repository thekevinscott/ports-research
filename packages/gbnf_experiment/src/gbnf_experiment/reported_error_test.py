import json
from unittest.mock import Mock

from botbox import PiAgent

from gbnf_experiment.reported_error import reported_error

PI = Mock(spec=PiAgent)


def event(type: str, role: str, stop_reason: str | None = None, error_message: str | None = None) -> str:
    message = {"role": role, "content": []}
    if stop_reason:
        message["stopReason"] = stop_reason
    if error_message:
        message["errorMessage"] = error_message
    return json.dumps({"type": type, "message": message})


def stdout(*lines: str) -> str:
    return "\n".join(
        [json.dumps({"type": "agent_start"}), event("message_end", "user"), *lines, json.dumps({"type": "agent_settled"})]
    )


BAD_REQUEST = '400: {"message":"maximum context length exceeded","type":"BadRequestError","code":400}'


def describe_reported_error_for_pi():
    def it_returns_none_when_the_last_assistant_message_stopped_normally():
        out = stdout(event("message_start", "assistant", "pending"), event("message_end", "assistant", "stop"))
        assert reported_error(PI, out) is None

    def it_returns_the_error_message_when_the_last_assistant_message_errored():
        out = stdout(
            event("message_start", "assistant", "error", BAD_REQUEST),
            event("message_end", "assistant", "error", BAD_REQUEST),
            event("turn_end", "assistant", "error", BAD_REQUEST),
        )
        assert reported_error(PI, out) == BAD_REQUEST

    def it_returns_the_error_message_when_every_retry_errored():
        failed = [event("message_end", "assistant", "error", "Connection error."), json.dumps({"type": "auto_retry_start"})]
        out = stdout(*failed, *failed, event("message_end", "assistant", "error", "Connection error."))
        assert reported_error(PI, out) == "Connection error."

    def it_returns_none_when_a_retry_recovered_from_an_earlier_error():
        out = stdout(
            event("message_end", "assistant", "error", "Connection error."),
            json.dumps({"type": "auto_retry_start"}),
            event("message_end", "assistant", "stop"),
        )
        assert reported_error(PI, out) is None

    def it_returns_none_for_empty_stdout():
        assert reported_error(PI, "") is None
