[English](./README.md) | 简体中文

# 模型下载脚本使用说明

> 此脚本仅作演示用途，仅限个人使用，请勿商用。

## 功能

从 ModelScope 下载模型，并自动移动到项目 `models\` 目录并重命名。支持**交互式选择**要下载的模型，不再强制全部下载；下载前会自动检查目标目录，**已存在的相同模型会跳过下载**。下载采用**多线程并发**（默认同时下载 3 个），单个模型**超时或失败会自动重试**。

可选模型列表（编号、大小、目标目录、说明会在运行时列出）：

| 分组 | 模型 | 目标目录 |
| --- | --- | --- |
| LLM | `DeviLeo/Qwen3-4B-int4-ov` | `models\llm` |
| 文本向量 | `DeviLeo/bge-m3-int4-sym-ov` | `models\emb` |
| 重排序 | `DeviLeo/bge-reranker-v2-m3-int4-sym-ov` | `models\rerank` |
| 多模态向量 | `DeviLeo/gme-Qwen2-VL-2B-Instruct-int4-sym-ov` | `models\mmr\gme` |
| 语音识别 | `DeviLeo/FunASR-ov` | `models\asr` |
| OCR | `DeviLeo/PaddleOCR-ov` | `models\ocr` |
| Boss识别 | `DeviLeo/BossActionRecognition` | `models\bar` |
| 视觉语言 | `DeviLeo/Qwen3-VL-4B-Instruct-int4-ov` | `models\vlm` |
| 文本分块 | `DeviLeo/zh_core_web_sm-3.8.0` | `models\splitter` |
| 文本分块 | `DeviLeo/en_core_web_sm-3.8.0` | `models\splitter` |

> 分词/文本分块模型二选一，两者共用 `models\splitter` 目录。若同时选中，脚本会保留中文分词并跳过英文分词。

## 前置条件

1. 安装 Python 3.9+  
2. 安装 ModelScope SDK：

```powershell
pip install modelscope
```

## 用法

在命令行里执行：

```powershell
python download_modelscope_models.py
```

脚本会：

1. 选择脚本语言（中文 / English）；
2. 未指定 `--root` 时，提示输入游戏助手服务端目录路径（直接回车则使用当前目录，模型落在 `./models` 下）；
3. 列出所有模型，包含**大小**（参考 `..\GameAssistantToolServer\models` 中对应模型的已安装大小）、**目标目录、简要说明**；
4. 选择要下载的模型：
   - 交互式终端：用 **↑/↓ 移动光标、空格 勾选/取消、`a` 全选、回车 确认、`q`/`0` 取消**；
   - 非交互环境（管道 / 脚本）：自动退化为编号输入，支持逗号和范围（如 `1,3-5`），`all` 全选，`0` 取消；
5. 下载前自动检查目标目录，已存在的相同模型会**跳过下载**；
6. 确认后开始**并发下载**（默认同时下载 3 个），单个模型**失败 / 超时会自动重试**，完成后移动到目标目录。

可指定分词模型作为默认选择：

```powershell
python download_modelscope_models.py --splitter zh
python download_modelscope_models.py --splitter en
```

可指定游戏助手服务端目录（`models\` 会创建在该目录下，指定后不再交互询问）：

```powershell
python download_modelscope_models.py --root "C:\path\to\GameAssistantToolServer" --splitter zh
```

## 下载参数

下载采用**多线程并发**（默认同时下载 3 个模型），每次下载尝试都有**超时**，**失败或超时后自动重试**。

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--workers N` | 3 | 同时下载的模型数量。设为 `1` 则逐个下载。 |
| `--retries N` | 3 | 单个模型失败 / 超时后的最大重试次数。设为 `0` 不重试。 |
| `--timeout N` | 1800 | 单次下载尝试的超时秒数。设为 `0` 关闭超时。 |

```powershell
python download_modelscope_models.py --workers 4 --retries 5 --timeout 3600
```

> 并发下载时，ModelScope SDK 打印的进度条会同时显示在终端上、可能互相交错，仅影响观感，不影响结果。

## 注意事项

- 下载前会检查目标目录中是否已有模型：
  - 存在相同模型（通过目录内 `.modelscope_model_id` 标记，或目录大小比对）→ 跳过下载；
  - 目录已存在但内容不一致（可能不是同一模型）→ 询问是否覆盖；
  - 空目录或不存在 → 正常下载。
- 若所选模型均已存在，脚本会直接结束，不会触发下载。
- 下载完成后会在目标目录写入 `.modelscope_model_id` 标记，用于后续识别。
- 下载过程中会创建临时缓存目录 `_modelscope_download_cache`。全部模型下载成功时自动清理；若有模型多次重试后仍失败，缓存会保留，下次重跑时用于**断点续传**。
