# 企业微信 API 示例（WeCom API）

**企业微信 API** 的可运行示例：以员工账号身份给外部客户和**外部群**发消息（无需员工在手机上逐条确认）、读取单聊和群聊记录（**无需开通会话存档**）、修改客户群公告、把客户同步到 CRM、企业微信 ID 互转。Python 客户端零依赖，另附 Node.js 和 cURL 示例。

📖 完整接口说明：**[企业微信 API 接口文档](https://wechatapilabs.com/zh/docs/?utm_source=github&utm_medium=readme&utm_campaign=wecom-api)** · 产品介绍：[企业微信 API](https://wechatapilabs.com/zh/wecom/?utm_source=github&utm_medium=readme&utm_campaign=wecom-api)

## 和企业微信官方接口的区别

企业微信官方接口（developer.work.weixin.qq.com）适合做内部应用，但有几件大家天天要做的事，官方做不到或要额外付费：

| 需求 | 企业微信官方接口 | 本仓库（WeChatAPI Labs 接口） |
| --- | --- | --- |
| 往**内部群**推送告警、日报 | ✅ 群机器人 Webhook，见 [wecom-webhook-bot](https://github.com/wechatapilabs/wecom-webhook-bot) | — |
| 给**外部客户群**发消息 | ⚠️ 群发任务，每个员工都要在手机上确认 | ✅ `send_group_text()`，可 @ 成员或 @ 所有人 |
| 和外部联系人单聊 | ⚠️ 同样需要员工确认 | ✅ `send_text()` |
| 读取单聊、群聊记录 | ⚠️ 会话存档，按席位付费 | ✅ `private_history()` / `group_history()` |
| 修改客户群公告 | ❌ | ✅ `set_announcement()` |
| 企业微信 ID 和 CRM 记录对应 | 部分（只有 externalUserId） | ✅ externalUserId / chatId 与平台 VID 互转 |

官方能做的用官方，官方做不到的再用这套接口。服务**私有化部署**在你自己的服务器或云账号里，消息数据不经过第三方服务器。

## 快速开始（Python）

```bash
git clone https://github.com/wechatapilabs/wecom-api
cd wecom-api
cp .env.example .env    # 接口地址和 token 在部署后提供
export $(grep -v '^#' .env | xargs)
```

```python
from wecom_api import WeComAPI    # python/wecom_api.py，只用标准库

api = WeComAPI()                 # 读取 WECOM_API_BASE_URL、WECOM_API_TOKEN、WECOM_CORP_ID

# 找到发送目标：convType 0 是单聊，1 是群；vid 就是发送目标
convs = api.conversations(remote_id=2)["conversations"]

# 给外部客户群发消息并 @所有人
cmd = api.send_group_text(remote_id=2, group=3, content="新版价目表已上线", at_all=True)
print(api.wait_delivered(2, cmd))   # commandState 为 3 时返回 True

# 读取群聊记录，不需要会话存档
for m in api.group_history(group_id=3, uploader_id=2)["messageList"]:
    print(m["sender"], m["message"].get("content"))
```

更多示例在 [`examples/`](examples)：

| 文件 | 做什么 |
| --- | --- |
| [send_to_customer_groups.py](examples/send_to_customer_groups.py) | 给多个客户群发 @所有人 通知，并确认送达 |
| [read_group_history.py](examples/read_group_history.py) | 读取外部群最近的消息 |
| [sync_customers_to_crm.py](examples/sync_customers_to_crm.py) | 把全部客户导出成 CSV，导入 CRM / SCRM（[CRM 对接方案](https://wechatapilabs.com/zh/solutions/crm-integration/?utm_source=github&utm_medium=readme&utm_campaign=wecom-api)） |
| [node/send-message.mjs](node/send-message.mjs) | Node.js：单聊发消息并轮询指令状态 |
| [curl.sh](examples/curl.sh) | 用 cURL 调用同样的接口 |

## 接口一览

所有接口都是 HTTP + JSON，请求头带 `Authorization: Bearer <token>`，`errCode` 为 0 表示成功。发送是异步的：先拿到指令 ID，再查 `/open/v1/chat/command/single/request`，`commandState` 为 3 表示发送成功。

| 类别 | 接口 | 客户端方法 |
| --- | --- | --- |
| 会话 | `GET /open/v1/conversation`、`/conversation/search` | `conversations()`、`search_conversations()` |
| 发消息 | `POST /open/v1/chat/send/single`、`/chat/send/group` | `send_text()`、`send_group_text()`、`send_markdown()` |
| 指令状态 | `GET /open/v1/chat/command/single/request` | `command_status()`、`wait_delivered()` |
| 群公告 | `GET/POST /open/v1/group/announcement` | `get_announcement()`、`set_announcement()` |
| 聊天记录 | `GET /open/v1/chat/history/private`、`/chat/history/group` | `private_history()`、`group_history()` |
| 客户 | `GET /open/v1/customer`、`/customer/list` | `customer()`、`iter_customers()` |
| ID 互转 | `POST /open/v1/id-mapping/{member,external-contact,group}/resolve` | `resolve_external_ids()`、`resolve_group_ids()` |

全部参数、消息类型（文本、Markdown、图片、文件、视频、链接卡片、小程序等）和错误码见[企业微信 API 接口文档](https://wechatapilabs.com/zh/docs/?utm_source=github&utm_medium=readme&utm_campaign=wecom-api)。需要试用部署？[联系我们](https://wechatapilabs.com/zh/contact/?utm_source=github&utm_medium=readme&utm_campaign=wecom-api)。

## 相关

- [企业微信外部群机器人](https://wechatapilabs.com/zh/solutions/wecom-external-group-bot/?utm_source=github&utm_medium=readme&utm_campaign=wecom-api)：在外部群里自动回答客户问题
- [OpenClaw 接入企业微信](https://wechatapilabs.com/zh/solutions/openclaw-wecom/?utm_source=github&utm_medium=readme&utm_campaign=wecom-api)：把 AI Agent 接到企业微信
- [wechat-auto-reply](https://github.com/wechatapilabs/wechat-auto-reply)：关键词自动回复机器人
- [awesome-wechat-api](https://github.com/wechatapilabs/awesome-wechat-api)：微信 / 企业微信 API 各种方案对比

## 测试

```bash
python -m unittest discover -s tests
```

## 许可证

MIT。本项目与腾讯公司无关，企业微信是腾讯公司的商标。
