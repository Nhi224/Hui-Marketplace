import os
import tempfile
from pathlib import Path

# Test dùng SQLite riêng để không xóa trạng thái demo của server đang chạy (api/demo_state.db).
os.environ.setdefault("HUI_DB_PATH", str(Path(tempfile.mkdtemp(prefix="hui-test-")) / "test.db"))
