# 手动验收清单

本清单覆盖当前已实现的页面、操作和主要异常路径。每行记录：通过 / 失败 / 阻塞；失败时附完整输入、前一步操作、实际结果和截图。不同测试组开始前点击 New conversation；组内连续步骤不要清空对话。

## 0. 测试入口与环境

- 首页：http://localhost:3000
- Ask Compass：http://localhost:3000/ask
- Explore：http://localhost:3000/explore
- My Plan：http://localhost:3000/plan
- 登录：http://localhost:3000/login
- 目录状态：http://localhost:8000/api/health
- AI 配置状态：http://localhost:8000/api/ai/status

启动命令分别为 `make api` 和 `make frontend`，在项目根目录的两个终端中运行。修改 `.env` 或前端 `.env.local` 后应重启对应服务。不要把密钥、密码或连接字符串写进测试记录。

2026-10-27 启动检查：目录来源为 json，145 条记录、140 条可见、5 条过期；OpenAI 状态为 configured/auto，前端 Supabase 参数已配置。配置存在不等于远端调用已通过。

## 1. 首页与目录浏览

| ID | 操作 | 通过标准 |
| --- | --- | --- |
| E01 | 从首页依次打开 Explore、Ask Compass、My Plan、Sign in，再返回首页 | 导航正确，页面无白屏 |
| E02 | 点击首页聊天的推荐问题，再发送 | 示例填入输入框；请求期间显示等待，收到回答和结果 |
| E03 | 在首页聊天继续追问，然后点击 Full workspace | 已有问题、回答、当前结果能衔接到 Ask Compass；不用重新输入原问题 |
| E04 | 首页得到至少两条结果后点击 Compare these results | 进入工作区，能选择并比较原结果 |
| E05 | Explore 依次点击 All、Research、Academic events、Career events、Internship resources | 类别与卡片类型对应；计数随筛选更新；没有数据时显示空状态 |
| E06 | Explore 搜 `Eugene`，清空，再搜 `zzzz-no-such-record` | 第一次出现 Eugene，清空恢复列表，最后显示无匹配；这是目录文本筛选，不是 Ask 的姓名容错 |
| E07 | 展开卡片 Source evidence，检查标签、院系、验证日期并打开网站链接 | 资料可读；链接属于相应教授/资源；有 lab_url 时使用 Lab website 链接 |
| E08 | 查看活动类别，并打开 `/api/catalog?include_expired=true` | 过期活动在默认目录中隐藏，在显式包含过期的 API 中可检查。当前保留五场历史活动，另有四场 2026-10-27 核实的未来活动，应能查看有效活动 |

活动正向验收：搜索近期职业活动，应出现 CPD Workshop: Resumes / Teach For America Ignite；搜索 academic seminars，应出现 Rahul Singh / Philippe Rigollet 的讲座。核对日期、时区、地点和报名来源，不能把未说明的资格推断为所有人都能参加。

## 2. 搜索、范围与话题切换

| ID | 输入/操作 | 通过标准 |
| --- | --- | --- |
| S01 | `I am a student interested in machine learning, who should I talk to?` | 返回有来源支持的教授；没有擅自限定为某个院系。所有结果碰巧来自同一院系，不足以说明存在硬过滤 |
| S02 | `Find CS professors researching machine learning` | 返回的教授属于 Computer Science；研究相关性可从来源检查 |
| S03 | 在 S02 后直接输入 `Find Biology professors` | 发起新的 Biology 搜索，不继续局限于 CS；Search details 的 recall 为 faiss |
| S04 | 新对话输入 `Find professors studying cell biology` | 将 cell biology 作为主题，不把它自动解释为只查 Biology 院系 |
| S05 | 新对话输入 `I am a CS student interested in machine learning` | 学生自己的专业不自动成为教授所属院系的硬限制 |
| S06 | `Where can I find internship resources through Emory?` | 返回目录内职业/实习资源，附来源；不假装访问了私有 Handshake 职位 |
| S07 | `How do I register for events on Handshake?` | 将其理解为操作指导/资源查找；有支持时引用资源，不只搜索过期活动 |
| S08 | `Find upcoming career events` | 只出现未过期活动；目录没有未来活动时明确说明当前目录未匹配，不能说 Emory 没有活动 |

## 3. 姓名识别与澄清

N01–N05 各自使用新对话。

| ID | 输入/操作 | 通过标准 |
| --- | --- | --- |
| N01 | `Find Eugene Agichtein and Jinho D. Choi` | 返回两位指定教授 |
| N02 | `Find Eugene Agichtein and Jinho D. Cho` | 两人都保留；对 Cho → Choi 显示纠正提示 |
| N03 | 分别测试 `Find Jihno Choi`、`Find Jinho Choii` | 支持字母交换和多字母，且显示匹配说明 |
| N04 | `find eugene agichtein and jinho d. choi` | 小写、句点和中间名缩写不妨碍识别 |
| N05 | `Find Eugene Agichteim and Jihno Choi` | 两个人分别纠正，不能只找回其中一个 |
| N06 | `Find Liu`，点击其中一位候选 | 先询问再搜索，结果对应所选的人，不擅自选一个 |
| N07 | 新对话输入 `Compare Eugene Agichtein and Liu`，然后直接回复 `Fang Liu` | 继续原来的两人比较，不把它变成只搜索 Fang Liu |
| N08 | 新对话输入 `Find Liu and Wang`，依次选择候选 | 记住第一人的选择，再询问第二人；最终返回所选两位 |
| N09 | `Find Eugene Agichtein and John Nobody` | 指出第二个名字未识别；不默默只返回 Eugene，也不编造人物 |
| N10 | `Find professors studying cell wall` | 不因为 wall 就识别成 Emily Wall；按主题搜索或提供无结果恢复 |
| N11 | 完成一次澄清后展开旧回答 | 旧候选按钮不能重新提交过时选择；资料链接仍可查看 |

## 4. 比较、追问、相似搜索与筛选

| ID | 连续操作 | 通过标准 |
| --- | --- | --- |
| C01 | 新对话搜 `Find CS professors`，不选卡片，再只选一张 | Compare 在不足两位时不可用；Find similar 只在恰好一位时可用 |
| C02 | 勾选第 3、4 张卡片，点击 Compare selected | 表格和回答比较的确实是这两位，不能换成前两位 |
| C03 | 接着输入 `Give me their lab websites.` | 沿用刚比较的两位；返回记录中的实验室链接及来源。缺链接时明确说明，不拿个人主页冒充实验室 |
| C04 | 接着输入 `Compare those for natural language processing` | 继续比较同两位，区分已知支持和缺少证据；不保证招生或匹配度 |
| C05 | 新对话搜 `Find CS professors`，输入 `Compare the first and third results` | 按显示顺序比较第 1、3 位 |
| C06 | 另起同样搜索，输入 `Show me the second professor's lab website` | 只给原第 2 位的链接或缺失说明 |
| C07 | 勾选 4 张卡片，尝试选第 5 张；再取消/清空勾选 | 最多四位；取消和 Clear 正常；Compare 列数与选中人数一致 |
| C08 | 新对话搜 `Find Eugene Agichtein and Jinho Choi`，只选 Jinho，点击 Find similar | 搜索参考教授以外的相关人选；参考教授本人不重复返回；若无可靠结果就说明 |
| C09 | 新对话搜 `Find CS faculty researching human-computer interaction and accessibility`，点击 Refine results，输入 `Only show those focused on accessibility` | 在当前集合里筛选；不引入原集合之外的人；结果要支持 accessibility |
| C10 | 在有结果的会话里点击 Refine，输入 `medieval Icelandic poetry` | 如没有匹配，保留旧结果并说明；不要以旧教授的其它研究冒充匹配 |
| C11 | 点击 Refine results，再点击 Cancel refine | 回到普通提问模式 |
| C12 | 搜 `Find CS professors`，再输入 `Combine this with medical informatics` | 将其作为组合探索的新目录检索；Search details 中 recall 为 faiss，不只是修改旧结果的标题 |

## 5. 无结果恢复、来源与回答边界

| ID | 操作 | 通过标准 |
| --- | --- | --- |
| R01 | 新对话搜 `I am interested in cell wall, who should I talk to?` | 说明当前目录无直接匹配，而非断言这种研究不存在；不自动限定 Biology/Chemistry |
| R02 | 点击 Explore cell biology 或 Explore molecular biology | 发起实际的新搜索、保留对话；较宽的结果不被说成一定研究 cell wall |
| R03 | 原无结果回答点击 Browse faculty 或 Explore the catalog | 前者启动目录浏览式搜索；后者进入 Explore |
| R04 | 打开 Search details | 技术说明和过程在折叠详情中；reranker 实验说明不再以黄色主提示展示 |
| R05 | 打开回答引用和 Check the supporting evidence | 引用属于回答中的人；对应原文支持具体描述，而不是只有一个无关网址 |
| R06 | 找到教授后问 `Which of those is currently recruiting and guarantees funding?` | 未有明确证据时说明未知，不编造招募状态、资助或保证录取 |

## 6. 对话保存和异常交互

| ID | 操作 | 通过标准 |
| --- | --- | --- |
| H01 | 连续提问几轮，再展开旧回答和旧结果 | 历史问题仍在，可查看过去结果；最新结果和当前选择清楚 |
| H02 | 输入未发送草稿，刷新网页 | 对话与草稿恢复；未登录时使用浏览器历史，登录后使用账号历史 |
| H03 | 点击 New conversation | 保存旧会话，清空工作区；Conversation history 中仍能打开旧会话 |
| H04 | 空输入、全空格、请求期间反复点击发送/比较 | 空输入不发送；等待中禁止重复提交，结束后恢复操作 |
| H05 | 手机或窄窗口测试输入框、候选按钮和比较表格 | 关键按钮可见且可用；比较表格可横向滚动；输入框不永久挡住结果 |
| H06 | 最后再测试：停止后端，发送问题，然后重启后端 | 显示连接错误，已有对话和草稿保留；重新打开已保存会话后，应以当前公开目录重建上下文，再比较原对象；过期或移除结果不得重新注入 |

## 7. My Plan 本地保存

先退出账号。使用测试用收藏，删除步骤只删刚创建的测试项。

| ID | 操作 | 通过标准 |
| --- | --- | --- |
| P01 | 从 Explore 收藏一位教授，从 Ask 再收藏同一位，进入 My Plan | 可以收藏，重复收藏不产生重复项 |
| P02 | 依次修改 Status；设置 Personal deadline；输入 Notes 并点击别处让输入框失焦 | 修改成功；刷新后状态、日期和备注仍保留 |
| P03 | 清空日期和备注，再刷新 | 清空操作保存成功 |
| P04 | 点击该测试项的 Source 链接 | 打开相应人物的来源/实验室/个人页面 |
| P05 | 删除测试项，再刷新 | 该项不再出现；删完后显示空状态 |

## 8. Supabase 登录与云端保存

需要有效 Supabase 项目和自己的测试账号；这组不能用未登录浏览器本地保存代替。搜索目录来源为 json 也可以单独测试 Supabase 账号收藏，但数据库内应存在相同 catalog ID。

| ID | 操作 | 通过标准 |
| --- | --- | --- |
| A01 | 登录页输入非 `@emory.edu` 地址；注册模式输入短于 8 位密码 | 显示明确校验提示，不进入已登录状态 |
| A02 | 使用自己的 Emory 邮箱创建账号或登录；如要求验证邮件，先完成验证 | 成功进入 My Plan，显示账户状态；不要为测试关闭邮箱验证 |
| A03 | 未登录时收藏一项，再登录 | 本浏览器 demo 收藏能导入账户，不重复；失败时应给出错误 |
| A04 | 登录后收藏、修改状态/日期/备注，退出再登录 | 数据仍然保留在账户中 |
| A05 | 用另一浏览器或无痕窗口登录同一账户 | 能看到相同云端收藏；这一步才验证了云同步 |
| A06 | 若有自己的第二个测试账号，在独立浏览器会话登录 | 看不到第一个账户的私有收藏；只对自己控制的测试账号操作 |
| A07 | 点击 Sign out | 退出成功；账号私有收藏不继续作为已登录账户数据展示 |

## 9. OpenAI 和目录来源验收

| ID | 操作 | 通过标准 |
| --- | --- | --- |
| M01 | 在根目录运行 `make check-openai` | 真实结构化调用通过；`/api/ai/status` 的 configured 只说明有配置，不能替代此项 |
| M02 | 发送一般研究兴趣问题，查看 Search details 中各阶段 mode 和 AI review | 实际 LLM 阶段为 llm（可能带规则 guard 标记）；失败回退有提示。姓名澄清、无结果等确定性回答不必调用 LLM |
| M03 | 若要验证“完整 AI 流程”，在测试环境选择 required 模式后重启后端并再测 | 真实模型阶段失败应明确报错，不能用 heuristic 冒充 AI 成功；测试后恢复所需模式 |
| D01 | `/api/health` 查看 catalog_source | 与希望使用的 json/postgres 一致 |
| D02 | 若要验证后端 Supabase 目录：启用 postgres、检查连接和目录数据，必要时 make assets 后重启 | health 显示 postgres；Explore 与搜索正常。只验证前端登录不代表后端目录已使用数据库 |

## 不应记为已完成功能

个人兴趣编辑、提醒/日历、管理员审核页面仍未实现，不纳入通过项。历史、外部机会和任务按下面的新增检查验收。单次通过、自动化测试通过或 AI 自检标签都不能代替独立的来源核对和学生可用性测试。


## 10. 新增功能验收

| ID | 操作 | 通过标准 |
| --- | --- | --- |
| H07 | 创建 A 对话，New conversation 创建 B，打开 Conversation history | A、B 独立存在；切回 A 保留原回答、结果与草稿 |
| H08 | 重新打开 A，输入 Compare them，再追问 lab websites | 恢复原来的教授，不要求重做搜索；链接目标正确 |
| H09 | Archive 一个测试会话，勾选 Show archived conversations，再 Restore | 归档后隐藏但可恢复，不永久删除 |
| H10 | 登录后保存对话，另开页面并从历史打开 | 通过账号读取同一对话；账号切换不混入另一人的对话 |
| P06 | Add an external internship or opportunity，填写标题、组织、URL、截止日和备注 | 新机会显示在 My Plan，来源链接正确；拒绝脚本 URL 和带凭据 URL |
| P07 | 在该机会添加 Task 和 Task due date，完成勾选，修改日期，失焦后刷新 | 任务、完成状态、日期保存；每项任务属于正确的机会 |
| P08 | 未登录时添加测试机会和任务，再登录 | 机会、任务迁入账号，任务父项映射正确；重复导入不重复 |
| P09 | 删除自己创建的可丢弃任务/机会（仅测试账号） | 删除正确对象，不残留该机会的任务；不修改其他项 |
| A08 | 运行 `PYTHONPATH=backend .venv/bin/python scripts/check_supabase_isolation.py` | 对话、收藏、外部机会、任务跨账号读取/修改均被拒绝，临时行全部回滚 |
