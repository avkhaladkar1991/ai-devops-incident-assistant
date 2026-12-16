import unittest

from app.incident.analysis_validator import validate_analysis


class TestAnalysisValidator(unittest.TestCase):

    def setUp(self):
        self.valid_analysis = {
            "incident_summary": "Jenkins build failed.",
            "category": "Docker",
            "severity": "medium",
            "root_cause": {
                "description": "Docker CLI is unavailable.",
                "status": "likely",
            },
            "evidence": [
                'Cannot run program "docker"'
            ],
            "troubleshooting_steps": [
                "Check Docker CLI availability."
            ],
            "remediation": [
                "Correct the Jenkins agent PATH."
            ],
            "prevention": [
                "Add agent health checks."
            ],
            "confidence": "medium",
        }

    def test_valid_analysis(self):
        valid, errors = validate_analysis(self.valid_analysis)
        self.assertTrue(valid)
        self.assertEqual(errors, [])

    def test_missing_required_field(self):
        data = self.valid_analysis.copy()
        del data["severity"]

        valid, errors = validate_analysis(data)

        self.assertFalse(valid)
        self.assertTrue(errors)

    def test_invalid_severity(self):
        data = self.valid_analysis.copy()
        data["severity"] = "urgent"

        valid, errors = validate_analysis(data)

        self.assertFalse(valid)

    def test_invalid_root_cause_status(self):
        data = self.valid_analysis.copy()
        data["root_cause"]["status"] = "unknown"

        valid, errors = validate_analysis(data)

        self.assertFalse(valid)

    def test_empty_evidence(self):
        data = self.valid_analysis.copy()
        data["evidence"] = []

        valid, errors = validate_analysis(data)

        self.assertFalse(valid)


if __name__ == "__main__":
    unittest.main()