# Localhost 浏览器实测（2026-10-27）

## 新功能验收

- Ask Compass 登录后建立两段独立对话；New conversation 保存旧对话。历史列表可切换、归档、显示归档、Restore；归档恢复没有删除内容。
- 新页面从账号读取到同样的会话、旧答案和比较表。重新打开教授会话后 `Compare them` 比较原两位教授成功；活动会话仍独立存在。
- 在另一个新建 Ask 页面打开云端教授会话，再发送 `Give me their lab websites.`，成功返回原两人的 `https://ir.cs.emory.edu/` 与 `https://emorynlp.org/`。这是重新读取持久化快照后恢复上下文的实际验证。
- 近期活动查询返回两场 CPD 活动与两场学术讲座，日期、地点和 Eastern 时区显示正常；有目录报名地址时显示 Registration details。
- My Plan 合成 QA 机会包含组织、来源、状态、备注、个人截止日与两个任务。登录时本地项和任务迁入账号；刷新和新开页面均恢复相同数据。个人截止日为 2026-11-10，两个任务分别为 2026-11-02（完成）和 2026-11-05（未完成）。这些是测试数据，不是实际申请记录。
- 日期失焦保存和首屏 hydration 错误已修复；最终新建 My Plan 页面控制台无 error。
- 真实 Supabase：目录发布后 145 条，本地/远端一致性检查通过；临时 postgres API 使用真实 FAISS 资产搜索 `Show upcoming resume workshops` 返回 CPD Workshop: Resumes。RLS 回滚测试通过，无测试账号残留。
- 自动化：284 后端通过、1 skipped、1 xfailed；5 组前端存储测试、类型检查、生产构建通过。新增索引测试同时覆盖目录顺序/时区等价，以及元数据重排仍须报错。
- 截图：被 Git 忽略的 `evaluation/runs/browser-2026-10-27/history-and-events.png`、`cloud-plan-tasks.png`。记录不含登录密码、密钥或连接字符串。

限制：浏览器跨页面读取不等于第二台设备实测；部分 AI 草稿仍会被证据校验拒绝，目录证据回退有提示。首页小聊天需通过 Full workspace/Compare 转入保存的工作区；不宣称所有浏览器故障或并发编辑场景均已覆盖。

## 修复后回归

下方原始失败记录保留，不能视为当前版本状态。

- 姓名规则未被最近更新覆盖；旧参数化测试覆盖 `Jinho D. Cho`、`Jihno Choi` 等，但遗漏 `Jnho D. Cho`。相对目录名 Jinho Choi，这是名字和姓各一次编辑，旧的短姓保护规则拒绝了它。新增唯一候选、近似候选冲突测试；不会对单独姓氏启用自动模糊替换。
- 浏览器重新输入 `Find Eugene Agichtein and Jnho D. Cho`，已显示纠正提示和两位教授；输入 `Compare Eugene Agichtein and Jnho D. Cho` 已生成正确的双人比较。
- 普通搜索的有界证据现在为每个人提供 department、tags 和 summary；浏览器重跑原 Computer Science / machine learning 查询，回答已列出五位教授的正确部门。该次 AI 草稿未通过证据检查，页面使用目录证据回答；没有宣称该次 AI 草稿本身通过。
- 不通过检查的 AI 草稿不再直接展示；trace 保留原始拒绝原因。目录证据回退经过单独测试。
- 明确的 lab website 请求直接使用 catalog lab_url，并单独引用 source_url；五个对象的链接证据全部保留。找不到链接时说明目录缺失，不能用个人介绍页替代。
- 最终版本浏览器完成缺字比较 → `Give me their lab websites.`，实际返回 `https://ir.cs.emory.edu/` 和 `https://emorynlp.org/`，对象未变化。截图：`evaluation/runs/browser-2026-10-27/followup-websites-fixed.png`。
- 未知姓名的纯姓名补全可以恢复原双人请求和比较意图，已增加回归测试。
- 最终完整后端测试：278 passed、1 skipped、1 xfailed；未修改前端或密钥。

## 原始测试记录（修复前）

环境：Chrome，http://localhost:3000/ask；本地 JSON 目录；实际页面显示 AI evidence review。通过 UI 输入问题、选择卡片、点击 Compare 和展开 Search details。没有修改密钥或登录账号。

| 项目 | 实际结果 | 结论 |
| --- | --- | --- |
| 自然语言 machine learning 推荐 | 返回五位教授，包含 Data and Decision Sciences 的 Alexander Tolbert | 未擅自限定 CS，通过 |
| 明确指定 Computer Science | 五张结果卡片均为 Computer Science | 部门筛选通过 |
| 明确部门时的 AI 回答 | 卡片有部门，回答却说 Joyce Ho、Li Xiong、Wei Jin、Liang Zhao 的部门无法确认 | 回答与结构化数据矛盾，失败 |
| `Find Eugene Agichtein and Jnho D. Cho` | 无法识别 Jnho D. Cho，要求补充姓名 | 该拼写容错失败 |
| 仅回复 `Jinho D. Cho` | 匹配到 Jinho Choi，但仅返回一人 | 未恢复原始双人请求 |
| `Find Eugene Agichtein and Jinho D. Cho` | 返回 Eugene Agichtein 和 Jinho Choi | 通过 |
| 选一个/两个人 | 一个时 Compare 禁用；两人时启用 | 通过 |
| 点击 Compare selected (2) | 生成这两人的比较文字、表格、共同点和区别 | 通过 |
| 比较后 `Give me their lab websites.` | 仍回答这两人；trace 为 follow_up_on_previous_results / rerank_existing，复用两条记录 | 上下文路由通过 |
| 网站精确性 | Eugene 链接为 https://ir.cs.emory.edu/；Jinho 回答链接为 https://emorynlp.org/people/jinho-choi/，但卡片 Lab website 为 https://emorynlp.org/ | Jinho 使用个人介绍页冒充实验室首页，失败 |
| 多轮对话 | 页面保留五轮问题，旧回答可折叠展开 | 本次多轮保留通过，未验证刷新 |

补充：部分 Search details 的 verify 显示 missing or unrecognized source citations/URLs；界面仍标记 AI evidence review，不能据此认定证据校验完全通过。第一条搜索出现明显等待，其余也需等待生成；本次未进行精确计时。

截图保存在被 Git 忽略的 `evaluation/runs/browser-2026-10-27/`：`department-answer.png`、`name-typo.png`、`followup-websites.png`。

范围：本次重点实测部门约束、姓名、比较及网站追问；没有将登录、云端收藏、全部恢复路径、移动端或完整清单标记为已通过。未修改业务代码。
