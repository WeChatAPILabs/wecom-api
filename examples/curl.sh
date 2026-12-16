#!/usr/bin/env bash
# 用 cURL 调用企业微信 API。先 export WECOM_API_BASE_URL=... WECOM_API_TOKEN=...
set -euo pipefail
H=(-H "Authorization: Bearer $WECOM_API_TOKEN" -H 'Accept: application/json')

# 1. 会话列表（convType 0 单聊，1 群聊），vid 就是发送目标
curl -sS --get "$WECOM_API_BASE_URL/open/v1/conversation" "${H[@]}" \
  --data-urlencode corpId=corp-example --data-urlencode remoteId=2 --data-urlencode limit=20

# 2. 给外部群发消息并 @所有人
curl -sS -X POST "$WECOM_API_BASE_URL/open/v1/chat/send/group" "${H[@]}" -H 'Content-Type: application/json' \
  -d '{"corpId":"corp-example","remoteId":2,"toRemoteId":3,"requestUuid":"EXAMPLE-REQUEST-001","needBasicInterval":true,
       "message":{"contentType":"TEXT","content":"大家好","quoteMsgRemoteId":0,"ats":[{"atName":"所有人","atRemoteId":0}]}}'

# 3. 企业微信 externalUserId 转平台 VID（对接 CRM）
curl -sS -X POST "$WECOM_API_BASE_URL/open/v1/id-mapping/external-contact/resolve" "${H[@]}" -H 'Content-Type: application/json' \
  -d '{"corpId":"corp-example","externalUserIds":["wm-example"]}'
