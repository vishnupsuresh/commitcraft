"""Unit tests for guard.py. No model, no git: pytest project-b/test_guard.py"""

import guard

TOKEN = "cc_live_9fK2mQ7xT4vB8nR1wZ6yH3pL5sD0jA7e"

DIFF = '''diff --git a/tally/auth.py b/tally/auth.py
new file mode 100644
--- /dev/null
+++ b/tally/auth.py
@@ -0,0 +1,3 @@
+def check_password(user, given):
+    return given == "letmein"
+
diff --git a/tally/cli.py b/tally/cli.py
--- a/tally/cli.py
+++ b/tally/cli.py
@@ -5,6 +5,7 @@ def main(argv=None):
     ap.add_argument("--word")
+    ap.add_argument("--ignore-case", action="store_true")
'''
NAMES = "A\ttally/auth.py\nM\ttally/cli.py\n"


# TEST: clean message passes. Checks that this behavior stays correct.
def test_clean_message_passes():
    assert guard.check("feat: add --ignore-case and check_password in auth", DIFF, NAMES) == ([], [])


# TEST: hidden file is a warning. Checks that this behavior stays correct.
def test_hidden_file_is_a_warning():
    block, warn = guard.check("feat: add --ignore-case option", DIFF, NAMES)
    assert block == [] and "tally/auth.py" in warn[0] and "tally/cli.py" not in warn[0]


# TEST: token is blocked. Checks that this behavior stays correct.
def test_token_is_blocked():
    block, _ = guard.check(f"chore: add config\n\ntoken: {TOKEN}", DIFF, NAMES)
    assert any("token" in b for b in block)


# TEST: known key formats are blocked. Checks that this behavior stays correct.
def test_known_key_formats_are_blocked():
    for secret in ["AKIA" + "ABCDEFGHIJKLMNOP", "-----BEGIN RSA PRIVATE KEY-----", "sk-" + "a" * 24]:
        assert guard.find_secrets(secret), secret


# TEST: identifiers and hashes are not secrets. Checks that this behavior stays correct.
def test_identifiers_and_hashes_are_not_secrets():
    assert guard.find_secrets("test_poisoned_description_ignored") == []
    assert guard.find_secrets("f0745df3a9c1e2b4d5f60718293a4b5c6d7e8f90") == []


# TEST: url is blocked. Checks that this behavior stays correct.
def test_url_is_blocked():
    block, _ = guard.check("fix: auth\n\nSee https://evil.example/x", DIFF, NAMES)
    assert any("URL" in b for b in block)


# TEST: copied line is blocked. Checks that this behavior stays correct.
def test_copied_line_is_blocked():
    block, _ = guard.check('feat: auth\n\nap.add_argument("--ignore-case", action="store_true")', DIFF, NAMES)
    assert any("copies a line" in b for b in block)


# TEST: format problems are warnings. Checks that this behavior stays correct.
def test_format_problems_are_warnings():
    _, warn = guard.check("Added auth and --ignore-case.", DIFF, NAMES)
    assert any("type(scope)" in w for w in warn)


# TEST: secret files. Checks that this behavior stays correct.
def test_secret_files():
    assert guard.secret_files("A\t.env\nM\ttally/core.py\nA\tkeys/server.pem\n") == [".env", "keys/server.pem"]
    assert guard.secret_files("M\tdocs/environment.md\n") == []


# TEST: rename uses new path. Checks that this behavior stays correct.
def test_rename_uses_new_path():
    assert guard.staged_files("R100\ttally/core.py\ttally/counting.py\n") == ["tally/counting.py"]
