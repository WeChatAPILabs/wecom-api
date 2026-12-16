"""打印外部群最近的消息（不需要开通会话存档）。"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))
from wecom_api import WeComAPI  # noqa: E402

api = WeComAPI()
page = api.group_history(group_id=3, uploader_id=2, limit=20)
for m in page.get("messageList", []):
    print(m["createTime"], m["sender"], m["message"].get("content"))
