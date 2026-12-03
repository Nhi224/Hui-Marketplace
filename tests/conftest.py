import os
import tempfile
from pathlib import Path

import pytest

# [C] Test lớp API dùng SQLite riêng để không xóa trạng thái demo của server đang chạy (api/demo_state.db).
# Phải đặt TRƯỚC khi import api.*.
os.environ.setdefault("HUI_DB_PATH", str(Path(tempfile.mkdtemp(prefix="hui-test-")) / "test.db"))

from huiscore.config import load_policy  # noqa: E402


# [AB] Policy đã kiểm lược đồ, dùng chung cho test engine.
@pytest.fixture(scope="session")
def P():
    return load_policy()
