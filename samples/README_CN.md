# Samples 使用说明

[English](./README.md) | 简体中文

本目录包含可直接运行的本地 HTTP API 客户端示例，对应 GameAssistantToolServer 的各项能力。

## 目录说明

- `knowledge/`：Knowledge 服务示例（文本知识插入 / 构建 / 查询）。
- `memory/`：Memory 服务示例（结构化记录 + 图片插入 / 构建 / 检索）。
- `mmr/`：MMR 服务示例（多模态文本/图片插入与检索）。
- `vision/`：Vision 服务示例（场景图片插入 / 构建 / 查询）。
- `asr/`：ASR 服务示例（原始采样 / 音频文件 / OpenAI 兼容接口识别）。
- `ocr/`：OCR 服务示例（图片文字识别，可选返回文本框）。
- `bar/`：BAR 服务示例（Boss 动作识别：插入 / 构建 / 查询）。
- `vlm/`：VLM 服务示例（纯文本与文本+图片的流式问答）。
- `requirements.txt`：示例脚本依赖。

## 前置条件

1. 先启动 GameAssistantToolServer（默认地址：`127.0.0.1:9190`）。
2. 按项目根目录 README 完成模型准备。
3. 建议使用 Python 3.10 及以上版本。

## 安装示例依赖

在本目录执行：

```bat
cd samples
pip install -r requirements.txt
```

`requirements.txt` 中包含：

- `rich`
- `requests-toolbelt`
- `pillow`

## 运行示例

建议从 `samples` 目录开始执行。

### 1) Knowledge 示例

```bat
cd knowledge
python run_knowledge_sample.py
```

流程说明：

1. 使用 `sample_texts/sample_1.txt` 与 `sample_texts/sample_2.txt`。
2. 初始化一个 knowledge 实例。
3. 插入文本并构建索引。
4. 执行两次查询。
5. 删除实例并清理。

### 2) Memory 示例

```bat
cd memory
python run_memory_sample.py
```

流程说明：

1. 在 `memory/sample_images` 下生成演示图片。
2. 初始化一个 memory 实例。
3. 插入包含 properties/tags/images 的记录。
4. 构建索引。
5. 执行条件检索、文本检索、图片检索。
6. 校验图片检索 top-1 结果并清理实例。

### 3) MMR 示例

```bat
cd mmr
python run_mmr_sample.py
```

流程说明：

1. 在 `mmr/sample_images` 下生成演示图片。
2. 检查 MMR enable 状态。
3. 初始化一个 MMR 实例。
4. 插入纯文本、纯图片、文本+图片三类记录。
5. 构建索引。
6. 分别执行文本查询与图片查询。
7. 列出记录并清理实例。

### 4) Vision 示例

```bat
cd vision
python run_vision_sample.py
```

流程说明：

1. 在 `vision/sample_images` 下生成演示图片。
2. 初始化 vision 实例并插入场景图片。
3. 构建索引。
4. 使用同一批图片发起查询。
5. 校验 top-1 picture_id 是否符合预期。
6. 删除实例并清理。

### 5) ASR 示例

```bat
cd asr
python run_asr_sample.py
```

流程说明：

1. 使用随附的音频文件 `asr/sample_audio/demo_speech.wav`。
2. 检查 ASR 服务启用状态。
3. 以原始采样（JSON 列表，由 wav 解码得到）方式查询。
4. 以上传音频文件方式查询。
5. 调用 OpenAI 兼容接口 `/v1/audio/transcriptions` 查询。

### 6) OCR 示例

```bat
cd ocr
python run_ocr_sample.py
```

流程说明：

1. 在 `ocr/sample_images` 下生成带文字行的演示图片。
2. 检查 OCR 服务启用状态。
3. 查询 OCR 并打印识别文本。
4. 以 `return_boxes=True` 再次查询并打印文本框。
5. 查询一张空白图片展示空结果。

### 7) BAR 示例

```bat
cd bar
python run_bar_sample.py
```

流程说明：

1. 在 `bar/sample_frames` 下生成演示 Boss 动作（移动形状）。
2. 初始化一个 BAR 实例。
3. 插入一个 Boss 动作。
4. 在第 0 帧添加点位标注。
5. 执行 process 与 build。
6. 用一帧发起查询并打印识别的 Boss 动作。
7. 删除实例并清理。

### 8) VLM 示例

```bat
cd vlm
python run_vlm_sample.py
```

流程说明：

1. 在 `vlm/sample_images` 下生成演示图片。
2. 检查 VLM 服务启用状态。
3. 以纯文本发起查询。
4. 以文本 + 图片发起查询。
5. 以文本 + 两张图片发起查询。
6. 打印流式返回的完整回答。

## Host 与端口

所有示例默认使用：

- `HOST = "127.0.0.1:9190"`

如果服务部署在其他地址，请修改以下文件中的 HOST：

- `knowledge/knowledge_api.py`
- `memory/memory_api.py`
- `mmr/mmr_api.py`
- `vision/vision_api.py`
- `asr/asr_api.py`
- `ocr/ocr_api.py`
- `bar/bar_api.py`
- `vlm/vlm_api.py`

## 预期输出

示例正常执行时通常会看到：

- API 返回 `"code": "ok"`
- 构建/查询阶段的进度输出
- 最终 cleanup 请求成功

## 常见问题

- 连接失败：确认服务已启动，且 HOST/端口可访问。
- 构建/查询失败：检查服务日志、模型与配置是否就绪。
- 缺少依赖：重新执行 `pip install -r requirements.txt`。
- 路径或权限问题：请在对应示例目录运行脚本，确保相对路径正确。
