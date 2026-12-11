import unittest
from provider_transport_evidence import AttemptIdentity, TransportReceipt, AcceptedOutputLineage
class EvidenceTests(unittest.TestCase):
 def setUp(self): self.a=AttemptIdentity.create("p","m","op",1)
 def test_http_exact_bytes(self):
  r=TransportReceipt.from_http(self.a,200,b'{"x":1}'); self.assertTrue(r.validate(self.a)); self.assertEqual(r.evidence_kind,"http_response_bytes")
 def test_tamper_detected(self):
  r=TransportReceipt.from_http(self.a,200,b"good"); object.__setattr__(r,"raw_body",b"bad")
  with self.assertRaisesRegex(ValueError,"digest/length"): r.validate(self.a)
 def test_other_attempt_rejected(self):
  b=AttemptIdentity.create("p","m","op",2); r=TransportReceipt.from_http(self.a,200,b"{}")
  with self.assertRaisesRegex(ValueError,"different physical attempt"): r.validate(b)
 def test_incomplete_fails_closed(self):
  r=TransportReceipt.from_http(self.a,200,b"{}",complete=False)
  with self.assertRaisesRegex(ValueError,"incomplete"): r.validate(self.a)
 def test_sdk_is_explicitly_extracted_not_wire(self):
  r=TransportReceipt.from_sdk_extraction(self.a,"answer","GroqResponse",complete=True)
  self.assertEqual(r.evidence_kind,"sdk_extracted_response"); self.assertEqual(r.raw_body,b""); self.assertTrue(r.validate(self.a))
 def test_lineage_binds_receipt(self):
  r=TransportReceipt.from_http(self.a,200,b'{"x":1}')
  l=AcceptedOutputLineage.bind(r,self.a,'{"x":1}',{"x":1},{"answer":"x"},("parse","validate"))
  self.assertTrue(l.validate(r,self.a))
  b=AttemptIdentity.create("p","m","op",2); rb=TransportReceipt.from_http(b,200,b'{"x":1}')
  with self.assertRaisesRegex(ValueError,"does not bind|different physical attempt"): l.validate(rb,b)
 def test_lineage_needs_steps(self):
  r=TransportReceipt.from_http(self.a,200,b"{}")
  with self.assertRaisesRegex(ValueError,"transformation lineage"): AcceptedOutputLineage.bind(r,self.a,"{}",{}, {},("parse",""))
if __name__=="__main__": unittest.main()
