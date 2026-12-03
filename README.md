# Research Map · 科研进度地图

把研究阶段、实验依据、决策和待复核的问题放在同一张可缩放的地图上。全图用短标题展示关系，放大后可以沿跨阶段连线左右拖动。点击研究节点查看证据，点击问题旁支查看来源、下一步和处理历史。

生成的 `atlas.html` 可以单独复制或离线打开。下载示例 HTML 即可在本地浏览。[稀疏注意力实验与问题旁支](examples/sparse-attention-sim/atlas.html) · [唐代丝路史料考据](examples/tang-silk-road-philology/atlas.html)

## 在 Codex 中使用

以下命令将仓库克隆到 Codex 的默认技能目录。

```sh
git clone https://github.com/hunmingtianzi-boop/research-map.git "$HOME/.codex/skills/research-map"
```

在课题目录打开新会话，可以这样调用技能。

> 用 $research-map 为这个课题建一张进度地图，把今天讨论中需要复核的问题挂到对应实验上。

## 从命令行生成

从本仓库根目录运行以下命令。渲染器使用 Python 3.9 或更高版本的标准库。第一条命令创建新课题，第二条在更新数据后重新导出。

```sh
python scripts/validate_atlas.py --init "../my-research" --domain compute_sim --title "我的研究课题" --north-star "哪条证据能区分这两个假设？" --strict --render --export-state-md
python scripts/validate_atlas.py "../my-research" --strict --interactive --render --export-state-md
```

用浏览器打开新课题中的 `.research-map/atlas.html`。工作区使用 `atlas.json` 记录研究图谱、`adr.jsonl` 记录决策、`ledger.tsv` 记录执行过程、`issues.json` 保存问题历史。`STATE.md` 用于下次会话恢复进度。

完整工作流程见[技能说明](SKILL.md)，问题记录格式见[旁支台账说明](references/issue-branches.md)。
