# CHG130 验证记录

## 当前实测：B站登录与环境

2026-11-26，通过已安装 Desktop 的本人账号列表打开实际 Profile，而非信任历史 `login_status=normal`：

- 账号1 / Profile10 / 比特窗口51：当前创作中心跳转到B站登录页，未发起投稿。已请求账号持有人恢复登录；等待期间继续独立的契约、编码及测试。
- 账号5 / Profile40 / 比特窗口32：创作中心连接失败 `ERR_SOCKS_CONNECTION_FAILED`，不能作为可用并发账号。
- 本次尚无B站稿件受理或公开证据，真实单条、批次、两批计划验收均未通过。

128、129依赖的各仓合并提交已核对；`wt.py chg start`、`chg resume` 已通过。各仓在130分支实施；其他会话的原型与设计工作稿保持原状，不纳入本项提交。

## 登录恢复后的实际字段复核

用户回复窗口51已登录，并确认在投稿页明确协议提示下上传本轮测试成片、继续已授权验收。工程师通过真实比特浏览器页面上传 `/tmp/chg129-output141.mp4`，实际显示“上传完成”，未点击立即投稿，未生成正式发布成功证据。

- 头像个人空间显示“视角：我自己”，当前账号是游戏魔王嘟嘟，UID `3706971620379308`，与Cloud账号1旧UID不同。禁止沿旧账号归属继续发布；后续须正常识别并建立正确关联。
- 标题计数 `/80`、简介 `/2000`；标签最多10个，粘贴21个汉字后实际输入只保留20个。自动带入“短片/原创/剪辑”标签，执行器须清除再填冻结标签，不能保留自动原创主张。
- 声明实际单选：内容无需标注、含AI生成内容、含虚构演绎内容、内容含营销信息、个人观点，仅供参考、内容为转载。转载展开200字来源说明；独立可选权利勾选，不存在旧式必选原创/转载字段。
- 封面制作窗口明确4:3首页推荐和16:9个人空间，双比例同步为可选。当前分区选择“游戏”即关闭，未出现子分区，真实分区ID尚待平台读回。
- 更多设置包含公开/仅自己可见；商业推广另有花火官方合作/其他及行业、品牌等，属于独立业务，不自动选中。本轮核查后已取消商业推广选项，声明恢复内容含营销信息。

界面核查通过；平台受理、公开读回、任务/批次/计划 E2E 尚未执行。代码定向测试当前通过 publish 全模块和 config，后续修改需继续回归。

## 正常账号识别与准备记录

为避免把新登录错误归入旧UID，通过正常账号API创建本轮账号17，保留旧账号1的身份与历史，仅解除其当前Profile10绑定；账号17绑定Profile10。随后在真实安装版“社媒账号”点击账号17的“检查”，Agent实读后，页面显示游戏魔王嘟嘟、UID3706971620379308、正常、刚刚。Cloud GET账号17读回：`identified`、`normal`、`last_check_status=completed`，类目1/4，检查时间2026-11-26 08:40:09 +08:00。不是手工伪造识别回报。

当前窗口51官方公开查询返回既有视频BV135WM6uE4A的`aid=117590282275872`、`tid=17`、`tid_v2=2071`。仅用于核实标识格式，不是本轮发布证据；新页面“游戏”的实际分区标识仍须投稿准备读回，不能用既有稿件推定默认分区。

## Cloud基础实现与自动化验证

提交：`a2089c1`（平台规则、独立B站内容/双封面、冻结资源/引用、准备/计划守恒、AI建议、结果规则、按能力领取）；`a2bf704`（Cloud-Agent契约说明引号修正及契约验证）。B站部署配置缺省关闭，未在真实环境开启。

- `go test ./...`：PASS。
- 发布、作品、Cloud-Agent、config定向测试：PASS；覆盖旧百度JSON保持、B站独立字段/长度/封面、跨平台内容拒绝、幂等、复制不继承成片封面或确认、计划按平台守恒、空间封面证据匹配、原稿AID/URL绑定、AI只建议不采用、旧Agent能力缺省仅百度等。
- `/tmp/chg109-contract-validation/bin/python scripts/verify/test_publication_plan_contract.py`：20项PASS，包含Cloud API和Cloud-Agent两个OpenAPI的正式校验。额外校验发现并修复既有未引号化响应说明的YAML歧义。
- `git diff --check`：PASS。上述结果不替代真实数据库闭环、Agent和页面测试或平台公开验收。

接下来：实现Agent平台发布与原稿核验、共享Vue和Desktop消费，完成编码自测后，强制新环境进行单条/批次/两批计划E2E及主动浏览器走查。未通过的验收项继续保持未勾选。

## 当前接口与封面格式复核

通过窗口51的DevTools Network/Response，读取当前投稿页的 `GET /x/vupre/web/archive/human/type2/list`：`data.type_list` 中游戏为1008，验证不能沿用旧作品分区17。稿件管理实际读取 `GET /x/web/archives?status=is_pubing%2Cpubed%2Cnot_pubed&pn=1&ps=10&coop=1&interactive=1&client_type=1`，响应含 `data.page={pn:1,ps:10,count:2}` 和 `arc_audits[].Archive`，已有公开记录含aid/mid/title、state=0、state_desc=开放浏览、attrs.is_owner=1/no_public=0。两条均为既有稿件，不计为本轮验收。

当前官方投稿静态源码 `https://s1.hdslb.com/bfs/static/creator-monorepo/videoup/static/js/index.42bdcf01.js` 复核：提交端点 `/x/vu/web/add/v3`；正文包含human_type2、creation_statement、copyright/no_reprint、is_only_self、videos.cid/filename、cover/cover43，封面上传在最终提交流程内执行。平台二创默认值可能开启，适配器须显式关闭，不自动接受独立协议。测试上传的自动内容建议会再次改变声明/标签，因此提交前必须重新核对冻结内容，不能相信曾经填入的值。

封面文件输入accept实读为 `image/png, image/jpeg`。Cloud提交 `d3cdd7d` 补齐发布前、准备及批次PNG/JPEG校验和只读规则；`go test ./internal/modules/publish/... -count=1`、20项正式契约测试、diff检查：PASS，百度已有格式/元数据兼容测试通过。

Agent已补准备/独立空间封面、平台内容冻结、只读原稿协议、核验及一次提交保护实现。`PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test_bilibili*.py'`：19项PASS（含原有3项准备测试），验证精确分页、重复记录拒绝、错误UID/标题、审核/退回/私密、匿名元数据、停止后禁止提交、重复提交拦截、表单与实际POST差异拒绝、PNG/JPEG与文件原字节。尚未运行新适配器的真实投稿；受控浏览器、完整Agent回归、共享页面与真实E2E继续实施。

## 编码与完整自测阶段

Cloud增加真实分区选项（完整目录共30项，1001–1027及1029–1031），由只读平台规则统一提供。批量模板封面沿既有图片域接口增加B站recommendation/space两种规格，分别4:3和16:9；百度landscape/portrait保持原义。修复批量现成图片把比例误传为横/竖分类的问题，按实际比例、格式跨页选择。正式契约增加跨平台规格拒绝用例。

共享Vue在原有单条/批次/计划框架内增加B站字段、草稿与空间封面独立引用、AI审阅采用、列表和详情标题、跨平台目标矩阵；配置默认只应用于新内容，不覆盖保存配置。Desktop只更新Cloud-Agent消费修订，Local Agent API不变。

本轮实际自测：

| 检查 | 实际结果 |
| --- | --- |
| Cloud `go test ./...` | PASS；真实业务数据库闭环留待下面E2E，不以单测替代 |
| Cloud图片全模块测试 | PASS，覆盖平台专用规格及跨平台拒绝 |
| 正式OpenAPI与业务Schema | 21项PASS，含封面接口及旧百度兼容 |
| Agent完整单测 | 970项PASS |
| Agent受控浏览器完整回归 | 52项PASS；包含百度回归及B站实际匿名媒体加载/登录专用媒体拒绝 |
| B站受控浏览器定向 | 6项PASS，两个不同颜色/比例的真实图片、独立空间封面变化拒绝、表单与最后POST篡改拒绝、一次受理及匿名播放证明；不等同真实B站受理 |
| Web完整测试 | 初次并行构建时1项模块导入测试超时；限制到2个Worker后1258项全部PASS，未放宽断言或超时 |
| 发布模块定向 | 184项PASS；最后UTF-16/封面短标题长度对齐后24项相关定向PASS |
| Cloud Web / Desktop前端构建 | 两端PASS |
| Desktop `scripts/test.sh` | Rust 561项PASS、6项既有忽略；打包/控制脚本及Python检查PASS，Windows实际安装未在macOS执行 |
| 治理及文档 | Delivery、产品总计划、配置及文档检查PASS |

以上仍是编码自测阶段。尚未创建本轮正式B站发布任务；平台受理、匿名公开、独立批次、两批计划、最终安装包及真实浏览器逐页走查尚未计为PASS。接下来按已有环境规范强制重建和启动，再执行这些真实验收。

## 新包真实单条首轮（2026-11-26）

- 使用私有验收配置开启B站，固定原数据库；强制重启Cloud、Worker、Compose Worker/Scheduler、Agent及两端前端。新包`0.1.0-local.31fd8e1950`挂载版本记录核对通过，frontend=`0.1.0+45f60b3.dirty`（dirty仅他人原型文件），使用operator01原密码登录。
- 窗口51当前真实账号为游戏魔王嘟嘟（UID 3706971620379308），通过正常账号检查识别后使用账号17；旧账号1的历史身份未改写。
- 单条任务17由新包UI创建，采用129成片141；真实DeepSeek生成标题/简介/标签、逐项采用后按事实修订，首页推荐封面55由模板3和成片缩略图渲染，空间封面47独立保留。声明为内容含营销信息，自制权利未勾选。
- UI执行授权后attempt40进入preparing/ready，随后提交前失败，正式状态failed，`submit_started_at=null`，未取得稿件回执；不计为受理或公开PASS。
- 失败日志中的断开浏览器异常遮蔽原始错误，补充清理失败不遮蔽原异常的定向测试及修复（Agent14c4b24，4项PASS）；Cloud b4372d4修复B站空间封面仍称竖版封面的无障碍名称。正在重建全环境后继续定位。
- PR审查仍未完成：Agent PR21已建立；连接器返回GitHub连接不可用，原生Chrome Cloud对比表单及备用浏览器均响应超时。未将其记为审查通过。
- 额外核对到129归档里“听音”勾选与证据不一致：既有证据仅实际播放和PCM相关性，不能证明主观听音；本轮继承该未满足项，最终不得把数值音轨检测冒充主观听感。

## 真实上传故障与PR整改续验

- attempt41保留原始错误后定位到上传文字点击超时；当前官方投稿源码中该文字属于`upload-btn no-events`，改为唯一视频上传组件`.upload-wrp .upload input[type=file]`，6项受控浏览器用例PASS，提交9b13b70。
- attempt42仍在导航处超时，未进入提交；改为HTTP提交导航成功后等待真实上传控件挂载（单独120秒准备上限），而非等待整个文档资源完成。新增一个故意未完成无关defer资源的真实浏览器用例。
- [Agent PR21](https://github.com/piqiu96/wt-media-agent/pull/21)两条P2均已落实：临时上传副本在成功和异常路径均清理；只接受本次确认双封面保存期间的两笔实际图片上传回执，按4:3/16:9映射，最终POST逐一精确匹配URL，拒绝交换、陈旧或其他同CDN图片。官方源码核实，图片导出在封面“完成”动作内通过`/x/vu/web/cover/up`提交。
- Agent73a3829：全量974项单元测试PASS。完整浏览器55项首次54项通过，新增无关资源测试因Python内建回调不支持Playwright包装而报错；修正为lambda后相关9项全部PASS（含原稿公开2项、最终URL交换/替换拒绝、临时文件清理及异步页面挂载）。日志`/tmp/chg130-agent-review-all.log`、`/tmp/chg130-agent-review-browser-all.log`、`/tmp/chg130-review-cover-final.log`。不将初次完整命令记为全绿。
- Cloud单条页面46项定向回归PASS，日志`/tmp/chg130-final-detail-ui.log`。Desktop PR20已创建：https://github.com/piqiu96/wt-media-desktop/pull/20 。Agent9b13b70对应CI verify为success；新提交CI/独立审查仍待核对。
- 期间本机负载实测超过600，隔离浏览器启动/连接也失败；仅清理本轮`wt-publisher-browser-*`测试进程，不终止其他BitBrowser Profile。负载回落后恢复测试。未把资源异常下的超时记为平台业务通过。
- 当前继续强制重建73a3829组合，尚无真实受理/公开、独立批次、两批计划或最终浏览器验收PASS。

## 当前环境阻断及CI核对（11:09后）

- 最新组合已强制重建并挂载，frontend=`0.1.0+b4372d4.dirty`，Agent源提交73a3829；健康、Worker/Scheduler、两端入口、资源来源、DMG和登录门禁通过，已在新包正常登录。
- task17 / attempt43在`publication_preparation.py:104`的Profile归属扫描处停止，未打开本次执行现场；Cloud保守投影为`uncertain`，没有稿件回执或公开作品。再次读取BitBrowser完整快照：main_user_id仍为`2c9bc06191effa4e0191f9589996619f`，仅剩窗口41/39/34；原窗口51的Bit Profile ID不在列表。已请求恢复原窗口及登录或提供另一个可用本人B站窗口；不盲目重试未知任务。
- 随后浏览器工具明确报告Mac已锁定、自动解锁失败。已请求手动解锁，期间不继续CUA操作或伪造浏览器验收。
- Workspace PR72已由GitHub页面提交并由公开API确认open/非draft：https://github.com/piqiu96/wt-media-workspace/pull/72 。Cloud PR尚未建立，仅准备好表单。
- Agent73a3829自动审查completed且无finding；其CI verify失败于Test Agent步骤。完整日志下载API无认证返回403（要求仓库管理权限），现有连接器不可用。Desktop31fd8e1与Workspace8f98503对应CI均success。
- 为定位CI，创建本轮独立干净工作树`/tmp/chg130-agent-ci`，以已安装Python3.12运行`UV_PYTHON=3.12 scripts/bootstrap.sh`、`scripts/test.sh`：974项PASS，脚本退出0且未污染.local。日志`/tmp/chg130-agent-ci-python312.log`。本机3.12未复现Linux CI失败，未宣称CI已修复或通过；解锁后继续读取Actions完整日志定位。

## 用户指定的干净数据基线（2026-11-26）

- 先停止 Cloud、Worker、Scheduler、Agent、Desktop，再备份固定 `wt_media_cloud` 数据库与两种运行方式的 Agent SQLite/发布目录。备份保存在本机私有 `.local/backups/test-reset-20261126-114026`，不提交任何数据库、凭证或素材备份。
- 事务清空36张旧业务/执行表；保留迁移、技术合成模板、不可变存储校验记录及准入切换标记。仅保留 admin、senior01、operator01 与原密码、默认运营团队和授权；删除其他用户/旧团队。保留游戏子类目火影忍者、绝区零、三角洲，其他一级类型无业务数据。未删除平台已发表作品，未修改比特浏览器实际窗口与登录。对象存储旧资源键已存入私有备份清单，未执行整个共享存储桶清空。
- 源码 Agent 和安装包 Agent 的旧任务日志、待回报结果、发布草稿与发布工作目录均清理，防止已删除任务重放。旧 task17/attempt43不再执行。
- 用正常 Desktop 会话换取 Agent Token，由 Agent 实读并绑定比特主账号，完整扫描→提交扫描→确认4个新镜像；随后逐个正常创建账号、绑定窗口、启动账号检查、Agent实时识别、回报结果。没有复制旧账号身份或伪造检查结果。
- 新窗口：967/51（B站）、968/41、969/39、970/34（百度）；新账号18–21，全部归operator01/三角洲。B站UID3706971620379308（游戏魔王嘟嘟），百度UID6949353902（游戏主播甜甜）、4908760199（平台未返回昵称）、6572476037（你阿邱爷）；4/4登录检查normal。
- 数据库与API读回：users=3，profiles=4，accounts=4（B站1/百度3）；materials/source_contents/operations_files/image_asset/cover_template/compose_strategies/compose_tasks/composite_outputs/publication_plan/publication_batch/publication_task/work均0。当前operator01可见2个已授权游戏类目，管理员目录共3个游戏类目，未擅自扩大用户授权。
- 一级选项只保留游戏；历史AI/二次元类型保留解析兼容，新建请求只允许game。PRD、ADR0028、提供方identity契约已同步。Cloud提交6a366f7。定向identity全包测试PASS，共享类目/字段组件7项PASS；真实admin API创建AI类目返回HTTP400，未产生数据。
- 全流程发布验收改用用户即将提供的新广告切片与新策略；本轮数据重建不等于B站公开、批次/计划或最终UI验收已完成。

- 重建环境复核曾发现compose_worker_capacity基础行被清空，Worker因“sql: no rows”退出；已按迁移20261014_059恢复id=1/max_running=2（基础容量，非业务任务），随后重启并重新验证。首次wt chg verify的Cloud全模块、Agent974项、Desktop及Workspace220项测试阶段已运行，环境阶段因该基础行缺失失败；不将首次总命令标为通过，后续仅复核修正后的环境。
- 新包构建成功，前端来源0.1.0+6a366f7（digest b57ae1f87ac471e87840f0a770a1aec3fe0e4afcb39b8f7b846e61f783c51bf1），DMG位于Desktop target/release/bundle/dmg；未冒充已完成包内UI人工走查。

- 修正基础容量后，local_env.py up --force-restart及verify均退出0；Cloud、文件Worker、合成Worker、合成Scheduler、Agent、BitBrowser、双前端入口、前端来源/新鲜度、DMG与operator01原密码登录烟测全部PASS。日志/tmp/chg130-reset-environment-final.log、/tmp/chg130-reset-final-verify.log。配置治理、Product/Master对齐、Delivery治理检查PASS。已注销临时维护Desktop会话，避免用户登录时被维护会话占用。

- launch-dmg退出0，已从新DMG挂载并打开起飞.app；挂载来源校验读回frontend=0.1.0+6a366f7.dirty（Cloud另有其他会话原型工作区改动，未纳入本次提交）。这证明新包来源，不代表已完成界面走查。

## 新广告与重新抓取素材（2026-11-26）

- 用户指定三角洲_网站.mp4作为新广告；实读32,861,804字节，26.933333秒，1920×1080 H.264/AAC，SHA256 b730c4fa73d280a7389dd66e0d3b53108432f024ce5afc454f55bc7120247c51。通过正常文件上传API写入file56，未复用旧广告。
- 最新源环境与DMG强制重建，local_env.py all --force-restart退出0，日志/tmp/chg130-new-ad-environment.log。CUA已正常打开新包并登录operator01，账号页查询显示4账号/4正常，真实UI访问阻断解除。
- admin创建手动抓取策略44，三角洲类目4、团队1；真实抓取任务96成功：scanned/found/added=20，failed=0。operator01将6条内容转素材189–194。
- 新策略1016：广告画中画＋片尾模板12/v1，负责人operator01，手动执行，一次最多6条，单输出组1份，B站/百度标签；无开头，广告插入10–15秒，前景宽度0.92，转场0.2秒，成片最长120秒。广告引用明确指向新file56。
- 建任务前个人素材归属门禁拒绝未加入个人素材的输入；经正常usages接口传strategy_id=1016/operator_id=3建立关系后，创建合成批次74、任务740–745。未直接写业务数据库或伪造下载/成片。
- 首个源视频实测64分13.83秒、1.4259GB，不适合本轮短片验收；从正常内容搜索接口重新获取三角洲精彩片段，实读CDN元信息和媒体时长选择80.6–243.23秒的6条。导入5条新内容、1条去重，material195–200；创建批次75、任务746–751（创建6/失败0）。长素材相关任务经正常cancel入口取消，保留真实历史，不删除失败证据或冒充完成。
- 已通过浏览器读取Agent CI失败日志（run45746330323/job139663180469）：test_slow_report_of_one_attempt_does_not_block_other_heartbeat在进入停留屏障前就阻塞同attempt心跳，依赖线程时间片。改为停留后再触发阻塞，新增明确blocked_report事件保证实际阻塞发生，再检测另一个任务心跳；不改发布运行逻辑。Agent7257cc9已推送；7项定向、20次重复及scripts/test.sh 974项均PASS。CI结果待新运行核对。
- Chrome在Cloud95文件比较表单上出现原生AX超时；已有表单准备不等于Cloud PR已创建。不会宣称已提交或合并。

- Agent7257cc9 GitHub verify已completed/success：run45752687795/job139683954898。抓取策略44已改为手动短素材关键词“三角洲行动 一分钟 精彩瞬间”。批次74六项已读回cancelled；素材189真实准备成功保留，不用于继续旧投稿。新任务746–751继续正式Worker执行。


## 新切片真实成片及安装包建单（2026-11-26 12:45）

- 新合成批次75的746–751全部success，产出145–150；材料198/197/195/196/199/200分别对应145/146/147/148/149/150。前五条120秒，第六条112.933秒；1280×720，均读取新file56广告快照，before/ad/after/ending四段，插入点10–15秒，广告后正片从插入位置续播，片尾6秒。未将已取消批次74计为成功。
- 下载真实145并核验SHA256 05292c5378f0d18abc232f1462c3f1b8e10900934650deec7357d45e8d113ad4；检查4/20/50/117秒画面，确认正片、广告画中画、续播、片尾实际存在。新包成片详情打开视频链接后，Chrome实际播放新广告画面，音频播放指示可见。广告段与用户广告5秒处的3秒PCM相关性0.999576，零毫秒偏移；这是客观音轨检测，不能替代主观听音。
- 正常创建并发布启用封面模板5/6/7（1200×900、1920×1080、1080×1440），通过实际渲染生成145–150所需封面file70–81。安装包单条建单另外现场生成file82推荐封面，空间封面使用145的file57缩略图。
- 实际走查发现取消准备任务后素材仍显示准备中，Cloud48782b0增加生产域投影修复：仅匹配同团队/素材/用途的已取消准备且无新pending/running任务，恢复not_downloaded；保护ready与新准备记录。真实MySQL会话临时表7种情况PASS，生产/jobs/filetransfer回归PASS，日志/tmp/chg130-cancelled-material-live.log及/tmp/chg130-cancelled-material-regression.log。固定库真实读回190–194恢复待准备，189/195–200仍ready，安装包我的素材页面同步验证。
- 最终本轮组合Cloud48782b0/Agent7257cc9/Desktop31fd8e1重新执行local_env.py all --force-restart，全部环境门禁PASS（/tmp/chg130-new-ad-projection-environment.log）；新DMG挂载来源一致，前端0.1.0+48782b0.dirty（他人原型改动不纳入本次提交）。
- 新包实际从成片145的去发布进入B站快速发布，选择账号18、游戏分区、三项标签、营销信息声明；未勾选自制权利。填写源作者及原链接，现场生成/检查推荐封面并核对空间封面，正式创建新任务18。正常start接口授权后首次attempt44进入running/preparing；尚未取得受理/公开证据。
- 新数据真实DeepSeek生成标题、简介、标签成功（new-ai-content.json），结果保留来源和营销提示，未臆造战绩或授权。当前任务18采用人工核对的事实文案，未将后台生成成功冒充UI逐项采用。
- GitHub原账号正常CLI登录恢复仍等待验证器验证码；页面显示Existing access，不新增权限。Cloud PR表单已准备但尚未提交；其余三PR未合并，不能宣称全流程交付完成。


## 恢复执行、页面遗留修复与未提交视频保护（2026-11-26）

- 正常API建立独立批次9（146/147）、计划3及顺序批次10/11（148/149）；三批均ready/not_started，正式任务0条。新百度任务19使用150、账号19及双封面80/81，attempt45在首页发布入口hover前提交失败，submit_started_at=null；尚无真实公开证据。
- 新包真实走查复现并修复批次列表固定操作栏裁切按钮（Cloud d3ddb1f），采用局部换行；18项批次定向测试PASS。计划详情、列表筛选和资源盘点仍硬编码百家号（Cloud aa1ec14），统一读取真实平台；16项计划定向测试及Desktop前端构建PASS。实际走查时计划批次详情能读回真实账号、成片名和时长；新修复仍需新包最终视觉复验。
- Cloud aa1ec14/Agent1964ca8/Desktop31fd8e1完整重建并挂载，frontend0.1.0+aa1ec14.dirty，日志/tmp/chg130-resumed-environment.log。原密码登录新包成功。正常API读回任务18/attempt44失败且从未进入submit_started后，按原revision重试，未重复建单；新attempt46在浏览器恢复未提交视频时被保护拒绝。日志明确Existing draft分支fill_form:222，submit_started_at仍null，未授权最终POST。
- 两笔preupload观测name_matches/size_matches均false，来自恢复视频过程；不能当作当前145的视频上传证明，也不足以断言首轮44缺失回执的全部根因。保留旧尝试，不删除或覆盖平台恢复的视频。
- 用户再次允许访问BitBrowser；工具层仍曾明确拒绝当前页面，禁止以其他浏览器控制技术绕过。受限页面的真实走查尚未完成；普通源代码、任务API读回、执行日志及无外部平台请求的隔离测试可继续。
- Agent22645f5为恢复视频冲突提供固定、安全、可操作的任务错误消息，仅在能够确认未提交且现场已关闭时使用；未知结果仍走uncertain。任意底层异常文本不出Agent，不泄露URL/凭据。响应读取遇到Playwright关闭异常时保留缺失证明的拒绝行为，不产生异步未处理异常。
- 新增任务结果脱敏及无投稿测试、响应关闭缺失证明测试、真实隔离浏览器保留恢复视频且不上传/不覆盖/不投稿测试。最终scripts/test.sh 976项PASS，B站隔离浏览器10项PASS；日志/tmp/chg130-existing-draft-final-all-tests.log和/tmp/chg130-existing-draft-final-browser-tests.log。隔离浏览器不计为真实平台验收。
- 代码已提交并推送现有Agent PR21；新组合重建日志/tmp/chg130-draft-conflict-environment.log，最终运行结果随后核对。Cloud PR尚无，Agent21/Desktop20/Workspace72未合并；GitHub CLI认证仍待二次验证。CHG维持VERIFYING，不提前归档。

- 最终重建all退出0；Cloud aa1ec14/Agent22645f5/Desktop31fd8e1，frontend0.1.0+aa1ec14.dirty。新包登录operator01后sidecar校验并启动成功（SHA256 bbd217547af9653a47cf4da517777198fd1cbe185c4bf43dc245d9f956283d8d），工作环境UI明确本机服务已连接/比特浏览器已登录指定账号/执行凭证已配置。启动前一次verify因sidecar尚未启动失败；登录后verify的Cloud/Agent/两个Worker/Scheduler通过，在脚本非所属Agent的BitBrowser探测门禁停止，未冒称该命令全绿，改由新包工作环境正式桥读回验证。日志/tmp/chg130-draft-conflict-environment-verify.log。
- 新包最终局部复验：独立批次9的开始发布/继续配置/详情/终止四按钮分两行完整可见；计划列表平台下拉含百家号/B站，选择B站查询保留计划3，详情发布平台现为B站且矩阵一致。未触发批次/计划正式执行，不将局部页面复验计为完整E2E通过。
- Agent22645f5 GitHub verify已completed/success。用户已收到关于窗口51恢复视频是否为可放弃旧测试或需保留稿件的问题，尚未回复；保持原稿，不再次触发投稿。真实平台受理/公开、批次/计划发布、Cloud PR及三运行仓合并和完整最终E2E仍未完成。


## 用户重试故障复核与正常内容流程纠正

- 真实API读回task18最新attempt47、task19最新attempt48均failed且submit_started_at=null。轮转执行日志显示47仍在B站恢复未提交视频分支拒绝，48在百度发布入口video_entry_ready的浏览器求值失败；二者发生于14:48，早于22645f5新包14:58启动。不可称已恢复真实发布，也不以重试替代前置问题处理。
- 用户明确标题、简介按正常发布流程，不使用任意测试文案。本轮通过正式publication/generate逐条重新生成145–150的标题/简介/标签或话题及封面短标题，来源为实际素材标题，随后核对无制作/研发/验收描述、未添加自制授权声明。通过正式cover/render重新渲染双封面，按正常批次configuration及再次确认流程采用到9/10/11；三批读回ready、issues为空，尚未开始执行。
- 任务18/19已有授权和执行历史，正常Edit接口只允许未授权pending任务；本轮不直接改数据库，不篡改历史，也不再沿用其验收文案发起重试。145/150正常新内容及双封面已准备，尚未另建正式任务或发表。原始生成与采用结果在本机私有normal-publication-content.json、normal-prepared-publication-content.json。
- 当前仍未解决的外部条件：窗口51存在归属未核实的恢复视频，相关保留/放弃问题尚未答复；受限浏览器页面不得以其他控制技术绕过。百度真实页面故障及B站上传回执首轮缺失不能仅凭隔离测试宣称修复，真实E2E仍待完成。


## 旧稿提示误拦截的根因修复

- 重新分析本轮已保存的B站官方videoup源码：showEntranceTip渲染“本地浏览器存在…未提交的视频”以及继续编辑/不用了；recovery(true)才从record创建旧视频任务，recovery(false)清除记录。普通上传入口在该提示存在时仍可用，handleChange直接创建新任务。此前仅凭“继续编辑”可见就拒绝属于误拦截；“必须用户先清理旧稿”的既有判断由此纠正，不再作为空白上传入口的前置门禁。
- Agent98a9cc1移除以旧稿提示为依据的全局拒绝，保留当前已加载上传完成视频的保护。空白入口直接上传本次输入，不调用旧稿恢复/丢弃，不放宽UID、视频回执、唯一视频、双封面、固定字段及最终POST屏障。正式工程设计同步说明入口提示和已恢复编辑现场的区别。
- 原“旧稿提示即拒绝”测试改为正常带提示上传及单次提交的受控回归；增加真正载入旧视频时不覆盖的拒绝用例。976项单测、B站隔离浏览器11项全部PASS，日志/tmp/chg130-recovery-banner-unit.log及/tmp/chg130-recovery-banner-browser.log。隔离浏览器不向平台发送请求，不替代真实投稿验收。
- 修复推送现有Agent PR21，安装包重建日志/tmp/chg130-recovery-banner-build.log。尚未以新版本完成真实平台投稿复验，不能把该根因已修复扩大为B站/百度全流程已通过。既有任务18/19继续保留不可变历史，不用旧验收标题重投；待使用已准备正常内容的新流程验证。

- 98a9cc1 GitHub verify已completed/success；新DMG构建及launch-dmg均退出0，已挂载并原密码登录operator01。包内Agent SHA256=2de23246daa4a4e08ebaee3332cdeab3b6d6c573183dcf988cd507c01ef530ed；工作环境UI读回本机服务已连接/比特已登录指定账号/执行凭证已配置。当前运行已切换到误拦截修复包，未使用旧任务验收文案投稿。真实发布复验尚未完成。


## 稳定性复验：启动预检平台错用

- 以真实批次9正常内容执行execution-preview，复现配置ready但两候选均content_incomplete/can_start=false。根因是batch_execution.go及plan_execution.go仍调用固定百家号contentValid，导致B站字段被当作百家号非法输入；既有保存校验使用正确平台，因此出现就绪与启动矛盾。
- Cloud30d5dc0改为使用各批次实际平台contentValidFor，删除无平台的旧包装，避免新调用误用；同步补齐启动时SpaceCoverRender短标题一致性校验。新增真实Service准备任务测试覆盖B站可启动和空间封面过期拒绝；publish Handler/Model/Repository/Service全模块回归PASS。
- 最新Cloud启动后，以同一批次9/revision5及同样候选读回execution-preview：can_start=true，两行ready=true/issues=[]，目标2/可建2/缺口0。未通过削弱规则或跳过检查使其就绪。新组合重建日志/tmp/chg130-stability-platform-environment.log；正式执行及平台结果继续验证，尚未计为通过。

- 新包实际点击批次9开始发布，预检成功后事务返回404“批次或资源不存在/无权限”，读回仍未启动/0任务。正常API同输入复现，Cloud SQL日志定位operations_files id=0的FOR UPDATE；batch_start.go仍直接将PortraitCoverFileID加入锁集合，B站该值为0，且遗漏SpaceCoverFileID。
- Cloud49afaf3复用单条任务已有taskCoverIDs，统一主封面及存在的第二封面锁。发布模块全包PASS；新增隔离MySQL事务回归验证B站锁集合精确为[1,2]并在故意终止后回滚，已实际执行PASS。首次命令因测试工作目录导致migrations路径错误失败，补齐WT_MEDIA_CLOUD_HOME后重跑通过，不掩盖初次失败。没有修改固定运行库的业务状态来使启动成功。
- 新组合完整重建日志/tmp/chg130-stability-cover-environment.log，后续继续同批真实启动验证；此时仍未计为实际投稿成功。

- 新组合Cloud49afaf3/Agent98a9cc1完整重建及原密码登录后，同批次9正常start返回running/revision6，原子创建task20/21，目标2/创建2/缺口0。首次group1仅task20，task21保持pending未授权，实际只有一个Profile时并发5已向下兼容为串行分组。task20/attempt49已由安装包Agent领取preparing。真实投稿结果继续核验，不能计为已公开。

- task20/attempt49已到ready，旧稿提示不再拒绝，实际开始上传；但3笔preupload观测仍name_matches=false/size_matches=false，未获得当前视频匹配回执。尚未确定实际请求差异，不能据此宣称平台上传SDK已兼容。为避免task21重复走相同等待，按正常API暂停batch9并安全取消task20；Cloud读回cancelled/finished、submit_started_at=null，正式Agent结果not_submitted=true/scene_closed=true。此次为明确记录的诊断终止，不计发布成功，不删除失败历史。task21仍pending未执行。
- 回执身份比较改为读取实际request.url而非响应落点，补充请求method、字段存在及响应查询是否一致的脱敏诊断；隔离单测覆盖响应地址无查询但请求正确、其他文件名拒绝，7项定向及11项隔离浏览器PASS。下一次正式执行需先部署该版本并读回真实诊断。


## 百度双入口严格定位故障与上传形状诊断

- 实际task19/attempt48的结构诊断显示#home-statistic-card与.cheetah-popover-inner各有一个可见“发布视频”，原全局get_by_text在后续evaluate触发严格定位错误。Agent159470e改选当前可见展开菜单，兼容唯一入口；没有force点击或随机选first。新增双入口完整填表回归，最终不触发投稿。
- 百度+B站隔离浏览器58项PASS（/tmp/chg130-entry-browser-suite.log）；Agent全量977项PASS（/tmp/chg130-stability-agent-all.log），B站定向7项PASS（/tmp/chg130-upload-shape-unit.log）。这些不计真实平台发布通过。
- 部署49a618a后，正常resume批次9进入task21/attempt50，15:48开始执行，当前running/ready、submit_started_at=null。真实preupload诊断response_query_matches=true，name/size仍不匹配，证明改用request.url并未解决实际回执缺失。159470e补充字段计数、文件/元数据类型及数值字节数诊断，不输出原始文件名、URL或凭据；真实差异仍待新版本核实。
- 新版本只build-dmg（/tmp/chg130-entry-diagnostic-build.log），不为部署打断在途50。task20诊断取消不能计成功；task21及计划3、批次10/11无公开成功，CHG保持VERIFYING。

- 旧百度task19/attempt48正式可信结果为not_submitted/scene_closed=true且从未submit；通过正常abandon保留历史并释放成片150，正常AI内容与双封面93/94新建task22/pending未授权，不复投旧测试标题。
- 原生新包实际读回batch9执行中/第2组、task20已取消、task21执行中/资源核对，任务文案正常且与API一致；Plan3未执行/两批就绪。局部走查不等于最终E2E完成。
- 发现B站_wait把每轮正常_check耗时也延长到deadline，导致真实等待可超过900秒。失败回归证实预算1秒、单次检查2秒时原实现还检查11次；Agent d0fb4b8只扣除真正人工验证等待，回归变为1次即超时，人工120秒仍可从预算排除。9项定向、11项B站隔离浏览器、979项全量单测PASS（/tmp/chg130-wait-budget-*）。新包只构建，等待在途50安全结束后部署。
- 本次wt chg verify已通过Cloud回归及Agent977项，但运行环境verify在Desktop已接管的非脚本Agent BitBrowser门禁退出1（/tmp/chg130-stability-delivery-verify.log），不是全绿；未重启在途任务伪造门禁通过。


## 新包真实复验暴露的菜单挂载竞争

- d0fb4b8新包构建完成后，首次launch-dmg因旧挂载资源忙失败；原应用退出后正常重试挂载成功，无强制覆盖挂载。原密码登录及原生工作环境读回三项正常；包内Agent SHA256=9592d5322866a1425245d905cf836c30c1418d61b7e0f201b5fe4e4d4d591d56。
- task21/attempt50自然结束为failed/completed，submit_started_at=null且not_submitted/scene_closed=true；正常原任务retry进入attempt51，不增加任务数。实际name/size不匹配的一笔声明191033字节，预期视频71987824字节，尚不能说明是主视频响应，不能猜测CID。
- 新正常百度task22/attempt52真实复验仍在video_entry_ready失败，未提交且现场关闭。结构证据显示首页卡片先出现，hover菜单异步挂载；current_entry在菜单出现前把全局同名locator当唯一入口返回，随后变多匹配。e089eb8在首页卡片存在时只等待明确菜单，不提前回退全局；新增延迟挂载回归旧代码确实导航超时，修复通过。首次编写回归误用了仅填字段的helper且断言不存在属性，纠正为完整fill_form后重新跑了失败→成功，未把错误测试当证据。
- Agent全量980项PASS；首次59项隔离浏览器套件有1项封面响应500ms预算超时，f0c3a5b仅把两个正常完整流程用例改为2秒，生产预算未放宽，完整59项重跑PASS（/tmp/chg130-menu-race-browser-final.log）。源码e089eb8/f0c3a5b，当前只build-dmg（/tmp/chg130-menu-race-build.log），未部署，不能说百度已恢复。
- e089eb8还补充preupload所有HTTP状态、是否当前视频，以及200响应的安全数值code/biz_id及URI是否存在诊断；此前只观测HTTP200不足以裁定主视频是否被平台拒绝。增加非200响应不接受CID且不泄露查询值的回归。尚需真实读回。
- 计划批次10/11使用正确row_keys与revision执行正常预检均can_start=true、ready且issues=[]、各目标1/可建1/缺口0。首次省略row_keys请求400属于调用不完整，补齐后通过，不是新服务端缺陷。未启动计划。


## PR与真实入口稳定性继续修复

- GitHub公开API确认Agent PR21 head=f0c3a5b、open且mergeable，CI run45781606151 success；并实际读取Review反馈。封面临时副本和双封面URL绑定旧反馈已有修复；P1可选Playwright导入及P2简介末尾换行在f07b507修复。无Playwright的子进程Cloud bootstrap回归、简介两种段落/空行、保留换行正常提交及删掉原换行拒绝均验证。测试初版未模拟Quill文档而取innerText导致空行翻倍，改为独立的段落文档模型；日志隔离规范要求继承LoggingStateTestCase并调用super.setUp，初次两轮测试规范失败已修。最终982项全量、14项B站浏览器PASS，不掩盖初次失败。
- f0c3a5b真实运行21/attempt53仍在缺少匹配回执后超时，not_submitted/scene_closed=true。HTTP200的两笔无name/size响应均无视频ID，另191033字节请求为frames ZIP，无视频ID；没有看到预期71987824字节主视频证明，不能称已解决或臆测是平台风控。
- 百度22/54在准备后因Passport组件等待人工；用户明确窗口41已登录且正常。通过新包原生“已经处理，继续原尝试”恢复同一54，API读回running/ready，16:42:48真实video_entry_ready完成；随后click超时，结构证据表明悬浮菜单收起。54未提交且现场关闭，不计为真实发布成功，也不把用户账号归为未登录。
- 5f7e73a改优先真实首页视频入口，保留菜单兼容路径并移除成功路径诊断截图；透明、空白Passport组件不进入人工处理，真实持续可见组件继续要求原现场处理，短暂组件给750ms正常稳定。透明/瞬态回归旧代码失败、修复后通过，实际菜单之外的稳定入口仍待新包复验。
- Playwright官方Service Workers文档明确后台请求属于BrowserContext事件：https://playwright.dev/python/docs/service-workers 。本机127.0.0.1真实Worker发起预上传形状请求，Page响应为0、Context为1，Playwright1.58.0验证PASS（/tmp/chg130-worker-real-local-browser.log），没有向平台请求。caa8193增加后台回执读取与去重，仍按本次文件名/大小捕获并在最终POST精确核对CID/文件标识；平台Worker外发投稿同样受最终授权保护，不关闭Worker，不跳过原输入证明。单测拒绝其他文件/其他Worker，非Worker后台也覆盖；这只能证明漏监听能力已补，真实平台根因仍待验证。
- 最新983全量PASS（/tmp/chg130-context-final-all.log）、51项百度浏览器PASS、15项B站浏览器PASS；新组合开始完整all --force-restart（/tmp/chg130-context-entry-environment.log），启动前再次核实无在途任务。未提前计为已部署或真实E2E成功。
- 剩余PR反馈：匿名可播放媒体须关联原CID的实际播放来源，当前实现仅元数据和媒体时长不足，尚未修复，不宣称全部问题清零。

- 完整all首轮在hdiutil verify报“资源暂时不可用”退出1，未计环境通过。正常卸载本轮旧挂载后从头force-restart重跑，/tmp/chg130-context-entry-environment-retry.log退出0，Cloud/Worker/Scheduler/两个前端/BitBrowser/DMG/登录烟测及挂载源记录通过。新包侧Agent校验SHA256=ad20a958d824987174d8db953244790bc46a983ed4a7d86ce345bcc8e644b80e，5f7e73a；初次打开工作环境处于启动中返回暂时不可达，数秒后正常三项读回。这个短暂启动提示不等于任务失败。原密码登录后正式retry21/22，待本轮真实结果。Agent5f7e73a CI run45786552349 success，Cloud PR正文已准备但写入认证未恢复，仍未创建。


## 17:02–17:34真实结果与控件修复

- 百度22/56按正常内容真实受理，回执1882910900152502022；submit_started_at=17:02:42、finished_at=17:02:49，reviewing。用户确认41正常；未再要求登录41、不重复投稿。自动核验后停止提示接口读取需人工核对，公开尚未证明。
- Agent9d421ce在真实57中证明当前File与Vue视频行同对象、单视频、上传完成及CID/filename，原上传完成误拦截已排除。57随后标签定位失败，5e13f70隔离复现修复；新包部署SHA256=811db5c34af1c4a17b8acc6fb9c2802d921a1ef27070c092a0a49ee5e7d9b3cc，原生登录/工作环境三项正常。58通过标签后在二创内部checkbox检查失败，未提交且现场关闭，未伪造成功。
- f9aee0e沿官方VideoRecreate._recreate绑定读取状态并通过原控件关闭二创；重复内部input复现旧代码FAIL，新25项B站隔离浏览器PASS（/tmp/chg130-recreate-after.log），另2项新增聚焦用例PASS（/tmp/chg130-recreate-focused.log），984项全量PASS（/tmp/chg130-recreate-unit.log）。不能仅据此声称真实二创已通过。572890e固定错误分类及隐私输出回归38项PASS（/tmp/chg130-diagnostic-categories.log）。
- d4281f9修复CID公开播放来源绑定：可信原CID播放接口URL/redirect链与实际direct/blob已加载媒体对应；匹配元数据但错误媒体的用例先FAIL后PASS，984全量和30项相关用例PASS，真实公开仍未满足。
- 两个百度账号回归素材146/147经真实AI生成正常文案，cover96–99四张逐张视觉检查通过。batch12保存ready/not_started；完整预检2行ready/issues=[]/缺口0，17:31:39启动创建23/24；23/59入口hover超时且未提交/已关闭，24/60等待原现场登录验证，异步问询#34。没有冒称批次通过。
- 最新二创+错误分类源码包构建中/tmp/chg130-recreate-build.log；当前仍运行5e13f70。Agent5e CI45791667413 success，f9 CI45793027383运行中。Cloud PR因gh登录失效仍未创建，SSH推送正常。


## 17:36–17:42 原尝试继续与PR收口进展

- 用户确认#34正常后，原生任务24“已经处理，继续原尝试”恢复同一60；UI显示执行中、等待人工0。17:37:29提交，17:37:35受理submission1882913089029275698、reviewing，原账号UID6572476037，未重建尝试或重复投稿。百度22/24均有受理，公开尚未证明。
- 实际gh auth status恢复成功，Cloud Draft PR59已创建：https://github.com/piqiu96/wt-media-cloud/pull/59 。四仓PR均存在但未合并；Cloud CI仍运行中，572890e Agent CI成功。
- PR4706058925所述网络回执路径确有漏洞：三个独立隔离浏览器用例（另一个File对象/多视频/未完成）旧代码均FAIL（/tmp/chg130-binding-before.log）。1f98f70要求每次就绪均有当前File完成绑定，最终表单再强制检查；09bb371识别已结算尝试的固定上传副本/诊断文件，原缓存回归先FAIL后PASS。47项浏览器+缓存PASS（/tmp/chg130-binding-cache-after.log），986项全量PASS（/tmp/chg130-binding-cache-unit.log），未知文件/链接保护保持。
- fbafd6b补百度原稿核验回退的固定原因分类及HTTP/errno数值，不输出账号、Cookie、地址或平台原文；42项相关回归PASS（/tmp/chg130-check-diagnostics.log）。最新组合build-dmg=/tmp/chg130-binding-cache-build.log，仍未部署，不能当最终真实验证通过。


## 17:42–18:07双账号结果及公开页走查

- fbafd6b实际新包部署，sidecar SHA256=b276d4c7854d001517e8c6e6f4cc2614e67f7469fdba3ef254cd48bde37519de，原生工作环境三项正常。22/56、24/60缓存目录实际不存在，固定副本清理修复真实复验PASS。21/23均确认无submit且现场关闭后正常retry，没有重试已受理22/24。
- 23/62提交17:45:29、受理17:45:35，submission1882913592059779284，reviewing；双账号批次12两条均取得真实受理。24/60在17:59:13读回published，work_id7277548266066867187、实际published_at17:37:33、URL=https://mbd.baidu.com/newspage/data/videolanding?nid=sv_7277548266066867187。不能将23审核中计为公开。
- IAB公开页两次超时、Chrome browser-provider不可用；后使用同CUA原生Google Chrome新标签打开该公开URL，实际页面标题/话题、02:00时长、未登录入口及播放中的游戏画面、广告画中画画面可见。截图观察证据来自本次实际浏览器调用，已关闭本轮标签保留其他页面；尚未完成尾部及主观听音。原生坐标操作有windowNotFoundAtPosition，键盘导航和截图有效，不能将工具坐标问题当产品失败。
- 21/61实际通过本次File绑定、标签和二创，后在封面同步native input数量检查失败、无submit。官方CoverEditor源证明两比例共享isSyncEnabled，999a2d3按组件状态和比例控件适配。旧隔离复现FAIL→30浏览器PASS（/tmp/chg130-cover-sync-after.log）；首次987单测1个旧mock结构缺失FAIL，补模拟evaluate后987全量PASS（/tmp/chg130-cover-sync-unit-final.log），CI45797607182 success。新包build完成，launch进行中，未宣称真实B站封面通过。
- Cloud PR59 CI45793563267 success（14m13s），Agent fbafd6b CI success，Workspace72 CI success；PR仍未合并，真实B站/计划闭环及最终走查未完成。


## 18:07–18:13封面回执与批次最终投影

- 999a2d3包实际SHA256=ce26298581f01603bca33e6482ae436587c7ba43af34602d213d6d285a5814a4，正常登录后原生环境三项正常。21/63通过双封面同步及文件/画布校验，在完成保存后的30秒回执等待超时；无submit、现场关闭。不把超时猜成平台拒绝。
- e06f18b补guard已绑定封面请求的Context.response读取，固定导出/HTTP/等待状态诊断不包含地址、图片、CSRF或正文。隔离context-cover旧代码FAIL（/tmp/chg130-cover-response-before.log）；14项定向、988全量、2项完整表单浏览器PASS（/tmp/chg130-cover-response-after.log、-unit.log、-browser.log）。新包构建中，真实效果待复测。
- 23/24均可信公开；真实batch12结束，目标2/建2/公开2/差额0，待核实0。主动原生批次列表显示2/2、100%、已结束、无待处理；详情显示公开2、失败0、待处理0、待公开0、公开率100%，两个任务已发布、操作记录齐全，已结束动作无编辑/再次执行。仅计本次实看页面，不冒称全部逐页走查完成。


## 18:16–18:24封面回执兼容修复

- 21/64真实导出2张均guard接受、各HTTP200、保存窗口关闭，却receipts0后超时；没有submit。e06f18b后台响应监听确实收到，不能把该次原因再归为漏监听或平台拒绝。
- b6bb028以本次官方上传成功回执绑定封面地址，移除旧单一CDN作为前提，兼容官方客户端数字/字符串零码、有效HTTP(S)/网络路径，最终POST仍精确匹配已确认两张回执。新CDN/网络路径旧用例FAIL（/tmp/chg130-cover-url-before.log）；990全量、15定向及3项浏览器PASS（/tmp/chg130-cover-url-unit.log、-after.log、-browser.log、-contract-browser.log）。暂未将推测的CDN/成功码类型冒称真实观察。
- build-dmg成功，正常二次launch成功，原密码登录和三项环境正常，sidecar SHA256=b0c5f692374bca30273aa8b0240819a7806c0efa401327295ef1fe8a052f949c；CI45800454775 success。确认64可信未提交/现场关闭后正常retry21，产生65，18:24本轮执行中，不能提前记投稿通过。
- task23公开URL已原生Chrome主动打开，正常标题/话题、作者白变小灵、02:00及游戏画面播放，关闭本轮标签。task24此前已实看游戏与广告PIP；全片尾部/听音仍未完成。


## 18:24–18:36 CSS封面预览与真实CDN结论

- b6bb028真实21/65在18:24:43接纳两张封面成功回执：code_kind=int/data_object=True/url_form=absolute/legacy_cdn=False。确认旧CDN前提导致64误拦截；无需猜测具体域名，不输出平台URL。随后预览检查只找img而失败，无submit、现场已关闭；官方CoverSlot实际以cover-img的backgroundImage显示。
- c2a02c5兼容CSS背景/旧img、实际解码就绪，等待编辑器重建原画布，不以瞬时空画布误判。CSS延迟预览和重开恢复旧代码FAIL；修复18项定向及1项CSS篡改拒绝PASS，990全量PASS。首轮完整浏览器在测试Worker残留后的Context.route卡住，主动中断exit130，未冒称通过；只清理测试创建的localhost Worker注册，完整34项重跑101.140秒PASS（/tmp/chg130-cover-preview-final-browser.log）。CI45802700716 success。
- 新c2包build完成；launch进行中，仍未记真实投稿通过。下一步保持正常内容，从65安全闭合后重试21，不重复百度受理/公开任务。

- c2a02c5新包已实际部署，sidecar SHA256=3d87b96933172d5a17653b059bb8b58b220fbe99d940640bb4931fd73fa53a72；原密码登录、三项环境正常。确认65未提交/现场关闭后正常retry21产生66，18:38执行中；未提前计投稿通过。


## 18:39–18:47提交前字段诊断与后台投稿响应

- 真实66在c2包通过CSS预览，后_assert_form综合字段比对失败，无submit/现场关闭；字段尚未观察到，不把猜测当根因。
- eb03e65补本次授权投稿request的Context.response，旧用例FAIL→991全量及18项相关回归PASS（/tmp/chg130-submit-context-before.log、-unit.log、-final.log）；未宣称真实投稿已遭后台漏回执。字段比对语义不放宽，只增加固定字段名及简介/标签数字形状，不输出内容/凭据。CI45804039506 success。
- 新包build/launch成功，sidecar SHA256=b86511a461c48870861e47eb496f49666689cf1ac1b9404e6a8ecd871084c918，原密码登录及三项环境正常。确认66安全闭合后正常retry产生67，18:47执行中，勿重启。


## 18:48标签丢失根因

- 21/67实际失败仅tags：2条已加入/6条确认，trim不匹配；其他字段一致，无submit、现场已关闭。官方setCustomTag在checkCustomTagLoading时直接返回“校验中”，原连填忽略了异步确认。
- 2b6bc83逐条等待标签前缀准确读回及输入清空，删除旧标签等待DOM数量减少；不改变确认内容。旧异步校验复现FAIL（/tmp/chg130-async-tags-before.log），完整35项浏览器105.162秒PASS、19项定向单测PASS（/tmp/chg130-async-tags-browser.log、-unit.log）。新包构建中，真实6标签及投稿仍待验证。


## 18:55–19:00以已保存图片为核验依据

- 2b6bc83包hash4ee01724bd17b73f6c43563b3e56ee129da7b83db1cc62927166825b6e370e48，环境正常，CI45805313308成功。真实68全部字段包括6标签一致，卡在重开编辑器比较显示画布，仍无submit/现场已关闭。
- af196b0保留本轮两图独立验证、成功回执、已保存预览、最终POST精确双URL，去掉额外重开显示像素条件。未应用的隐藏画布不会替换已保存图片；初始主图被空间图覆盖、最终URL交换/无关URL继续拒绝。旧用例先FAIL，3聚焦、19定向及完整36浏览器98.811秒PASS（/tmp/chg130-saved-covers-focused.log、-unit.log、-browser.log）。新包构建中，不能提前计投稿成功。
- 18原尝试无submit且可信未提交/关闭，经正常abandon接口保留历史并释放145。正常AI/cover83/84新建单条25，pending/rev1/未授权无尝试，未重复使用旧坏标题。20 cancelled不满足正常abandon规则，未改SQL或重写取消历史。


## 19:04–19:10 B站实际受理与计划异常处理

- af196b0包首次build因hdiutil资源不可用失败；正常退出/卸载本轮review挂载后，build-retry与launch均exit0。实际sidecar SHA256=7ee9bbbade120084bc2bec4779bf95e6bec2b27e10cb97e3be2d4df31bd59a74，Cloud49afaf3/Desktop31fd8e1；原生登录/环境三项正常。CI45806349265 success，日志991单测PASS。
- 21/69于19:05:54提交、19:05:57真实受理，aid117682405968275，reviewing；19:06:22原稿核验匹配原账号/原稿/标题，仍在平台处理中。没有把受理计成公开，不再重试21。
- 主动原生起飞进入计划3详情，全批确认窗口实际显示10/11两批各目标1/候选1/缺口0，勾选全批范围后确认执行。API核对19:07:02计划running，batch10建26/70、batch11尚未建单；原生页面计划目标2/公开0、首批待处理1，顶部失败率超过10%等待确认、第二批未开始，配置均锁定。
- 26/70实际在标签接受等待超时；无submit、not_submitted/scene_closed=true。页面通用错误仅说明现场关闭，不能作为真实原因。源码7cfe076仅补固定字段诊断（序号、数量、空输入、trim/casefold是否一致），不输出文案或自动改标签；16相关单测PASS、diff check PASS，构建进行中。
- 正常单条25于19:09:50经原start API授权，71执行中；不重用旧坏标题、不修改已受理任务，不声称已完成。

- 7cfe076新增诊断的991全量单测59.503秒PASS（/tmp/chg130-tag-diagnostics-full-unit.log），2b0e228中文未投稿提示38项协调器回归PASS（/tmp/chg130-failure-message-tests.log），两轮新包build均exit0，尚未替换仍在执行71的旧包。
- PR4707605028指出测试写死Apple Silicon FFmpeg路径：已改为shutil.which从PATH解析，5项匿名原媒体/错CID/错媒体/登录限定浏览器证明47.735秒PASS（/tmp/chg130-portable-ffmpeg-browser.log）。未把本机ARM测试冒称实际Intel运行。
- 原生任务列表最初类目空白，完成类目加载后返回列表已全部显示三角洲，与详情一致，未发现实际类目丢失。原生Chrome本轮导航被用户操作打断，不干扰用户当前页面、未据此计B站公开走查；独立IAB公开原稿页仍30秒超时，不计PASS。
- 成片145本地20秒帧实看广告前景与模糊背景，118秒帧实看片尾，不能替代平台端完整播放或主观听音。


## 19:25–19:33 实际匿名播放与原稿补录

- 25/71上传就绪900秒超时，无提交且现场关闭，failed；仍未解决其上传未开始原因。169a934新包正常二次launch、原生登录/环境三项正常，SHA256=2aa8473f294b5c6d8a02567e96ed20eebd67dfd7c3a0e39c801193771d2bd948。
- 26正常retry产生72，真实标签第5个未保留（index4、observed4/expected5、input_empty=true、trim/casefold=false），无提交且现场关闭。新中文失败提示已实际回传。不能自动删掉正常AI标签或修改已执行计划配置。
- 21后台开放浏览但自动核验停止；本次主动Chrome独立无痕窗口实看登录入口、原稿标题/作者/声明、00:17/02:00、游戏与广告PIP；只关闭本轮窗口。公开API HTTP200/code0/state0，aid/owner.mid/title逐项对应原任务，published_at19:06:31。正常resolve实际人工补录21→published/work_id12/rev88，保留69原尝试/占用，不重传。B站存在试看30秒提示，不声称匿名完整看完或主观听音。
- 096a4f1匿名播放手势兼容：旧无自动播放真实浏览器用例FAIL→单项PASS；完整37浏览器112.545秒、991单测46.398秒PASS。尚未部署真实核验，不能认定自动停止原因已消除。

- 标签late-busy用例旧代码FAIL→2定向/16单测/完整38浏览器150.229秒PASS；等待平台已有busy状态结束，标签数量和最终POST仍完整匹配，不删除第5标签。新包构建中，尚未计真实26通过。21补录后batch9真实ended，target2/published1/cancelled1/shortfall1。

- 6f834ea新包部署，实际sidecar SHA256=5eb4887bafb85f104f27237bcf0ff38aa692475e1c0d76099178a1957bef2c7d、原生登录/环境正常。26/73真实复测在途，尚未记PASS。原生作品列表查询显示今日3/总3，作品12 B站原标题、游戏魔王嘟嘟、三角洲、19:06，与原任务21补录关联一致。
- Cloud PR4707851694已修0f1862a；旧移除前平台/影响幸存固定批次两用例FAIL，19项计划工作区/拆批回归PASS，diff check PASS。新前端未部署，待组合包复核；Agent6f最新CI和自动代码审查已成功，无未解决findings。

- 73/74均确认无投稿，标签busy=false；74匹配的标签接口均HTTP200/code0，但还不能证明内部业务接受或当前控件正确读取，未删标签、未改冻结计划、未计成功。74准备阶段已实查46MB下载进度，未误记为死锁。
- bb814a7补内部schema/固定业务标记分类、UI标签是否可见；隐私诊断旧用例FAIL→17单测PASS，完整单测及组合包在途。当前运行6b55005/hashfb2aa147ddb0af182b2338fcd2962834668007a540b581164dbd24b60925d4a8。
- Cloud4707918438已修e7dc60c，旧平台更改3用例/保存前顺序2用例FAIL→24定向PASS；整个发布模块23文件192测试PASS。e7尚未安装包部署，待同bb组合复核。


## 20:04–20:27 慢速文件准备、安全分类及组合包

- bb/e7组合build及正常第二次launch通过，hash9fa04a1c3d3ca4c376e3920b065141d0af6a422d3b2f7800bd169d60853acf4b。原生登录/环境正常；原26正常retry→75，25按原71未提交/关闭证据正常retry后queued。实读26/75 running、25 queued/attempt=None，未同Profile并发。
- 75于20:04:50开始，仅preparing；成片持续下载，20:16约31MB，最终20:19:52被原900秒绝对期限截断。日志claimed/ResourceVerificationError、路径停在prepare下载循环，无ready/submit，尚未调用浏览器。旧版回传uncertain；本机BitBrowser只读/browser/ports两次实际确认Profile关闭。停止已无在途发布的旧Agent后，通过正常resolve核实75→failed/rev30，依据明确仅本次未进入平台阶段，原75结果/历史保留，未SQL改状态或冒称检查了私有后台。
- b304b7e：健康20分钟下载旧用例ERROR、关闭Profile的准备失败旧分类FAIL，打开Profile原保护PASS；修后55定向PASS、995全量46.831秒PASS。文件准备默认3600秒有限绝对截止、普通检查不续期；单次网络30秒、授权/散列校验仍保留。准备失败只在只读核实关闭后回报失败，不关闭不归属窗口。新时限已写工程规格，跨仓契约未变。
- c424233修PR4707967824百度隐藏菜单：旧用例4.934秒ERROR；首次修复4定向中1个测试跨导航window状态断言失败，测试改sessionStorage后4项9.345秒PASS，完整52百度浏览器82.770秒PASS、11单测PASS。
- 9e77ffb上传输入框disabled初始化旧用例4.200秒FAIL→4.662秒PASS，完整39 B站浏览器106.655秒PASS。等待正常控件启用后只选一次文件，File/CID/实际最终POST仍绑定，不声称已证明25旧失败由disabled引起。
- 9e/e7/31新组合build/launch exit0，hash64349a47b97bbfba7d1498200c6316f0f764abd97f7ee47617065179743dd730，原生原账号登录及三项环境正常。75正常核实后retry26→queued/rev32；25优先领取76 running，26无新attempt，同Profile仍互斥。现在在途，不重启、不重复授权，不提前计发布成功。
- 安装版主动未保存计划走查：双平台（三角洲）目标矩阵各1→生成2批→移除百度出现确认→确认后B站一批、目标1/分配1、显示顺序01→返回确认离开，列表仍只有原计划3。没有创建/保存额外计划，不能将此视觉走查冒称实际保存API验收。Cloud e7 CI/自动审查已通过，无未解决findings。

### 20:42 计划中批次暂停的状态投影

- 实际batch10已通过正常入口暂停，26仅queued且无新attempt，计划3却显示waiting_tasks。单条25/76独立在途，未重启或重复授权。
- 新隔离数据库用例覆盖仅排队/已经领取两种情况。修复前排队子用例FAIL（waiting_tasks而预期batch_paused）、在途子用例PASS；最初测试误用ErrConflict，改为既有ErrUnresolved后复跑，失败记录为/tmp/chg130-batch-pause-projection-before-final.log。
- 仅调整Cloud计划投影：暂停且没有在途未决任务时显示batch_paused；在途、待处理、未知仍等待任务，核验仍优先。AdvancePlan未放行暂停批次；不改API契约、目标、任务或调度权限。
- 修复后5项真实隔离DB测试全部PASS（含两个新子用例、计划暂停/恢复/公开收口），5.809秒，/tmp/chg130-batch-pause-projection-after.log。publish四包单测PASS，/tmp/chg130-batch-pause-publish-unit.log；git diff --check通过。只提交两个所属源码文件，保留web/example原有修改。运行后端暂未更新，待76安全结束再部署及原生页面复核。

### 20:42–20:44 正常单条受理与原批次恢复

- 当前9e77ffb包中25/76完成视频及双封面准备。20:42:24绑定本次File到完成视频，20:42:28正常进入一次提交，20:42:31受理aid117682791777077；无更改正常AI标题、简介或四个标签。正常任务读回reviewing/rev13，20:42:49原稿仍处理中；不计公开成功。
- 主动打开安装版batch10，实看已暂停、26排队、批次暂停阻断、恢复/终止按钮和原操作记录。点击“继续发布”，确认页展示原暂停原因与保留原尝试记录，再确认继续。实看执行中/分组执行、26仍同任务、继续操作审计。20:44后正常领取26/77，不重复建单，第二批仍未建任务；当前不重启Cloud/Agent。
- Cloud暂停投影修复commit782e0c3已用SSH推送Cloud59。最初HTTPS push停滞，终止该单独push后SSH成功，不修改Git全局配置。源码回归通过不等同已部署页面验证。

### 20:48–20:49 单条25公开页主动浏览器核查

- 在原生Chrome新建独立无痕窗口，访问原aid117682791777077公开页；实看未登录入口、正常AI标题/简介（实际换行、素材署名）、四个标签、游戏魔王嘟嘟账号、营销声明，页面时间20:43:03，播放器从00:03推进至00:28/02:00，28秒新广告域名画面可见。已关闭本次窗口，原用户页面保留。
- 页面有匿名试看30秒提示，未证明平台全片尾部或主观听音。25仍等待正常自动原稿核验；当前同Profile原任务26/77准备中。没有人工补录25，没有重复上传或修改冻结内容。实际公开浏览事实与产品自动核验结果分开记录。

### 20:51 Cloud审查4708555461：已保存批次的平台编辑

- 审查指出已保存独立批次仍可切平台并清空候选，但Service.EditBatch明令禁止改平台，造成无法保存。新回归中已保存保护/确认期间变为锁定2项FAIL，新建/复制2项原PASS（/tmp/chg130-saved-platform-lock-before.log）。
- BatchResourceSetup新增platformLocked，由PublishingBatchesPage仅edit模式传入；选择控件禁用与事件处理前/确认后均检查同一锁定条件。新建/复制仍可确认切换、清理旧平台资源并保留类目目标；不放宽后端既有不可改平台规则。
- 修后29项相关回归PASS，完整发布模块24文件196测试PASS7.47秒（/tmp/chg130-saved-platform-lock-after.log、-publication.log），diff检查通过。最初一条测试命令工作目录错误未写入测试文件，修正路径后才得到上述真实失败；后续npm第一次在Cloud根目录执行也未运行测试，改web目录后PASS。未把命令错误当产品回归。安装包部署/实际编辑页面核对待在途任务安全结束。

### 20:54 新包与审查回归

- Cloud平台编辑修复d07fe0d已SSH推送，三条Cloud审查4707851694/4707918438/4708555461均在核对相应用例通过后正常resolve，GraphQL返回isResolved=true。
- python3 scripts/dev/local_env.py build-dmg exit0（/tmp/chg130-platform-lock-build.log）。新包frontend0.1.0+d07fe0d.dirty、Desktop31fd8e1，最终Sidecar SHA2565393b46fef97144f7e5f9e38e397495afd9e742d280473604ed69ddb50e95ab8，约70MB。dirty为保留的web/example原有修改；只构建，尚未停止旧包/切换运行环境。
- go test ./internal/modules/... exit0（/tmp/chg130-latest-cloud-modules.log）。现有995 Agent单测与39 B站/52百度浏览器回归仍对应9e77ffb，未新增Agent源码。

### 20:58–21:03 原26第五标签的真实拒绝及可理解错误

- 26/77完整下载后正常进入同原Profile的发布准备。第5标签的匹配校验HTTP200/外层code0，但内部data.code=-1、schema含content；UI输入已清空且第5标签不在可见标签中。20:58:54等待超时，本次无submit、not_submitted=true、scene_closed=true，26failed/rev36；Plan3正常进入waiting_continue并提供confirm-next。不能把内部拒绝称为程序误拦，也不擅删冻结标签或继续重复相同失败。下一批11仍未建任务，其正常AI配置为四标签。
- 修清楚、及时地报告平台拒绝：只对匹配本次标签、内部明确非零code且具content校验结构记录拒绝；在等待本标签时抛出结构化PublicationTagRejected（仅安全标签序号），Runner从该序号生成固定中文，不保存上游content/异常原文。不改冻结标签或最终POST核对，不在回调里发起发布。
- 新隔离浏览器旧用例FAIL：期待第1个标签拒绝，实得通用表单超时（/tmp/chg130-rejected-tag-before.log）。修后单项浏览器与41项Job共42测试PASS3.720秒；17发布器单测PASS0.496秒（/tmp/chg130-rejected-tag-after.log、-unit.log）；新增Job用例把异常args换成私有原文，回传仍仅固定序号说明，未投稿。diff检查通过。
- 单条25原自动核验20:59:41停止，产品实跑日志selected_sources=0/media_responses95/bound_sources0，Chrome无痕已实看可播放。正在用全新隔离匿名浏览器调用产品原_anonymous_proof定位公开页面内嵌播放数据，绝不读BitBrowser私有页面或人工伪造自动成功。

### 21:04–21:10 原稿公开核验遗漏内嵌播放来源

- 25的正常Runner原稿核验已匹配后台开放浏览，但匿名证据selected_sources0而停止。主动Chrome无痕可播放；进一步在全新隔离、无Cookie浏览器调用原产品_anonymous_proof，同一原稿仍返回False（/tmp/chg130-live-public-proof-before.log）。只观察官方公开页面，不读取或绕过BitBrowser私有页面。匿名页面__playinfo__包含code0/data.dash；原页面videoData精确aid/CID，实际video ready4/width640/duration120/blob，播放器已加载媒体而未另发playurl请求（/tmp/chg130-live-public-bootstrap.log）。
- 新同场景隔离浏览器用例旧实现FAIL22.287秒（/tmp/chg130-bootstrap-proof-before.log）。补同页内嵌来源：原aid/BV/UID/标题/CID/pubdate及播放时长全部匹配才提取实际选定媒体地址，仍须与实际媒体请求/重定向及唯一已解码视频绑定，不以元数据或HTTP200代替媒体。跨仓契约未变，工程正式依据已同步。
- 修后三项PASS44.677秒，包含无playurl的正常Blob媒体、错误页面CID拒绝、其他已加载媒体拒绝（/tmp/chg130-bootstrap-proof-after.log）。同一真实公开25在全新匿名浏览器调用产品proof返回True，实际video ready4/width640/duration120/time0.485/paused=false（/tmp/chg130-live-public-proof-after.log）。这是公开能力真实回归，尚不等同25的正式Cloud自动回写；没有重新上传或人工修改25状态。
- 全996单测PASS49.074秒、完整43 B站浏览器PASS150.638秒（/tmp/chg130-bootstrap-full-unit.log、-full-browser.log），diff检查通过。标签拒绝修复4ad42fc已推送。旧安装版已用原生菜单快捷键退出，并实际确认isRunning=false；26failed且25自动检查已停，无在途任务。下一步重新构建/重启整套环境，原生界面验证再推进计划下一批。

### 21:13–21:17 新环境走查与配置纠正

- 首轮all --force-restart基础门禁/登录/挂载全部exit0（/tmp/chg130-bootstrap-environment-all.log），原生operator01用原凭据登录，三项环境正常。启动最初短暂提示Agent未运行，随后自动恢复；此启动提示问题仍需处理，不能声称无异常。Workspace220单测PASS29.468秒，M0配置PASS（/tmp/chg130-latest-workspace-unit.log、-m0-config.log）。
- 原生Plan3列表/详情实看10%超限、首批26失败/第二批未开始、两批已锁定、首批快捷动作及目标2/公开0/缺口2。点击确认下一批，完整中文填写保留原失败与缺口的原因。原输入键入工具只输入数字，已在提交前用粘贴纠正并核实63字符完整原因。
- confirm-next返回409，界面保留原请求，点击一次“核对原计划请求”仍409；读取实际计划仍current10/rev8，没有第二批任务。正常execution-preview揭示原资源execution_input_unavailable；实际platform-rules B站enabled=false，确定为本次重建遗漏私有测试配置环境变量（原Go进程一直使用/tmp/chg130-cloud-config）。没有改目标、换键或绕过预览。
- 已向用户明确说明该重建失误。原生退出App、实证isRunning=false、保留原待核对journal，使用WT_MEDIA_CLOUD_CONFIG_PATH=/tmp/chg130-cloud-config重新执行all --force-restart（/tmp/chg130-bootstrap-environment-configured-all.log）。私有app.toml已只读断言B站enabled=true；不更改正式默认开关、不输出私有配置。重新all在途，尚未计环境/第二批通过。

### 21:21–21:22 正确配置环境与原请求恢复成功

- 带WT_MEDIA_CLOUD_CONFIG_PATH的全新all exit0（/tmp/chg130-bootstrap-environment-configured-all.log），全部基础门禁、admin登录、私有挂载版本核对通过；正常operator01原凭据登录，原生环境三项正常。本轮B站enabled=true，11执行预览can_start=true/no issues。当前Go/前端Cloud d07fe0d、Agent6c7023c、Desktop31fd8e1；实际挂载Sidecar SHA256=f7644145e8a93c116be651ce2de090d8f17cb598ae2f16fc34cb65daab5333ad。
- 原生计划详情恢复保留的“核对原计划请求”，点击后原请求成功收敛，未新建请求键。实看当前位置批次11、1/2批、第二批执行中、首批失败保留，操作审计记10→11人工确认及完整原原因。正常API读回Plan3rev9/current11，batch11rev6/group1，仅新建任务27/attempt78/running，created1/target1/缺口0；第一批26不重试、不更改冻结文案或目标。
- 正在下载27/78，勿重启或重复授权。需要证明本次完整自动公开及计划最终目标差额读回后再收口；单条25仍待正式人工核实处理，不能以独立匿名proofPASS冒称已回写。

### 21:24–21:30 安装版批次配置边界走查

- 原生批次列表对已结束12点击复制，进入新建。改名“三角洲·配置边界走查”，切B站出现明确清理资源确认；确认后目标2保持、账号/成片/候选清为0。确认资源明示缺口2、保存配置不建任务/占用、此次新建续编不退第一步。第二步仅内容/保存草稿/下一步，第三步可返回内容配置，保存批次得到13。
- 13详情实看未开始/待完善、目标2/候选0/缺口2/正式任务0、明确空态而非空表头。点继续配置：平台B站disabled，仍可将目标2改1；确认资源→内容→结果保存修改成功，详情目标1/候选0/正式任务0，两条审计。
- 点空候选“开始发布”，仅显示“批次已保存，尚无发布候选。请完善配置后开始。”，只有返回/刷新，无最终发布按钮。返回后通过正常终止入口填写原因并确认，13已取消、任务0、空态说明不会生成任务；API复核revision3/candidate0/config.incomplete，完整任务列表中batch13关联0条。未发布额外测试文案或取得占用。
- 补修真实走查中检查未结束却显示旧失败的问题：WorkEnvPill只在首次结果未到/手动检查中显示中性“正在检查工作环境”，抑制过期阻断/错误；检查结束正常/失败照实展示，aggregateWorkEnv就绪条件及重试/轮询不变。旧初始SSR/状态回归3失败，修后30相关测试PASS2.13秒（/tmp/chg130-environment-checking-before.log、-after.log）；完整Web回归在途，新包尚未部署。27/78仍准备中，不重启。

### 21:33 检查中提示回归与25正常补录

- WorkEnvPill检查中展示修复：完整Web172文件1273测试PASS20.25秒（/tmp/chg130-environment-checking-full-web.log），30定向及diff检查通过。仅显示中性检查中，不改变实际就绪判定或调度；新包待构建/部署，不能把源码回归称已安装走查通过。
- 原生发布任务25“补录结果”进入原attempt76表单，实际回执ID固定117682791777077；核实结论已公开、原链接/作品ID、实际北京时间20:43:03、完整真实依据及三项已核实条件已逐项检查。正常保存后列表25已发布，补录按钮变查看作品/复制/详情，提示原尝试与占用保留。API读回published/work13/rev15/verification_required=false/published_at2026-11-26T20:43:03+08:00。
- 明确这是工程师真实Chrome匿名走查、官方元数据和修复后产品匿名proof共同支持的人工补录，不冒称25正式自动回写；不重投25。原26失败与27在途不受影响；27/78仍preparing，21:33下载约27MB。

### 21:35 待核实公开结果的页面提示一致性

- 实际安装版任务25（补录前）、22（仍待核实）verification_required=true，但列表仅显示平台审核中与补录入口，缺少“核验已停止，需要人工处理”的独立提示。保留PRD规定的reviewing业务状态和补录动作，在任务列表、任务详情及批次正式任务表按既有verification_required标记补充“公开结果需人工核实”。不修改状态、统计定义或契约，不把普通审核任务标为人工待办。
- 相关发布模块24文件196测试PASS7.26秒（/tmp/chg130-verification-label-publication.log），diff检查通过。此为小型展示补充，实际新包页面待在途27/78安全结束后复核；不声称已部署。当前27视频约33MB且仍preparing。检查中提示9a9693b已推送，其完整1273前端测试证据不与本次新标签回归混算。


## 21:44 公开片尾与资源顺序缺陷

- 主动Chrome无痕打开百度24原公开视频7277548266066867187，正常游戏播放至01:30，原生进度跳转01:54后实看动漫片尾继续到01:58/02:00，随后循环至00:03。片尾实际渲染与播放PASS；不声称主观听音。只关闭本次无痕窗口，用户原窗口保留。
- 27/78于21:41:53结束，PUBLICATION_NOT_SUBMITTED，submit_started_at=null、not_submitted=true、scene_closed=true。本机video.mp4实际53931212字节，SHA256=6fae803487d981c8bf8834995135101780f5508f1f45b01531ed7fb34551830a，与冻结快照完全一致；无封面成品。配置只读核实presign_ttl=15m，产品代码先视频后两封面，视频约19分钟后才首次请求封面，已超过地址有效期。没有平台提交，不是B站发布拦截。
- 新增模拟15分钟地址有效期、视频传输20分钟的回归：旧实现16项中1ERROR（封面请求过期），/tmp/chg130-cover-expiry-before.log。修复为三资源按冻结体积升序，完整校验后才开浏览器，准备总截止、单次网络等待、授权检查及签名有效期不变。19项准备测试PASS0.432秒，/tmp/chg130-cover-expiry-after.log；完整回归继续。
- Cloud070d3ae前端提示包后台build-dmg成功，/tmp/chg130-status-hints-build.log；sidecarSHA256=c1772e9c0c0a856093f11e550cd0096149dc63395ddc5c1f571fe53d4668912d。该包未部署，后续将含资源顺序修复重新构建，不以旧包代替最终验收。

58f8102已推送，完整Agent997单测PASS46.252秒（/tmp/chg130-cover-expiry-full-unit.log），diff检查通过。未扩大签名期限或复用未经校验文件；当前按正确B站测试配置完整all强制重建。


## 21:51 新组合实际启动与原任务重试

- 正确配置命令WT_MEDIA_CLOUD_CONFIG_PATH=/tmp/chg130-cloud-config python3 scripts/dev/local_env.py all --force-restart，exit0；/tmp/chg130-cover-expiry-environment-all.log。Cloud/Agent/Worker/Compose Scheduler/BitBrowser/前端/包资产/CORS/登录/挂载全部门禁PASS。包前端070d3ae.dirty（仅既有原型他人改动）、Agent58f8102、Desktop31fd8e1，sidecarSHA256=6bf6df325d0705f7e1d8ee0dd0d8de83d82e1b45f920045427cf2686ca64947a。
- 工程师原生登录operator01原凭据，正常替换旧桌面会话；首次环境探测曾显示本机未启动，点击重新检查后确认本机已连接/比特指定账号/凭证已配置。该次请求很快完成，未直接捕捉中性检查中瞬间，不冒称已肉眼验证该过渡。
- 任务22列表及详情均实看平台审核中/公开结果需人工核实，详情保留已停止核验说明与原回执；不补录未经证明的结果。26只有详情、无重试，25已发布及查看作品，动作匹配事实。
- 27详情核对原标题/简介/四标签/声明/双封面及78失败历史；从列表确认正常重试，21:51:54领取attempt79，未改内容或创建新任务。21:53只读文件实证cover936766、space-cover1520192均先完整落盘，随后video.mp4.part130521，stage preparing，submit_started_at=null。证明新顺序实际生效；仍需等待完整提交及原稿自动核验。


## 21:57 B站单条公开视频片尾与CI

主动Chrome新无痕窗口打开25原aid117682791777077，实看正常标题、UID3706971620379308、20:43:03、营销声明及简介四标签；视频正常播放，00:33实看新广告兑换画面。普通进度条跳01:54，最终截图01:55/02:00为动漫片尾正常解码；先一次到02:00并自动连播推荐视频，未把推荐当原稿，重新打开原aid复核片尾。只关闭本次窗口、保留用户原页面。片尾渲染PASS，不冒称主观听音或Cloud自动回写。

Cloud070d3ae CI run45830769360已success（13:50:49Z），包含Cloud/Web、原型交互、迁移及双前端构建；Agent58f8102 CI跟进中。27/79仍preparing、视频.part7601625，两个封面完整、submit_started_at=null，不重启/重复授权。


## 22:06 作品回链及已推进批次状态修复

- 新安装版作品列表实看今日已发布4，B站12/13与百度10/11；作品13详情原aid、UID、实际公开20:43与首次核实21:33分开，来源task25/attempt76/output145；点击任务25正确返回原发布详情。未把人工核实计为原自动检查成功。
- 新安装版计划3→去当前批次处理→batch11正常显示任务27/准备资源，第2组，返回保留from_plan/scroll；当前只1执行任务。发现首批10已handed_off仍显示待处理/去处理，当前等待执行写当前有待处理任务，容易诱导无效重复操作。
- a009dbb仅修显示：已推进且无真实未决显示已推进、明确历史失败不算待办；保留失败/缺口和历史异常，uncertain/awaiting_human/verification_required仍有处理入口，终态优先，不更改后端推进和10%规则。原回归旧1FAIL→24文件197PASS7.38秒、完整172文件1274PASS21.68秒，/tmp/chg130-handoff-presentation-before.log、-after.log、/tmp/chg130-handoff-full-web.log。
- 主动Chrome新独立无痕Cloud网页登录：计划3等待当前批次完成，首批已推进/0比1/当前待办无/仅详情，第二批执行中/0比1/原暂停终止接管入口；首批详情已推进至后续批次、失败1/待办0/差额1、历史异常结果和原task26均真实保留，PASS。关闭本次窗口，用户页面保留。
- 追加81e4fa4隐藏已交接批次旧最早下一组时间，避免暗示可继续派发；197发布回归PASS6.82秒，/tmp/chg130-handoff-final-publication.log。新包正在后台构建，不停止在途79；必须79安全结束再换包。
- Agent58f8102 CI run45832653307 PASS；Desktop31fd8e1与Workspace34fd9d8 CI均PASS，Cloud81最新CI跟进。


## 22:12 原尝试79资源修复成功、真实平台标签拒绝

三份资源实际文件分别与79冻结size/SHA完全匹配，stage ready，下载顺序修复真实通过。22:12:57第2标签三角洲行动手游请求匹配，第一路data.code0/msg，第二路data.code=-1/content；Runner及时报告第2标签未接受，22:12:59finished/failed/revision11，submit_started_at=null，not_submitted/scene_closed均true，未产生稿件或作品。日志仅输出固定序号、字段形状和非敏感代码，未输出原平台文本。

复核既有官方公开投稿静态源码/tmp/chg130-bilibili-official-videoup.js：tx(tag)为Promise.all(checkCustomTag,checkTopicName)，后者/x/vupre/web/topic/tag/check在data.code非0时Promise.reject(Error(data.content))，界面setCustomTag只在then后插入并清空输入。这次确为平台校验拒绝，不能删冻结标签、忽略校验或盲重试假装成功。原两批计划真实公开0/2，等待正常失败结束。完整自动公开验收仍未通过。


## 22:22 安装版失败结束与下一轮正常内容准备

正确B站配置完整all再次exit0（/tmp/chg130-handoff-final-environment-all.log），最新前端81e4fa4挂载，原运营登录后三项工作环境正常。单独launch后登录前verify因无Agent失败；登录后verify虽确认Sidecar健康，但脚本没有该Sidecar key，按既有ownership guard拒绝BitBrowser检查；两次单独verify不标PASS，不把命令不适用当作产品故障。完整all基础门禁及安装版原生三项核实为实际证据。

安装版原计划3结束弹窗明确按真实公开结果结束、保留目标和缺口，输入79字真实原因并逐字核对后确认。读回status ended/end_reason unmet，目标2/公开0/缺口2、processed2/2，两批均ended，只有详情，页脚只有返回；原21:22人工推进审计与结束记录保留。失败结束路径PASS，不计正常公开路径通过。

22:22正常POST /compose-tasks source_output_id148/149、remake_confirmed=true，幂等键独立创建batch76/77、task752/753，使用尚未投稿的素材196/199。原策略1016快照/新广告SHA/120秒/6秒尾部不变，新的随机种子，原失败占用与历史不修改。不复制已公开成片反复投递。新任务运行中；成功后按正常AI生成与审阅采用流程再准备新两批计划。为避免黑色首帧封面，已从原未投稿视频60秒提取并实看游戏内容，后续可经正常图片库上传作为同素材封面背景；尚未上传。


## 22:47 持续传输被5分钟资源时限截断的修复

- 新合成752已成功为output151；753尝试345源视频准备713898ms成功，fetch_guide恰300109ms后storage_error并自动重试，第二次重新下载源素材。策略只读分类确认广告为公开HTTPS直链、无查询、非file-resource/s3引用；现有DownloadGuide的固定5分钟Client.Timeout命中该真实路径，不是成片校验或平台发布错误。
- 抽出原HTTP Client配置但仍保持5分钟，加入Go1.25+ testing/synctest虚拟时钟回归：8分钟持续字节传输旧实现FAIL（Client.Timeout while reading body），/tmp/chg130-guide-transfer-before.log，0.682秒，无真实8分钟等待或外部请求。
- 4922330：单公开资源最大1小时，原任务Context仍可提前取消/截止；在原固定公网连接上每次Read刷新30秒停滞期限，保留10秒连接/握手、30秒响应头、DNS固定/逐跳校验/无代理和500MiB上限。测试持续8分钟完成、父任务90秒取消删除partial、每20秒有数据跨40秒仍通过、30秒停滞退出，及既有非公网/超限拒绝6项PASS0.543秒，/tmp/chg130-guide-transfer-after.log。
- production/compose/executor/model/repository/service、jobs、storage相关包fresh回归PASS（/tmp/chg130-guide-transfer-regression.log）；完整业务模块Go回归PASS（/tmp/chg130-guide-full-modules.log）。无Schema/Contract变化，不改Worker总截止或发布授权。
- 正常POST /compose-tasks/753/cancel，cancel_requested=true后实际cancelled，保留尝试345失败和346取消；752已success，无在途发布/合成后才强制正确配置all重建492（/tmp/chg130-guide-fixed-environment-all.log，执行中）。部署后再正常retry753，不修改输入和种子。
- 已经正常图片库上传原未投稿视频游戏帧：素材196→file100/asset4，199→file101/asset5，可作新成片对应封面背景。前10秒FFmpeg blackdetect未发现持续>=0.5秒黑屏；不以黑色缩略图推断整片黑屏。


## 23:14 新两批计划正常投稿与自动推进

- 4922330正确配置完整all exit0（/tmp/chg130-guide-fixed-environment-all.log），前端4922330.dirty仅原型他人改动，Agent58f8102、Desktop31fd8e1，实际sidecar SHA256=441248e9ad2f48a7c24c6fb19479cb3d8f5eec5dbd340ed81f50deb0248b70b1。原运营安装版登录，22:52及23:03三项环境正常。Cloud492 CI run45842595801 PASS14分钟。
- 正常admin重试753后成功output152，原失败/取消尝试保留；752成功151。两片正常时间线断言120秒、无intro、26.933秒广告PIP、6秒尾部、广告SHA匹配、源从插入点续播。真实AI结果正常审阅采用：151标题“盘点三角洲超绝跳拉 换做是你能破局吗”，152标题“感觉每次打三角洲像是在头上装了块吸铁石”，简介含原作者归属；仅常规三角洲行动/射击游戏两标签，不删原失败冻结内容。正常图片库实际游戏帧渲染双比例封面，151用同素材70秒asset6改善背景裁切，152用60秒asset5。
- Plan4目标2，batch14/15各目标1/候选1/缺口0/保存正式任务0。原生实看14只读配置、零任务、继续配置资源确认/第二步不回第一步边界；未保存多余编辑。23:11逐批确认后正常一次开始，task28/80与output151绑定；短暂核对原计划请求为正常请求处理中，返回running，没有重复点击或重复任务。
- 23:14:49原尝试80完成，受理117683378980067，reviewing、无错误，原生14显示正式1/审核1/失败0。23:14:53系统自动handed_off14、启动15，仅建task29/81绑定152，Plan4 current15/processed1/running。正常两批10%自动推进PASS；公开仍0/目标2，不能称自动公开或计划完成，继续等待原稿检查。


## 2026-11-27 需求调整及标题检索回归

- 用户确认后续广告切换文件95“三角洲微光.mp4”，SHA256=9c24396e88af86a6d14c1cb585b5d9273cf0831ce9a1f135b6f6fb24d25febee，230741877字节。本人文件列表精确核对ID/归属/未删除，ffprobe公开文件实际27.033333秒、7680×4320、有音轨。正常admin策略接口更新1016顶层与每个输出ad_video_url并读回一致，策略名“三角洲·广告画中画＋片尾·微光广告”；旧任务与成片不回写。operator无编辑权限403符合既有角色规则。
- 用户明确B站普通即“内容无需标注”，新建固定并只读展示，历史已有其他声明保留；自制权利独立、不自动勾选。已回写Milestone及本CHG设计；两平台生成加入游戏语境、各自标题风格和不编造/去引流约束。
- Cloud59新审查4709534276准确指出两处查询只检索description。隔离MySQL测试真实复现B站标题不在简介时列表/汇总/批次均查不到，/tmp/chg130-title-search-before.log（首轮测试配置路径错误已纠正，未计为业务复现）。最小修复只对B站增加title分支，百度仍description，原权限/筛选和通配语义保留。7个检索场景及owner/category隔离PASS3.13秒，/tmp/chg130-title-search-after.log。
- 生成与新默认旧回归明确FAIL（/tmp/chg130-game-style-before.log），修复后publish service完整PASS0.657秒（/tmp/chg130-game-style-after.log）；25文件198发布Vue PASS6.36秒（/tmp/chg130-ordinary-publication-web.log），含实际SSR声明只读、历史营销值不覆盖、新建普通默认、重新分配仅新行初始化。真实DeepSeek和新组合尚待部署后核实，不能提前声称质量验收通过。
- Plan4只读跟进已公开2/2、缺口0、ready_to_finish，28/80及29/81原自动核验，无人工补录；尚未执行正常结束动作，不称计划已结束。


### 真实生成发现旧标签污染并继续修复

首轮真实DeepSeek两平台建议仍沿用互动问句，B站还继承“双子星”，/tmp/chg130-platform-game-ai-real.log；不计内容质量PASS，未写入已投稿记录。新增素材正文与尾部标签隔离回归旧FAIL，移除附加源平台hashtags后再送模型，保留真实标题正文；强化重新组织、去评论/点赞括号动员和不沿用互动问句。正常接口只生成建议，不创建或发布任务。

同时发现复制已发布任务/结束批次会把旧营销声明带入新建；用户固定普通应适用于副本。共享copyCandidateContent仅在副本置普通并清旧转载来源，原声明/原来源/标签深拷贝不变，旧回归FAIL后修复；publish四包重新PASS，/tmp/chg130-ordinary-copy-after.log。编辑旧空声明通过正常patch补齐，disabled不写回，2项真实SSR PASS1.25秒，/tmp/chg130-ordinary-draft-statement.log。

首版ec79164完整all exit0，/tmp/chg130-weiguang-ordinary-environment-all.log；含副本/输入清理的最终组合再次完整重建中，/tmp/chg130-weiguang-final-environment-all.log，完成后重做真实生成。


### 最终风格真实生成读回

运行bb9b9e6后使用同一真实素材151、空初稿、正常生成接口，B站建议“三角洲跳拉操作盘点：这些身法值得反复看”，简介“整理《三角洲》里几种跳拉身法片段，看看不同场景下的操作选择。”，标签三角洲/射击游戏/游戏操作/身法技巧，封面“三角洲跳拉名场面”；不再继承双子星/赛季/抖音推广或原互动问句。百度首请求返回item_error，未采用不完整内容，未自动重放；工程师明确28字标题/8字话题预算后正常重新生成得到“三角洲跳拉操作盘点与实战要点”，话题三角洲，封面“三角洲跳拉操作盘点”。两平台真实建议均经核对，仅作为建议保存私有证据，未更改原151已公开任务。日志/tmp/chg130-platform-game-ai-final.log、/tmp/chg130-baidu-game-ai-final.log；一次item_error如实保留，不称零错误率。

最终完整Web173文件1276项PASS18.83秒（/tmp/chg130-ordinary-final-web.log）；publish四包完整PASS（/tmp/chg130-ordinary-copy-after.log），隔离数据库检索PASS及文档/Delivery/master/M0检查均PASS。


最终正确配置完整all已exit0（/tmp/chg130-weiguang-final-environment-all.log），Cloud bb9b9e6、Agent58f8102、Desktop31fd8e1，挂载前端0.1.0+bb9b9e6.dirty仅原型非本人修改；sidecar SHA256=cc65941607c9f6c77094bd0323246780906e9bc218628d47e93a8d7b0c528d94。基础门禁/双端构建/DMG检查/正常登录smoke/挂载全部通过。规则实际读回2026.11.27.1、新建defaults.statement=内容无需标注。安装版本轮现场声明控件尚待核对；不称新广告已经合成为新成片或完成真实投稿。


00:50最终安装版operator01原凭据正常登录并替换旧会话，工作环境实际显示本机已连接/比特已登录指定账号/执行凭证已配置。主动任务列表输入B站28完整独立标题正确查得原28与26两条，标题检索真实PASS。快速发布选择B站/三角洲/本人18，仅选择现有未在B站占用的150查看输入，不创建或提交；创作声明实际只读“内容无需标注”、普通固定说明、自制权利未勾选。没有保存此次走查草稿或创建正式任务，不把旧150当95广告验收。


00:51正常创建batch78/task754，material200采用当前策略1016，实际下载广告230741877字节/SHA256=9c24396e88af86a6d14c1cb585b5d9273cf0831ce9a1f135b6f6fb24d25febee，与95精确一致，不用旧成片快照。原Plan4按当前revision/逐格shortfall0，经正常finish接口达成结束，读回ended/achieved/2比2/缺口0/仅复制；28/29为自动原稿核验，不是人工补录。


### 新广告153实际合成及普通发布开始

754首次成功output153，1280×720/113033ms/66086609字节；正常视频接口下载文件SHA256=03f9ff5713c8193a280e1d0414e25fa001c13f7f2def03e9b5aaa55c5b08b512与成片事实完全相同。源素材80.6秒＋广告27.033秒＋尾部6秒减三处0.2秒交叠为113.033秒，120为最大时长，不强补时长。execution_timeline四段无intro，ad_start12.03869，source_after_ad从原source_insert12.23869续播，尾部6秒；资源快照广告SHA与95精确一致。实际20秒为微光广告前景/模糊游戏背景，65秒为恢复游戏正片，110秒为正常动漫片尾，均主动打开本地实际帧核对。首次脚本按旧120秒取117秒超过新片实际长度，后按实际时长改110秒，未把抽帧边界当成品故障；不冒称主观听音。

153正常真实AI建议“三角洲行动高燃操作：一穿三兜底名场面合集”，简介/常规游戏标签/封面“一穿三兜底操作”经核对，与素材一穿三主题对应，不使用广告名或研发术语。实际65秒同成片游戏帧正常上传asset7，模板5/6正常渲染4:3及16:9 file113/114，实际两图字形/边界/画面均实看通过。正常创建30并确认执行attempt82，冻结output153、普通声明内容无需标注，自制false；不修改旧150或25内容，无重复创建。当前正常准备/填表，尚未宣称受理或公开。

### PR4711312816：计划换平台残留旧字段

旧实现只清确认，B站→百度残留title/bilibili/space-cover且编辑器无法移除。隔离DB两方向真实FAIL、同平台目标调整对照PASS（/tmp/chg130-plan-platform-reset-before.log）。55ca11c在同结构事务重置换平台批次的完整资源配置/候选数/封面读模型/新目标缺口；目标调整仍保留输入并清确认。已固定校验沿用原规则。新增明确保存后清资源的确认，取消不改原配置。3场景加原骨架约束隔离DB PASS2.03秒，10平台Vue PASS2.58秒，200发布Vue PASS8.37秒，publish四包PASS；完整Web及仅build-dmg后台进行中，不重启在途30。


00:58:53任务30/82获得一次提交许可，00:59原受理117683798410574，reviewing/首次检查“原稿件仍在平台处理中”/verification_required=false，无失败。冻结声明内容无需标注、权利false，沿既有Publisher声明选中/表单读回/最终提交体校验，不切回营销。当前等待原自动公开，禁止重启或重复投稿。后台55ca11c只build-dmg不部署。

完整Web并发后台打包时1276项PASS、1项localSettingsWiring导出检查超过5秒，/tmp/chg130-plan-reset-full-web.log；不是断言错误。保留原失败、不放宽测试超时，使用maxWorkers=2重新完整运行，/tmp/chg130-plan-reset-full-web-confirmed.log。


限制2个Vitest worker完整复验173文件1277项PASS39.93秒（/tmp/chg130-plan-reset-full-web-confirmed.log），原超时项正常通过，未修改测试断言/超时配置。后台构建与测试资源争用如实记录，非零失败假称全绿。


广告音轨客观比对：从文件95与成片153广告中段分别解码8kHz单声道2秒PCM，在±240样本对齐搜索，最佳相关0.9540183/偏移-1样本，匹配新广告音轨；/tmp/chg130-weiguang-ad-audio.log。仅客观验证，不称已完成主观听音。


01:04:38原自动检查将30/82正式回写published，原aid117683798410574，实际公开00:59:45，last_check_message=原稿件已公开且可匿名播放，verification_required=false。新广告95→策略1016→合成754/153→真实AI/双封面→普通声明一次投稿→原稿自动公开通过，未人工补录、未二次投稿。完整原monitor见/tmp/chg130-weiguang-publication-monitor.log。无在途发布/合成后才正确配置完整all部署55ca11c，日志/tmp/chg130-weiguang-delivery-environment-all.log，执行中。


55ca11c真实正常接口E2E：新建未启动Plan5/批次16、17，先给16保存B站150候选及完整B站字段，再正常结构编辑为两批百度并逐格守恒2条。读回16账号/成片/候选全部清空、candidate_count0、封面读模型空；再通过百度configuration正常保存成功，正式任务0。仅本配置核查完成后正常cancel计划5，读回ended，未启动发布。保留核查证据，不把它计入发布成功。私有收据plan-platform-reset-e2e.json。


最终55正确配置完整all exit0（/tmp/chg130-weiguang-delivery-environment-all.log），挂载前端0.1.0+55ca11c.dirty仅原型非本人修改；Agent58f8102/Desktop31fd8e1，sidecarSHA256=5e1340e6747d91e1646f4a0729d1b8d1e05b9fe6cda5eeb81d96b89461308b49。01:10安装版原运营登录后三项环境正常。任务列表30已发布、详情普通声明/准确标题/简介/标签/原UID/实际时间，作品16原aid和来源30/82/153精确一致，点击来源正确回任务30。计划列表原4显示目标达成2/2、5仅核查正常终止、3未达成历史保留。没有残留旧150未保存走查输入。

Cloud55 CI run45863579211 PASS12分15秒，最新代码已通过远程完整验证。主观听音/私有后台及最终main组合依旧未全部满足，不将CHG标DONE。


### 新作品主动公开页走查

IAB直接打开本次原aid超30秒、Chrome连接器不可用；改从安装版work16正常公开链接打开默认Chrome，native CUA成功读取精确av117683798410574（BV1pk1EzxEyT）。实际标题、UID3706971620379308/游戏魔王嘟嘟、00:59:45、简介、五个普通游戏标签均与原task30一致，未显示旧营销声明。页面实际正在播，主动暂停后截图01:04/01:54为正常游戏正片；本轮是现有登录浏览器的主动走查，不称匿名走查，匿名能力由原自动检查实证。

进度条跳广告段时CUA返回windowNotFoundAtPosition；重新读取实际截图仍停01:04。后续窗口Raise/播放器控制调用返回input_required未完成，下一次读取等待289秒后kernel重置/publicChrome变量丢失。没有假称广告/片尾已在公开页跳转通过；二者已有新153本地20/110秒实际画面和音轨客观证据。未读取其他私有标签页或绕过既有拒绝，保留本次公开页供review；工程师私有后台完整走查及主观听音仍未证明。


## 2026-11-27 简介可空与取消额外素材来源

用户明确没有有效补充就先不写简介，尤其不需要“素材来源：xx”。核实运行时本来没有自动拼接作者，旧30等署名来自工程师验收准备时的额外操作，不是产品必填；本轮停止该做法并移除本地准备脚本追加步骤，旧冻结/投稿记录不改写。新增正式生成提示：输入只有标题或没有有效补充时description返回空字符串，不重复标题、不凑泛泛介绍、不写来源/作者。百度description仍是必填发布标题。

旧后端将空B站简介拒为model field invalid，旧单条前端拒为空建议，批量公共覆盖跳过空串；新增回归真实FAIL（/tmp/chg130-empty-intro-before.log、/tmp/chg130-empty-intro-web-before.log）。进一步发现批量AI审阅也拒空，修复测试上下文后真实复现错误，/tmp/chg130-empty-intro-batch-before.log。ef52314分别修复可选字段校验、单条显式采用、批量覆盖及批量AI审阅，不默认清掉人工内容；空建议显示不填写简介，输入框提示可留空。203发布Vue PASS7.54秒，含批量实际prepare/review/apply路径与百度空标题拒绝；publish四包PASS，/tmp/chg130-empty-intro-all-publication.log、/tmp/chg130-empty-intro-go-after.log。

正确配置完整all正在重建ef52314，/tmp/chg130-empty-intro-environment-all.log；完整Web限制2worker验证中，/tmp/chg130-empty-intro-full-web.log。真实AI和运行组合核实待完成，不提前称PASS。


完整Web174文件1280项PASS37.80秒，/tmp/chg130-empty-intro-full-web.log。首轮真实生成title-only返回description空串通过，但old-filler仍同义改写旧简介，因此不计该场景通过，/tmp/chg130-empty-intro-real-ai.log。继续明确旧简介不是新素材证据、默认留空，仅本次要求提供具体新增信息才写；重新publish Service测试PASS，/tmp/chg130-empty-intro-final-go.log。新最终组合及两个真实场景待重新验证。


8214c5c真实正常生成接口复验，两场景均无额外文案要求：仅素材标题→description空串；传入旧公开简介/署名作为待评审草稿→description空串。两条完整item_result字段修订均匹配，原30内容读回完全未变化，未创建/重复投稿。/tmp/chg130-empty-intro-final-real-ai.log，私有收据empty-intro-real-ai.json。服务最终回归PASS0.566秒，前端未再变化，完整174文件1280项PASS仍适用。

首轮ef完整all因执行中提交821源码，最终Freshness门禁检测Compose Scheduler构建早于最新源码而exit1，未宣称环境通过；冻结821后从头正确配置完整all再次重建，/tmp/chg130-empty-intro-final-environment-all.log，待最终结果。


最终8214c5c正确配置完整all exit0，/tmp/chg130-empty-intro-final-environment-all.log，挂载前端0.1.0+8214c5c.dirty仅非本人原型修改，Agent58f8102/Desktop31fd8e1。全部基础门禁、双端构建、DMG验证、登录smoke和挂载通过。两个真实AI空简介用例通过；旧已发布30未改，没有新增投稿。最新Cloud821 CI run45868739707待结果，当前小调整已交付到运行包，整体CHG继续VERIFYING。

## 2026-11-27 发布任务账号窗口与执行反馈

- Cloud 正式 Vue 工作区差异覆盖账号弹窗读取真实窗口状态、本人开关、窗口归属或状态变化时拦截，以及任务详情的执行记录失败、状态更新和手动恢复。定向测试 4 文件 74 项 PASS，最终 `npm test` 174 文件 1290 项 PASS，`npm run build:desktop` 与 `npm run build:cloud` 均 PASS。桌面任务详情入口复用已有「桌面设置 → 本地日志」，选择本机执行服务来源。此次验证未重新安装桌面包、操作真实窗口或执行投稿。
- 源码核对：模板封面在配置阶段由 Cloud 渲染并保存，Agent 领取时先下载和校验小文件，再下载视频。短期签名失效、模板渲染超时、平台生成／处理封面是不同的等待点，截图没有任务 ID 或错误反馈，本次未定位本次卡点，也未执行云端对象删除。任务可见时间线仍使用既有阶段，上传视频、等待平台处理、上传双封面的细分阶段尚无独立回报。

## 2026-11-28 任务 31 成片下载性能核查

- 正式记录：尝试 83 的 `preparing` 至 `ready` 用时 28 分 34 秒。成片 168 的对象引用、大小 53,255,218 字节、SHA-256 均与该尝试的冻结输入匹配。原尝试未记录逐文件传输计时，无法回溯当时的链路吞吐或把全部准备耗时归给下载。
- 现有 `download_verified` 以同样大小数据走本机 HTTPS、边读边计算 SHA-256 并写盘，三次 0.110 / 0.086 / 0.094 秒，均通过完整性校验。用同一函数及任务原成片的只读签名重新实测，默认系统网络的首字节为 0.314 秒，70.043 秒采样截止时收到 27,786,713 字节（0.38 MiB/s），本轮截止前未下载完整。只读对照中，直连单连接 45.016 秒收到 49,036,761 字节（1.04 MiB/s）；默认网络的 4 路不重叠 Range 请求均返回正确的 206 区间，15.587 秒读完 53,255,218 字节（3.26 MiB/s）。分段试验仅测传输与区间校验，未执行生产落盘及整文件 SHA-256 校验。样本说明当前单连接吞吐偏低及分段有收益，无法还原任务 31 当时的网络状态。
- 源码核对：发布准备独立串行下载，失败丢弃本次未完成文件；素材下载已有分段与续传。发布执行历史只保存粗粒度阶段；目前本机日志入口打开通用查看页，`task.log` 只收 runner 日志，百度适配器的细节在 `agent.log`，现有日志均未给出成片下载字节进度。本次只读核查，未改运行时代码、代理或任务状态，临时传输数据已清理。

## 2026-11-28 发布成片分段下载与桌面包

- Agent ≥32 MiB 对象改四路有界 Range，首片从 0 发 Range，逐片校验响应区间和总长度，全部完成后校验整文件 SHA-256。对端忽略 Range 时回退单连接。失败清理临时文件，保留原目标，沿用原授权与超时。Agent `bash scripts/test.sh` 1007 项 PASS，`git diff --check` PASS。
- 用任务 31 的原对象签名、53,255,218 字节、原冻结 SHA-256 调用修改后的 `download_verified`。完整下载、写盘及校验耗时 2.112 秒（24.05 MiB/s）；落盘摘要独立复核一致。本次测量未提交稿件，下载耗时受网络影响。
- 桌面构建复用前端 `0.1.0+b2b019f.dirty`，重新封装 Agent。DMG 校验 PASS，原挂载忙后使用独立挂载路径，启动的桌面壳来自新包。挂载 sidecar SHA-256 `a10fc9339cf92595f56e06423efc7a74ed5320c1b2a5a39b7de158c780e8e744`，隔离运行 `/healthz` HTTP 200。用户以运营账号登录后由桌面壳启动正式 Agent，真实新任务由用户复验。
- 用户要求从当前源码重新构建后，2026-11-28 00:58 前端、Agent、桌面壳与 DMG 全量重新构建并通过镜像校验（`/tmp/wt-desktop-kit-rebuild.OwBIO0`）。重新挂载并启动，确认 :8765 的实际进程来自新挂载包，包内分段下载代码存在，挂载的 Agent SHA-256 与最终构建一致（`79f3b34f708d27062cbe23a4604ea098b866f6fd167e03e456b8d0c23489e0ee`）。挂载 Agent 隔离健康检查及 BitBrowser 状态通过，Cloud 健康检查通过。切换前发布队列为空。

## 2026-11-28 人工关窗与原稿核验恢复

- 任务 31／尝试 83 第 2 代核验在本机 SQLite 为 `active` 且未尝试开窗，BitBrowser 确认原人工窗口运行中。旧版显式关闭被同一核验预留拒绝（409）；该运营账号的串行核验未轮到任务 32，其首轮尚无领取记录。两条均已收到原投稿回执。
- Agent 仅对显式关闭放行未开窗的核验预留，发布占用、互斥锁内操作及 `possible_open` 继续拒绝。恢复 `active` 并实际读到结果时照常回报，从 `possible_open` 恢复时仅释放已确认关闭的现场。新增定向回归，Agent 全量 1009 项 PASS（`/tmp/wt-agent-profile-close-tests.qh0kyr`）。
- 修复版 DMG 构建和镜像校验 PASS（`/tmp/wt-desktop-profile-close.kux1Kg`），Agent SHA-256 `e23e7ab7cec204680434e53a0b17480cb99208ada24f5eceb9f208dd27044808`。切换前确认无在途发布。新版 Agent 使用原核验日志调用本机关闭接口得到 HTTP 200，随后 BitBrowser 只读端口确认任务 31 原窗口已关闭。已挂载并启动新版桌面端。
- 挂载的 Agent 隔离健康检查 PASS，BitBrowser 为 normal。正式桌面 Agent 等待运营登录启动。末次 Cloud 读回仍为 31／第 2 代待回报、32／第 0 代待领取，均无公开作品关联。

## 2026-11-28：已受理原稿的人工检验恢复

- 正式发布任务仍为 `reviewing`。自动核验因可恢复的读取/公开证据阻塞或原稿查询耗尽而结束时，桌面端任务操作出现「人工检验」。发起后页面按「执行中／原稿核验」显示，阻止重复点击，通过原尝试与原回执重新查 API。核验说明显示查询、浏览器核验、窗口关闭确认和回报。已知平台拒绝或原稿不公开按原结果提示，无需引导重复检验。
- 新 Agent 在提供方声明能力后才使用 `untouched`。窗口处于打开状态时，纯 API 观察可回报；确需浏览器而窗口已打开时报告阻塞并释放本轮预留。已尝试开窗仍须证明自有窗口关闭。等待人工领取核验超过两分钟且没有在途预留时恢复入口；24 小时自动核验截止继续有效。
- 定向隔离 MySQL `TestLiveManualPublicCheckReusesOriginalAttempt` PASS，覆盖单窗口容量下另一 Profile 继续领取、非本人拒绝、重复触发合并、复用原尝试和回执、成功读取审核状态后恢复轮询。Go 发布与 Cloud-Agent 包 PASS，前端全量 174 文件 1291 项 PASS，Agent 全量 1011 项 PASS，Workspace 契约映射校验 PASS。
- macOS Apple Silicon 本地包 `起飞_0.1.0-local.d0496a566e_aarch64.dmg` 已完成构建及镜像校验。DMG SHA-256 `1e75761a62a3a988b9242718fa7a63dccc8d6684d526c50fe14b358d9e947b4d`，Sidecar SHA-256 `beddc0c5955c6ca2043f8db191515ef1ee90f9d3374d95cd5e367201bcba0ad4`。目标环境启用此组合需要更新 Cloud 并应用 `20261128_121_publication_check_recovery.sql`。本轮未切换在运行的 Cloud 或验收包，未操作真实账号或触发投稿。

## 2026-11-28 20:31–20:34：人工检验环境重建

- 原 `/tmp/chg130-cloud-config` 已不存在。以当前 Cloud 配置复制出本机验收副本 `../.local/m2b/chg130-cloud-config`，仅开启该副本的 B 站发布开关。已登录后通过规则 API 读回 B 站已启用，默认声明为「内容无需标注」。切换前后只读检查同一个 `wt_media_cloud`，无提交中任务，原有一条排队与一条审核中任务。
- 使用该副本运行 `python3 scripts/dev/local_env.py all --force-restart`，退出码 0，日志 `/tmp/wtmedia-rebuild-20261128.tqzuVm`。迁移 `20261128_121_publication_check_recovery` 已应用，读回 `check_retry_available` 与 `manual_check_requested_at`。Cloud、Worker、Compose Worker、Compose Scheduler、双前端、包资产及管理员登录烟测通过。Cloud-Agent 兼容接口返回 `2026.11.28.1`，人工检验路由未登录请求返回 401，Tauri CORS 预检返回 204 且允许凭证。
- 基线 Cloud `b2b019f`、Agent `087c026`、Desktop `d0496a5`，从当前工作树打包。DMG 通过镜像校验并重新挂载，运行壳来自本轮验收挂载。包内前端 `0.1.0+b2b019f.dirty`，包含「人工检验」界面代码。DMG SHA-256 `80dfb701012df1edae04c7ea820039e14cf332abb58cfd7cf50ed87d99167099`，挂载 Sidecar SHA-256 `bc5ae928fa3cc6eb290ac7e35ce4a12dd60332cff11b5b77b70eba163afa53f4` 与本轮构建一致。
- 挂载 Sidecar 用隔离数据目录和端口通过健康、运行时令牌与 BitBrowser 检查。验收结束时正式桌面 Sidecar 仍待运营账号登录启动。本轮未触发真实稿件核验或投稿。

## 2026-11-28：登录重启后的未开窗核验恢复

- 任务 32／原 attempt 84／核验代次 1 占用预约 372。Cloud 同 Profile 互斥拒绝任务 33 的领取，33 无发布尝试。本机持久日志为 `active` 且无窗口端点，BitBrowser 只读检查确认该窗口已打开。替换会话拒绝重放旧读取授权后，旧 Agent 仍要求确认窗口关闭，两个任务因此一直等候。
- 新 Agent 对支持 `untouched` 的 Cloud 结清从未尝试开窗的旧预约。旧 Cloud 沿用关闭验证，曾尝试开窗的预约保留原关闭证明要求。新增回归覆盖重启、会话拒绝、仍有打开窗口时的原预约释放，验证没有读取稿件或开关窗口。定向 46 项、Agent 全量 1012 项通过（`/tmp/wtmedia-check-recovery-tests.iSoVzM`）。
- 初次 DMG 校验遇到系统临时资源占用，复用已完成签名的本轮 App 重新制包并校验通过（`/tmp/wtmedia-check-recovery-package.pOLmee`）。挂载与启动通过（`/tmp/wtmedia-check-recovery-launch.gn7B4t`）。DMG SHA-256 `bbcb167e5d451b52ba10511f752e1622913501bd6e48f3638fe61b20d913eb74`，挂载 Sidecar SHA-256 `716736f44985af823bae21c06f3844777e1866f2a7b033e827d6c6fde7f5baf4`。
- 起飞显示登录页，验收账号的历史测试密码未通过。正等待有效运营账号登录来启动正式 Agent；实际预约释放和原任务后续状态待登录后读回。没有改动任务或预约数据。

## 2026-11-28：运营登录后的真实队列读回

- 正式桌面 Agent 于 21:21:57 监听，BitBrowser 状态正常。21:22:02 任务 32 的原核验预约 372 实际按 `untouched` 释放。21:22:07 任务 33 从排队转为执行中，创建尝试 85，领取同一账号的发布预约 483。任务 32 的原投稿和发布尝试 84 保留。
- 封面和竖版封面已落地，Agent 启用四路 Range 下载成片 167，冻结长度 108,334,846 字节。Cloud 保持 `preparing` 并收到心跳，本机稀疏临时文件持续写入，21:24:55 实际分配约 22.4 MiB，21:28:02 约 65.0 MiB。该阶段任务 32 等待同一 Profile 的发布预约释放。
- 从 Cloud 成片预览接口取得同一对象的只读签名，对同一 512 KiB 区间做串行对照。直连和 macOS 默认代理均返回正确 206，耗时分别 10.934 秒和 12.222 秒，分别约 46.8 和 41.9 KiB/s。此次慢点为对象响应体传输，直连小样本也慢。未切换系统网络、干预预约或重复发起任务。
- 任务 33 成片最终写入时间 21:33:46，下载窗口约 10 分 52 秒。21:35:18 开始提交，21:35:23 收到百度投稿 ID `1883109244046176289` 并结清发布预约 483，任务转平台审核中。21:35:56 首轮核验已回报「等待指定作品公开」，下一轮排定 21:40:40。
- 任务 32 于 21:35:23 重新领取第 2 轮原稿核验，API 无法确认身份后走浏览器兜底。21:35:43 已回报、释放预约 484、状态转已发布并关联作品 18，平台作品 ID `7289746020503986566`。任务 32、33 当时均无未释放预约。

## 2026-11-28 22:04：百度任务 33 人工检验与公开读回

- 只读核对 `audit_logs`、`publication_observation` 和桌面 Agent 任务日志。21:42:08、21:58:37 两次「人工检验」请求分别对应代次 3 和 5，先走本机 API，身份未确认后走浏览器兜底，分别于 21:42:22 和 21:58:49 回报 `reviewing`。回报记录确认原账号及原稿链接，未确认完整匿名公开证据。当前日志未细分跳转、媒体、确认内容和时间各项失败原因。
- 22:02 使用无登录态 Chrome 只读检查原投稿 `1883109244046176289`。原预览链接实际跳转至百度公开作品 `5094554357131490647`。公开页标题等于原尝试 85 冻结文案，现有 Agent 匿名媒体判定脚本成功获取已解码的 120 秒视频及平台 `publish_time`（21:35:21 CST）。独立公开页读回通过，桌面端核验闭环尚未通过。
- 22:03:51 自动代次 6 的本机 API 仍未确认身份，系统依已用过浏览器兜底的规则停止自动核验。任务原尝试仍为 85，业务状态 `reviewing`、无公开作品 ID、`check_retry_available=1`、无待执行人工请求。未改任务状态或触发投稿。

## 2026-11-28 22:14：任务 33 百度公开标题尾空格修复

- 旧包 22:11:34 收到第三次人工请求，22:11:43 代次 7 回报仍为 `reviewing`。逐字符对照原尝试 85 冻结文案与原投稿跳转公开作品的标题，冻结文案为 30 字符，尾部多一个 ASCII 空格，公开页为 29 字符。旧版 `verify_public_metadata` 用实际标题严格比较冻结标题，用真实字段复现返回 `None`，只移除冻结尾空格即返回平台时间。
- 仅在 Agent 百度公开证据比较中剔除预期标题末尾的 ASCII 空格。定向回归覆盖尾空格可匹配、内部多空格仍不匹配，既有 ID、媒体和时间错误用例保留。Agent 全量 `unittest` 1012 项通过，`git diff --check` 通过。
- 从原投稿链接只读解析真实公开作品 `5094554357131490647`，调用修正后 `_anonymous_proof`，以任务 33 的完整冻结文案在无登录态浏览器验证实际媒体，返回 `2026-11-28T21:35:21+08:00`。
- 桌面 DMG 从当前工作树重新构建，镜像验证、挂载版本核对和启动通过。DMG SHA-256 `e200123fb4cd1fbedea176d6138fa5aba8aaed8fcc07d20eb8d2ee62c7abb5d4`，包内 Sidecar SHA-256 `ac1ef9b18eddee29759f7cd7532499840835752417e4e25c00311a8354ee654c`。新包启动至登录页，尚待运营账号登录并由正式桌面 Agent 回报。未直接修改任务状态或重新投稿。

## 2026-11-28 22:24：百度任务 33 稿件列表实际字段

- 用原 Profile 的浏览器登录态以 GET 读取 `/pcui/article/lists`，核对原账号 UID 后按 `article_id=1883109244046176289` 精确匹配。真实行返回 `status=publish`、`is_published=1`、`nid=5094554357131490647`、`share_url=https://mbd.baidu.com/newspage/data/videolanding?nid=sv_5094554357131490647`，`publish_time` 与 `publish_at` 均为 `2026-11-28 21:35:54`，与创作者后台截图时间一致。`url` 是原稿预览地址，`share_url` 与此前独立读回的公开作品地址完全一致。`first_storage_time=1795872921` 等于此前公开页元数据的时间戳，与后台发布时间相差 33 秒。
- 本机非浏览器接口使用现有 Profile 请求环境仍返回登录过期，稿件列表拒绝读取；原 Profile 内同接口读回成功，两次临时诊断窗口均已关闭。未更改任务或提交稿件，本次读回不依赖播放视频。

## 2026-11-28 22:30：百度原稿按投稿 ID 单条查询

- 从百度创作者后台前端已加载脚本发现 `getAuditinfo` 指向 `/pcui/article/auditinfodetail`。通过原 Profile 登录态核对原账号后，实际 `GET /pcui/article/auditinfodetail?article_id=1883109244046176289` 返回 HTTP 200／`errno=0`，无需分页。响应 `data.id` 为投稿 `1883109244046176289`，`data.article_id` 与 `data.nid` 均为公开作品 `5094554357131490647`，`status=publish`、`is_published=1`。`publish_at=2026-11-28 21:35:54` 与创作者后台和列表发布时间一致，详情 `publish_time=2026-11-28 21:35:21`。
- 详情响应无 `share_url`。其 `url` 是包含精确投稿 ID 的百度预览链接，升级 HTTPS 后 GET 并禁止自动跟随重定向，实际返回 HTTP 302，`Location` 是同一 `nid` 的公开作品地址。无需打开播放器。对照 `GET /builder/author/article/getArticleInfo?id=1883109244046176289` 返回 `errno=0` 但无数据，`/pcui/article/edit` 的只读请求本次未取得可用结果。诊断窗口均已关闭，无运行时代码或任务状态改动。

## 2026-11-28 22:36：百度核验改为按投稿 ID 直查详情

- Agent 原稿核验只读取 `auditinfodetail`。本机接口和原账号浏览器使用同一响应解析，按 `data.id` 绑定原投稿，联合 `status`／`is_published` 解析平台状态，保存 `nid` 与 `publish_at`。详情未提供公开链接时，只读取原预览地址的 HTTP 重定向头，核对其公开作品 ID。百度列表分页、匿名上下文、视频加载及标题逐字比较已从核验路径移除。沿用现有 Cloud 回报字段及安全关闭结算。
- 新 `BaiduPublicationChecker` 对任务 33 原投稿进行真实只读验证，本机身份校验未通过，浏览器使用同一详情 API 兜底，返回 `published`、原投稿 `1883109244046176289`、作品 `5094554357131490647` 和 `2026-11-28T21:35:54+08:00`，诊断窗口确认关闭。该诊断未写任务状态。
- Agent 全量 `unittest` 1008 项通过。定向覆盖原账号与投稿 ID、状态字段冲突、`publish_at` 时间、浏览器只调用详情与原预览 HTTP GET、跳转作品 ID 不符和原窗口不动的本机成功路径。`git diff --check` 通过。
- Cloud 发布与 Cloud-Agent 包测试通过。桌面包构建、镜像校验、挂载版本核对及启动通过。DMG SHA-256 `0ccbc3b1ebf744715445793339f6c0f4b7f7e54dbff852ffe31fff0476be832a`，包内 Sidecar SHA-256 `cbb04e22c23937484c35a8f16df92bb202bfe90ef22a4caf790a8398ec7f2711`。22:38 新版桌面端处于登录页，任务 33 在 Cloud 仍为核验暂停且可人工检验。真实 Agent 回报待运营账号登录后验证。
- Chrome 隔离的百度发布浏览器套件 44 项通过，包括新详情路径复用原浏览器上下文、关闭专用页并保留编辑页的回归。
- 正式新版 Agent 登录后，任务 33 代次 9 于 22:46:43 开始本机 API，22:46:45 以 `api_fallback_reason=identity` 进入浏览器，22:46:53 回报并结算 `closed`。Cloud 同时读回 `published`，原 attempt 85，公开作品 `5094554357131490647`，BitBrowser 只读确认原窗口已关闭。复用同一配置独立测试本机 HTTP，身份接口返回 HTTP 200、业务 `status.code=202006`，Agent 判为 `expired`；直接请求稿件详情同样返回 HTTP 200 但业务 `errno=20040001` 和登录相关提示，无匹配原稿数据。正式核验按身份门槛在访问详情前切换浏览器。
- 追加检查任务 33 原 Profile 的本机 Cookie 来源。BitBrowser `/browser/detail` 的 `cookie` 数组返回 67 项，符合当前传输对象结构，但 `baidu.com` 及其子域条目为 0。以同一原配置复测，在 curl 出站头仅收集 Cookie 名称计数，身份接口和原稿详情接口的实际 Cookie 项均为 0，分别复现 `202006` 和 `20040001`。Profile 窗口在本次只读复测期间关闭，没有输出或保存 Cookie 值。该证据定位到关闭窗口时当前配置读取路径无百度登录 Cookie。

### 任务 33 的 Cookie 来源对照

- 原投稿 `1883109244046176289` 绑定的窗口 ID 与 `/browser/detail` 返回一致。打开原窗口后，通过浏览器会话查得的百度 UID 与原发布账号一致。开窗前、开窗时和关窗后，窗口详情的 `cookie` 字段均返回 67 项，其中百度域名及其子域均为 0 项。配置返回 `syncCookies=true`、`clearCookiesBeforeLaunch=false`。
- 同一窗口的 Chromium 会话针对百度身份和稿件详情地址读到 22 项百度 Cookie，包含 `BDUSS`。将这份会话 Cookie 仅在进程内存中交给现有本机 HTTP 客户端，关闭并确认原窗口已退出后，从本机直连复测。百度身份查询成功且 UID 匹配，`auditinfodetail` 按原投稿 ID 返回 `publish`。Cookie 值未输出或持久化，未改写任务状态。
- 比特浏览器[官方窗口接口文档](https://doc2.bitbrowser.cn/jiekou/liu-lan-qi-jie-kou.html)将 `POST /browser/cookies/get` 定义为读取已打开窗口的实时 Cookie，参数为 `browserId`。原 Profile 按该契约实测，开窗前、开窗时和关窗后均收到成功响应但数据为空。当前环境未验证出能在关窗状态读回实时百度会话的官方接口，`/browser/cookies/get` 在开窗时返回空的内部原因也未查明。
- 当前 Agent 的 `clients/bitbrowser/client.py::read_request_environment` 取 `/browser/detail` 配置字段，`services/browser/http.py::ProfileHttpSession` 按域名及有效期装载。实测问题发生在 Cookie 来源，详情响应在进入 HTTP 过滤前就没有百度条目。正式核验因此在身份步骤进入浏览器兜底，独立只读复测确认正确会话可经本机 HTTP 在关窗状态完成核验。本次对照沿用同一 Agent 工作区实现。
- 联网核对比特浏览器供应方公告，并从本机应用 `Info.plist` 读取版本 `7.0.8`。[7.0.7 更新日志](https://www.bitbrowser.net/hk/updatelog/bitbrowser-7.0.7-upgrade-log)明确 `/browser/cookies/get` 在窗口关闭后清空自身 Cookie 缓存。[7.1.0 更新日志](https://www.bitbrowser.cn/updatelog/bitbrowser-7.1.0-upgrade-log)提到改善部分标签页和 Cookie 不同步问题，未说明开窗时接口返回空的具体触发条件，也未承诺通过窗口配置详情离线读取实时会话。现有证据可以解释接口关窗后的限制，开窗时的空响应仍未定因。本次未升级客户端或修改窗口配置。

## 交付一：登录态同步与关窗核验、发布进度与本机日志

- 隔离 MySQL `TestMySQLCheckAndMetadataSettlement` 通过。用合成凭证验证当前检查操作只更新账号的 `active_cookie` 和 `cookie_updated_at`，保留原凭证及独立编辑的资料；重复、旧操作和换绑后的迟到结果仍被拒绝。
- 隔离 MySQL `TestLiveBaiduWindowFreeCheckProjectsPublishedWork` 通过。原回执核验以 `untouched`、`scene_closed=false` 回报，Cloud 释放本轮预留，并读回已发布、关联作品、平台作品 ID、链接与发布时间。终态随后允许清理任务日志。仅创建隔离测试数据，未产生平台投稿。
- Agent `bash scripts/test.sh` 共 1012 项通过，覆盖本机密文重开、账号和平台隔离、换绑、过期、限流时保留缓存、复用原已开窗口时不关窗、跨次追加及在途日志保护。共享 Vue 37 个测试文件共 293 项通过。浏览器以测试数据运行独立日志页面，验证按游标增量读取、WARN 橙色、ERROR 红色、上滚后保持位置和「回到底部」。该测试使用模拟原生桥，未操作真实任务日志窗口。
- Cloud 定向测试、Desktop `cargo check --locked`、四仓 diff 检查和 Workspace 契约校验通过。`scripts/wt.py chg verify` 已通过各仓测试，最后的独立运行检查在交接后执行，桌面停留登录页时未拉起 Sidecar，因此该命令整体仍为失败。完整环境重建流程在交接前通过 Cloud、Agent、BitBrowser、前端、登录和安装包门禁，并核对挂载后应用版本。
- 保留原本机 Cloud 配置及数据库，执行 `scripts/dev/local_env.py all --force-restart`，返回 0。运行中 Cloud 契约为 `2026.11.28.2`。macOS 安装镜像 `起飞_0.1.0-local.d0496a566e.dirty_aarch64.dmg` SHA-256 `a3d674088e76a134aa7bafcb4d30b3016088801f796f7147af767dfa8b5face8`，最终签名后的 Sidecar SHA-256 `8a5871dd3294750d8efd0de13f84f51c566c942fcb7218c3b60d3c9fdf15ab70`。从新镜像启动后，辅助功能树读回 `tauri://localhost/login` 和新版本号。
- 待实机验收：运营账号登录后以新任务观察「检查并同步」与系统钥匙串、原稿核验及任务详情的原生日志窗口；记录真实下载耗时。既有任务 33 已完成旧链路回报，本轮未重放或修改该任务。

## 2026-11-29：本地合并验证

- Cloud `go test ./...`、共用前端 `npm test -- --maxWorkers 2`（174 个文件、1,295 项）、Cloud 与 Desktop 前端构建通过。首次共用前端测试在其他编译并行时遇到一项导入检查超时，复跑全套通过。
- 本机 MySQL 六项定向验证通过，覆盖百度无需开窗的回报结算、人工核验、自动核验兜底、成片查询与执行快照、账号检查同步。数据写入临时库、临时表或回滚事务。
- Agent `scripts/test.sh` 1,012 项通过。Desktop `scripts/test.sh` 561 项 Rust 测试通过、6 项按仓库配置忽略，配套脚本测试通过。Workspace 220 项通过，Cloud API 版本登记与文件接口定义对齐为 `2026.11.29.1`。
- 原型构建和全量浏览器回归 123 项通过。独立浏览器会话验证外部作品、复刻降量、批次回链、评论深链与多作品互动，使用原型数据。

## 2026-11-29 四仓同步后的本机验收

- 从 Cloud `1de34dd`、Agent `83d3f19`、Desktop `6ccf4ae` 重新构建环境。Desktop 补交的生成文件与已有 `publication-log` 权限源码一致，窗口权限为空。`bin/control.sh start` 退出 0，Cloud、Agent、Cloud Worker、Compose Worker、Compose Scheduler、比特浏览器、双前端、管理员登录、DMG 校验及挂载来源检查均通过。原验收库共 123 条迁移，本次无需应用新迁移。
- 最终挂载版 `起飞_0.1.0-local.6ccf4ae1a2_aarch64.dmg` 包含 Cloud 前端 `0.1.0+1de34dd`，Desktop 构建记录 `source_dirty=false`。DMG SHA-256 `723fef3ca9859b017c91aead8dd635ad2836039ad27cbbf46bf61e7539af6d8b`。
- 隔离 MySQL 六项通过，覆盖账号同步、百度按原回执关窗回报并关联作品、人工核验复用原尝试、并发代次保护、人工结论结束挂起核验及指标领取与回写。
- 百度和 B 站隔离浏览器回归共 87 项通过。首轮有一条百度用例调用旧的私有方法，改用正式核验入口后，继续验证复用同一浏览器上下文、关闭专用核验页并保留原页面。该补交仅修改测试。
- 既有百度任务 33、B 站任务 30 均读回已发布，分别关联作品 19、16。任务与作品可以双向查看，任务详情分区展示发布进度、执行历史和发布日志。两条历史任务均无本机任务日志，查看按钮置灰并显示「本机暂无该任务的发布日志」。既有批次 12 和计划 4 均读回 `ended`。
- 通过先行构建的同版桌面包手动刷新 B 站作品 16。桌面从「等待更新」转为「已更新」，显示 05:49，播放量从 166 更新为 167。验收库读回 `bilibili_public_api` 于 05:49:14 写入指标快照 255。此后的 Agent 补交只涉及浏览器验收用例。两条已发布任务均未重投。
- 验收库无排队、执行中或平台审核中的任务。本轮实机范围为现有作品与任务读回和指标刷新。最后重建的安装包已挂载并启动至登录页。真实新投稿、成片下载计时和原生日志窗口的追加与自动滚动仍待带新任务验收。

## 2026-11-29 任务 34 填表失败

- 尝试 87 的本机任务日志记录 53,255,218 字节的成片资源准备耗时 2.89 秒。06:09:30，Agent 日志确认编辑器绑定已上传成片。第 2 个冻结标签「三角洲行动手游」对应的旧日志记录 HTTP 200、外层 `code=0`、内层 `code=-1` 和 `content` 字段。06:09:32 确认关窗并回报 Cloud，`submit_started_at` 为空，无投稿回执。
- 对照 B 站投稿页公开脚本和历史尝试 79，`msg` 对应自定义标签校验，`content` 对应话题名校验。任务 34 的记录与话题名校验拒绝一致。旧日志未保留请求路径和拒绝原文，具体拒绝理由待平台复验。
- Agent 在 `83d3f19` 上的本地差异精确匹配两道校验的 HTTPS 来源、GET 路径和标签参数，记录校验类型和业务码。标签通过仍以页面已插入并清空输入为据，校验失败时不能进入正式投稿。
- 两个标签诊断单测在旧实现复现误判和漏判。修改后全量单测命令通过 1,013 项，B 站隔离浏览器回归通过 43 项。随后加强的定向用例通过 19 项，确认第 1 个标签保留、第 2 个报告拒绝、正式投稿请求数为 0。任务 34 保持原执行结果，改动待桌面环境更新和真实平台复验。

### 跳过 B 站明确拒绝的标签

- 真实尝试 79 和 87 均命中同一个词。任务 30 的五个标签曾全部通过并公开，尝试 77 曾在第 5 个标签收到同形态拒绝。公开投稿脚本的自定义标签与话题名校验分别发送 `tag_name` 和 `tag`，均无标签序号。现有证据指向标签词或其平台规则，真实平台换位结果和拒绝原文仍待复验。
- 本地 Agent 只跳过官方校验明确拒绝的当前标签，记录原序号并验证其余标签。投稿检查要求已通过标签保持原顺序，至少一项通过。冻结输入保留原值。
- 定向单测与隔离浏览器共 64 项通过。同一个模拟坏词分别放在第 1 位和第 2 位，其他两个模拟标签通过，最终请求只带这两项，隔离平台各返回一次模拟回执。全部被拒或仅收到 HTTP 503 时，投稿请求数均为 0。正式请求校验同时拒绝额外添加、重新排序、补回受拒标签或删除已通过标签。
- Agent `scripts/test.sh` 1,014 项、B 站隔离浏览器 46 项及 Workspace Delivery 校验通过。
- 本轮使用合成数据验证投稿链路。自动审批拦截了将原任务标签发送至 B 站再次校验的操作，平台具体拒绝理由仍未取回。

### 复制原成片与失败后编辑

- 复制响应返回原成片 ID。页面按 ID 查询所选平台的占用，保留已复制内容和原成片选择，并显示占用或不可用原因。继续已有草稿时保留原草稿。
- 确认未投稿且没有受理记录时，失败任务的列表和详情提供「编辑」。保存保留失败状态、执行时间和原尝试，手动重试后新尝试使用修改后的内容。父级冻结和停止仍限制操作。
- Cloud 发布模块 Go 测试通过，Web 发布模块 26 个文件、211 项通过，桌面前端构建通过。本机隔离 MySQL 6 项通过，验证自动失败、人工核实失败、受理记录拦截、修订竞争、复制只读以及重试冻结新内容。
- 改动保留在本地工作区。未更新安装包或重投任务 34。

### 桌面发布自动化走查

- 用隔离 Chrome 运行桌面前端构建，桌面桥接和 Cloud 响应均使用测试数据。首次走查复现单条任务详情没有「编辑」「重试」，原因是操作栏只在批次详情中渲染。补齐单条安全失败任务的详情入口后，重新构建并通过实际点击验证。
- 浏览器确认副本带入原成片、B 站标题、简介和标签，显示同平台占用提示。复制阶段没有写请求。失败任务从详情编辑标签并重新确认，保存后保留失败状态和第一条执行记录。单独确认重试才发送重试请求，使用保存后的修订号，页面更新为排队中。已受理和平台审核中任务的列表不提供编辑。
- 发布前端 211 项回归、隔离 MySQL 6 项和 B 站隔离 Chrome 46 项通过。同一拒绝标签放在第 1 位或第 2 位均可跳过，其余标签按原顺序提交并取得一次模拟回执。全部标签被拒或校验接口返回 HTTP 503 时，投稿请求数为 0。
- 任务 34 保留原记录，真实 B 站投稿和原生安装版未参与本次走查。

### 重新构建原生桌面安装包

- `bin/control.sh start` 退出 0，Cloud、Agent、比特浏览器、工作进程与桌面安装镜像校验通过。原数据库 123 条迁移，本次新增 0 条。挂载版前端为 `0.1.0+1de34dd.dirty`，包含当前工作区的发布页修复。
- 镜像 `起飞_0.1.0-local.6ccf4ae1a2_aarch64.dmg` SHA-256 `022d269c2a689d69ac1e73da2279bd528f86dec334d31c887e8f6ea7829fc0ce`。通过 Computer Use 读回新挂载的原生窗口及版本 `v0.1.0-local.6ccf4ae1a2`。窗口停留在登录页，待运营账号登录后继续业务走查。

### 任务 34 的重试入口与 Toast

- 上次构建日志显示 Cloud 加载仓库默认配置，B 站发布关闭。重试服务按同一平台开关返回 `publication_platform_closed`，旧页面仍允许点击并把一次性错误写到常驻提示区。发布任务列表和详情现在按平台规则禁用重试并给出原因，点击后遇到服务端拒绝则刷新任务并显示 Toast。
- 新增两项定向回归，发布模块 26 个文件、213 项通过。使用已有本机验收配置 `../.local/m2b/chg130-cloud-config` 运行 `bin/control.sh start` 退出 0，Cloud、Agent、BitBrowser、镜像验证、挂载和登录烟测通过。
- 使用运营账号登录本轮起飞安装版。任务 34 的重试打开确认弹窗，取消后仍为发布失败，页面无常驻错误。编辑页仍关联成片 168。复制到快速发布表单后保留成片 168、B 站标题，并提示选择账号。未确认向 B 站重新投稿，原尝试保留。

### 2026-11-30 成片下载失败复查

- 任务 34 的第 4 次尝试（89）在双封面准备成功后，成片阶段约 0.27 秒失败，`submit_started_at` 为空。成片 168 的存储对象和冻结快照均为 53,255,218 字节，完整下载的 SHA-256 与快照匹配。原日志未保留具体 HTTP 状态。
- 回归确认旧下载器在分段被拒、断流、短读或校验错误时会中止任务。Agent 保留并行下载，分段失败后在原时限内切换一次完整下载，完整文件须校验大小和 SHA-256。分段错误与完整下载失败原因写入本机任务日志。使用真实成片复测，并行通过。模拟第一段返回 HTTP 503 后，完整下载与校验在 2.25 秒通过。503 为受控用例。
- 本机 17 条任务为 10 已发布、4 失败、1 取消、2 放弃。任务 27 曾发生资源下载或校验失败，最近一次因标签被拒。任务 26 有多次停止及一次提交结果不确定。百度任务 22 经人工核实未发布。任务 34 的第 2、3 次为标签拒绝，已有标签跳过修复。
- Agent 下载、发布和 B 站相关单测共 248 项通过，通用传输回归 55 项通过。该修复验收覆盖任务的成片准备阶段，保留现有任务尝试和真实投稿记录。

### 2026-11-30 发布任务作品预览

- 发布任务列表「查看作品」及任务详情「关联作品」在当前页打开弹窗。关闭后保留当前页面及筛选，只有「查看作品详情」进入对应作品详情。隔离 API 用例同时验证读取失败后重读和公开链接。
- 原生起飞首次在已发布任务 28 中打开作品 14 的预览，复验遇到空作品 ID 导航。后续改用当前预览 ID 并拦截空值。Web 发布和作品定向测试 228 项通过，Web 源码及最终桌面包前端均在 1440 px 和 390 px 通过弹窗到对应详情的浏览器走查。最终包原生挂载、启动和运营登录通过，最终包的原生任务到作品详情跳转未单独跑通。
- 最终 DMG `起飞_0.1.0-local.c349cf2682_aarch64.dmg` 校验通过，SHA-256 `2b06b9c7aef83a8629990996b669a22d51ea4d6cc459d8fe581ad75e18bc1613`。随包前端为 `0.1.0+fcbfc0c.dirty`，含本机验证中的改动。

### 2026-11-30 发布进度和下载日志

- 详情用两列展示当前动作和对应时间。执行中的下载、上传和填写由真实执行节点上报。进入平台审核后显示回执等待，人工核验显示本轮核验。执行详情保留原有核心步骤，页面轮询持续更新。Cloud 兼容协议 `2026.11.30.1` 增加原尝试显示用活动记录，无迁移。
- 发布前端 218 项测试、Chrome 1440 px 和 390 px 共 131 项走查、Cloud Go 模块测试、本机隔离 MySQL 的阶段报告与心跳两项回归、桌面前端构建均通过。Chrome 走查拦截了业务 API，没有写请求。
- Agent 发布 219 项、下载 14 项和通用传输 55 项回归通过。本机临时任务日志复测记录了分段请求范围、HTTP 503、完整下载的预期 21 字节和实际 20 字节。签名下载地址未写入日志。SHA-256 用例核对了快照摘要与下载数据摘要。
- 任务 34 原尝试 89 保留历史记录。未向平台重投，当前原生安装包未更换。

### 2026-11-30 回执先回报与原稿 API 核验

- 隔离 MySQL 验证发布窗口占满时，真实 Cloud 仓储仍可记录模拟平台回执、领取纯 API 核验并生成作品记录。浏览器兜底在容量满时被拒绝，发布窗口在收到原回执的独立关窗确认前保持占用。已发布后重放关窗确认保留作品和原回执摘要。Cloud 发布模块、Cloud-Agent 模块和完整迁移链通过。
- Agent 回归覆盖关窗失败保留原尝试、重启后重放相同回执、只在浏览器兜底时检查本机资源，以及只读复用人工窗口后保留窗口。两平台 API 核验只使用原账号与投稿 ID。
- B 站任务 30 以原账号 UID `3706971620379308` 直查 `/x/vupre/web/archive/view?aid=117683798410574`。详情返回 `archive.aid=117683798410574`、`bvid=BV1pk1EzxEyT`、`state=0`、`state_desc=开放浏览`、`no_public=0`、`ptime=1795712385`。公开详情的 `pubdate` 与 `ptime` 一致，对应北京时间 `2026-11-27 00:59:45`。使用本机保存的原账号登录配置、禁用浏览器兜底，实际核验输出 `published`。
- 百度任务 33 的原投稿 `1883109244046176289` 通过 `/pcui/article/auditinfodetail` 得到 `status=publish`、`is_published=1`、`nid=5094554357131490647` 和北京时间 `2026-11-28 21:35:54`。使用本机代码核验原账号登录态、关窗后将登录态仅保存在测试内存中，禁用兜底并通过本机 API 读回同一稿件及作品链接。仅使用 BitBrowser 面板存量配置时，该百度账号未返回正常身份。
- 原生桌面走查确认运营账号可登录，工作环境显示本机服务已连接、比特浏览器已登录指定账号、执行凭证已配置。任务 34 的独立日志窗口可打开，关闭后回到原详情。第 4 次尝试（89）约 0.27 秒时在成片阶段中断，回执为空。沿用原失败记录，未再次向平台发送投稿。
- Cloud-Agent 协议与 Desktop 版本锁已同步至 `2026.11.30.2`。最终 Agent 全套 1,015 项、隔离浏览器 81 项、Workspace 220 项、跨仓配置和交付对齐检查均通过。最终 `bin/control.sh start` 退出 0，首次加迁移 127 后合计 129 条，复建无需再次应用。最终包 `起飞_0.1.0-local.c349cf2682.dirty_aarch64.dmg` SHA-256 `a2ae3d7f0bd7d811620b24b369e9bf25e01933358280abd367e2b63b69ba142a`，挂载版重新完成运营登录和工作环境检查，停留在任务 34 详情。

### 2026-11-30 本机安装与任务 34 真实重试

- 将已校验的镜像内应用安装到 `/Applications/起飞.app`。安装版和镜像内 Sidecar 的 SHA-256 一致，应用通过递归签名校验。读回两个进程均从安装路径运行，桌面显示 `0.1.0-local.c349cf2682.dirty`，运营登录、比特浏览器和执行凭证状态正常。Cloud 契约读回 `2026.11.30.2`。
- 重试前，四条历史尝试均无正式提交时间与受理记录。通过起飞的正式运营 API 沿用任务 34、账号 18 和成片 168，按修订 20 重新排队。安装版 Agent 领取第 5 次尝试 90，53,255,218 字节成片下载并校验通过，耗时 2.74 秒。B 站自定义标签校验通过，话题名校验对第 2 个标签返回内层 `code=-1`。执行跳过该标签后继续，未修改原任务配置。
- 北京时间 03:04:45.793 开始执行，03:05:16.238 收到 B 站回执 `117701280269420`。Cloud 在同秒确认回执。随后缓存本机登录态，03:05:18.843 确认关窗并释放原发布窗口。首次原稿核验在释放之前通过本机 API 返回 `state=-30`，Cloud 记录平台处理中。该核验的窗口槽位为 0，结算为 `untouched`。
- 原生任务详情显示回执与平台审核状态。独立日志窗口能读回五次执行记录，告警呈橙色，错误呈红色。上滚暂停跟随，「回到底部」恢复跟随。
- 03:11:00.757，第 2 次自动核验在原窗口已关闭的情况下按回执查询单稿详情，返回 `state=0`、`no_public=0`、`ptime=1795979138`。数据库读回任务 `published`、作品 20、当前尝试 90 与成片 168 的关联，平台作品 ID `117701280269420`、链接 `https://www.bilibili.com/video/av117701280269420`、北京时间 03:05:38 发布。两轮核验的窗口槽位均为 0，原发布窗口已释放。安装版详情自动更新为「已发布」，「关联作品」打开预览，再从预览进入作品 20 的正式详情，读回相同的公开链接。

### 2026-11-30 广告画中画原片画幅

- Cloud 生产模块、模板发布命令和合成 Worker 的 Go 测试通过，Cloud 服务及合成 Worker、调度器构建通过。`TestAdTemplateUsesSourceCanvas` 使用真实 FFmpeg 验证横屏、竖屏、方屏、非标准比例、手机旋转元数据、非方形像素及长短边上限，并抽点检查广告前后原片边缘、插入点续播、广告动态背景及片尾。旧 v1 仍输出原固定画布。
- 使用本机原验收配置重启 Cloud、合成 Worker 和调度器。Cloud 健康接口通过。模板目录读回 v2 为 `id=15`。策略 `1016` 绑定 v2，成片设置读回 `platforms=[bilibili,baidu]`、`copies=1`。历史任务 `763` 仍绑定 v1。
- 使用任务 `763` 的原素材、广告、片尾及其冻结摘要，按 v2 在本机重渲染。`ffprobe` 读回 `1566×1080`、方形像素，音视频时长均为 `120.000` 秒，完整解码通过。广告含转场仍为 `12.35–39.39` 秒。对照第 5 秒画面确认 v1 写入的两侧模糊边已从 v2 成片中消失，第 25 秒保留广告画中画，第 60 秒回到正片。本次无平台投稿或线上部署。

### 2026-11-30 本地无头发布

- Agent 最终工作树运行 `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test_*.py'`，1,020 项通过。验证无头启动参数、已打开窗口保护、开窗回执不明、登录失效走原失败回报、仅关闭本次标签页及提交后结果核实。
- 隔离工作树运行 `PYTHONPATH=src .venv/bin/python -m unittest discover -s tests/browser -p 'test_*.py'`，84 项通过。无头 Chrome 访问隔离模拟页面，验证 B 站上传控件就绪、公开选项与安全验证，及百家号双自定义封面、投稿回执和验证中断。上述五项用例在 Agent 最终工作树复验通过。
- 产品与总计划对齐、Delivery 治理检查和两仓 `git diff --check` 通过。桌面安装包和两平台正式任务的真实无头投稿仍待验收。

### 2026-11-30 无头发布正式 E2E 进展

- 在固定本机数据库上通过 `bin/control.sh start` 重建。使用 `.local/m2b/chg130-cloud-config` 启用本机 B 站验收。迁移已应用 129 条，Cloud、Agent、工作进程、双前端、BitBrowser、管理员登录及桌面 CORS 均通过。新 DMG `起飞_0.1.0-local.e74563f5bd_aarch64.dmg` 已校验、挂载并启动，前端版本 `0.1.0+244466b`，镜像 SHA-256 `169d1fbbdaa229163a590d232c1205f541803d1e14ab3aa8141288719809d127`，包内 Sidecar SHA-256 `7accf4babb2fdb2ed5fafde2cd3cb0bd40a4e0c90dfb3b6a2b1a6538d45218c5`。
- 从当前 Agent 工作树经发布专用开窗方法分别验证 B 站 51 和百家号 34。两个 CDP 监听进程均带 `--headless`，平台登录正常且 UID 与原账号一致。只读检查后关闭本轮实例，BitBrowser 返回窗口已关闭，两个 CDP 地址均不可达。另以 51 的本轮实例验证重复开窗被拒绝，原标签页保持。关闭发布会话时仅移除本轮新增标签，随后关闭该测试实例。51 启动时仍有一个 HTTPS 标签页。
- 当前 Agent 1,020 项、两平台隔离 Chrome 84 项、隔离 MySQL 4 项和发布核实对话框浏览器测试通过。覆盖安全验证中断、现有失败回报、双封面校验、原回执和窗口占用、核实及重试保留原尝试。
- 新挂载的起飞停留在登录页。`operator01` 未恢复会话，验收文档中的默认凭据请求返回 HTTP 401。两平台的账号均归该运营账号，管理员不能代为启动。沿用原凭据的约定，保留该账号。此次没有创建任务或向平台投稿。B 站公开发布、百家号双自定义封面及正式任务回执与关联作品仍待验收。

### 运营登录与正式验收稿

- 用户提供有效凭据后，新包 `0.1.0-local.e74563f5bd` 登录 `operator01` 成功。「工作环境」确认本机服务已连接、比特浏览器已登录指定账号、执行凭证已配置。进程文件路径确认运行的是挂载包内 Sidecar。
- 从未被各自平台占用的成片新建两条正式任务。B 站任务 35 为账号 18（窗口 51）、成片 154，配置公开可见，封面 158（1200×900）和 159（1920×1080）。百家号任务 36 为账号 21（窗口 34）、成片 155，自定义横版封面 160（1920×1080）、竖版封面 161（1080×1440）。四张封面由正式渲染接口生成。
- 原生发布列表读回任务 35、36 均为「待执行」。任务详情监控在停下前均显示尝试数 0，回执为空。启动命令未执行，自动审批要求用户明确确认这两条具体视频及封面的公开范围。尚无本次投稿、关窗或关联作品验收结论。

### 2026-12-01 B 站和百家号真实无头投稿

- 用户确认任务 35、36 及指定封面的公开范围后，经正式运营 API 启动原任务。挂载版「起飞」包内 Sidecar 领取并各完成一次投稿。真实监听进程命令行均有 `--headless`。B 站窗口 51 的 CDP 端口 59492 和百家号窗口 34 的端口 59438 均在投稿后释放，两个实例均核实已关闭。

| 平台 | 正式任务、尝试与成片 | 平台投稿回执、公开标识与系统作品 | 平台发布时间（北京时间） |
| --- | --- | --- | --- |
| B 站 | 任务 35，尝试 91，账号 18，成片 154，封面 158 和 159 | `117706229613382`，`BV1111RzFEwx`，作品 21 | 00:04:25 |
| 百家号 | 任务 36，尝试 92，账号 21，成片 155，横版封面 160 和竖版封面 161 | `1883299807966082931`，`sv_6758495449952475081`，作品 22 | 00:05:45 |

- B 站第一次自动核验仍在处理中，00:08:56 第二次自动核验确认公开。匿名公开详情返回正确标题、账号、AID 和 BV 号，时长 120 秒，匿名播放接口返回对应 MP4 地址。
- 百家号提交前分别下载两张指定封面，通过字节数、SHA-256 与编辑器预览匹配检查，保留两张自定义封面。首两次原稿核验真实读到 `analyze`、`audit`，同时 `is_published=1`。旧执行器误判为读取失败。修复版继续用现有审核中结论，只有读到 `publish`、有效作品 ID、发布时间及匹配原稿的作品链接才确认公开。修复后重打包并挂载，经现有「重新核验」入口在 00:12:49 确认原稿公开，仍关联原尝试 92，未重投。匿名读取百家号公开页返回 HTTP 200，页面包含对应标题、作品 ID 和 MP4 地址。
- 正式接口 `GET /publication/{35,36}`、`GET /publication/{35,36}/attempt`、`GET /work/{21,22}` 读回两条任务均为 `published`、尝试数均为 1，原回执、尝试、成片、账号、作品及链接一一匹配。安装版发布列表两条均显示「已发布」与「查看作品」。桌面自动化未完成详情入口实点，详情关联以正式接口读回为准。本轮未逐段观看公开视频。
- 修复版仍显示 `0.1.0-local.e74563f5bd`。包内 Sidecar SHA-256 为 `0e00065e2bf741ae37621a048bfd36e35ef02491703b8d76c81181360fd9897b`，DMG SHA-256 为 `691778fb273276c59992b8451118fe5aa354f185628f8a976c9394493d7aa899`。百家号核验修复后的定向回归 57 项、Agent 全量 1,021 项通过。先前的隔离 Chromium 84 项、隔离 MySQL 4 项和发布核实对话框浏览器测试通过。真实登录失效、安全验证和人工处理后重试未主动触发。
- 原始进程与任务快照位于 `/private/tmp/wt-headless-formal-e2e/`，修复后的全量回归日志为 `/private/tmp/wt-headless-baidu-review-unit.log`，桌面任务日志为 `~/Library/Logs/WTMedia/Agent/publication/3/35.log` 和 `36.log`。本轮正式无头投稿项通过，CHG 整体仍为 `VERIFYING`。

### 2026-12-01 执行记录同步公开核验结果

- 任务 35 和 36 的正式任务接口均返回 `published`，当前尝试分别为 91 和 92。尝试接口仍返回投稿当时的 `reviewing`。旧界面只按原结果渲染执行记录，因此任务已公开后仍显示「平台审核中」。
- 共享 Vue 通过 `current_attempt_id` 关联已发布任务与原尝试。匹配行和执行详情均显示「已发布」，时间线在已有回执后呈现本次确认时间。原尝试回执与其他尝试继续按原值读取，无需重新投稿。
- 客户端交互回归在旧代码复现审核中徽标，修复后发布模块 219 项通过。用正式运营会话在本地 Web 打开任务 35、36，逐条点击「查看执行详情」，实读两条记录与详情均为「已发布」。时间线分别保留 00:03、00:04 的原回执，并显示 00:08、00:12 的确认结果。未触发平台操作。
- 用户要求重新构建后，经 Desktop 原有打包入口从当前源代码生成 macOS Apple 芯片 DMG。只读挂载核实了包内发布页和执行记录修复资源，DMG 完整性、应用本地签名完整性及 Sidecar 清单 SHA-256 均通过。产物为 Desktop 的 `target/release/bundle/dmg/起飞_0.1.0-local.e74563f5bd_aarch64.dmg`，SHA-256 为 `1517ae755de8acbb06997b652e2ed69991b67adf6c355c2f1bd427f15470286c`。仅验证新镜像，当前运行实例仍为原挂载包。
