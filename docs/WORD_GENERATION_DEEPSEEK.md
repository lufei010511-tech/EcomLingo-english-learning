# 使用 DeepSeek 构建大规模词库（5000～8000 词）

## 1. 数据库字段（与 `words` 表一致）

| 字段 | 说明 |
|------|------|
| `word` | 英文词/缩写，最长 100 字符，唯一 |
| `phonetic` | 音标，可选 |
| `meaning` | 中文释义（`Text`，可较长） |
| `example` | 英文例句 |
| `example_zh` | 例句中文翻译 |
| `category` | 分类（见下方白名单） |
| `difficulty` | 1～5，默认 3 |

生成脚本输出的 JSON 使用 `definition` / `example_sentence` / `example_translation` 命名时，**导入脚本会自动映射**到上述列。

**分类白名单**（生成提示词与导入校验一致）：

`电商运营`、`产品开发`、`物流仓储`、`市场营销`、`数据分析`、`项目管理`、`法律法规`；未命中时落入 `跨境基础`，常见旧标签见 `import_words_json.py` 中的别名表。

## 2. 环境准备

```bash
cd backend
pip install -r requirements.txt
set DEEPSEEK_API_KEY=sk-你的密钥
```

密钥在 [DeepSeek 开放平台](https://platform.deepseek.com/) 申请。

## 3. 批量生成

```bash
# 目标约 5000 词，每批 35 条，结果写入 data/generated_words.json
python scripts/generate_words_deepseek.py --target 5000 --batch 35 --out ../data/generated_words.json --sleep 1.5

# 中断后继续（会去重合并）
python scripts/generate_words_deepseek.py --target 8000 --batch 40 --out ../data/generated_words.json --resume --sleep 1.5
```

参数说明：

- `--target`：去重后的目标条数（约 5000～8000）。
- `--batch`：每轮让模型生成的条数（25～50 较稳）。
- `--sleep`：批次间隔，降低限流风险。
- `--max-batches`：硬上限，防止误跑爆额度（默认 250）。

**消耗估算**：5000 词 ÷ 35 ≈ 143 次对话，请自行对照官方计价。

## 4. 导入数据库

```bash
# 确保后端能连上 DATABASE_URL（本地或 Docker 内）
cd backend
python scripts/import_words_json.py ../data/generated_words.json
```

导入后重启 API；学习队列、生词本、考试等接口会自动使用新词。

## 5. 清洗与质检（建议）

1. **去重**：生成脚本已按 `word`（忽略大小写与多余空格）去重。
2. **抽查**：随机抽样检查例句是否自然、分类是否合理。
3. **难度分布**：可在提示词中要求「本批 difficulty 比例」，或导入后用 SQL 批量调整。

## 6. 合并多个 JSON

若分文件生成，可先合并再导入：

```bash
python scripts/merge_words_json.py ../data/part1.json ../data/part2.json -o ../data/merged_words.json
python scripts/import_words_json.py ../data/merged_words.json
```

## 7. 与前后端关系

- 表结构变更（`difficulty`、`meaning` 为长文本等）在应用 **启动时自动迁移**（`ensure_words_extra_columns`）。
- `GET /api/v1/study/queue` 返回 **`{ items, meta }`**（非数组）；`items` 中每条含 **`difficulty`**，前端可按难度展示或后续做分级学习。
