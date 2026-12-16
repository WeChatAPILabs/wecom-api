"""把企业微信账号的全部客户（externalUserId、名字、备注）导出成 CSV，用于导入 CRM。"""
import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "python"))
from wecom_api import WeComAPI  # noqa: E402

api = WeComAPI()  # 客户接口还需要 WECOM_BIZ_ID
with open("customers.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["externalUserId", "vid", "name", "remark", "owner"])
    for c in api.iter_customers(remote_id=2):
        w.writerow([c.get("externalUserId"), c.get("vid"), c.get("name"), c.get("remark"), c.get("userId")])
print("已保存 customers.csv")
