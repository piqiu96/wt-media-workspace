# CHG130 执行检查点

## 2026-11-27：指标增量后的当前基线

- CHG131 B站六项指标已技术交付并归档，Cloud60/Agent22/Desktop21/Workspace73全部CI通过并合入main；Cloud/Agent最新自动审查无新问题。原130分支已吸收main，运行代码与已验证130+131组合完全一致，未暂存原型或docs/design他人改动。
- 当前运行的已冻结组合：Cloud3739e7c（含8214c5c及指标8c0b121）、Agent079a231、Desktop4a2692d。新包0.1.0-local.4a2692d3f7，仍在原target/release/bundle/dmg。源码原目录已吸收main；验证运行进程保留review工作树，勿在服务运行中移除。
- 必须保留私有B站验收配置：WT_MEDIA_CLOUD_CONFIG_PATH=/tmp/chg130-cloud-config；本次最终完整all exit0，日志/tmp/chg131-preserved-config-final-environment.log，全部门禁通过。规则API已核实B站enabled=true、默认“内容无需标注”，生产默认开关未改。配置重建曾误用默认配置，已恢复原验收配置并从头重建，没有遗留关闭B站的运行进程。
- 最终新包按挂载全路径选择，operator01正常登录，环境三项正常，正式包内Sidecar手动刷新作品16到03:03；六项7/1/2/0/0/0。原任务30/尝试82/成片153及发布时间不变，当前停留作品列表。最终包和Sidecar SHA见evidence/metrics-foundation-environment.json。只读刷新，没有创建或重投发布任务。
- 本次增量组合Web1285、Agent1001、Cloud模块及隔离MySQL、Workspace220均PASS；浏览器与正式安装版走查、限流故障注入保留旧值及真实恢复、滚动与返回列表状态同步通过。
- CHG130继续VERIFYING；此前记录中仍待完成的私有后台完整走查、主观听音及130本身的main/整体验收没有被131代替。后续从这些未完成项继续，不重投已公开稿件。


## 范围与授权

- 唯一状态change.md为VERIFYING；128/129已合入，当前单执行器，无子Agent并行。用户授权编码、自测、PR修复、真实发布/DeepSeek限定内容、完整E2E和主动浏览器/安装包走查，不逐项确认。整体最终验收由用户进行；没有完成条件不能标DONE或提前合并。
- 用户/数据：仅admin、senior01、operator01；沿原凭据，不重置、不写入文档。一级类目仅游戏。本人B站18/Profile967/窗口51/UID3706971620379308；百度19/#41、20/#39、21/#34。
- 最新确认：广告95三角洲微光.mp4；B站新建及副本固定内容无需标注，旧冻结/投稿记录不回写，权利勾选独立。AI按B站自然玩家表达/百度信息标题，去尾部源平台活动标签/引流、避免复制互动问句，不编造赛季/手游/战绩，不以广告作正片主题。
- 107保存零正式任务/占用；108启动原子建单/占用/授权；109执行后冻结、原10%推进与原批快捷操作。只走正常业务接口，不SQL修改业务事实。

## 当前源与运行组合

- Cloud8214c5c（新增ef52314空简介支持和821旧草稿不算新证据，含55ca11c及f05baae标题检索、ec79164普通/风格、bb9b9e6副本/源标签清理及55换平台清配置）；Agent58f8102；Desktop31fd8e1。工作分支均chg/CHG-20261126-130。
- 最新正确配置完整all exit0：WT_MEDIA_CLOUD_CONFIG_PATH=/tmp/chg130-cloud-config python3 scripts/dev/local_env.py all --force-restart；日志/tmp/chg130-empty-intro-final-environment-all.log。挂载前端0.1.0+8214c5c.dirty，dirty仅未提交的他人原型，sidecarSHA256=423f03ec6ff3227bc136bf8bd5cb5bd886baaa5b7243becd8429194a7409e7b5；最终包原路径target/release/bundle/dmg/起飞_0.1.0-local.31fd8e1950_aarch64.dmg。821包脚本登录smoke与基础门禁通过；01:10原运营实际三项环境核对属于此前55包，未冒称821额外原生走查。
- 私有B站测试配置必须保留上述环境变量，默认生产开关仍false。单独verify无Sidecar key的ownership拒绝不是完整all通过证据，不反复重建来绕过保护。
- 保留Cloud web/example大量非本人改动与Workspace docs/design六文件，不暂存/还原/覆盖；只显式暂存本CHG路径。

## 真实业务结果

- 最新广告95：230741877字节、27.033秒/8K/音轨，SHA9c24396e88af86a6d14c1cb585b5d9273cf0831ce9a1f135b6f6fb24d25febee。正常admin更新1016顶层/全部输出；旧成片快照不回写。
- 新batch78/task754首次成功output153；源200/80.6秒＋广告27.033＋片尾6减交叠0.6=113.033秒，120是上限。实际视频SHA03f9ff5713c8193a280e1d0414e25fa001c13f7f2def03e9b5aaa55c5b08b512核对，20/65/110秒实际广告/正片/片尾图已实看，四段时间线无intro并从原插入点续播。广告中段PCM相关0.9540183，仅客观比对、不冒称主观听音。
- 153正常真实AI、asset7实际65秒游戏帧、双封面113/114均审阅通过。task30/attempt82一次投稿，普通声明、rightsfalse，受理117683798410574；01:04:38原自动检查published，实际pub00:59:45、work16、verification_requiredfalse，无人工补录/重投。最终安装版实查标题/简介/标签/普通声明、原UID、双封面、作品16→任务30回链；当前停在30详情，没有未保存的旧150走查输入。
- Plan4（旧网站广告56）原14/15→28/80、29/81，两条自动公开2/2、缺口0，系统正常自动推进；已正常finish为ended/achieved，仅复制/详情，最终安装版已核对。不得将它当95新广告两批验收。
- 原Plan3两次真实标签拒绝，无投稿，已正常unmet结束0/2/缺口2，原26/27历史保留，不重试。B站21/25经主动公开页核对后人工补录work12/13，不称自动成功，不重投。
- 百度batch12已结束target2/created2/published2/shortfall0：23/62公开8351506294205442839、24/60公开7277548266066867187；原生/Chrome正片、24PIP/片尾实查。22/56受理1882910900152502022但旧自动停止待核实，未证明公开，不重投/不补造结果。旧18/19放弃、20诊断取消，保留历史。
- 55换平台真实API核查Plan5/16、17：16从B站完整配置切百度后全部清账号/成片/候选/封面，重新保存百度成功、任务0，正常cancel5为ended；仅配置核查，无新投稿。

## 验证与PR

- 最新publish四包PASS；隔离MySQL标题检索7场景及权限PASS，换平台双向清配置/同平台目标保留及既有骨架约束PASS2.03秒。200发布Vue PASS，完整173文件1277Web PASS39.93秒；一次并发打包导致旧导入检查超5秒，限制2worker完整复验通过，未改断言或超时。文档/Delivery/master/M0检查PASS。
- 资源下载升序旧FAIL→19准备/997Agent单测PASS；公开bootstrap绑定旧FAIL→3浏览器用例、43完整B站浏览器PASS；广告持续下载旧FAIL→6定向及production/jobs/storage/完整业务模块Go PASS。既有百度52浏览器PASS，均见evidence。
- 真实AI首轮仍带原标签/问句不计质量通过，强化后B站/百度实际建议经核对；一次百度item_error未采用，明确字数预算后正常重新生成成功，无自动重放，不称零失败。
- PR：Agent21、Cloud59、Desktop20、Workspace72均open未合并。Cloud五条审查含4711312816及标题搜索均已修复并resolve；Agent八条旧讨论已resolve。Agent58/Desktop31 CI已PASS，Cloud55最新run45863579211已PASS12分15秒；不得冒称最新代码已独立review。

## 下一步与工具边界

1. 跟进最新CI/PR，补最终55安装版和源组合证据；本次公开页已主动实看精确原稿标题/UID/时间/简介/五标签及01:04正片播放，公开页广告/片尾拖动因CUA窗口/会话异常未完成；本地对应帧已实看。完整私有平台后台/主观听音未证明不能伪造。
2. 仍需满足CHG验收矩阵，完成各仓main merge commit、本地main确认和最终main新包组合；当前不得DONE/归档。
3. CUA此前拒绝私有BitBrowser平台页和某次Chrome当前URL；不以临时CDP/Playwright/私有Cookie读取绕过。正常产品Runner/API和隔离测试允许。最新原生起飞走查正常，CUA活动已结束，没有手动接管等待。后续公共原稿若也被工具拒绝，保留具体未验项，不绕过。
4. 私有证据根相邻.local/m2b/chg130-new-data；API helper /tmp/chg130_api.py（不输出凭据），8188/api/v1；attempt为/publication/:id/attempt。新微光证据weiguang-*，当前public task30/work16/aid117683798410574。起飞在相邻.local/m2b/desktop-review-mount/起飞.app。中文输入用paste。

公开页补充：通过work16正常外链打开默认Chrome后native CUA可读本次新publicURL，BV1pk1EzxEyT；先前IAB超时/Chrome连接器不可用均不当PASS。正片已核对并暂停在01:04/01:54，广告/片尾跳转失败后CUA会话重置；当前没有可用绑定，活动已browser-complete，无接管等待。本次公开页是现有登录Chrome，不冒称工程师匿名走查。勿关闭用户其他Chrome标签。

## 最新简介调整（已落地）

用户要求B站简介无有效补充留空，不要额外素材来源。Cloud ef52314/8214c5c已提交推送；203发布Vue/Go发布四包PASS，完整Web174文件1280项PASS37.80秒，最终Service回归PASS0.566秒。单条、批量AI审阅和公共覆盖支持空简介；明确采用才清原文，百度标题仍必填。旧来源是工程师验收准备额外拼接，已停止且移除本地准备脚本追加，不改历史冻结/公开记录。

8214c5c真实正常API、无额外要求：title-only与old-filler均返回description空串，原30内容读回未变化；私有收据empty-intro-real-ai.json，日志/tmp/chg130-empty-intro-final-real-ai.log。没有具体信息默认不生成简介，仅本次要求给出标题外的具体补充时才写，避免同义改写旧套话。

正确配置最终完整all exit0，/tmp/chg130-empty-intro-final-environment-all.log，挂载前端0.1.0+8214c5c.dirty（仅原型非本人变更），Agent58f8102/Desktop31fd8e1。821包已更新挂载，脚本门禁/登录smoke全部PASS，未冒称本轮额外原生走查。首轮ef构建因执行中提交821，freshness门禁检测Scheduler早于最新提交而exit1，不计PASS；冻结821后从头重建成功。

最新Cloud821 CI run45868739707待结果；此前55 CI已PASS。本轮无新投稿，仍待原整体CHG剩余走查/main合并与最终main组合，不标DONE。当前App为最新821登录页，CUA本轮未调用，无接管等待。

### 交付一实现与重建

- Cloud、Agent、Desktop 与共享 Vue 已接通登录态同步、百度原稿关窗回报、发布进度和本机日志，仍处于 `VERIFYING`。
- 隔离 MySQL 回写与发布投影通过，Agent 1012 项、Vue 293 项、Desktop 构建和包签名通过。完整重建通过，挂载新版起飞停留在登录页。
- 下一项验收是运营账号登录后一条新百度任务的真实回报、任务日志窗口及下载耗时。证据见 `evidence/verification.md` 的「交付一」一节。

### 2026-11-29：本地合并

- 用户要求先合并当前四仓本地改动。Cloud 业务 `655e56f`、原型 `a2174371`、Agent `2f8bd3e`、Desktop `3f2e32f` 纳入本地 `main`，合并验证见 `evidence/verification.md`。
- CHG 保持 `VERIFYING`。运营账号的实机验收仍按上一节执行。文件管理及资源库新方案按评审稿另行交付。

### 2026-12-01：正式无头发布实测

- B 站 35／尝试 91 和百家号 36／尝试 92 各投稿一次，两个无头实例均已确认关闭。原任务已公开，关联作品分别为 21 和 22。
- 百家号原稿审核态误判已修复并重打包。沿原任务重新核验后确认公开，保留原投稿回执和尝试。Agent 全量 1,021 项通过。
- 桌面列表、正式作品接口及匿名平台读回已核对。真实账号的登录失效和安全验证恢复、此二任务的桌面详情入口实点、整体交付矩阵剩余项继续留在 `VERIFYING`。本轮证据见 `evidence/verification.md`，两条原任务无需再投稿。
