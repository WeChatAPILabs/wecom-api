"""企业微信 API 精简客户端，对应 WeChatAPI Labs 的 /open/v1 接口。

零依赖（只用标准库），复制到项目里即可使用。
接口文档：https://wechatapilabs.com/zh/docs/
"""
import json
import os
import time
import uuid
import urllib.parse
import urllib.request


class WeComAPIError(Exception):
    def __init__(self, err_code, err_msg, request_id=None):
        super().__init__(f"errCode={err_code} {err_msg} request_id={request_id}")
        self.err_code, self.err_msg, self.request_id = err_code, err_msg, request_id


class WeComAPI:
    """给外部联系人和外部群发消息、读取聊天记录、同步客户、ID 互转。"""

    def __init__(self, base_url=None, token=None, corp_id=None, biz_id=None, timeout=10):
        self.base_url = (base_url or os.environ["WECOM_API_BASE_URL"]).rstrip("/")
        self.token = token or os.environ["WECOM_API_TOKEN"]
        self.corp_id = corp_id or os.environ.get("WECOM_CORP_ID")
        self.biz_id = biz_id or os.environ.get("WECOM_BIZ_ID")
        self.timeout = timeout

    # ---- 请求 -------------------------------------------------------
    def request(self, method, path, params=None, body=None):
        url = self.base_url + path
        if params:
            q = {k: v for k, v in params.items() if v is not None}
            url += "?" + urllib.parse.urlencode(q)
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            **({"Content-Type": "application/json"} if data else {}),
        })
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            rid = resp.headers.get("X-Request-Id")
            out = json.loads(resp.read().decode() or "{}")
        code = out.get("errCode", out.get("subCode", 0))  # 批量转发接口用 subCode
        if code not in (0, None):
            raise WeComAPIError(code, out.get("errMsg", ""), rid)
        return out.get("data")

    def _base(self, remote_id, **kw):
        return {"corpId": self.corp_id, "remoteId": remote_id, **kw}

    # ---- 会话 ---------------------------------------------------
    def conversations(self, remote_id, cursor=0, limit=20):
        return self.request("GET", "/open/v1/conversation", self._base(remote_id, cursor=cursor, limit=limit))

    def search_conversations(self, remote_id, keyword, conv_type=0, cursor=None, limit=10):
        return self.request("GET", "/open/v1/conversation/search",
                            self._base(remote_id, keyword=keyword, convType=conv_type, cursor=cursor, limit=limit))

    # ---- 发消息 -------------------------------------------------------
    def _send(self, path, remote_id, to, message):
        return self.request("POST", path, body=self._base(
            remote_id, toRemoteId=to, requestUuid=str(uuid.uuid4()).upper(),
            needBasicInterval=True, message=message))

    def send_text(self, remote_id, to, content, ats=None):
        """单聊：发给外部联系人或同事，返回指令 ID。"""
        return self._send("/open/v1/chat/send/single", remote_id, to,
                          {"contentType": "TEXT", "content": content, "quoteMsgRemoteId": 0, "ats": ats or []})

    def send_group_text(self, remote_id, group, content, at_all=False, ats=None):
        """发到外部客户群，at_all=True 时 @所有人。"""
        ats = list(ats or []) + ([{"atName": "所有人", "atRemoteId": 0}] if at_all else [])
        return self._send("/open/v1/chat/send/group", remote_id, group,
                          {"contentType": "TEXT", "content": content, "quoteMsgRemoteId": 0, "ats": ats})

    def send_markdown(self, remote_id, to, content, group=False):
        path = "/open/v1/chat/send/group" if group else "/open/v1/chat/send/single"
        return self._send(path, remote_id, to, {"contentType": "MARKDOWN", "content": content, "ats": []})

    def command_status(self, remote_id, request_id):
        return self.request("GET", "/open/v1/chat/command/single/request",
                            self._base(remote_id, requestId=request_id))

    def wait_delivered(self, remote_id, request_id, timeout=30, interval=1.5):
        """轮询直到指令完成。commandState 3 为成功，4 及以上为失败。"""
        deadline = time.time() + timeout
        while time.time() < deadline:
            vos = (self.command_status(remote_id, request_id) or {}).get("commandVos") or []
            states = [v.get("commandState") for v in vos]
            if states and all(s == 3 for s in states):
                return True
            if any(s and s >= 4 for s in states):
                return False
            time.sleep(interval)
        return False

    # ---- 群 ----------------------------------------------------------
    def get_announcement(self, remote_id, group_id):
        return self.request("GET", "/open/v1/group/announcement", self._base(remote_id, groupId=group_id))

    def set_announcement(self, remote_id, group_id, text):
        """整体替换群公告（需群主或管理员，账号在线），返回指令 ID。"""
        return self.request("POST", "/open/v1/group/announcement", body=self._base(
            remote_id, groupId=group_id, announcement=text, requestUuid=str(uuid.uuid4()).upper()))

    # ---- 聊天记录 ---------------------------------------------------------
    def private_history(self, sender, receiver, cursor=0, limit=50, ascending=False):
        """读取 sender 发给 receiver 的消息；两者对调可读取另一方向。"""
        return self.request("GET", "/open/v1/chat/history/private", {
            "remoteId": sender, "friendRemoteId": receiver, "cursor": cursor,
            "limit": limit, "queryType": 1 if ascending else 0})

    def group_history(self, group_id, uploader_id, cursor=0, limit=50, ascending=False):
        return self.request("GET", "/open/v1/chat/history/group", {
            "groupId": group_id, "uploaderId": uploader_id, "cursor": cursor,
            "limit": limit, "queryType": 1 if ascending else 0})

    # ---- 客户与 ID -------------------------------------------------
    def customers(self, remote_id, cursor=None, limit=100):
        return self.request("GET", "/open/v1/customer/list",
                            self._base(remote_id, bizId=self.biz_id, cursor=cursor, limit=limit))

    def iter_customers(self, remote_id, limit=100):
        """遍历账号的全部客户，自动翻页直到 nextCursor 为空。"""
        cursor = None
        while True:
            page = self.customers(remote_id, cursor, limit) or {}
            yield from page.get("dataList") or []
            cursor = page.get("nextCursor")
            if not cursor:
                return

    def customer(self, external_user_id, remote_id=None):
        return self.request("GET", "/open/v1/customer", {
            "bizId": self.biz_id, "corpId": self.corp_id,
            "externalUserId": external_user_id, "remoteId": remote_id})

    def resolve_external_ids(self, external_user_ids=None, vids=None):
        """externalUserId 与平台 VID 互转，每次 1 到 100 个，用于对接 CRM / SCRM。"""
        body = {"corpId": self.corp_id}
        if external_user_ids:
            body["externalUserIds"] = [str(x) for x in external_user_ids]
        else:
            body["vids"] = [str(x) for x in vids]
        return (self.request("POST", "/open/v1/id-mapping/external-contact/resolve", body=body) or {}).get("items", [])

    def resolve_group_ids(self, chat_ids=None, group_ids=None):
        """企业微信群 chatId（wr 开头）与群 VID 互转。"""
        body = {"corpId": self.corp_id}
        if chat_ids:
            body["chatIds"] = list(chat_ids)
        else:
            body["groupIds"] = [str(x) for x in group_ids]
        return (self.request("POST", "/open/v1/id-mapping/group/resolve", body=body) or {}).get("items", [])
