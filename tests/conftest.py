import json
import os
from tempfile import TemporaryDirectory

# Set isolation before app imports; never touch the user's real database.
_TEST_DATA = TemporaryDirectory(prefix="knowledge-tests-")
os.environ.update(
    {
        "APP_ENV": "test",
        "DATABASE_URL": f"sqlite:///{_TEST_DATA.name}/test.db",
        "CHROMA_PATH": f"{_TEST_DATA.name}/chroma",
        "EMBEDDING_PROVIDER": "hash",
        "LLM_PROVIDER": "mock",
        "APP_USERS": json.dumps(
            {
                "viewer": {"key": "test-viewer", "role": "viewer"},
                "analyst": {"key": "test-analyst", "role": "analyst"},
                "analyst-other": {"key": "test-analyst-other", "role": "analyst"},
                "admin": {"key": "test-admin", "role": "admin"},
            }
        ),
    }
)
