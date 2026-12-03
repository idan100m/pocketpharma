import os
import tempfile

# Settings for the tests only: a throwaway database and a fake secret.
# They must be set BEFORE the server code is imported.
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["SECRET_KEY"] = "test-secret-only-for-tests-0123456789abcdef"
