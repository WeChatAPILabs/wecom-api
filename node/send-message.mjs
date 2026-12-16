// 给企业微信外部联系人发一条单聊消息，然后查询指令状态。
// node --env-file=.env node/send-message.mjs
const { WECOM_API_BASE_URL: BASE, WECOM_API_TOKEN: TOKEN, WECOM_CORP_ID: corpId } = process.env;
const H = { Authorization: `Bearer ${TOKEN}`, Accept: 'application/json', 'Content-Type': 'application/json' };

const send = await fetch(`${BASE}/open/v1/chat/send/single`, {
  method: 'POST',
  headers: H,
  body: JSON.stringify({
    corpId, remoteId: 2, toRemoteId: 3,
    requestUuid: crypto.randomUUID().toUpperCase(), needBasicInterval: true,
    message: { contentType: 'TEXT', content: '您的订单已发货。', quoteMsgRemoteId: 0, ats: [] },
  }),
}).then((r) => r.json());
if (send.errCode !== 0) throw new Error(`${send.errCode} ${send.errMsg}`);

// commandState：1 初始化，2 发送中，3 成功，4 及以上失败
for (let i = 0; i < 20; i++) {
  const q = new URLSearchParams({ corpId, remoteId: 2, requestId: send.data });
  const s = await fetch(`${BASE}/open/v1/chat/command/single/request?${q}`, { headers: H }).then((r) => r.json());
  const states = (s.data?.commandVos || []).map((v) => v.commandState);
  if (states.length && states.every((x) => x === 3)) { console.log('已送达'); break; }
  if (states.some((x) => x >= 4)) { console.log('失败', states); break; }
  await new Promise((r) => setTimeout(r, 1500));
}
