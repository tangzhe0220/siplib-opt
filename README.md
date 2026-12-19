# siplib-opt

**Simple Library Optimization** · An agent skill for measuring bottlenecks, optimizing algorithms and checking that the results still match.

让编程助手从实际调用入口定位瓶颈，比较优化前后的结果和耗时。适用于 Python 数值计算、Rust/C++ 原生加速、GPU 推理、多进程调度与医学影像处理。

## 四种用法

| 模式 | 对助手说 | 期望结果 |
| --- | --- | --- |
| `audit` | `$siplib-opt audit 分析现有请求日志，只读，不改代码。` | 按证据列出瓶颈、未知项和下一步实验 |
| `quick` | `$siplib-opt quick 优化这段重复查找，不要新增依赖。` | 局部改动，检查代表输入与边界情况 |
| `deep` | `$siplib-opt 优化这条流水线，保持输出一致，比较耗时和峰值内存。` | 默认模式，建立基线，优化并复测整个调用 |
| `extreme` | `$siplib-opt extreme 评估 Rust 和 GPU 方案，优先降低并发请求的尾延迟。` | 根据实测评估算法重构、原生算子和任务调度，保留可验证的参考实现 |

只读要求优先。所有模式都默认保持结果一致。浮点容差只应用于已获认可的字段，整数标签、数据类型、数组形状和空间信息分别检查。

## 先用一个反例试试

从仓库根目录运行下面的命令即可体验基准工具，无需安装 Skill。示例只依赖 Python 3.9+ 标准库。

```sh
python3 skills/siplib-opt/scripts/bench.py examples/lookups.py --case small --case default --pairs 20 --format markdown
```

示例比较逐次搜索和构建索引。两种方法都要返回第一次命中的位置，缺失时返回 -1。`small` 只查一次，`default` 查 256 次。建索引的时间计入每次调用。观察两行结果，就能判断额外的准备工作在什么情况下值得做。

工具交替运行 AB、BA，逐对检查结果。表里展示两组耗时中位数和每对加速比的中位数。省略 `--format markdown` 可得到原始 JSON 样本。添加 `--require-speedup 1.05` 时，每种输入都要有至少 75% 的配对达到 1.05 倍，否则返回状态码 3。该筛选条件由调用者选择，不能证明统计显著性。

## 接入自己的项目

Skill 的完整目录是 [skills/siplib-opt](skills/siplib-opt/)。支持 `SKILL.md` 的客户端只需要这一整个目录，包括 `agents/`、`references/` 和 `scripts/`。仓库根目录的样例和测试独立于 Skill。无需注册后台服务。

1. 阅读 [SKILL.md](skills/siplib-opt/SKILL.md)，确认任务范围和输出约束。
2. 优先复用项目基准。也可以参照 [Python 示例](examples/lookups.py) 定义 `prepare`、`baseline` 和 `candidate`，按需增加 `observe` 与 `sync`。适配器会运行本地代码，只运行已审阅的可信文件。
3. 按[测量指南](skills/siplib-opt/references/measurement.md)比较真实调用和边界条件。记录环境、误差要求、失败样本、内存代价和无法验证的部分。

| 工具 | 何时使用 | 依赖 |
| --- | --- | --- |
| [bench.py](skills/siplib-opt/scripts/bench.py) | 配对计时、差分检查、生成 Markdown 表格或 JSON | Python |
| [compare.py](skills/siplib-opt/scripts/compare.py) | 对比 JSON 或 NPY，可逐字段配置绝对和相对误差 | NPY 需 NumPy |
| [profile_workload.py](skills/siplib-opt/scripts/profile_workload.py) | CPU 热点、Python 分配峰值、CUDA 当前流计时及分配器峰值 | CUDA 模式需 PyTorch 与 CUDA 设备 |
| [timeline.py](skills/siplib-opt/scripts/timeline.py) | 对齐同一时钟下的请求记录，合并重叠区间，计算成功吞吐和延迟 | Python |

专项指南覆盖[算法与数组](skills/siplib-opt/references/algorithms.md)、[原生迁移](skills/siplib-opt/references/native.md)、[GPU 与推理](skills/siplib-opt/references/accelerators.md)、[排队与共享内存](skills/siplib-opt/references/scheduling.md)、[影像几何和拓扑](skills/siplib-opt/references/imaging.md)。助手按任务读取相关内容。脚本只检查交给它们的输出，不会自动解析影像文件或连接集群。

## 验证

```sh
python3 -m unittest discover -s tests -v
```

测试覆盖错值、类型变化、非有限数、误差范围、可变缓冲区、交替计时、性能退化、失败请求和重叠时间。缺少 NumPy 或 `rustc` 时会跳过对应测试。Rust 测试在临时目录编译 [连续区间计数内核](examples/runs.rs)，使用 [Python 适配器](examples/runs.py) 比较空输入、小输入和大输入，计入数据转换。测试使用合成数据，不需要 GPU。CUDA 性能和服务吞吐均需在目标环境另行测量。

## 公开参考

以下项目启发了流程设计。运行此 Skill 无需安装这些项目。

- [Addy Osmani · Performance Optimization](https://github.com/addyosmani/agent-skills/blob/main/skills/performance-optimization/SKILL.md) 与 [wshobson · Python Performance Optimization](https://github.com/wshobson/agents/blob/main/plugins/python-development/skills/python-performance-optimization/SKILL.md) 提供基于测量和 Python 性能分析的思路。
- [Ponytail](https://github.com/DietrichGebert/ponytail) 强调控制改动范围和维护成本。[Rust Anything](https://github.com/erkamyaman/rust-anything) 展示如何分步迁移并回放验证。
- Hugging Face Kernels 的 [CPU](https://github.com/huggingface/kernels/tree/main/kernel-builder/skills/cpu-kernels)、[CUDA](https://github.com/huggingface/kernels/tree/main/kernel-builder/skills/cuda-kernels) 和 [Triton](https://github.com/huggingface/kernels/tree/main/kernel-builder/skills/triton-kernels) 指南提供了原生算子调优的实践参考。
