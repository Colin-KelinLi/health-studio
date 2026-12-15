# Testing

- **Test the contract through the consumer's interface.** Scoring tests call
  `assess_health`. Server tests call the HTTP API with `TestClient`. No test
  calls a private function.
- **A test name states the behavior**, as a sentence:
  `test_half_a_blood_pressure_reading_is_refused`.
- **Tests read as examples.** Use readable inputs and assert the result that a
  person sees: a level, a score, a refusal.
- **Watch each new test fail.** A test counts only after you see it fail for
  its reason. Name the bug that makes it fail.
- **Never weaken a test to make it pass.** A failing expectation is a finding
  about the code or about the requirement. Decide which.
- **No production code exists only for a test.** Hard to test is a design
  finding.
- **No real health record in a test.** Use invented values. Write history
  files to `tmp_path` only.
- **Prefer a few tests that distinguish failure modes** to many tests that
  are almost the same.
