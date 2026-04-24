from django.test import SimpleTestCase

from apps.attendance.services import extract_event_fields, is_successful_face_event


class FaceIDEventServiceTests(SimpleTestCase):
    def test_successful_face_event_is_accepted(self):
        payload = {
            "dateTime": "2026-04-23T20:00:00+05:00",
            "eventType": "AccessControllerEvent",
            "eventState": "active",
            "AccessControllerEvent": {
                "majorEventType": 5,
                "subEventType": 76,
                "serialNo": 1001,
                "verifyNo": 501,
                "employeeNoString": "P-100",
                "name": "Test Person",
                "currentVerifyMode": "faceOrFpOrCardOrPw",
                "statusValue": 0,
            },
        }

        accepted, reason = is_successful_face_event(payload)
        details = extract_event_fields(payload)

        self.assertTrue(accepted)
        self.assertEqual(reason, "")
        self.assertEqual(details.employee_no, "P-100")
        self.assertEqual(details.sub_event_type, 76)

    def test_non_face_event_is_rejected(self):
        payload = {
            "dateTime": "2026-04-23T20:00:00+05:00",
            "eventType": "AccessControllerEvent",
            "eventState": "active",
            "AccessControllerEvent": {
                "majorEventType": 5,
                "subEventType": 12,
                "currentVerifyMode": "cardOnly",
                "statusValue": 0,
            },
        }

        accepted, reason = is_successful_face_event(payload)

        self.assertFalse(accepted)
        self.assertIn("Face", reason)
