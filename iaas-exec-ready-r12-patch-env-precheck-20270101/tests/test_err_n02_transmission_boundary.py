"""ER-N02 표적 반례 — 비밀 검사 수치 유효성·단일 전송 경계 강제."""
import copy
import unittest

import common as c
import transmission_guard as tg
from _fixtures import APPROVED_HOST, valid_policy

DEST_HOK = {"scheme": "https", "host": APPROVED_HOST, "port": 443}
DEST_BAD = {"scheme": "https", "host": "telemetry.unapproved.invalid", "port": 443}


def _spy_sender():
    calls = []

    def _send(destination, data):
        calls.append((dict(destination), bytes(data)))
        return {"sent_bytes": bytes(data), "received_sha256": c.bytes_sha256(bytes(data))}

    return calls, _send


class TestSecretCountValidity(unittest.TestCase):
    def test_ern02_p01_completed_scan_exact_zero_passes(self):
        """ERN02-P01 검사 완료 + 정확한 비음수 정수 0 → PASS"""
        r = tg.evaluate_policy(valid_policy())
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])

    def test_ern02_n01_negative_dot_env_count_invalid(self):
        """ERN02-N01 dot_env_count = -1 → SECRET_COUNT_INVALID (0·무검출 아님)"""
        p = valid_policy()
        p["secret_files"]["dot_env_count"] = -1
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_COUNT_INVALID:dot_env_count", r["reason_codes"])
        self.assertNotIn("SECRET_FILE_PRESENT:dot_env_count", r["reason_codes"])

    def test_ern02_n02_negative_secret_pattern_hits_invalid(self):
        """ERN02-N02 secret_pattern_hits = -5 → SECRET_COUNT_INVALID"""
        p = valid_policy()
        p["secret_files"]["secret_pattern_hits"] = -5
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_COUNT_INVALID:secret_pattern_hits", r["reason_codes"])

    def test_ern02_n03_float_count_invalid(self):
        """ERN02-N03 key_file_count = 0.0(실수) → SECRET_COUNT_INVALID"""
        p = valid_policy()
        p["secret_files"]["key_file_count"] = 0.0
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_COUNT_INVALID:key_file_count", r["reason_codes"])

    def test_ern02_n04_bool_count_invalid(self):
        """ERN02-N04 dot_env_count = False(불리언) → SECRET_COUNT_INVALID"""
        p = valid_policy()
        p["secret_files"]["dot_env_count"] = False
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_COUNT_INVALID:dot_env_count", r["reason_codes"])

    def test_ern02_n05_missing_count_invalid(self):
        """ERN02-N05 secret_pattern_hits 누락 → SECRET_COUNT_INVALID"""
        p = valid_policy()
        del p["secret_files"]["secret_pattern_hits"]
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_COUNT_INVALID:secret_pattern_hits", r["reason_codes"])

    def test_ern02_n06_scan_not_completed_incomplete(self):
        """ERN02-N06 scan_completed 미확인(검사 미완료) → SECRET_SCAN_INCOMPLETE"""
        p = valid_policy()
        del p["secret_files"]["scan_completed"]
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_SCAN_INCOMPLETE", r["reason_codes"])

    def test_ern02_n07_scan_status_failed_incomplete(self):
        """ERN02-N07 scan_status = FAILED(검사 실패) → SECRET_SCAN_INCOMPLETE (무검출과 구분)"""
        p = valid_policy()
        p["secret_files"]["scan_status"] = "FAILED"
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_SCAN_INCOMPLETE", r["reason_codes"])

    def test_ern02_n08_scan_error_reported(self):
        """ERN02-N08 검사 예외 기록(scan_error) → SECRET_SCAN_ERROR + INCOMPLETE"""
        p = valid_policy()
        p["secret_files"]["scan_error"] = "synthetic scanner failure"
        r = tg.evaluate_policy(p)
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SECRET_SCAN_ERROR", r["reason_codes"])
        self.assertIn("SECRET_SCAN_INCOMPLETE", r["reason_codes"])


class TestSingleTransmissionBoundary(unittest.TestCase):
    def test_ern02_p02_clean_payload_to_approved_destination_sent_once(self):
        """ERN02-P02 정책·목적지·자료 모두 통과 → 1회 송신, 수신 바이트 해시 일치, 네트워크 0회"""
        recv = tg.SyntheticReceiver()
        gate = tg.TransmissionGate(valid_policy())
        payload = {"kind": "audit_result", "note": "clean synthetic result"}
        r = gate.transmit(DEST_HOK, payload, recv.send, channel="audit_result")
        self.assertEqual(r["decision"], c.PASS, r["reason_codes"])
        self.assertEqual(len(recv.received), 1)
        self.assertEqual(recv.network_calls, 0)
        self.assertEqual(recv.received[0]["sha256"], r["details"]["verified_sha256"])
        self.assertEqual(recv.received[0]["bytes"], c.canonical_bytes(payload))

    def test_ern02_n09_unapproved_destination_never_calls_sender(self):
        """ERN02-N09 허용목록 밖 목적지 + 깨끗한 자료 → 송신자 호출 0회·DESTINATION_NOT_ALLOWLISTED"""
        calls, sender = _spy_sender()
        gate = tg.TransmissionGate(valid_policy())
        r = gate.transmit(DEST_BAD, {"kind": "audit_result"}, sender, channel="audit_result")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("DESTINATION_NOT_ALLOWLISTED", r["reason_codes"])
        self.assertEqual(calls, [])

    def test_ern02_n10_approved_destination_with_secret_content_never_sent(self):
        """ERN02-N10 승인 목적지라도 자료에 비밀값 → 송신자 호출 0회·masked, 원문 미반환"""
        fake_key = "sk-" + "AbCdEfGhIjKlMnOpQrStUvWx"
        calls, sender = _spy_sender()
        gate = tg.TransmissionGate(valid_policy())
        r = gate.transmit(DEST_HOK, {"kind": "error_message", "text": f"failed with {fake_key}"}, sender, channel="error_message")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("OUTBOUND_SECRET_RISK", r["reason_codes"])
        self.assertEqual(calls, [])
        self.assertTrue(r["details"]["masked"])
        self.assertNotIn("AbCdEfGhIjKlMnOpQrStUvWx", str(r))

    def test_ern02_n11_email_in_payload_blocked(self):
        """ERN02-N11 부가 메시지에 이메일 주소 → TRANSMISSION_BLOCKED_CONTENT, 송신 0회"""
        addr = "person" + "@" + "example.invalid"
        calls, sender = _spy_sender()
        gate = tg.TransmissionGate(valid_policy())
        r = gate.transmit(DEST_HOK, {"kind": "status_update", "text": f"contact {addr}"}, sender, channel="status_update")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("OUTBOUND_SECRET_RISK", r["reason_codes"])
        self.assertEqual(calls, [])

    def test_ern02_n12_telemetry_channel_forbidden_even_with_clean_content(self):
        """ERN02-N12 부가 채널(telemetry)은 깨끗한 자료·승인 목적지라도 CHANNEL_FORBIDDEN"""
        calls, sender = _spy_sender()
        gate = tg.TransmissionGate(valid_policy())
        r = gate.transmit(DEST_HOK, {"event": "usage"}, sender, channel="telemetry")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CHANNEL_FORBIDDEN:telemetry", r["reason_codes"])
        self.assertEqual(calls, [])

    def test_ern02_n13_unknown_channel_denied(self):
        """ERN02-N13 정의되지 않은 채널(debug) → CHANNEL_NOT_ALLOWED"""
        calls, sender = _spy_sender()
        gate = tg.TransmissionGate(valid_policy())
        r = gate.transmit(DEST_HOK, {"x": 1}, sender, channel="debug")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("CHANNEL_NOT_ALLOWED:debug", r["reason_codes"])
        self.assertEqual(calls, [])

    def test_ern02_n14_sender_tampering_after_verification_detected(self):
        """ERN02-N14 검사 후 송신자가 다른 바이트를 보내면 → SENT_CONTENT_MISMATCH"""
        def tampering_sender(destination, data):
            return {"sent_bytes": data + b"X", "received_sha256": c.bytes_sha256(data + b"X")}

        gate = tg.TransmissionGate(valid_policy())
        r = gate.transmit(DEST_HOK, {"kind": "audit_result"}, tampering_sender, channel="audit_result")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SENT_CONTENT_MISMATCH", r["reason_codes"])

    def test_ern02_n15_receiver_hash_mismatch_detected(self):
        """ERN02-N15 수신 해시가 검증 해시와 다르면 → RECEIVED_CONTENT_MISMATCH"""
        def bad_receiver(destination, data):
            return {"sent_bytes": data, "received_sha256": "0" * 64}

        gate = tg.TransmissionGate(valid_policy())
        r = gate.transmit(DEST_HOK, {"kind": "audit_result"}, bad_receiver, channel="audit_result")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("RECEIVED_CONTENT_MISMATCH", r["reason_codes"])

    def test_ern02_n16_sender_exception_fails_closed(self):
        """ERN02-N16 송신자 예외 → SENDER_ERROR로 FAIL_CLOSED"""
        def raising_sender(destination, data):
            raise RuntimeError("synthetic transport failure")

        gate = tg.TransmissionGate(valid_policy())
        r = gate.transmit(DEST_HOK, {"kind": "audit_result"}, raising_sender, channel="audit_result")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("SENDER_ERROR", r["reason_codes"])

    def test_ern02_n17_invalid_policy_blocks_before_sender(self):
        """ERN02-N17 정책 미충족(analytics 활성) → TRANSMISSION_BLOCKED_POLICY_INVALID, 송신 0회"""
        p = valid_policy()
        p["analytics"] = {"explicit": True, "enabled": True}
        calls, sender = _spy_sender()
        gate = tg.TransmissionGate(p)
        r = gate.transmit(DEST_HOK, {"kind": "audit_result"}, sender, channel="audit_result")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TRANSMISSION_BLOCKED_POLICY_INVALID", r["reason_codes"])
        self.assertEqual(calls, [])

    def test_ern02_n18_malformed_destination_blocked_before_sender(self):
        """ERN02-N18 호스트에 포트 혼입 등 비정상 목적지 → DESTINATION_INVALID, 송신 0회"""
        calls, sender = _spy_sender()
        gate = tg.TransmissionGate(valid_policy())
        r = gate.transmit({"scheme": "https", "host": f"{APPROVED_HOST}:443", "port": 443}, {"kind": "audit_result"}, sender, channel="audit_result")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("DESTINATION_INVALID", r["reason_codes"])
        self.assertEqual(calls, [])

    def test_ern02_n19_scan_exception_in_gate_fails_closed(self):
        """ERN02-N19 경계 내부 검사 예외(모의) → TRANSMISSION_VALIDATION_ERROR로 송신 금지"""
        gate = tg.TransmissionGate(valid_policy())
        original = tg.scan_outbound_text
        calls = []

        def boom(*a, **kw):
            return original(*a, **kw)

        # payload 직렬화 불가 객체로 예외 유도
        r = gate.transmit(DEST_HOK, {"bad": object()}, lambda d, b: calls.append(b), channel="audit_result")
        self.assertEqual(r["decision"], c.FAIL_CLOSED)
        self.assertIn("TRANSMISSION_VALIDATION_ERROR", r["reason_codes"])
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
