# 单词库 / 语句库：实现思路与开源来源

## 一、在你当前项目里「怎么接」

你的后端已有表 `words`、`sentences`，字段与 `progress.md` 里的「词句库管理」一致。实现路径通常是：

| 方式 | 适用场景 |
|------|----------|
| **JSON/CSV 批量导入** | 运营/产品维护词表；从开源数据清洗后导入 |
| **启动种子数据** | `main.py` 里 `seed_data()`，仅适合少量演示 |
| **管理后台上传** | 与 `progress.md` 一致，后续可做 `POST /admin/words/import` |
| **定时任务拉取** | 若自建 Git 仓库维护词表，可 cron 拉 JSON 合并入库 |

**推荐主路径**：用 **结构化 JSON（或 CSV）** 作为「主词库」，版本化管理；通过脚本或管理接口 **upsert**（按 `word` 唯一键更新或插入）。

本仓库提供：

- `data/pm_crossborder_words.json`：跨境电商 / 产品相关示例词（可扩展）
- `data/pm_crossborder_sentences.json`：听说练习用场景句示例（可选字段 **`scene`**：页面顶部场景标签，如「供应链管理」）
- `backend/scripts/import_words_json.py`：单词导入（支持 `definition` / `example_sentence` / `example_translation` / `difficulty`）
- `backend/scripts/generate_words_deepseek.py` + **[WORD_GENERATION_DEEPSEEK.md](./WORD_GENERATION_DEEPSEEK.md)**：用 DeepSeek API 批量生成 5000+ 词再导入
- `backend/scripts/import_sentences_json.py`：句子导入
- 管理后台 **通义千问生成**（`POST /admin/words/preview`、`POST /admin/sentences/preview`）：可在请求体中传 **`difficulty_weights`**（长度 5，依次对应难度 1～5；前端为 **合计 100%** 的整数占比，拖动一档会联动调整其余档位；省略则均匀）。服务端用最大余额法拆成本批各难度条数，再分档调用模型，合并后打乱顺序。生成前会从数据库读取 **已收录词条/英文句节选** 写入提示词，并要求模型 **不要与库内重复**（库超大时为新近优先抽样，无法覆盖全部历史）。

---

## 二、能否用「开源单词库」？

可以，但要注意 **许可证** 与 **是否含例句/音标/中文释义**。

### 1. 通用英语 / 词典类（适合做「基础词」或查义）

| 资源 | 说明 | 许可注意 |
|------|------|----------|
| **ECDICT**（GitHub `skywind3000/ECDICT`） | 常用中英词典、音标、释义较全，可筛词频/等级做词表 | 以项目 LICENSE 为准，商用前请阅读条款 |
| **CC-CEDICT / MDBG** | 汉英方向为主，需转换为你库的「英→中」结构 | CEDICT 有明确许可说明 |
| **Wiktionary 数据转储** | 词义、例句丰富，体量大 | 多为 **CC BY-SA**，衍生数据需合规署名/同许可 |
| **WordNet** | 英文义项、同义词，无自带中英例句 | 需自行配翻译与例句 |
| **CMU Pronouncing Dictionary** | 美式音标/发音参考 | 研究常用，商用查其声明 |

这些 **不会自动带「跨境电商 PM」场景**，一般需要：**选词子集 + 人工/半自动写例句 + 打 category 标签**。

### 2. 例句 / 平行语料（适合做「听说/场景句」）

| 资源 | 说明 | 许可注意 |
|------|------|----------|
| **OPUS**（opus.nlpl.eu） | 多语言平行语料，可筛「英文+中文」 | 各子库许可不同，需逐库确认 |
| **Tatoeba** | 用户贡献例句，多语言 | **CC BY**，需署名 |
| **ManyThings / ESL 句库** | 教学向简单句 | 各页面声明不同，批量用前需确认 |

用法建议：先按关键词（如 *order, shipment, invoice, listing*）过滤英文句，再机翻或人工校对中文，写入 `sentences` 表。

### 3. 「产品经理 + 跨境电商/外贸」专用库

公开领域 **很少有** 一份现成的、带协议清晰的「PM 跨境英语完整库」。实务上多为：

- **自建词表**：从岗位 JD、Amazon/Shopify 卖家文档、物流报关术语表、你们内部 PRD 高频词提炼；
- **半开源流程**：用 **ECDICT/WordNet 查义** + **自写例句**（版权清晰）+ **category** 标记为 `跨境运营` / `产品` / `物流` 等。

本仓库的 `data/pm_crossborder_words.json` 即 **自建场景词 + 自写例句** 的模板，你可复制增删。

---

## 三、推荐架构（与记忆曲线配合）

1. **词库表**（你已有 `words`）：稳定、可版本号字段（后续可加 `source`, `version`）。
2. **学习队列**：继续用 `user_word_learning` + SM2；**只决定「哪些词进入用户队列」**，不与具体开源项目强耦合。
3. **句子表**（你已有 `sentences`）：听说模块独立拉取；可与 `word` 通过标签或关联表弱绑定（后续扩展）。

---

## 四、快速导入示例词库

在项目根目录（或 `backend` 目录按脚本说明）执行：

```bash
cd backend
pip install -r requirements.txt
python scripts/import_words_json.py ../data/pm_crossborder_words.json
python scripts/import_sentences_json.py ../data/pm_crossborder_sentences.json
```

确保 `DATABASE_URL` 指向当前使用的数据库（本地 SQLite 或 PostgreSQL）。

**注意**：`seed_data()` 仅在「词表为空」时写入 4 个演示词；导入 JSON 可在任意时候执行，已存在的 `word` 会被更新。

---

## 五、若要用 ngrok 给手机测 H5

本地起前后端后，另开终端：

```bash
ngrok http 5173
```

手机访问 ngrok 给出的 HTTPS 地址；若 API 走同源代理则只需暴露 5173。若前端直连 `VITE_API_BASE`，需再开一个 tunnel 指 `8000` 或配置合并转发。
