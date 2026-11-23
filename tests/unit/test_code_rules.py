import pytest
from engine.code.code_detector import CodeDetector


class TestCodeRules:
    """Verifies that each Code, Reliability, and Cost rule has positive and negative test cases."""

    @pytest.fixture
    def detector(self):
        return CodeDetector()

    # --- COD-001: Generic Function Names ---
    def test_cod_001_positive(self, detector):
        content = '''
        function handleData(input) {
            return input.map(x => x * 2);
        }
        '''
        findings = detector.scan_file("src/utils.js", content)
        rule_ids = [f.rule_id for f in findings]
        assert "COD-001" in rule_ids

    def test_cod_001_negative(self, detector):
        content = '''
        function calculateInvoiceTotal(items) {
            return items.reduce((sum, item) => sum + item.price, 0);
        }
        '''
        findings = detector.scan_file("src/billing.js", content)
        rule_ids = [f.rule_id for f in findings]
        assert "COD-001" not in rule_ids

    # --- COD-002: Excessive Console Logs ---
    def test_cod_002_positive(self, detector):
        content = '''
        console.log("Starting job");
        console.log("Processing payload");
        console.debug("Intermediate debug info");
        console.log("Job finished");
        '''
        findings = detector.scan_file("src/service.js", content)
        rule_ids = [f.rule_id for f in findings]
        assert "COD-002" in rule_ids

    def test_cod_002_negative(self, detector):
        content = '''
        logger.info("Starting job");
        logger.info("Processing payload");
        logger.info("Job finished");
        '''
        findings = detector.scan_file("src/service.js", content)
        rule_ids = [f.rule_id for f in findings]
        assert "COD-002" not in rule_ids

    # --- COD-003: Empty Catch Blocks ---
    def test_cod_003_js_positive(self, detector):
        content = '''
        try {
            fetchUserData();
        } catch (e) {}
        '''
        findings = detector.scan_file("src/client.ts", content)
        rule_ids = [f.rule_id for f in findings]
        assert "COD-003" in rule_ids

    def test_cod_003_js_negative(self, detector):
        content = '''
        try {
            fetchUserData();
        } catch (err) {
            logger.error("Failed to fetch user data", err);
            throw err;
        }
        '''
        findings = detector.scan_file("src/client.ts", content)
        rule_ids = [f.rule_id for f in findings]
        assert "COD-003" not in rule_ids

    def test_cod_003_py_positive(self, detector):
        content = '''
        try:
            write_to_db()
        except:
            pass
        '''
        findings = detector.scan_file("src/worker.py", content)
        rule_ids = [f.rule_id for f in findings]
        assert "COD-003" in rule_ids

    def test_cod_003_py_negative(self, detector):
        content = '''
        try:
            write_to_db()
        except DatabaseError as e:
            logger.exception("DB write failed: %s", e)
            raise
        '''
        findings = detector.scan_file("src/worker.py", content)
        rule_ids = [f.rule_id for f in findings]
        assert "COD-003" not in rule_ids

    # --- COD-004: Unused Imports (Python) ---
    def test_cod_004_positive(self, detector):
        content = '''
        import os
        import sys
        
        def run():
            return os.path.exists("test")
        '''
        findings = detector.scan_file("src/main.py", content)
        rule_ids = [f.rule_id for f in findings]
        assert "COD-004" in rule_ids
        finding = next(f for f in findings if f.rule_id == "COD-004")
        assert "sys" in finding.evidence

    def test_cod_004_negative(self, detector):
        content = '''
        import os
        
        def run():
            return os.path.exists("test")
        '''
        findings = detector.scan_file("src/main.py", content)
        rule_ids = [f.rule_id for f in findings]
        assert "COD-004" not in rule_ids

    # --- REL-003: Hardcoded Localhost in Production ---
    def test_rel_003_positive(self, detector):
        content = '''
        const API_ENDPOINT = "http://localhost:8000/api/v1/users";
        export function fetchUsers() {
            return fetch(API_ENDPOINT);
        }
        '''
        findings = detector.scan_file("src/api.js", content)
        rule_ids = [f.rule_id for f in findings]
        assert "REL-003" in rule_ids

    def test_rel_003_negative(self, detector):
        content = '''
        const API_ENDPOINT = process.env.NEXT_PUBLIC_API_URL || "https://api.example.com";
        export function fetchUsers() {
            return fetch(API_ENDPOINT);
        }
        '''
        findings = detector.scan_file("src/api.js", content)
        rule_ids = [f.rule_id for f in findings]
        assert "REL-003" not in rule_ids

    # --- CST-001: Loop Calling AI SDK ---
    def test_cst_001_positive(self, detector):
        content = '''
        for user_prompt in prompts:
            response = openai.ChatCompletion.create(model="gpt-4", messages=[{"role": "user", "content": user_prompt}])
            save(response)
        '''
        findings = detector.scan_file("src/batch.py", content)
        rule_ids = [f.rule_id for f in findings]
        assert "CST-001" in rule_ids

    def test_cst_001_negative(self, detector):
        content = '''
        def process_batch(prompts):
            # Batch prompt sent as single array to queue worker
            queue.enqueue("generate_batch", prompts)
        '''
        findings = detector.scan_file("src/batch.py", content)
        rule_ids = [f.rule_id for f in findings]
        assert "CST-001" not in rule_ids
