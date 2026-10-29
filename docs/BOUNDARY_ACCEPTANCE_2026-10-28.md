# 本地修复审查与边界验收 — 2026-10-28（America/New_York）

> Delivery note: this report is included with the session recovery, guest migration and saved-state fixes. Statements about uncommitted/unpushed work below describe the original acceptance checkpoint. The final validation is 371 backend passed (1 skipped, 1 historical xfailed), 38 frontend passed, TypeScript and production build passed. See [boundary acceptance](BOUNDARY_ACCEPTANCE_2026-10-28.md) for the latest behavior and verification limits.

## 结论

用户本轮授权：审查整理当前本地修复并补浏览器边界验收，发现问题直接修复。未提交、未推送、未部署。
本地 HEAD 与本轮 `git ls-remote origin refs/heads/main` 均为 `001db84bb6227c553cf5c89ad9adb1773df677ef`。

## 本轮新增修复

- `frontend/lib/saved.ts`：无法读取、JSON损坏或形状错误的游客计划抛出明确错误，不再伪装为空列表，防止后续保存覆盖原数据。
- `frontend/components/SavedRecordsProvider.tsx` / `OpportunityCard.tsx`：读取收藏状态失败显示 `Retry saved status`，不宣称未收藏；保留已有状态，支持手动重试和online事件刷新，账号代际保护不变。
- `frontend/lib/saved.ts`：导入计划和任务后只清理与本次上传快照完全相同的数据；保留上传期间其他标签页新增/修改的数据。现有云端重复项仍采用ignoreDuplicates；这不是多端编辑冲突合并。
- 收藏变更发送仅含随机UUID的localStorage失效通知；其他标签页重新按自己的账号读取，不广播账号ID或收藏内容。写通知失败不影响已成功的云端保存。
- 新增3项存储回归测试：损坏/不可访问存储保护、上传期间并发本地修改保留、跨页通知及通知存储失败容错。

## 自动化验证

1. 改动前 `make check`：371 passed、1 skipped、1历史xfailed；前端35 passed；TypeScript和生产build通过。
2. 前两项修复后 `make check`：371 passed、1 skipped、1历史xfailed；前端37 passed；类型/build通过。
3. 跨页通知修复后：前端37项、类型/build通过；追加通知专用测试后前端38 passed。最后只新增测试，应用源码与已构建版本相同；后端未再改变。
4. `git diff --check`通过。对当时23个修改/未跟踪文本文件做常见密钥、JWT、私钥及带凭据URL扫描，唯一匹配为原有安全URL测试中的合成`user:secret@example.edu`，不是实际秘密。此扫描不等同全面安全审计。

日志和源码SHA256在 ignored `evaluation/runs/boundary-acceptance-2026-10-28/`。

## 真实浏览器验收

使用原已登录测试账号，没有重新索取登录信息。新增独立QA对话，不覆盖原Joyce迁移验收草稿。
浏览器搜索使用 `COMPASS_LLM_MODE=off`，验证功能状态而非模型质量，没有运行付费28题回归。

| 场景 | 实际观察 |
| --- | --- |
| 后端不可用 | 首次Joyce搜索成功后停止本轮启动的后端；追问失败时保留草稿、原结果和一轮历史，显示可重试提示 |
| 后端重启/内存会话丢失 | 不刷新页面，重发原追问；服务器顺序为search 409 → restore 200 → search 200。答案仍指Joyce Ho，只增加一轮 |
| 云端对话持久化 | 新构建重新打开Ask后，QA boundary对话仍为两轮，最后追问/回答保留 |
| 跨标签页收藏 | 原先第二页不即时更新；修复后两个已打开Explore标签页显示Abhishek Ananth，一页保存，另一页无需刷新显示Saved |
| 收藏去重 | My Space显示Abhishek Ananth一条 |
| 320px | Ask、筛选后的Explore、My Space资料页、登录页均未观察到页面横向溢出 |
| 375px | Explore、My Space、Ask无页面横向溢出；Ask截图检查回答、来源和底部输入框 |
| 768px | Explore与My Space收藏页无页面横向溢出 |
| 键盘 | Explore搜索框按Tab到All按钮，Enter可激活 |
| 登录表单 | 空表单提交留在login，email/password原生校验失败；Create account切换展示必填资料，无实际注册/发邮件 |

截图：`evaluation/runs/boundary-acceptance-2026-10-28/recovered-chat-mobile.png`，仅QA回答/公开目录，无账号头部。
保留的测试数据：一段名为 `Find Joyce Ho — QA boundary 2026-10-28` 的两轮对话；新增Abbey Julian、Abhishek Ananth两项收藏。未删除旧数据。

## 仍未验证/范围限制

- 第二真实账号隔离、另一台物理设备、邮件确认后的登录流程未新增实测。
- 未模拟整机断网；本轮真实故障是后端进程停止。收藏读取失败和并发导入的数据保护由代码审查/测试替身覆盖，未在真实云账号中注入数据库故障。
- 多标签页修改同一云端聊天仍不提供协同编辑或冲突合并保证。
- 键盘和响应式是上述样本，不是完整无障碍认证或所有设备覆盖。
- 旧28/28仍仅为历史调试回归，本次不产生新准确率。

## 交付分组

建议代码交付包含当前14个tracked修改，以及以下4个新文件：
`frontend/components/GuestConversationImport.tsx`、`frontend/components/SavedRecordsProvider.tsx`、`frontend/tests/search-recovery.test.cjs`、`tests/test_session_recovery.py`。

可随代码提交的公开行为报告：本报告、`docs/SESSION_AND_SAVED_STATE_2026-10-28.md`、`docs/GUEST_CHAT_MIGRATION_2026-10-28.md`。
本地交接/会话总结/PPT brief继续独立保留；`.env`、生成构建、ignored原始验收材料不纳入交付。
推送前再核对远端并逐项暂存，不使用`git add .`。

## 结束状态

前端生产构建服务运行于127.0.0.1:3000；后端已撤销临时COMPASS_LLM_MODE=off覆盖，按现有配置运行于127.0.0.1:8000。未修改.env，未发送恢复后的模型请求。临时响应式窗口覆盖已重置，只保留Ask验收页。
