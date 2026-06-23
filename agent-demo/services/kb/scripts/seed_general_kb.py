#!/usr/bin/env python3
"""Seed the general knowledge base with demo collections & data.

Run from the kb service root:
    python3 scripts/seed_general_kb.py

Or directly:
    cd agent-demo/services/kb
    python3 scripts/seed_general_kb.py

This script writes directly to the JSONL files (same as kb_service.py internals).
Safe to re-run: it removes previous seed collections by name before inserting.
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parent / "defect-kb-data"

KB_REGISTRY = DATA_DIR / "knowledge_bases.jsonl"
COLLECTIONS_FILE = DATA_DIR / "collections.jsonl"
DATAS_FILE = DATA_DIR / "datas.jsonl"

# --- Target general KB ---
GENERAL_KB_ID = "kb-d987bc01"

# --- Seed collection names (will be cleaned before re-insert) ---
SEED_COLLECTION_NAMES = {
    "Python 编程常见问题",
    "RAG 技术文档",
    "FastAPI 框架指南",
    "软件工程最佳实践",
    "前端开发踩坑",
    "AI 代码生成避坑指南",
}


# --------------------------------------------------------------------------- #
# JSONL helpers (mirrors kb_service.py internals)
# --------------------------------------------------------------------------- #
def _load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def _save_jsonl(path: Path, records: list[dict]) -> None:
    path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n",
        encoding="utf-8",
    )


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _col_id() -> str:
    return f"col-{uuid.uuid4().hex[:8]}"


def _data_id() -> str:
    return f"data-{uuid.uuid4().hex[:8]}"


# --------------------------------------------------------------------------- #
# Demo data definitions
# --------------------------------------------------------------------------- #

def _python_qa() -> list[dict]:
    """Python 编程常见问题 — Q&A pairs."""
    return [
        {
            "q": "Python 中 list 和 tuple 的区别是什么？",
            "a": "list 是可变序列，支持 append/insert/pop 等操作；tuple 是不可变序列，创建后不能修改。tuple 因为不可变所以可以作为 dict 的 key 或 set 的元素，且在内存占用和创建速度上略优于 list。选择建议：数据集合不会改变时用 tuple，需要增删改用 list。",
        },
        {
            "q": "Python 装饰器（decorator）的工作原理是什么？",
            "a": "装饰器本质上是一个接收函数并返回函数的高阶函数。使用 @decorator 语法等价于 func = decorator(func)。装饰器在模块导入时就被执行（而非调用时），常用于日志、权限校验、缓存、重试等横切关注点。functools.wraps 用于保留原函数的 __name__ 和 __doc__。",
        },
        {
            "q": "asyncio 中 gather 和 wait 的区别？",
            "a": "asyncio.gather 返回一个 Future，所有子任务完成后返回结果列表（按传入顺序），任一异常默认取消其余任务（return_exceptions=True 可改为收集异常）。asyncio.wait 返回 (done, pending) 两个集合，支持 FIRST_COMPLETED/FIRST_EXCEPTION/ALL_COMPLETED 三种返回策略，更灵活但需要手动处理结果和异常。",
        },
        {
            "q": "Python GIL（全局解释器锁）对多线程有什么影响？",
            "a": "GIL 确保同一时刻只有一个线程执行 Python 字节码，因此 CPU 密集型任务无法利用多核。但 I/O 密集型（网络请求、文件读写）在等待 I/O 时会释放 GIL，多线程仍然有效。CPU 密集型任务应使用 multiprocessing、concurrent.futures.ProcessPoolExecutor 或 C 扩展绕过 GIL。Python 3.13+ 实验性支持 free-threaded 模式（no-GIL）。",
        },
        {
            "q": "如何正确处理 Python 中的循环导入？",
            "a": "循环导入的根因是模块 A 和 B 在顶层互相引用。解决方案：1) 重构为第三个模块 C 承载共享定义；2) 延迟导入（在函数内部 import）；3) TYPE_CHECKING 守卫配合 from __future__ import annotations 解决类型提示依赖；4) 使用 importlib 动态加载。推荐方案 1，延迟导入是临时手段。",
        },
        {
            "q": "Pydantic V2 和 V1 有哪些主要区别？",
            "a": "V2 核心变化：1) 底层用 Rust（pydantic-core）重写验证逻辑，性能提升 5-50x；2) model_config 替代 class Config；3) model_validator 替代 root_validator/validator；4) 严格模式（strict=True）默认不做类型强转；5) model_dump() 替代 dict()；6) 序列化与验证解耦（model_serializer）。迁移建议：先跑 pydantic.v1 兼容层，逐步迁移。",
        },
        {
            "q": "Python 的 dataclass 和 NamedTuple 该怎么选？",
            "a": "dataclass 生成可变类，支持默认值、继承、__post_init__、field 元数据，适合领域对象。NamedTuple 是不可变的，内存更省，支持按索引访问和解包，适合数据传输和函数返回值。如果需要 hash 或作为 dict key，用 frozen=True 的 dataclass 或 NamedTuple。需要大量实例且追求性能时考虑 NamedTuple。",
        },
        {
            "q": "Python 中如何实现单例模式？",
            "a": "常用方式：1) 模块级变量（Python 模块天然单例）；2) __new__ 方法重写 + 类变量缓存；3) metaclass 控制实例创建；4) functools.lru_cache 装饰工厂函数。推荐方式 1（最 Pythonic）或方式 3（需要初始化参数时）。注意：单例在测试中需要特殊处理（mock/重置），且不利于并发场景。",
        },
    ]


def _rag_docs() -> list[dict]:
    """RAG 技术文档 — text chunks."""
    return [
        {
            "q": "RAG（检索增强生成）架构概述",
            "a": "RAG（Retrieval-Augmented Generation）是一种将外部知识与大语言模型结合的架构。核心流程：1) 文档预处理 — 将原始文档（PDF、Markdown、网页）解析为纯文本；2) 分块（Chunking）— 按固定长度、段落边界或语义切分为 chunk；3) 向量化 — 使用 Embedding 模型将 chunk 转为向量并存入向量数据库（如 ChromaDB、Pinecone）；4) 检索 — 用户 query 向量化后在向量库中做相似度搜索（cosine similarity）；5) 增强生成 — 将检索到的 chunk 拼入 prompt，由 LLM 生成回答。RAG 的优势是知识可实时更新、回答可溯源、减少幻觉。",
        },
        {
            "q": "RAG 分块策略（Chunking Strategies）",
            "a": "常见分块策略：\n1. 固定长度分块（Character-based）：按字符数切分，设置 overlap 防止语义截断，简单但可能切断句子。\n2. 递归分块（Recursive）：按分隔符层级（\\n\\n → \\n → . → 空格）递归拆分，尽量保持语义完整。LangChain 默认策略。\n3. Markdown 分块：按标题层级（#/##/###）切分，保留文档结构，适合技术文档。\n4. QA 分块：识别 Q:/A: 模式，保持问答对完整，适合 FAQ 类数据。\n5. 语义分块：用 Embedding 相似度检测语义断点，效果最好但计算开销大。\n\nchunk_size 通常 500-2000 tokens，overlap 10-20%。选择取决于文档类型和下游任务。",
        },
        {
            "q": "混合检索（Hybrid Search）与 RRF 融合排序",
            "a": "混合检索结合了向量检索（语义匹配）和全文检索（关键词匹配）的优势。\n\n向量检索（Dense Retrieval）：用 Embedding 模型将 query 和文档转为向量，通过 cosine similarity 或 inner product 计算相似度。擅长语义匹配（\"如何提高模型准确率\" 能匹配 \"提升 precision 的方法\"）。\n\n全文检索（Sparse Retrieval）：基于 BM25/TF-IDF，精确匹配关键词。擅长精确查找（专有名词、错误码）。\n\nRRF（Reciprocal Rank Fusion）融合：对每个检索源的排名取倒数加权求和，score = Σ 1/(k + rank_i)，k 通常取 60。优点是不依赖各源的绝对分数，只依赖排名，天然适配异构检索源。最终按 RRF score 降序返回 top-k 结果。",
        },
        {
            "q": "Embedding 模型选择与向量化最佳实践",
            "a": "Embedding 模型选择要点：\n1. 维度：768（BERT 系列）/ 1024（BGE-large）/ 1536（OpenAI text-embedding-3-small）/ 3072（text-embedding-3-large）。维度越高表达力越强但存储和检索成本越高。\n2. 多语言支持：中文场景推荐 BGE（BAAI）、M3E、text-embedding-3-*；纯英文可用 OpenAI 或 Cohere。\n3. 性能基准：MTEB 排行榜是评估 Embedding 模型的主流基准。\n\n最佳实践：\n- 文档和 query 使用相同模型\n- 对 chunk 做 normalize（L2 归一化）使 cosine similarity 等价于 dot product\n- batch 处理提升吞吐（通常 batch_size=64-256）\n- 本地部署用 ONNX Runtime 或 TensorRT 加速\n- 向量数据库选型：小规模用 ChromaDB/FAISS，大规模用 Pinecone/Milvus/Qdrant",
        },
        {
            "q": "RAG 系统的 Re-Ranking（重排序）机制",
            "a": "Re-Ranking 是 RAG 检索链路的第二阶段，用 Cross-Encoder 对初检结果精排。\n\n初检（Bi-Encoder）：query 和 doc 独立编码，向量点积/余弦计算相似度，速度快但精度有限。\n\n重排（Cross-Encoder）：将 query 和 doc 拼接后联合编码，输出相关性分数。精度远高于 Bi-Encoder 但速度慢（O(N) 次前向推理）。\n\n典型流程：Bi-Encoder 召回 top-50 → Cross-Encoder 重排取 top-5 → 送入 LLM。\n\n常用 Cross-Encoder 模型：bge-reranker-v2-m3、cohere-rerank-3、cross-encoder/ms-marco。\n\n注意事项：重排模型和 Embedding 模型的分数不可直接比较；重排后建议做 diversity 去重（MMR）避免结果过于同质。",
        },
    ]


def _fastapi_qa() -> list[dict]:
    """FastAPI 框架指南 — Q&A pairs."""
    return [
        {
            "q": "FastAPI 的依赖注入（Depends）系统如何使用？",
            "a": "FastAPI 的 Depends 实现了声明式依赖注入。用法：\n1. 定义依赖函数：def get_db(): ... yield db\n2. 在路由参数声明：def create_user(db: Session = Depends(get_db))\n3. 支持嵌套：Depends 函数本身可以依赖其他 Depends\n4. 共享依赖（不返回值）：app = FastAPI(dependencies=[Depends(verify_token)])\n5. 覆写依赖（测试）：app.dependency_overrides[get_db] = get_test_db\n\nyield 型依赖在 yield 后的代码相当于 finally 块，适合资源清理（关闭连接、释放锁）。",
        },
        {
            "q": "FastAPI 如何实现 WebSocket 通信？",
            "a": "FastAPI 原生支持 WebSocket：\n\n@app.websocket('/ws')\nasync def ws_endpoint(websocket: WebSocket):\n    await websocket.accept()\n    try:\n        while True:\n            data = await websocket.receive_text()\n            await websocket.send_text(f'Echo: {data}')\n    except WebSocketDisconnect:\n        pass\n\n进阶用法：\n- ConnectionManager 管理多连接广播\n- 支持 receive_json/send_json 做结构化通信\n- 通过 Depends 注入认证（WebSocket 握手时验证 token）\n- 配合 BackgroundTasks 处理耗时逻辑\n- 注意：WebSocket 不走中间件的 HTTP 异常处理链",
        },
        {
            "q": "FastAPI 中间件（Middleware）的执行顺序和常见用途？",
            "a": "FastAPI 中间件基于 Starlette，用 @app.middleware('http') 或 app.add_middleware() 注册。\n\n执行顺序：后注册先执行（LIFO），即最后 add_middleware 的最先拦截请求。\n\n常见中间件：\n1. CORSMiddleware — 跨域支持\n2. GZipMiddleware — 响应压缩\n3. 自定义日志中间件 — 记录请求耗时\n4. 认证中间件 — 全局 token 校验\n5. Request ID 中间件 — 注入 X-Request-ID 用于链路追踪\n\n注意事项：中间件对每个请求（含静态文件）都会执行，性能敏感的逻辑应放在路由层而非中间件。BackgroundTasks 不受中间件影响。",
        },
        {
            "q": "FastAPI 如何处理文件上传？",
            "a": "FastAPI 处理文件上传使用 UploadFile 类型：\n\n@app.post('/upload')\nasync def upload(file: UploadFile = File(...)):\n    content = await file.read()\n    return {'filename': file.filename, 'size': len(content)}\n\n多文件上传：files: list[UploadFile] = File(...)\n\n大文件建议流式读取：\nasync for chunk in file:\n    process(chunk)\n\n注意事项：\n- UploadFile 底层是 SpooledTemporaryFile，默认 1MB 内存阈值，超出自动写磁盘\n- 配合 python-multipart 包解析 multipart/form-data\n- 验证文件类型用 file.content_type 或 magic bytes\n- 生产环境限制文件大小：app = FastAPI(max_upload_size=10*1024*1024)",
        },
        {
            "q": "FastAPI 项目结构最佳实践？",
            "a": "推荐的项目结构：\n\napp/\n├── main.py          # FastAPI 实例 + 生命周期\n├── config.py        # 配置（pydantic-settings）\n├── dependencies.py  # 共享依赖\n├── routers/         # 按领域拆分路由\n│   ├── users.py\n│   └── items.py\n├── models/          # SQLAlchemy/ORM 模型\n├── schemas/         # Pydantic 请求/响应模型\n├── services/        # 业务逻辑层\n├── repositories/    # 数据访问层\n└── utils/           # 工具函数\n\n关键原则：\n1. 路由层只做参数验证和响应序列化，业务逻辑放 services\n2. 使用 APIRouter 按领域拆分，避免单文件膨胀\n3. 配置用 pydantic-settings 从环境变量加载\n4. 数据库连接用依赖注入，方便测试替换\n5. 异步优先，但 CPU 密集型用 run_in_executor",
        },
    ]


def _se_best_practices() -> list[dict]:
    """软件工程最佳实践 — text chunks."""
    return [
        {
            "q": "代码审查（Code Review）的核心关注点",
            "a": "高质量 Code Review 应关注：\n\n1. 正确性：逻辑是否正确，边界条件是否处理，并发安全性\n2. 可读性：命名是否清晰，函数粒度是否合理，注释是否必要且准确\n3. 可维护性：是否遵循 SOLID 原则，抽象层次是否一致，是否有适当的错误处理\n4. 性能：明显的 N+1 查询、内存泄漏、不必要的重复计算\n5. 安全性：输入验证、SQL 注入防护、敏感信息泄露\n6. 测试覆盖：关键路径是否有测试，测试是否测的是行为而非实现\n\nReview 不应关注（交给 linter/formatter）：代码格式、import 顺序、空格 vs Tab。\n\n最佳实践：每个 PR 不超过 400 行，超过应拆分。Review 反馈应区分 must-fix / nice-to-have / question。",
        },
        {
            "q": "微服务架构中的 API 设计原则",
            "a": "微服务 API 设计核心原则：\n\n1. 领域驱动：API 边界对齐限界上下文（Bounded Context），一个服务拥有自己的数据\n2. 契约优先：先写 OpenAPI/Protobuf 规范，再实现代码。消费者驱动的契约测试（Pact）防止意外破坏\n3. 版本策略：URL 路径版本（/v1/users）或 Header 版本。向后兼容优先，破坏性变更走新版本\n4. 幂等设计：GET/PUT/DELETE 天然幂等，POST 用 Idempotency-Key。网络不可靠时重试安全\n5. 异步优先：跨服务通信优先用事件驱动（消息队列）而非同步 RPC，降低耦合\n6. 可观测性：每个 API 暴露 /health 和 /ready，结构化日志，分布式追踪（OpenTelemetry）\n\n反模式：分布式单体（服务间循环依赖）、共享数据库（违反数据自治）、过度拆分（运维成本爆炸）。",
        },
        {
            "q": "缓存策略：Cache-Aside vs Write-Through vs Write-Behind",
            "a": "三种经典缓存策略对比：\n\nCache-Aside（旁路缓存）：\n- 读：先查缓存，miss 则查 DB 并回填缓存\n- 写：先更新 DB，再删除缓存\n- 优点：简单、缓存与 DB 一致性较好\n- 缺点：读 miss 有延迟（需两次 IO），缓存击穿风险\n- 适用：读多写少的通用场景\n\nWrite-Through（写穿透）：\n- 写：同时写缓存和 DB（由缓存层代理）\n- 优点：数据强一致\n- 缺点：写延迟高（两次写），缓存不热时写浪费\n- 适用：对一致性要求高的场景\n\nWrite-Behind（写回/异步写）：\n- 写：只写缓存，异步批量刷到 DB\n- 优点：写性能极高\n- 缺点：宕机可能丢数据，实现复杂\n- 适用：计数器、日志聚合等允许少量丢失的场景\n\n通用建议：默认 Cache-Aside，热点 key 加 single-flight 防击穿，TTL 加随机抖动防雪崩。",
        },
        {
            "q": "数据库索引设计原则与常见陷阱",
            "a": "索引设计核心原则：\n\n1. 按查询模式建索引：分析慢查询日志，为 WHERE/JOIN/ORDER BY 高频列建索引\n2. 复合索引最左前缀：(a, b, c) 可覆盖 WHERE a=1、WHERE a=1 AND b=2，但不能覆盖 WHERE b=2\n3. 覆盖索引（Covering Index）：如果 SELECT 的列都在索引中，无需回表，性能大幅提升\n4. 选择性（Selectivity）：高选择性列（如 user_id）适合索引，低选择性列（如 gender）效果差\n5. 避免过度索引：每个索引增加写开销（INSERT/UPDATE/DELETE 都要维护 B-Tree），一般单表不超过 5-6 个\n\n常见陷阱：\n- 隐式类型转换导致索引失效（varchar 列用 int 查询）\n- 函数包裹列导致索引失效（WHERE YEAR(created_at) = 2024）\n- LIKE '%prefix' 不走索引\n- 大事务期间索引重建导致锁表\n- 联合索引顺序不对（高选择性列应放前面）",
        },
    ]


def _frontend_tips() -> list[dict]:
    """前端开发踩坑 — Q&A pairs."""
    return [
        {
            "q": "React useEffect 闭包陷阱（stale closure）如何避免？",
            "a": "useEffect 闭包陷阱发生在依赖数组不完整时，effect 捕获了旧的 state/props 值。\n\n解决方案：\n1. 开启 react-hooks/exhaustive-deps ESLint 规则，不忽略警告\n2. 使用函数式更新：setState(prev => prev + 1) 替代 setState(count + 1)\n3. 使用 useRef 存储需要最新值但不想触发重渲染的变量\n4. 将复杂逻辑提取为 useReducer，dispatch 是稳定引用\n5. 使用 useCallback 稳定函数引用，避免不必要的 effect 重执行\n\n典型场景：setInterval 中读取 state 永远是初始值、事件监听器绑定旧值、WebSocket 消息处理用旧 token。",
        },
        {
            "q": "CSS 中 Flexbox 和 Grid 布局该怎么选？",
            "a": "Flexbox（一维布局）：\n- 适合单行/单列排列（导航栏、按钮组、卡片列表）\n- 主轴对齐（justify-content）和交叉轴对齐（align-items）\n- flex-grow/shrink/basis 控制子元素弹性\n- 内容驱动布局\n\nGrid（二维布局）：\n- 适合行列同时控制（仪表盘、图片画廊、表单布局）\n- grid-template-columns/rows 定义网格\n- grid-area 命名区域，适合复杂页面布局\n- 布局驱动内容\n\n选择原则：单方向排列用 Flex，二维网格用 Grid。两者可以嵌套使用（Grid 做页面骨架，Flex 做组件内部排列）。",
        },
        {
            "q": "TypeScript 中 type 和 interface 的区别与选择？",
            "a": "主要区别：\n1. 扩展方式：interface 用 extends，type 用 &（交叉类型）\n2. 声明合并：interface 支持同名合并（声明多次自动合并），type 不行（重复声明报错）\n3. 表达力：type 可以表达联合类型（A | B）、元组（[string, number]）、映射类型等，interface 不行\n4. 计算属性：type 支持 in 关键字做映射，interface 不支持\n\n选择建议：\n- 定义对象形状（尤其是会被扩展的 API 响应类型）→ interface\n- 需要联合类型、工具类型、复杂类型运算 → type\n- 第三方库类型扩展（declaration merging）→ interface\n- 团队保持一致即可，不要混用",
        },
        {
            "q": "前端性能优化：首屏加载时间如何降低？",
            "a": "首屏优化策略（按优先级）：\n\n1. 代码分割（Code Splitting）：路由级别 React.lazy + Suspense，避免单个巨大 bundle\n2. Tree Shaking：确保使用 ES Module 导入，sideEffects 标记正确\n3. 资源预加载：<link rel='preload'> 关键字体/CSS，<link rel='prefetch'> 次级路由\n4. 图片优化：WebP/AVIF 格式、srcset 响应式、lazy loading 非首屏图片\n5. CDN：静态资源走 CDN，缩短 TTFB\n6. SSR/SSG：Next.js/Nuxt 做服务端渲染或静态生成，减少白屏时间\n7. 关键 CSS 内联：首屏 CSS inline 到 HTML，非关键 CSS 异步加载\n8. 缓存策略：强缓存（1年 + hash 文件名）+ 协商缓存（HTML 文件）\n9. HTTP/2 Server Push 或 Early Hints\n\n度量工具：Lighthouse、WebPageTest、Chrome DevTools Performance。核心指标：LCP < 2.5s, FID < 100ms, CLS < 0.1。",
        },
        {
            "q": "Vite 和 Webpack 的区别，什么时候该用哪个？",
            "a": "Vite（开发优先）：\n- 开发环境基于 ESM 原生模块，不需要 bundle，冷启动毫秒级\n- HMR 通过精确更新修改的模块，不重新编译整个 bundle\n- 生产环境用 Rollup 打包，输出体积小\n- 配置简洁，开箱即用\n- 生态快速增长，覆盖大部分场景\n\nWebpack（生态成熟）：\n- 开发环境需要完整 bundle，大项目冷启动慢（但可用 cache/persistent cache 缓解）\n- 生态最丰富，loader/plugin 覆盖所有场景\n- Module Federation 微前端支持成熟\n- 高度可定制，复杂项目控制力强\n\n选择建议：新项目首选 Vite；已有 Webpack 项目按需迁移；需要 Module Federation 或特殊 loader 时留 Webpack。",
        },
    ]


def _ai_codegen_tips() -> list[dict]:
    """AI 代码生成避坑指南 — converted from engine/seeds/built-in.jsonl."""
    return [
        {
            "q": "AI 生成代码调用不存在的 API 或导入不存在的包",
            "a": "问题：LLM 训练数据包含相邻但不完全相同的 API，模型会内插出看似合理但实际不存在的符号，特别是对于新近或小众库。\n\n信号：ImportError、ModuleNotFoundError、AttributeError、unknown-method。\n\n修复策略：\n1. 钉死文档中的 API，验证每个导入符号对应已安装的包版本\n2. CI 中加 smoke import 测试（导入并调用一次真实 API）\n3. 优先使用官方示例而非 AI 现场生成的调用\n4. 用 vulture/unimport 做静态分析检测死导入\n\n放弃方案：\n- 用 try/except 包裹抑制异常：隐藏了底层问题\n- 盲目信任 AI 建议不做文档检查：生产时才暴露",
        },
        {
            "q": "AI 生成的日期时间代码混淆本地时间和 UTC",
            "a": "问题：AI 默认使用 datetime.now() / new Date() / Calendar.getInstance() 而不考虑时区，比较 naive 和 aware 值会静默偏移数小时。\n\n信号：timezone-bug、naive-datetime、utc-mismatch、DST 相关问题。\n\n修复策略：\n1. 存储和传输始终使用 UTC\n2. 仅在显示边界转换为本地时间\n3. 领域层禁止 naive datetime\n4. lint 检测 datetime.now() 调用\n\n补丁：将 datetime.now() 替换为 datetime.now(tz=timezone.utc)，集中时区转换到一个 helper 函数。\n\n验证：添加跨越 DST 边界和跨时区的测试用例。\n\n放弃方案：\n- 设置服务器 TZ 环境变量：跨部署环境脆弱\n- 手动加减小时数：易出错且 DST 不对称",
        },
        {
            "q": "AI 生成代码用 try/catch 包裹一切并吞掉异常",
            "a": "问题：LLM 优化目标是「代码能编译运行」而非「暴露故障」。宽泛的 catch 让 demo 看起来稳定，但在生产环境掩盖了真实 bug。\n\n信号：catch-all、silent-failure、empty-catch、missing-error-log。\n\n修复策略：\n1. 只 catch 特定异常\n2. 始终记录日志或重新抛出\n3. 将「通过抑制异常让测试通过」视为代码异味\n4. 任何宽泛 catch 必须有注释说明理由\n\n补丁：缩窄 catch 子句，在 catch 块中添加结构化日志，重新抛出领域有意义的错误。\n\n验证：静态分析规则检测空 catch / catch Exception；Code Review 中审查所有 PR 引入的 catch。\n\n放弃方案：\n- 仅 WARN 级别日志：生产仪表盘中信号不足\n- 返回默认值：静默破坏下游计算",
        },
        {
            "q": "列表接口 N+1 查询问题：每行一次额外查询",
            "a": "问题：ORM 在遍历结果集时懒加载关联实体，每行触发一次额外查询，而非 JOIN 或批量查询。\n\n信号：n+1、orm、lazy-loading、list-endpoint、query-explosion。\n\n修复策略：\n1. 使用预加载（selectinload/joinedload、JPA fetch join、Eloquent with()）\n2. 测试中添加 SQL 日志断言\n3. APM 中设置高 query-per-request 告警\n\n补丁：为关联集合添加 selectinload/JOIN FETCH；验证 SQL 数量从 O(N) 降到 O(1)。\n\n验证：在测试中开启 SQL 日志；断言端点查询数 <= K；用 N=1000 做负载测试确认线性变常量。\n\n放弃方案：\n- 缓存列表响应：只是掩盖问题并引入陈旧\n- 手动查询关联表一次：能用但脆弱、不可组合",
        },
        {
            "q": "并发更新同一资源时的竞态条件（Lost Update）",
            "a": "问题：两个请求读取同一行，在内存中修改，写回时后写入的覆盖了先写入的变更而不被检测。\n\n信号：concurrency、race-condition、lost-update、optimistic-lock。\n\n修复策略：\n1. 添加 version 列实现乐观锁（WHERE version = ? AND id = ?）\n2. 或使用 SELECT ... FOR UPDATE 行锁\n3. 高争用路径使用原子 DB 操作（UPDATE ... SET x = x + 1）替代读-改-写\n\n补丁：添加 @Version 列或 WHERE version 子句，每次更新递增 version。\n\n验证：N 个并发写入者的并发测试，断言最终值等于预期总和；注入 50ms 延迟的混沌测试。\n\n放弃方案：\n- 应用级互斥锁：跨多实例无效\n- 写前加 sleep：隐藏而非修复竞态",
        },
        {
            "q": "热点缓存 Key 过期导致数据库击穿（Cache Stampede）",
            "a": "问题：当高频读取的缓存 key TTL 到期时，所有并发请求同时 miss 缓存并冲击底层数据源。\n\n信号：cache-breakdown、stampede、thundering-herd。\n\n修复策略：\n1. Single-flight / 互斥锁：缓存 miss 时只有一个请求重建，其他等待\n2. 逻辑过期模式：返回陈旧数据 + 异步刷新\n3. TTL 随机抖动：避免同步过期\n\n补丁：用 single-flight 模式包裹 cache.get；miss 时仅一个 goroutine/thread 重建，其他等待。\n\n验证：在请求突增期间让 key 过期做负载测试；验证 DB QPS 不超过容量；追踪 cache_breakdown_count 指标。\n\n放弃方案：\n- 仅延长 TTL：数据变得陈旧且难以失效\n- 定时预热缓存：脆弱，无法应对意外的热点 key",
        },
    ]


# --------------------------------------------------------------------------- #
# Main seeding logic
# --------------------------------------------------------------------------- #

SEED_DATA = [
    ("Python 编程常见问题", "qa", _python_qa),
    ("RAG 技术文档", "chunk", _rag_docs),
    ("FastAPI 框架指南", "qa", _fastapi_qa),
    ("软件工程最佳实践", "chunk", _se_best_practices),
    ("前端开发踩坑", "qa", _frontend_tips),
    ("AI 代码生成避坑指南", "qa", _ai_codegen_tips),
]


def seed() -> None:
    print(f"[seed] Data dir: {DATA_DIR}")
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    # --- Load existing records ---
    collections = _load_jsonl(COLLECTIONS_FILE)
    datas = _load_jsonl(DATAS_FILE)

    # --- Clean previous seed collections ---
    removed_col_ids: set[str] = set()
    new_collections = []
    for c in collections:
        if c.get("kb_id") == GENERAL_KB_ID and c.get("name") in SEED_COLLECTION_NAMES:
            removed_col_ids.add(c["id"])
        else:
            new_collections.append(c)
    collections = new_collections

    new_datas = [d for d in datas if d.get("collection_id") not in removed_col_ids]
    datas = new_datas

    if removed_col_ids:
        print(f"[seed] Removed {len(removed_col_ids)} previous seed collections")

    # --- Insert new seed collections & data ---
    total_inserted = 0
    for col_name, col_type, data_fn in SEED_DATA:
        cid = _col_id()
        items = data_fn()
        total_text = sum(len(d.get("q", "")) + len(d.get("a", "")) for d in items)

        col = {
            "id": cid,
            "kb_id": GENERAL_KB_ID,
            "name": col_name,
            "type": "text",
            "tags": ["demo", col_type],
            "forbid": False,
            "data_count": len(items),
            "status": "active",
            "training_type": col_type,
            "chunk_settings": {"training_type": col_type} if col_type == "qa" else {},
            "raw_text_length": total_text,
            "created_at": _now(),
            "updated_at": _now(),
        }
        collections.append(col)

        for i, item in enumerate(items):
            datas.append({
                "id": _data_id(),
                "kb_id": GENERAL_KB_ID,
                "collection_id": cid,
                "q": item["q"],
                "a": item.get("a", ""),
                "chunk_index": i,
                "indexes": [],
                "created_at": _now(),
            })

        total_inserted += len(items)
        print(f"  [seed] ✓ {col_name} ({len(items)} items)")

    # --- Write back ---
    _save_jsonl(COLLECTIONS_FILE, collections)
    _save_jsonl(DATAS_FILE, datas)

    print(f"\n[seed] Done! Inserted {total_inserted} data items across {len(SEED_DATA)} collections.")
    print(f"[seed] Collections file: {COLLECTIONS_FILE}")
    print(f"[seed] Datas file: {DATAS_FILE}")
    print(f"[seed] Note: ChromaDB vector indexing will happen when the KB service is running.")


if __name__ == "__main__":
    seed()
