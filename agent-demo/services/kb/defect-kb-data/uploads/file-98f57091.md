# 缺陷修复沉淀（pitfalls）

> 本文件汇总**服务端 / 小程序前端 / 运营后台前端**三端已合入 master 的 Bug 修复中**可复用的根因与教训**，作为「缺陷知识卡片」的种子库。
> 数据来源：`dev_context/`（evolution/pitfalls.md、architecture/*、bug-*.md）+ git 修复记录（`fix(...)` commit，截至 2026-06-23）。
> 组织方式：服务端按单个修复展开；小程序前端因数量大（200+ 修复）按「踩坑家族」归纳，每族挂代表性 KKQA / commit 证据；运营后台前端按单个修复展开。
> 用途：① 新需求开发前快速扫一遍，避免重复踩坑；② 后续逐条沉淀为缺陷知识卡片。

---

## 高频坑点 TOP（先看这里）

**服务端**

| # | 坑点家族 | 一句话 | 涉及案例 |
|---|---------|--------|---------|
| S1 | **缓存失效遗漏 / 滞后** | 用户态数据被多个 cache key 持有，写路径必须 DEL 全部受影响 key；失效优先内联 DEL 而非异步事件；TTL 别太长（线上改 TTL 还要同步 Apollo） | user-cities 遗漏(06-08) / 彩蛋内联 DEL(05-25) / 进度 TTL 60s(05-25) |
| S2 | **进度分子分母口径漂移** | 任何对外 X/Y 进度，分子分母必须出自同一「online 配置交集」口径，只改一边必留对不上 | P017 >100%(06-03) / 3/2 截断(05-25) / 城市卡两端对不上(06-03) |
| S3 | **枚举/序列化脏数据硬失败** | 枚举重写必配数据迁移；反序列化对未知值 lenient（→null 兜底）；缓存对象含 LocalDateTime 必注册 JavaTimeModule | CouponUnlockType 全线 500(05-25) / Redis 50001(05-15) |
| S4 | **契约字段缺失 / 口径分叉** | 前端展示依赖的字段须在契约（TypeSpec SSOT）显式承载并随 JOIN 下发；红点等多维度状态须按维度拆字段 | UserStampVO 缺 stampName(06-15) / RedDot 拆全局+当前景区(06-09) / 券副标题去重过头(06-09) |
| S5 | **部署 / 环境配置事故** | 按 env 自动发现服务地址的 SDK 必须按 Maven/Spring profile 注入、禁字面值；prod profile 配置须与健康检查端口对齐；跨 namespace 可达性是真机盲区 | 发号 SDK env=PROD 致 stag login 50001(06-18) / prod server.port 缺失健康检查重启(06-16) / 雪花多 Pod 撞号(06-18) |

**小程序前端**

| # | 坑点家族 | 一句话 | 涉及案例 |
|---|---------|--------|---------|
| F1 | **真机 tap 合成 / touch 透传**（jest 测不出） | 浮层只 catchtap 不拦 touchmove 会透传到 `<map>` 拖图；catch:touchstart/touchend 会阻断子 tap 合成 | KKQA-69169 / KKQA-69275 / 84ed4d73 |
| F2 | **popupQueue 弹窗状态机** | 共享单例需 ownerRoute 过滤；全屏阻断弹层需屏蔽底层 marker/蒙层；非可中断 home 弹窗会占位阻塞领券弹窗，需整栈 stash | bug-202606021727 / KKQA-69139 / KKQA-69293 / KKQA-69315 |
| F3 | **地图原生组件 / cover-view / iOS remount** | map 上元素改 cover-view；锚定 cover-view 须每个独立 marker-id 槽位 + 同帧 .slice() 重锚；缩放/region-change 多次 setData 须同帧合并 | 452e5ac1 / d67ac7a5 / KKQA-69257 / KKQA-69356 |
| F4 | **定位权限 / GPS / mock 坐标** | onShow recheck 权限 + 重启 GPS stream；用户真实权限优先级高于 debug mock；mock 注入坐标不得触发收集；mock 后须显式落 locationState=normal | KKQA-69179 / KKQA-69253 / KKQA-69350/69351 |
| F5 | **太阳码深链冷启动 / 景区上下文原子切换** | 深链 viaScene 守门；景区上下文以 activePack 为单一核心源，丢弃 stale 返回；offline/无效 scene 静默回退防 reLaunch 死循环 | KKQA-69189/69190 / KKQA-69222 |
| F6 | **乐观 vs 悲观更新（云端权威）** | 强视觉切换最终统一悲观更新（接口成功才切，失败仅 toast 不写本地） | KKQA-69200 切角色 / KKQA-69201 寻宠 / KKQA-69346 |
| F7 | **硬编码兜底文案下线 / 后端原值透传** | 副标题/有效期一律后端原值透传（含空串），删前端 fallback；去重逻辑别误伤合法相同文案 | KKQA-69162 / KKQA-69202 / KKQA-69236↔69236-fix |
| F8 | **前后端字段口径统一** | 处足迹=stampCount；券态统一 displayStatus；flags key 对齐契约；枚举对齐 CouponUnlockTypeEnum | KKQA-69159 / KKQA-69206 / firstGuideShown / KKQA-69316 |
| F9 | **红点跨景区串区残留** | 切城后须重拉当前景区红点 + 重建 capsule 快照前先同步；跨景区只更新全局通道不污染当前 | KKQA-69261 / M020 round-1/2/3 / 9d6e9f98 |
| F10 | **图片闪烁 / 真机渲染盲区** | CDN 签名 URL 轮换致切回闪烁需 URL 稳定化；ctx.filter 灰化真机失效改 getImageData；基础库 2.33+ 禁 WXSS 本地 url() | KKQA-69297 / KKQA-69303 / e92bb296 / KKQA-69262 |
| F11 | **错误态 / 技术报错上屏** | 错误态恒用友好文案，原始报错只 console 不上屏；后端原始 message 不直出（如 42807） | KKQA-69250 / KKQA-69271 |
| F12 | **头像 / COS / CDN（运维侧）** | chooseAvatar 三态归一；STS Policy 补 name/ 前缀；缺 file 字段映射 40001 非 50001 | 40002540 / a567563a / 6ac03e6c |

**运营后台前端（frontend-admin）**

| # | 坑点家族 | 一句话 | 涉及案例 |
|---|---------|--------|---------|
| A1 | **API 调用未走统一 apiFetch / basePath** | 浏览器侧 API 调用须统一走 apiFetch（带 basePath），create/update 也不例外 | 2cf918c9 / dee34f37 |
| A2 | **SSO / 环境配置容错** | CI 缺 .env.* 不应 fail-fast；SSO 登录弹窗按环境硬关；canonical host 重定向默认关 | 3ef03a08 / 354dc351 |
| A3 | **表单 select value/options 漂移** | select 组件 value 与 options 须自动同步，否则校验失败 | be9cf18a |
| A4 | **二维码 envVersion 配置** | 太阳码 envVersion（trial/release）须随发布阶段切换 | 7caa9396 / 1b2a1d75 |

---

## 一、服务端

> 按单个修复展开。最新在最上面。

### 摘要

| 日期 | 关键坑 | 根因类型 | 教训 |
|------|--------|---------|------|
| 2026-06-18 | 发号 SDK `env=PROD` 字面值致 stag login 全线 50001 | 部署配置/跨 namespace 可达性盲区 | 按 env 自动发现 ZK 的 SDK 必须用 Maven Resource Filtering + profile 注入 env，禁字面值；跨 namespace 可达性须 stag/prod 各 1 Pod 冒烟 |
| 2026-06-18 | K8s 多 Pod 雪花 workerId 静默撞号 | 自研雪花 workerId 本地分配 + 默认兜底 | 迁移快看中心化发号 SDK，机器位收归发号服务集中分配，根因消除 |
| 2026-06-16 | prod 容器健康检查重启循环 | prod profile 缺 server.port 回落 8080 | prod/stag profile 端口须与部署平台健康检查端口（9319）对齐 |
| 2026-06-15 | 景点下架后已获印章名回退「景点N」 | 契约 UserStampVO 缺 stampName | 前端展示依赖字段须在契约显式承载并随 LEFT JOIN 下发；offline 保真、硬删除 null 兜底 |
| 2026-06-11 | 未接受任务可直连接口越级收集碎片 | 服务端无 debut_shown 闸门 | collectFragment 在 nonce/lock 前补任务接受闸门（42807），复用错误码不新增 |
| 2026-06-09 | 切 tab 红点闪烁 / 误清 | 红点单一共享值 + listCoupons 误 recompute | 红点拆「当前景区 / 全局」两维度字段；移除恒判 false 的 recompute |
| 2026-06-09 | 券名与使用说明相同时副标题全缺失 | 去重逻辑「==name 隐藏」过头 | 去重只保留「空白→回退配置」一边，相同文案视为合法配置 |
| 2026-06-08 | 收集碎片后 P012 足迹/城市卡计数滞后 | 缓存失效遗漏 key | 收集/完成事件要 DEL 全部受影响 cache key，含 `cache:user-cities` |
| 2026-06-08 | 查看券后新券不再亮红点 | 「记录存在」判定 vs 时间窗 | 红点未读改按 `seen_at` 时间窗判定，不能用「seen 记录是否存在」 |
| 2026-06-05 | days 券领后看不到真实过期日 | VO 派生 vs 写库语义边界 | 「截止点」用 VO 现场派生，不写 `expired_at`（该列语义为过期终态时刻） |
| 2026-06-04 | 广告碎片仍被景点时序拦 42802 | 豁免口径不完整 | 豁免要在校验入口早返回，覆盖全部时序维度 |
| 2026-06-04 | 多景区海报太阳码取错景区 | 配置与单一事实源脱钩 | 首发城市统一走 `t_tourism.is_pinned`，删除硬编码 `default-tourism-code` |
| 2026-06-04 | 单开碎片时序可越级收集 | 校验逻辑耦合开关 | 景点时序/碎片时序独立判定，不可共用一个短路开关 |
| 2026-06-03 | P017 角色记忆进度 >100% / 两端对不上 | 进度分子分母口径漂移 | 分子分母必须**同源 online 配置交集**口径 |
| 2026-06-03 | 切角色失败死循环 / 笼统 40002 | 错误码语义不可观测 | 拆分语义化错误码（40003/42807），便于监控区分非法传参与业务态 |
| 2026-05-25 | merge 误把 ErrorCode 退回 TOKEN_MISSING | merge 退化覆盖已修分支 | merge 后必跑全套单测；微信 errcode 不可误判为「未登录」 |
| 2026-05-25 | `/progress/cities` 等全线 500 | 枚举重写漏数据迁移 + 反序列化硬失败 | `fromJsonValue` 对未知值返 null + WARN，下游兜底 locked |
| 2026-05-25 | P002/P008/P011/P017/P018 图片裂图 | MapStruct interface 退化丢 @AfterMapping | Converter 用 abstract class；`signCdn` 必须 private（否则被当 universal converter 误签所有 String） |
| 2026-05-25 | 彩蛋完成后进度延迟 ~5.5min | 缓存失效依赖异步事件 | 状态推进时**内联 DEL** cache key，对齐 markFinaleShown 模式 |
| 2026-05-25 | 进度类缓存最长滞后 ~5min | cache TTL 过长 | 用户态进度 cache TTL 降到 60s；线上需同步 Apollo |
| 2026-05-25 | POI 碎片显示 3/2 破坏 UI 不变量 | 下架后分子>分母 | 分子按当前 online fragmentIds 求交集，`min` 截断 |
| 2026-05-20 | 碎片卡立绘空圈 / 对白缺失 | Converter 漏映射字段 | 补 `boundEasterEggId` 映射；契约字段名两端对齐 |
| 2026-05-15 | areas/online 等 50001 | Redis 序列化 LocalDateTime | RedisConfig 注册 JavaTimeModule |

### 详情

### 2026-06-18 | 发号 SDK `env=PROD` 字面值致 stag login 全线 50001 ⚠️经典部署事故

- **模块**：全局唯一 ID 生成（发号 SDK 接入链路 — env 注入方式）
- **角色**：后端
- **触发来源**：`setting.properties` 字面 `env=PROD` 合入 stag 分支部署到 `ai-stag` namespace；首个新用户首登触发 `BufferedIdGeneratorClient.<clinit>` → 拉到 prod ZK `*.tencn:2181` → stag 网段不通 → timeout → `ExceptionInInitializerError` → JVM 永久 errored → 之后所有 login `NoClassDefFoundError` → 50001，约 30 分钟全部 login 不可用
- **决策结论**：对齐 role-game-backend 已生产验证 pattern——`setting.properties` 改 `env=@env@` 占位符 + pom `<resources filtering=true>` + `stag`(activeByDefault)/`prod` 两个 profile 在打包期注入 env；新增结构性红线测试 `IdGeneratorBuildContractTest` 卡 4 类回滚
- **踩坑与教训**：
  - 按 env 自动发现 ZK/服务地址的中心化 SDK，配置**必须按 Maven/Spring profile 分环境注入，禁止字面值**。
  - 跨 namespace / 跨集群 / 跨网段访问外部服务的真实可达性是 **jest 单测盲区**（单测走 standalone 不连真 ZK），必须 stag/prod 各 1 Pod 真机冒烟（看 SDK 初始化日志 + 首个真实业务请求）。
  - prod 流水线必须显式 `mvn package -Pprod`，否则默认激活 stag profile → prod 拿 stag 发号 ZK 重蹈事故。
  - 红色预警（ADR 写过「待运维确认 ZK 可达性」）未消除不应合入。
- **影响范围**：login 链路（新用户路径）；pom / setting.properties / ADR-005
- **关联文件**：`backend/pom.xml`、`backend/src/main/resources/setting.properties`、`IdGeneratorBuildContractTest.java`、`docs/adr/ADR-005-snowflake-id-generation.md`、`dev_context/architecture/id-generation-kuaikan-sdk-migration.md`
- **commit**：`8ac6ae3a` / `11a9b9fd`

### 2026-06-18 | K8s 多 Pod 雪花 workerId 静默撞号 → 迁移中心化发号 SDK

- **模块**：全局唯一 ID 生成（`t_user.user_id` / `t_user_coupon.user_coupon_id`），跨 identity / coupon BC
- **角色**：后端
- **触发来源**：实际部署为 K8s 2 Pod（+ HPA 弹性 / Pod 漂移 / 滚动发布），与 ADR-005 原「首发期单实例」假设不符；自研雪花 `@Value("${snowflake.worker-id:1}")` 默认 `:1` 在多 Pod 下静默兜底为同一 workerId → 同毫秒 ID 100% 冲突
- **决策结论**：改委托快看中心化发号 SDK `BufferedIdGenerator.getId()`（双缓存 segment，按秒趋势递增），机器位由发号服务集中分配；保留 `SnowflakeIdGenerator` 类名 + `nextId()` 签名做薄包装，调用点/单测零改动、一行可回滚
- **放弃方案**：A. Redis 槽位 SETNX 自动抢占——仍是业务节点自行抢 workerId，长 STW/主从异步复制有重复窗口，否决；B. UUIDv4/v7——随机写页分裂、影响面大，否决；C. 继续自研雪花 + 启动强校验 workerId——HPA 动态扩缩仍需外部协调，否决
- **踩坑与教训**：SDK 自建 Dubbo 运行时不走 Spring 集成（只引 dubbo 核心 + zookeeper + netty + SDK，不引 starter）；enforcer requireUpperBoundDeps 冲突需 dependencyManagement 锁版本 + excludes 豁免；单测须 standalone + 离网（备 setting.properties / idgenerator.properties）；项目目标 JDK8，本机 JDK25 下 SpotBugs 崩溃为预存环境问题
- **影响范围**：pom 依赖 + 配置 + `SnowflakeIdGenerator` + ADR-005 / ops-checklist
- **关联文件**：见 `dev_context/architecture/id-generation-kuaikan-sdk-migration.md`
- **commit**：`411351a7`（迁移）/ `383fc2d9`（被取代的 Redis SETNX 方案）

### 2026-06-16 | prod 容器健康检查重启循环（缺 server.port）

- **模块**：部署 / 配置（application-prod.yml）
- **角色**：后端
- **触发来源**：prod profile 缺 `server.port`，应用回落默认 8080；部署平台 EXEC 健康检查固定 `curl 127.0.0.1:9319/health` → 容器启动成功后约 30s 被判不健康反复重启、部署不成功
- **决策结论**：`application-prod.yml` 补 `server.port=9319`，与 `application-stag.yml` 对齐
- **踩坑与教训**：prod/stag profile 的服务端口必须与部署平台健康检查端口一致；profile 差异化配置漏项会让「启动成功」假象掩盖部署失败。scope 仅一处，其余 stag/prod 差异（state-reset/redis）为有意，不顺手改。
- **影响范围**：prod 部署
- **关联文件**：`backend/src/main/resources/application-prod.yml`
- **commit**：`1a95f181`

### 2026-06-15 | 景点下架后已获印章名缺失 — UserStampVO 补 stampName（KKQA-69268）

- **模块**：P011 礼品页「纪念印章」Tab（M017）/ 景点下架兜底（PRD §1.7）
- **角色**：后端
- **触发来源**：前端并集修复（4537482a）依赖 `UserStampVO.stampName`，但契约原本只有 poiId/stampImageUrl/unlockedAt 三字段，无 stampName → 下架印章名回退「景点N」
- **决策结论**：契约 TypeSpec SSOT 新增 `stampName?`，取 `t_poi.short_name` 随 `selectByUserAndTourismJoinPoi` 的 LEFT JOIN 一并下发；offline 名/图保真，硬删除则 null（前端走通用兜底）；经 `generate.sh` 重新生成产物
- **踩坑与教训**：前端展示依赖的字段必须在契约显式承载——`s.stampName` 永远 undefined 是「契约没这个字段」而非数据问题。重新生成时 RedDotVO 出现既有生成漂移，`git checkout` 还原保持 scope 最小。该字段为 t_poi 实时取值（非快照），PRD §1.7「用户感知 ≥ 数据洁癖」。
- **影响范围**：P011 印章 Tab；UserStampVO 契约
- **关联文件**：`contracts/typespec/main.tsp`、`UserStampMapper.xml`、`UserStampWithPoiInfo.java`、`ProgressDetailAssembler.java`、`dev_context/bug-202606151641-kkqa-69268-stamp-name-join.md`
- **commit**：`aa69251b` / `0fdbc3b0`

### 2026-06-11 | 未接受任务时服务端拒绝碎片收集（API043 兜底）

- **模块**：M013 任务接受 / P002 TASK_ACCEPT_SHEET / M010 碎片收集（API043）
- **角色**：后端（不改前端，用户明确要求）
- **触发来源**：未点「接受任务」时落点在收集圈内仍自动触发 collectFragment；前端 `_evaluateSenseAndCollect` 守门缺「任务是否已接受」闸门，服务端 `doCollect` 又对缺失进度行自动 INSERT `debut_shown=0` 照常收集 → 来者不拒
- **决策结论**：`collectFragment` 在 tourism 校验后、时序/nonce/lock 之前新增「任务接受闸门」——进度行不存在或 `debut_shown=0` → 抛 `42807 CHARACTER_DEBUT_NOT_SHOWN`（复用现有码，与 switchActiveCharacter 同口径，不新增契约枚举）；放在 nonce/lock 之前，未接受任务的请求不消耗 nonce 与锁
- **踩坑与教训**：API043 设计期把「进度行缺失」当半注册兜底，从未把 debut_shown 作为收集闸门。其他「需先接受任务才能写」的接口应同样校验。**前端待办**：`home._evaluateSenseAndCollect` 应补 `_hasAcceptedTaskForArea` 闸门 + 红线测试，使 42807 不在正常用户路径触发（当前服务端只兜「绕过/漏拦」）。
- **影响范围**：碎片收集接口（含广告碎片）；contracts + api-business-rules
- **关联文件**：`FragmentCollectServiceImpl.java`、`dev_context/bug-202606111825-collect-fragment-require-task-accept.md`
- **commit**：`c88285fa`

### 2026-06-09 | 红点拆分当前景区/全局两维度（切 tab 闪烁 / 误清）

- **模块**：M020 红点 / 券中心
- **角色**：后端（+ 小程序 fan-out）
- **触发来源**：红点原为「单一共享值」（当前景区券与全局「我的」tab 角标同源），且 listCoupons 调 recompute（依赖 c.status/c.seen，实为 displayStatus 且无 per-coupon seen，恒判 false）误清刚点亮的红点 → 切 tab 红点闪烁/消失
- **决策结论**：契约 `RedDotVO` 新增 required 字段 `hasUnseenAvailableCouponAnyTourism`；后端逐景区 OR 聚合全局口径（当前景区命中短路），生成模型默认 false 兼容旧 60s 缓存反序列化；小程序 `applyRedDotVO` 按两字段 fan-out，新增 `clearCurrentTourism`（仅清当前景区通道、保留全局、含跨城守卫），listCoupons 移除 recompute
- **踩坑与教训**：红点这类「多维度状态」必须按维度拆字段——角色头像/查看奖励/城市卡走当前景区，底部「我的」tab 走全局。把不同维度塞进一个共享值必然互相污染。生成模型给默认 false 是为了兼容旧缓存反序列化。
- **影响范围**：4 处红点显示位；RedDotVO 契约、M020
- **关联文件**：`RedDotServiceImpl.java`、`contracts/`、`frontend-mini/utils/red-dot.js`、`services/coupon.js`
- **commit**：`fe6f8b52`

### 2026-06-09 | 券名与使用说明相同时仍展示副标题（去重过头回退）

- **模块**：M 券中心（coupon）
- **角色**：后端（+ 前端 deriveInstructionsText）
- **触发来源**：KKQA-69236 为躲避「接口误把券名写入 instructions」加了「instructions==name 则隐藏副标题」，导致运营合法地把券名与使用说明配成相同文案时，P011/P005/P018/核销/领取弹窗副标题全缺失
- **决策结论**：移除「==name 隐藏」这半边，仅保留「instructions 空白 → 回退配置使用说明」这一仍有用的兜底（后端 `UserCouponAssembler.isUsableInstructions` 仅判空白；前端 `deriveInstructionsText` 去掉 ===name 判定）
- **踩坑与教训**：为修一个边缘脏数据场景加的去重规则反而误伤了合法配置——「相同文案」按产品口径视为合法。翻转 5 处锁定旧 ==name 行为的断言并逐处注释 rationale（呼应 no-regression §4.3）。
- **影响范围**：所有券副标题展示位
- **关联文件**：`UserCouponAssembler.java`、`frontend-mini/utils/coupon-instructions.js`
- **commit**：`1b6fdad5`（前置 bug 引入：`0f9ab2e7` KKQA-69236）

### 2026-06-08 | 收集碎片失效 cache:user-cities（P012 计数滞后）

- **模块**：M013 进度 / 缓存 / P012 / API043 / API052
- **角色**：后端
- **触发来源**：收集碎片后切到 P012「我的」Tab，足迹聚合与城市卡计数在缓存窗口内返回旧值
- **决策结论**：`CollectCacheInvalidationListener` 在 `onFragmentCollected` 和 `onPoiCompleted` 两处分别 DEL `cache:user-cities:{userId}`，与既有 `onTourismCompleted` 对齐
- **踩坑与教训**：又一例「缓存失效遗漏 key」——同一份用户态数据被多个 cache key 持有时，写路径失效要覆盖**全部**受影响 key。`onPoiCompleted` 独立补 DEL，不假设两个事件总是同时发生。
- **影响范围**：P012 足迹聚合、城市卡记忆片数/印章数
- **关联文件**：`CollectCacheInvalidationListener.java`
- **commit**：`447af411`

### 2026-06-08 | M020 红点按 seen_at 时间窗判定（查看后新券不再亮）

- **模块**：M020 红点 / 券中心 / API064 / API065
- **角色**：后端
- **触发来源**：用户切到 P011 写入 seen 记录后，之后再获新可领券也不再点亮红点
- **决策结论**：`computeHasUnseen` 改为 `hasUnseen = 存在可领券 ∧（从未查看 ∨ 存在某可领券「变为可领时刻」> seen_at）`；「变为可领时刻」由 `UnlockConditionEvaluator.resolveUnlockedAt` 与解锁口径同源派生
- **踩坑与教训**：「有没有看过」是**时间窗**问题，不是「记录是否存在」的布尔——后者会把「看过旧的」误判成「看过所有未来的」。「变为可领时刻」必须与解锁判定同源否则漂移。改 2 条既有 seen 测试（原依赖 now() 锁死 buggy 行为）。
- **影响范围**：4 处红点显示位
- **关联文件**：`RedDotServiceImpl.java`、`UnlockConditionEvaluator.java`
- **commit**：`7d0ebd48`

### 2026-06-05 | days 券领取后下发绝对过期日（VO 派生，不写库）

- **模块**：M 券中心 / P011
- **角色**：后端
- **触发来源**：P011 看不到 days 券真实过期日（expiredAt 恒 null）
- **决策结论**：claimed/未过期态在 `UserCouponAssembler` 现场派生 `expiredAt`（days = `claimedAt + N`），validity 文案切「有效期至 YYYY-MM-DD」；抽有效期截止单一事实源
- **放弃方案**：领取事务直接写 `t_user_coupon.expired_at` —— 否决，该列语义是「过期终态时刻」，写未来截止点会破坏「`expired_at` 非空 ⟺ 已过期」不变式、污染对账
- **踩坑与教训**：DB 列语义边界要守住——「展示用截止点」与「终态时刻」是两回事，不要为省事把派生值写进有终态语义的列
- **影响范围**：GET /coupons；UserCouponVO.validity/expiredAt
- **关联文件**：`UserCouponAssembler.java`、`contracts/openapi.yaml`
- **commit**：`e055ac36`

### 2026-06-04 | 广告碎片完全豁免时序约束

- **模块**：M012 碎片收集 / API043
- **角色**：后端
- **触发来源**：产品决策——广告碎片不受景点时序、碎片时序任一约束
- **决策结论**：`validateSequentialUnlock` 入口对广告碎片早返回豁免（GPS 距离校验不变）
- **踩坑与教训**：此前只豁免「碎片时序」，景点时序仍对广告碎片抛 42802——豁免要在校验最入口处覆盖全部相关维度
- **影响范围**：碎片收集接口
- **关联文件**：`FragmentCollectServiceImpl.java`
- **commit**：`a7a52f7e`（前端对齐 `21e71d33`）

### 2026-06-04 | 多景区海报太阳码改取首发城市（is_pinned）

- **模块**：M002 景区 / 海报 / ADR-008
- **角色**：后端
- **触发来源**：运营把首发城市置顶到 `code≠jingdezhen` 的景区后，扫码冷启动未落地第一个景区
- **决策结论**：`resolveDefaultAreaQrCodeUrl` 改复用 `selectOnlineOrderByLaunchedDesc()` list[0]（`is_pinned DESC`），删除已脱钩的 `poster.default-tourism-code` 配置
- **踩坑与教训**：v1.7.0 起首发城市事实源已迁到 `t_tourism.is_pinned`，旧硬编码配置（字面 jingdezhen）与之脱钩。改事实源时要把所有旧选码路径一并清掉。顺带更正 ADR-008 fallback 表（旧字段在现行 schema 已不存在）。
- **影响范围**：多景区海报太阳码；ADR-008
- **关联文件**：`PosterServiceImpl.java`、`docs/adr/ADR-008-qrcode-auto-generation.md`
- **commit**：`27308ac3`

### 2026-06-04 | 碎片时序独立于景点时序

- **模块**：M012 / API043
- **角色**：后端
- **触发来源**：PRD §M012 更新为「两开关相互独立、冲突时景点优先」
- **决策结论**：`validateSequentialUnlock` 拆分——景点时序挂 `poiOrderEnabled`、碎片时序挂 `fragmentOrderEnabled`，独立判定，保留景点锁优先
- **踩坑与教训**：原实现整段挂 `poiOrderEnabled` 短路，单开碎片时序时完全跳过碎片顺序校验，直连接口可越级收集。两个独立业务开关不能共用一个短路条件。
- **影响范围**：碎片收集接口
- **关联文件**：`FragmentCollectServiceImpl.java`
- **commit**：`8fd95014`

### 2026-06-03 | 进度分子分母口径漂移（>100% / 3/2 / 两端对不上）⚠️连环坑

- **模块**：M013 进度 / 角色记忆 P017 / 城市卡 / P004 抽屉
- **角色**：后端
- **触发来源**：运营后台下架已收集碎片后，多处进度计算出错（TC-P017-013 >100%）
- **决策结论**：统一「分子分母同源 online 配置交集」口径——分母 = `getTotalFragmentCount`，分子 = 已收集 ∩ `getOnlineFragmentIds`（JOIN status=online），分子恒 ≤ 分母；`CharacterMemoryAssembler` 保留 `Math.min(percent,100)` clamp
- **踩坑与教训**：这是连环坑——先只改分母（64ee9289），再只改一半分子（fede5baa），最后才统一同源（ee5a8001）。进度类分子分母**必须出自同一口径函数**，任何「只改一边」都会留下另一种对不上。
- **影响范围**：城市卡记忆、P004 X/Y、P017、repairProgress
- **关联文件**：`UserFragmentMapper.xml`、`ProgressDetailAssembler`、`CharacterMemoryDerivationServiceImpl`

### 2026-06-03 | 切角色 40002 拆分为语义化错误码 + 缓存 TTL 对齐

- **模块**：M013 进度 / 角色切换
- **角色**：后端（+ 前端乐观更新）
- **触发来源**：笼统 40002 无法在监控区分「非法传参」与「真实业务态」
- **决策结论**：拆 `40003 CHARACTER_TOURISM_MISMATCH`、`42807 CHARACTER_DEBUT_NOT_SHOWN`；角色记忆缓存 TTL 120s→60s 对齐 detail
- **踩坑与教训**：错误码也是可观测性资产——一个码兜底多种语义会让线上监控失明
- **影响范围**：切角色/登场接口；contracts、api-business-rules
- **关联文件**：`backend/.../progress/`、`contracts/`

### 2026-05-25 | merge 误把 WechatAuthClient ErrorCode 退化 ⚠️

- **模块**：M001 身份认证 / API001
- **角色**：后端
- **触发来源**：mvn test 出现 4 个 WechatAuthClientTest 失败
- **决策结论**：恢复 4 处 ErrorCode `TOKEN_MISSING` → `WECHAT_API_FAIL`
- **踩坑与教训**：某次 merge 把 origin/stag 已正确的 `errcode != 0`/熔断兜底退回旧值，导致微信 errcode 40029/40163 被前端误判「用户未登录」→ 清 token → 跳登录 → 死循环。**merge 后必须跑全套单测**，单测是唯一拦截网。
- **影响范围**：微信登录链路
- **关联文件**：`WechatAuthClient.java`

### 2026-05-25 | CouponUnlockType 历史脏数据触发全线 5xx ⚠️经典案例

- **模块**：M 券中心（coupon）
- **角色**：后端
- **触发来源**：stag `/api/v1/progress/cities` 等所有触发 `CouponConfigCacheServiceImpl.loadFromDb` 的接口 500
- **决策结论**：`CouponUnlockType.fromJsonValue` 对未知值返 null + WARN，下游 `isUnlocked` 对 type=null 兜底 false（永远 locked）
- **原因**：MyBatis JacksonTypeHandler 反序列化时 `valueOf("custom_progress")` 抛 IllegalArgumentException——iter-005 枚举重写时漏写数据迁移，stag 残留 1 行历史脏数据
- **踩坑与教训**：枚举重命名/重写必须配套数据迁移，且枚举反序列化要 lenient（未知值→null 而非抛异常），否则一行脏数据就能让整条缓存加载链 500。`.cursor/skills/code-db-consistency-check` 标志性事故（commit 14f6ca5）。
- **影响范围**：所有走 coupon config 缓存加载的接口
- **关联文件**：`CouponUnlockType.java`、`UnlockConditionEvaluator.java`

### 2026-05-25 | CDN 签名丢失（MapStruct interface 退化）

- **模块**：M002/M 券/广告（catalog/coupon/advert）
- **角色**：后端
- **触发来源**：C 端 P002/P008/P017 头像/立绘加载失败（裸 COS key 直接下发）
- **决策结论**：`TourismConfigConverter`/`AdvertFragmentConverter` 由 interface 改回 abstract class 恢复 `@AfterMapping`，补全 16 个 URL 字段签名；`UserCouponAssembler` 追加 4 处 iconUrl 签名
- **踩坑与教训**：① iter-005 db migration 把 Converter 退回 interface，静默丢失 `@AfterMapping` → 全部 URL 字段不签名。② `signCdn(String→String)` helper 必须 `private`，否则 MapStruct 1.5.5 会扫描为 universal converter 自动应用到所有 String 字段（fullName/title 等纯文本被误签）。③ 新增 CdnSigningTest 用 Mockito stub 锁定 signReadUrl 必被调用。
- **影响范围**：P002/P008/P011/P017/P018 全部图片字段
- **关联文件**：`TourismConfigConverter`、`AdvertFragmentConverter`、`UserCouponAssembler`

### 2026-05-25 | 彩蛋完成缓存失效改内联 DEL + 进度 cache TTL 降到 60s

- **模块**：M013 进度 / 缓存
- **角色**：后端
- **触发来源**：彩蛋 discovered→completed 后 progressDetail 延迟 ~5.5min
- **决策结论**：① `markEasterEggFound` 由「事件 + @Async listener」改回 service 内联 DEL 4 个 cache key，对齐 markFinaleShown。② 用户态进度 cache TTL 120s→60s±5s
- **踩坑与教训**：缓存失效**内联**比异步事件更可靠（用户拿响应那刻 cache 即失效，零 race window，代价仅 +5-20ms）；需拆 `sessionRedis`/`cacheRedis` 双 bean；**线上 prod/stag 走 Apollo**，TTL 改动需同步 namespace，改代码不够。
- **影响范围**：P004 任务详情抽屉/我的足迹/城市卡碎片分母
- **关联文件**：`EasterEggProgressServiceImpl`、`CollectCacheInvalidationListener`

### 2026-05-25 | POI 碎片显示 3/2（下架后分子>分母）

- **模块**：M012 / API043 + API051
- **角色**：后端
- **触发来源**：运营把用户已收集碎片置 offline 后，`totalCount`（仅计 online）< `count(t_user_fragment)`
- **决策结论**：`buildPoiFragmentCounts` 做 `collected = min(rawCollected, total)` 截断，与 `repair-progress.js` 按 online fragmentIds 求交集口径一致
- **踩坑与教训**：进度分子分母连环坑的早期一环——任何对外展示的 X/Y 都要保证 X ≤ Y 的 UI 不变量
- **影响范围**：碎片进度展示
- **关联文件**：`ProgressDetailAssembler.java`

### 2026-05-20 | 碎片卡立绘空圈 + 对白缺失

- **模块**：M 碎片卡 / 角色（poster/character）
- **角色**：后端（+ 前端字段对齐）
- **触发来源**：碎片卡立绘空圈、对白缺失
- **决策结论**：`toCharacterConfigVO` 补漏映射 `boundEasterEggId`；前端 home.js 字段名对齐 OpenAPI（collectLines→collectDialogue 等），`<image>` 加 binderror 回落占位
- **踩坑与教训**：Converter 漏映射一个绑定 ID 就让整条立绘/对白链断；staging 缺值确认为**数据问题**而非代码缺陷——排查时先区分「代码漏映射」与「数据没填」
- **影响范围**：碎片卡立绘/对白
- **关联文件**：`PosterServiceImpl.java`、`frontend-mini/.../home.js`

### 2026-05-15 | Redis 序列化 LocalDateTime 触发 50001

- **模块**：基础设施（RedisConfig）
- **角色**：后端
- **触发来源**：stag 部署后 areas/online、coming-soon-banner、areas/match 报 50001（areas/upcoming 因 DB 空写 [] 缓存反而正常）
- **决策结论**：`RedisConfig` 注册 `JavaTimeModule`
- **原因**：`TourismArea` 含 4 个 LocalDateTime 字段，`GenericJackson2JsonRedisSerializer` 序列化抛 InvalidDefinitionException → 兜底 50001
- **踩坑与教训**：缓存对象含 Java 8 时间类型时 Redis 序列化器必须注册 JSR-310 模块；空集合缓存会掩盖该问题（误以为部分接口正常）
- **影响范围**：所有缓存含 LocalDateTime 实体的接口
- **关联文件**：`RedisConfig.java`

---

## 二、小程序前端

> 200+ 修复按「踩坑家族」归纳，每族列根因模式 + 教训 + 代表性案例（KKQA/commit）。
> 数据来源：bf-20260602 / feature_mini_gqy_1 / bugfix-* / worktree-fix-* 等已合并分支。

### 摘要

| # | 踩坑家族 | 核心教训 |
|---|---------|---------|
| F1 | 真机事件：tap 合成 / touch 透传 | 浮层 root + 弹窗体双层都要 `catch:touchmove`；catch:touchstart/end 会阻断子 tap 合成；jest 测不出，需真机/静态红线 |
| F2 | popupQueue 弹窗状态机 | 共享单例 subscribe 要 ownerRoute 过滤；全屏阻断弹层屏蔽底层 marker/蒙层；非可中断 home 弹窗会占位阻塞领券弹窗需整栈 stash；双重 closeCurrent 会误关刚晋升的弹窗 |
| F3 | 地图原生组件 / cover-view / iOS remount | map 上元素改 cover-view；每个锚定 cover-view 独立 marker-id 槽位；缩放/region-change 多次 setData 同帧合并（.slice() 重锚） |
| F4 | 定位权限 / GPS / mock 坐标 | onShow recheck 权限 + 对称重启 GPS stream；用户真实权限优先级高于 debug mock；mock 注入坐标不触发收集；mock 后显式落 locationState=normal |
| F5 | 太阳码深链冷启动 / 景区上下文原子切换 | 深链 viaScene 守门；activePack 为单一核心源丢弃 stale；offline/无效 scene 静默回退防 reLaunch 死循环 |
| F6 | 乐观 vs 悲观更新（云端权威） | 强视觉切换统一悲观更新：接口成功才切，失败仅 toast 不写本地；切角色走统一单点入口 `_adoptActiveCharacter` |
| F7 | 硬编码兜底文案下线 | 副标题/有效期后端原值透传（含空串），删前端 fallback；去重别误伤合法相同文案 |
| F8 | 前后端字段口径统一 | 处足迹=stampCount；券态统一 displayStatus；flags key 对齐契约；枚举对齐 CouponUnlockTypeEnum |
| F9 | 红点跨景区串区残留 | 切城后重拉当前景区红点 + 重建 capsule 快照前先 `_syncRedDotFromGlobal`；跨景区只更新全局通道 |
| F10 | 图片闪烁 / 真机渲染盲区 | CDN 签名 URL 轮换需 path 比对稳定化；ctx.filter 灰化真机失效改 getImageData 像素操作；基础库 2.33+ 禁 WXSS 本地 url() 改 `<image>`；安卓 cover-image 不播 GIF 改 marker.iconPath/JS 切帧 |
| F11 | 错误态 / 技术报错上屏 | 错误态恒友好文案，原始报错只 console；后端原始 message（如 42807）不直出 |
| F12 | 头像 / COS / CDN（运维侧） | chooseAvatar 三态归一；STS Policy 补 name/ 前缀；缺 file 字段映射 40001 |
| F13 | 时序锁定态渲染 / 下一站推荐 | marker 防御性 routeOrder 升序排序；locked 显式 iconPath 分支；下一站不指向刚完成景点本身 |
| F14 | 半注册降级 / 登录态只增不减 | getMyProfile 缺字段不得把 profile_ready 降级为半注册 |

### 详情

### 家族 F1 | 真机事件：tap 合成 / touch 透传（jest 测不出）

- **角色**：小程序前端
- **触发来源**：真机回归（开发者工具不暴露）
- **根因模式**：`<map>` 是原生组件会消费 touchmove 拖图；项目浮层靠同层渲染 view 覆盖，root 仅 `catchtap` 拦点击没拦 touchmove → 弹窗上滑动冒泡到 map 拖图。另一向：`catch:touchstart + catch:touchend` 会阻断子元素 tap 合成 → sheet 上所有 catchtap 失效。
- **教训**：覆盖型浮层 root mask + 弹窗体双层都加 `catch:touchmove`（84ed4d73 一次给 14 个浮层补齐）；sheet 下滑关闭只能用 `bind:` 不能 `catch:`（KKQA-69169，已升级 `no-regression-introduction.mdc` §3.2/§7）；coupon-ticket-modal mask 补 catch:touchmove（KKQA-69275）；这类坑必须真机回归 + wxml 静态契约红线
- **代表案例**：KKQA-69169（catch→bind 恢复 tap）、KKQA-69275（mask 拦滑动穿透）、KKQA-69115 v2、84ed4d73、1a95f915（海报锁底层滚动）
- **关联文件**：`frontend-mini/components/*-sheet`、`fragment-card`、`coupon-ticket-modal`、`pet-hunt-dialog`

### 家族 F2 | popupQueue 弹窗状态机

- **角色**：小程序前端
- **触发来源**：安卓真机弹窗时序闪 / 多次点蒙层 / 领券弹窗哑火
- **根因模式**：popupQueue 是共享单例，外页 enqueue 会通知所有 subscribe → 外页弹窗污染本页；全屏阻断弹层期间底层 marker/蒙层仍可点；非可中断 home 弹窗（CHAPTER_COMPLETE_MODAL/PET_FOUND）占住 `_current`，领取/核销弹窗无法抢占而哑火；fragment-card._onContinue 双重 closeCurrent 会误关刚 _tryPromote 晋升的 P020
- **教训**：① `subscribe` 加 `ownerRoute` 过滤，foreign-route enqueue 不通知本页；② 全屏阻断弹层屏蔽 marker / 蒙层不关闭；③ 弹窗 attach 即全量同屏渲染去 phase 串行；④ 领券前把「任意非 INTERRUPTIBLE 的 home 弹窗」整栈 stash + closeCurrent 释放，onUnload 恢复（KKQA-69293/69346）；⑤ close 路径单一化，删冗余第二个 closeCurrent（KKQA-69315 v4，wx.nextTick 延迟入队只是缓解不根治）
- **代表案例**：bug-202606021727、KKQA-69139/69148/69154、KKQA-69293（整栈 stash）、KKQA-69315（双重 close v4 根治）、a9519acb（P010 去三段串行）、c50208e6（page-container 接入回退）
- **关联文件**：`frontend-mini/utils/popupQueue.js`、`pages/home/home.js`、`pages/reward/center/center.js`

### 家族 F3 | 地图原生组件 / cover-view / iOS remount

- **角色**：小程序前端
- **触发来源**：iOS 真机交互卡死 P0 / 缩放拖动点击时 cover-view 异常消失 / cover-view 渲染异常
- **根因模式**：`<map>` 原生组件层级限制——普通 view/image 在真机被裁剪/层级错位；锚定 cover-view 都挂在「无 marker-id 包裹层」的孙子节点，wx 只认 `slot="callout"` 直接子的 marker-id → 全挤在同一 native 槽位，任一改尺寸 setData 触发整槽位重排连带丢锚；iOS 26/微信 8.0.71 native marker 卡死；进出寻宠态后锚定/点击绑定丢失
- **教训**：① map 上的 Q 立绘/灵宠/定位点/loading dot/POI 一律 `cover-view`/`cover-image`；② 锚定 cover-view 拉平为 `<map>` 直接子 + `slot="callout"` + 各自独立 marker-id，各占独立 native 槽位（d67ac7a5）；③ **同帧铁律**：对某锚定 cover-view setData 时必须同帧 `.slice()` 刷新其余 cover-view 引用让 wx 一次性重锚全部，孤立写单类会冲掉其他锚定；引入 `_mapWriteSink` 累加器把一次 GPS tick / region-change 的多次 setData 合并为同帧单次（d67ac7a5/KKQA-69356）；④ iOS 防卡死 `<map wx:if="{{mapMounted}}">` 允许整组件 unmount 重挂 + region change 重建 + 兜底 `_rebuildMarkers`；冷启动缓存 LAST_AREA_GEOFENCE 避免第一帧错城瓦片；⑤ 进出态双次 flush 重建 marker
- **代表案例**：452e5ac1/a7eba7f5（cover-view）、b380aa61（loading dot 裁剪）、d67ac7a5/8c4acaf8（拉平 callout 结构 + 同帧合并）、KKQA-69356（实时位移居中与锚定同帧）、KKQA-69257（region_change 跳过碎片重建消缩放闪烁）、6ac03e6c（iOS remount v5）、8975a39b/595bf16a（双次 flush）
- **关联文件**：`frontend-mini/pages/home/home.wxml`、`home.js`、`utils/map-markers.js`

### 家族 F4 | 定位权限 / GPS / mock 坐标

- **角色**：小程序前端
- **触发来源**：用户在设置页改权限后回流 / 调试 mock 坐标 / 热启切后台再回前台点位不更新
- **根因模式**：运行中撤销/授予权限后状态不联动；debug mock 坐标与用户真实权限优先级倒置；radar 态 mock 注入坐标误触发收集；`onHide` 无条件拆 GPS stream 但 `onShow` 从未重启 → 热启/弹窗期切后台回前台实时点位不更新；mock 锁坐标后未显式落 locationState=normal → 记忆页切角色误弹「请先进入景区」
- **教训**：① `onShow` recheck 定位权限从 browse-only 恢复 + 与 onHide 的 stop 对称重启 GPS stream（守门：bootstrap granted/mock + 权限仍授予 + 非 browse_only，KKQA-69350/69351）；② 用户真实权限优先级高于 debug mock（KKQA-69179），未授权设 mock 不得隐藏「开启定位」横栏；③ mock 注入坐标只用于派生不触发邻近自动收集；④ mock 进区/锁坐标后显式同步 `locationState=normal`（KKQA-69253 / 70f73057）
- **代表案例**：KKQA-69179/69180、KKQA-69253、KKQA-69350/69351（onShow 重启 GPS）、0cbfe33f、7b188228、7082869b、5a674c25（高精度）
- **关联文件**：`frontend-mini/pages/home/home.js`、`utils/storage.js`

### 家族 F5 | 太阳码深链冷启动 / 景区上下文原子切换

- **角色**：小程序前端
- **触发来源**：太阳码深链冷启动落地错景区 / 错弹 P019 / offline scene reLaunch 死循环
- **根因模式**：深链落地与 GPS 漫游争抢景区上下文；胶囊(P003)/抽屉(P004)/进度请求各取各的 tourismId → 「胶囊 B / 抽屉 A」分裂；offline/无效 scene 反复 reLaunch 死循环
- **教训**：① 深链在 `initialAreaState` 打 `viaScene` 标记，仅深链 launching→preview 短路 OUTSIDE_AREA_SHEET，保留漫游守门；② 景区上下文以 `activePack` 所属景区为单一核心源，`_refreshProgress` 丢弃 tourismId 不匹配的 stale 返回；③ offline/无效 scene 静默回退普通冷启动（GPS/online[0]），跳过不在 online 列表的 scene，阻断 toast 重扫循环
- **代表案例**：KKQA-69189/69190（原子切换）、KKQA-69110（漫游守门）、ca09e005/7c50b4e3（意图保护）、KKQA-69222（offline scene 回退）
- **关联文件**：`frontend-mini/app.js`、`pages/home/home.js`

### 家族 F6 | 乐观 vs 悲观更新（云端权威）

- **角色**：小程序前端
- **触发来源**：用户反馈切换闪烁（先切 B 立绘、接口失败又跳回 A）
- **演进/反复**：旧乐观 → round-202605261214 悲观 → 0f78ea90(06-02) 又改乐观 → KKQA-69200(06-05) 最终回到悲观；寻宠完成(KKQA-69201)对齐悲观
- **教训**：强视觉切换（立绘/角色这类「一眼看出回滚」的状态）乐观更新不可取——失败回滚闪烁比等待更差。最终口径：先 `await` 接口成功才 `_adopt(B)`，失败保持原态 + toast，不写任何本地标记（云端权威）。切角色走统一单点入口 `_adoptActiveCharacter`（统一 storage + 立绘预热 + 帧同步 + refreshQMarkers），避免 ad-hoc setGlobal 拿到缺帧兜底对象（KKQA-69346）
- **代表案例**：KKQA-69200（切角色悲观）、KKQA-69201（寻宠完成悲观）、KKQA-69346（单点 adopt）、ae12da72/cc98c6a4/efa9a4e8
- **关联文件**：`frontend-mini/pages/home/home.js`、`pages/memory/memory.js`、`services/pet.js`

### 家族 F7 | 硬编码兜底文案下线（后端原值透传）

- **角色**：小程序前端
- **触发来源**：所有景区显示同一副标题 / 重复「有效期至」前缀
- **根因模式**：前端写死 fallback 表（如 4 城副标题）让后端 NULL/空值无法暴露，违反 PRD「按后台原值（含空串）展示」；反向地，去重逻辑「==name 隐藏」过头会误伤合法相同文案
- **教训**：展示文案一律后端原值透传，删前端硬编码兜底链；后端已正确装配时问题真因常在前端兜底掩盖（先确认「后端没给」还是「前端盖住」）；硬编码下线加源码红线测试防回归；去重只保留「空白→回退配置」不要「==name 隐藏」
- **代表案例**：KKQA-69162（副标题兜底下线）、KKQA-69202（有效期重复前缀）、628985ef（引导文案统一）
- **关联文件**：`frontend-mini/services/poster-enrich.js`、`utils/poster-templates.js`、`utils/coupon-instructions.js`

### 家族 F8 | 前后端字段口径统一

- **角色**：小程序前端（+ 契约对齐）
- **触发来源**：处足迹数字偏大 / 券态不一致 / 新手引导重复弹 / 碎片弹窗混入景点券
- **根因模式**：取错字段或两端 key 漂移——处足迹取 `totalPoiCount`（应 `stampCount`）；券态前端自判（应统一 `displayStatus`）；前端写 flags key `firstGuide` 而后端读 `firstGuideShown` → 引导每次重弹；UNLOCK_TYPE 枚举混入非契约 `merchantName`/`custom_progress`
- **教训**：以 PRD/frame/契约为单一权威源核对字段名；flags/枚举类 key 严格对齐 OpenAPI/ADR（UNLOCK_TYPE 对齐 CouponUnlockTypeEnum 3 个有效值，删 merchantName/custom_progress 兜底，KKQA-69316/afeaff2c）；修字段时同步修「锁死了错误 key 的既有测试断言」
- **代表案例**：KKQA-69159（处足迹 stampCount）、KKQA-69206/69231（券 displayStatus / locked CTA 文案）、KKQA-69316（碎片弹窗只留 milestone/advert）、f042a147（firstGuideShown key 对齐）、KKQA-69133（chapterTotal follow server）
- **关联文件**：`frontend-mini/utils/poster-templates.js`、`services/coupon.js`、`components/fragment-card`、`guide` 相关

### 家族 F9 | 红点跨景区串区残留（M020）

- **角色**：小程序前端
- **触发来源**：KK 领城收券后进景德镇，顶部任务详情/查看奖励/任务胶囊红点残留误亮或先亮再消失（闪现）
- **根因模式**：切城时 `app.switchTourism` 已 `redDot.reset()` 清零 globalData，但多个切城同步入口（`_consumePendingAreaSwitch` 城市卡 / `_switchToPreviewArea` 漫游 / `_syncHomeDataFromGlobalAfterSwitch` reconcile）重建 questCapsulePayload 时读的是 `this.data.redDot.questDrawerChar` —— 仍是切城前 onShow 镜像的旧景区值；`getCouponRedDot` 不带 tourismId 时后端按「最近活跃景区」下发 VO 污染当前景区
- **教训**：① 重建 capsule 前先调 `_syncRedDotFromGlobal()` 使 data.redDot 与已 reset 的 globalData 对齐（新景区若真有券随后由权威 getCouponRedDot 自然出现，非闪烁）；② 城市卡入口切城后 fire-and-forget `_refreshRedDotFromServer` 带新 currentTourismId 重拉权威；③ `_syncRedDotFromGlobal` 独立 in-place patch `questCapsulePayload.redDot`（即便 data.redDot 未变 capsule 滞后也收敛）；④ `applyRedDotVO` 串区守卫：VO.tourismId 与当前不一致时仅全局 profileGift 通道跟随，当前景区通道保留
- **代表案例**：KKQA-69261（漫游切城）、1e856fd8（城市卡 round-1）、cbd3a887（round-2 capsule 快照）、1f0f3e9d（round-3 闪现）、9d6e9f98（串区守卫）
- **关联文件**：`frontend-mini/pages/home/home.js`、`utils/red-dot.js`、`services/coupon.js`

### 家族 F10 | 图片闪烁 / 真机渲染盲区

- **角色**：小程序前端
- **触发来源**：基础库升级 / 切后台亮灭屏 tab 切换图片闪烁 / 真机印章不灰显 / 安卓 GIF 不播
- **根因模式**：① CDN 签名 URL 每次返回带新 sign/t，setData 后 `<image>` src 变化触发框架重新请求 → 后台切回闪烁；② `ctx.filter='grayscale(1)'` 在微信安卓真机完全不生效（仅 Chrome 内核模拟器正常）；③ 基础库 2.33.0 起 WXSS 严格校验 `background-image:url()` 本地资源报错；④ 安卓 `cover-image` 不播 GIF
- **教训**：① setData 前 URL 稳定化——比较 path（去 query），路径不变复用旧 URL（KKQA-69297）；移除城市卡图片 `wx:if`；② 改 `getImageData/putImageData` 像素灰化（lum=0.299R+0.587G+0.114B，同步 API 不破坏同步绘制；坐标乘 dpr；跳过圆外像素；try/catch 降级，KKQA-69303）；③ 本地切图改 `<image src mode>` 承载（e92bb296）；④ 未收集碎片改 JS 切帧 / Android 碎片图标改走 `marker.iconPath` 原生渲染（KKQA-69262）
- **代表案例**：KKQA-69297（CDN URL 稳定化）、KKQA-69303（getImageData 灰化）、e92bb296（WXSS url 改 image）、KKQA-69262（安卓 GIF/iconPath）、KKQA-69249（aspectFill）
- **关联文件**：`frontend-mini/pages/profile/profile.js`、`pages/reward/center/center.js`、`utils/poster-templates.js`、`utils/map-markers.js`

### 家族 F11 | 错误态 / 技术报错上屏

- **角色**：小程序前端
- **触发来源**：记忆页加载失败时把 `request:fail / net::ERR_SSL_PROTOCOL_ERROR` 等原始报文上屏；未接受任务 collect 直出后端原始 message
- **根因模式**：catch 用 `err.message` 直接写 `data.error` → wxml `{{error}}` 原样上屏
- **教训**：错误态正文恒为友好文案（如「加载失败，请稍后重试」），原始报错改 `console.warn` 不上屏；后端原始 message（如 42807）不直出。scope 最小只修工单点名页，其他另立工单
- **代表案例**：KKQA-69250（记忆页友好文案）、KKQA-69271（42807 不直出）
- **关联文件**：`frontend-mini/pages/memory/memory.js`、`pages/home/home.js`

### 家族 F12 | 头像 / COS / CDN（运维侧）

- **角色**：小程序前端 + 后端
- **触发来源**：stag 头像 403 / avatarKey 恒 null / 缺图红圈
- **根因模式**：`chooseAvatar` 不同基础库返回协议不一（`http://tmp/` / `wxfile://` / `https://`）→ avatarKey 永远 null；stag CAM 缺 PostObject；STS Policy action 缺 `name/` 前缀；multipart 缺 file 字段后端误报 50001
- **教训**：`_ensureLocalPath` 兼容 chooseAvatar 三态返回；后端切 `cos.putObject` 绕 CAM + 修 CDN prefix 对齐 Apollo；STS Policy action 补 `name/` 前缀；缺 file 字段映射 40001（参数错）而非 50001（系统错）
- **代表案例**：40002540/f7fc654c（COS/STS）、a567563a（multipart 40001）、fa8770f2（COS SDK 字面量 require）、6ac03e6c（chooseAvatar 三态归一）
- **关联文件**：`frontend-mini/services/avatar.js`、`backend/.../avatar/*`

### 家族 F13 | 时序锁定态渲染 / 下一站推荐

- **角色**：小程序前端
- **触发来源**：碎片时序开启下锁定态碎片以 available 态（含收集圈）渲染 / P020 下一站推荐指向刚完成景点本身 / 时序关闭时下一站取错
- **根因模式**：① 后端不保证 routeOrder 顺序时 `lastPoiCompleted` 游标漏判 `isPoiOrderLocked`；② `_customIconPath` 为空 fallback 到 available 首帧；③ `_pickNextPoiAfter` 传入收集前旧快照，刚完成景点 A 的 stamps 未追加 → 被判「未完成」选回自己
- **教训**：① `buildPoiMarkers`/`buildFragmentMarkersAndCircles` 加防御性 routeOrder 升序排序；② `_buildFragmentCallouts` 补 locked/ad_locked 显式 iconPath 分支；③ `_pickNextPoiAfter` 的 isCompleted 显式把刚完成的 currentPoi 视为已完成（id 匹配→true），时序无关地从 uncompleted 剔除，三条选取路径都不选 A；④ 时序关闭时 P020 下一站优先 routeOrder 之后第一个未完成 / 无时序取 GPS 最近未完成
- **代表案例**：KKQA-69277/69278/69279（GPS 实时重算 + 锁定态渲染）、KKQA-69264（不指向自己）、KKQA-69274（时序关下一站）、KKQA-69240（GPS 最近）
- **关联文件**：`frontend-mini/pages/home/home.js`、`utils/map-markers.js`

### 家族 F14 | 半注册降级 / 登录态只增不减

- **角色**：小程序前端
- **触发来源**：冷启动 Step1 login 已写 profile_ready，Step2 getMyProfile 的 UserProfileVO 缺 profileReady/profileState → `deriveProfileState` 落 openid_only 分支把「已注册」错误降级为「半注册」
- **根因模式**：登录态派生未防降级，部分字段缺失被当作低权限态
- **教训**：新增 `_applyProfileStateNoDowngrade`——登录态只增不减，已是 profile_ready 且新派生态非 profile_ready 时保持不变（仍允许 openid_only→profile_ready 升级）；防回归测试含「真实升级仍允许」防矫枉过正
- **代表案例**：KKQA-69243
- **关联文件**：`frontend-mini/app.js`

---

## 三、运营后台前端（frontend-admin）

> 按单个修复展开。

### 摘要

| 日期 | 关键坑 | 根因类型 | 教训 |
|------|--------|---------|------|
| 2026-06-15 | select 字段校验失败 | value 与 options 未同步 | select 组件自动同步 value 与 options |
| 2026-05-28 | 太阳码体验版/正式版错位 | envVersion 配置未随发布切换 | envVersion 须随发布阶段（trial/release）切换 |
| 2026-05-11 | area-card 统计行不对齐 | 共享基线缺失 | 统计行对齐共享 baseline |
| 2026-05-09 | 浏览器 API 调用未走 apiFetch | 直连 fetch 丢 basePath | 所有浏览器侧 API（含 create/update）统一走 apiFetch |
| 2026-05-09 | SSO 登录弹窗 / CI 缺 .env fail-fast | 环境容错不足 | SSO 按环境硬关；缺 .env 降级 WARN 不 fail-fast；canonical host 重定向默认关 |

### 详情

### 2026-06-15 | select-field 自动同步 value 与 options 防校验失败

- **模块**：frontend-admin 共享表单组件 / select-field
- **角色**：运营后台前端
- **触发来源**：表单 select 的 value 不在 options 中时校验失败
- **决策结论**：`select-field` 自动同步 value 与 options，避免 value 漂移导致校验失败
- **踩坑与教训**：受控 select 的 value 与可选项须保持一致，options 异步加载或变更时要同步纠正 value
- **关联文件**：`frontend-admin/.../select-field`
- **commit**：`be9cf18a`

### 2026-05-28 | 太阳码 envVersion 随发布阶段切换

- **模块**：frontend-admin / 二维码（太阳码）生成
- **角色**：运营后台前端
- **触发来源**：staging 需要体验版二维码，发布时又需切回正式版
- **决策结论**：`envVersion` 在 trial/release 之间按发布阶段切换，`checkPath=false` 保留
- **踩坑与教训**：太阳码 envVersion 配置直接影响扫码落地的小程序版本，发版流程须显式管理（有过 trial↔release 反复切换的 commit）
- **关联文件**：`frontend-admin/.../qrcode`
- **commit**：`7caa9396` / `db021ee9` / `1b2a1d75`

### 2026-05-11 | area-card 统计行对齐共享基线

- **模块**：frontend-admin / areas 列表卡片
- **角色**：运营后台前端
- **触发来源**：area-card 统计行视觉不对齐
- **决策结论**：统计行对齐共享 baseline
- **关联文件**：`frontend-admin/.../areas`
- **commit**：`346c7519`

### 2026-05-09 | 浏览器 API 调用统一走 apiFetch（带 basePath）

- **模块**：frontend-admin / API 客户端
- **角色**：运营后台前端
- **触发来源**：部分浏览器侧 API 调用（含 areas create/update）直连 fetch，丢失 basePath → 请求路径错误
- **决策结论**：所有浏览器侧 API 调用统一走 `apiFetch`（带 basePath），create/update 也不例外
- **踩坑与教训**：API 客户端要有单一入口，绕过统一入口的直连调用会丢失 basePath / 拦截器等横切逻辑
- **关联文件**：`frontend-admin/.../apiFetch`
- **commit**：`2cf918c9` / `dee34f37`

### 2026-05-09 | SSO / 环境配置容错（CI 缺 .env 不 fail-fast）

- **模块**：frontend-admin / 构建 + SSO + middleware
- **角色**：运营后台前端
- **触发来源**：CI 缺 `.env.*` 直接 fail-fast 阻断构建；SSO 登录弹窗在非生产环境干扰；canonical host 重定向影响本地
- **决策结论**：缺 env 由 fail-fast 降级为 stderr WARN；SSO 登录弹窗按环境硬关；canonical host 重定向默认关；清理 SSO 硬关后遗留无用变量
- **踩坑与教训**：构建期对可选环境变量应容错（WARN 而非 fail）；环境强相关的功能（SSO / host 重定向）要有按环境关闭的开关
- **关联文件**：`frontend-admin/middleware`、构建配置、SSO 登录组件
- **commit**：`3ef03a08` / `354dc351` / `f72f0776` / `a287096b`

---

## 附：如何沉淀为缺陷知识卡片

每条修复可映射为一张缺陷知识卡片，建议字段：

- **缺陷现象**（用户/测试可观测的症状）
- **根因分类**（对应上方坑点家族编号 S*/F*/A*）
- **根因详述**（为什么会发生）
- **修复方案**（最终怎么改）
- **放弃方案**（考虑过但否决的，及理由）
- **防回归手段**（行为测试 / 结构性红线 / 真机回归）
- **盲区标记**（是否 jest 测不出、是否真机/部署盲区）
- **关联**（KKQA / commit / 文件 / PRD 模块）
