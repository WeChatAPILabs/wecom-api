"""给多个企业微信外部客户群发送 @所有人 通知，并确认送达。

    export WECOM_API_BASE_URL=... WECOM_API_TOKEN=... WECOM_CORP_ID=...
    python examples/send_to_customer_groups.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))
from wecom_api import WeComAPI  # noqa: E402

api = WeComAPI()
ACCOUNT = 2                 # 发送消息的员工账号 VID
GROUPS = [3, 5, 8]          # 外部群 VID（见 conversations()，convType 为 1）

for group in GROUPS:
    command_id = api.send_group_text(ACCOUNT, group, "今晚 22:00–23:00 系统升级，期间暂停服务。", at_all=True)
    ok = api.wait_delivered(ACCOUNT, command_id)
    print(group, "已送达" if ok else "失败")
