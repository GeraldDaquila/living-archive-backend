"""Fail-closed acceptance of exact selected output bytes."""
from transport_origin_attestation import TransportDisposition
import hashlib

def validate_selected_output_bytes(events, selection, acceptance, output,
                                  evidence, accepted_bytes):
    if not isinstance(accepted_bytes, bytes):
        raise TypeError("Provider Bank accepted output must be bytes")
    identities = [(x.invocation_id, x.provider, x.model)
                  for x in (selection, acceptance, output, evidence)]
    if len(set(identities)) != 1:
        raise ValueError("selected output identity mismatch across transport evidence")
    invocation_id, provider, model = identities[0]
    if not events or events[0].phase is not TransportDisposition.INVOCATION_ENTERED:
        raise ValueError("no matching transport attempt")
    if any((e.invocation_id, e.provider, e.model) != (invocation_id, provider, model)
           for e in events):
        raise ValueError("transport event identity does not match selected attempt")
    required = [TransportDisposition.INVOCATION_ENTERED,
                TransportDisposition.RESPONSE_RECEIVED,
                TransportDisposition.BODY_COMPLETE,
                TransportDisposition.DECODE_COMPLETE,
                TransportDisposition.PARSE_COMPLETE]
    if [e.phase for e in events] != required:
        raise ValueError("transport lifecycle is incomplete or out of order")
    if not acceptance.accepted or not acceptance.schema_valid:
        raise ValueError("selected output was not accepted")
    digest = hashlib.sha256(accepted_bytes).hexdigest()
    if evidence.byte_length != len(accepted_bytes):
        raise ValueError("output bytes evidence length mismatch")
    if digest != evidence.output_sha256 or digest != acceptance.output_sha256 or digest != output.output_sha256:
        raise ValueError("output bytes evidence does not match accepted bytes")
    if not all(e.response_received for e in events[1:]):
        raise ValueError("transport trace lacks response receipt evidence")
    if any(e.http_status != 200 for e in events[1:]):
        raise ValueError("transport trace has non-success HTTP status")
    return True
