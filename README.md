[下载历年真题详解·开卷黑白版（77 页）](解析版/高性能计算机体系结构_历年真题详解_开卷黑白版.pdf?raw=1)

第 1 页按题干关键词查找，第 2 页按年份和题号查找。全书收录 14 套试卷的 159 道题，附逐拍调度、循环展开推导和原卷勘误，按 A4 单面打印。

![首页](assets/preview.png)
![真题解答](assets/preview-solution.png)
![历年试卷数字版](assets/preview-exam.png)

# 《高性能计算机体系结构》期末真题参考解析

《高性能计算机体系结构》2007–2023 年期末真题的参考解析。用 Typst 排版。

## 高性能计算机体系结构_往年试卷_数字版.pdf

收录 14 套期末试卷，共 159 道题：2007–2013、2018、2019、2020、2022、2023 年各一套，另有两套没标年份的 A 卷和 B 卷。按扫描版重排成文字版，每套一页，方便搜索。

## 高性能计算机体系结构_往年试题_参考解析.pdf

按题型分成 10 个部分，每部分有做法、常见问答、易错提醒和每道真题的完整解答。时序表、状态表、调度拍数、CPI、路由这类计算题的答案由 `scripts/calc/` 里的脚本算出并验证。

| 部分 | 小节 |
|---|---|
| 名词解释 | 历年名词解释 |
| 高性能计算与性能评测 | 高性能计算的含义和发展<br>并行计算机的典型结构<br>性能评测<br>可扩展性与加速比 |
| 恒等效率函数 | 由开销求恒等效率函数 |
| 流水线与指令级并行 | 竞争的类型和解决方法<br>MIPS 指令对的相关判断<br>路径调度<br>基于硬件的推测执行 |
| 循环中的相关 | 列出相关并改写成并行循环 |
| 记分牌与 Tomasulo 算法 | 记分牌<br>Tomasulo 算法和推测执行<br>推测执行的时序和状态表<br>不带推测的 Tomasulo 循环 |
| 分支预测 | 分支目标缓冲的 CPI 和加速比<br>相关分支预测器 |
| 循环展开与软件流水 | 循环展开与指令调度<br>软件流水<br>循环展开与软件流水的综合题<br>超标量和 VLIW 调度 |
| 互连网络 | 交换方式、死锁和包冲突<br>E 立方体路由与多播<br>Ω 网络 |
| Cache 一致性 | 一致性问题的原因和解决办法<br>写一次协议<br>写回 Cache 的三状态协议 |

## 编译

Windows 安装 Typst 和 uv 后，运行 `build-detail.bat` 生成开卷黑白版。

原版试卷和参考解析使用 Python 和 Typst 编译。

```
python scripts/gen_all.py
typst compile --root . book/main.typ 高性能计算机体系结构_往年试题_参考解析.pdf
typst compile --root . book/exams.typ 高性能计算机体系结构_往年试卷_数字版.pdf
```

## 反馈

各位发现疏漏或有更好的写法，欢迎提 Issue 或 PR。

## [2026 年课程打印资料](https://github.com/Huoyuuu/2026-llm-exam-solutions/blob/main/COURSES.md)

| 课程仓库 | 内容 | PDF 下载 |
| --- | --- | --- |
| [大模型技术深度解析](https://github.com/Huoyuuu/2026-llm-exam-solutions) | 八讲原理、推导、课堂作业与参考答案 | [讲义 · 35 页](https://github.com/Huoyuuu/2026-llm-exam-solutions/blob/main/大模型技术深度解析-开卷参考讲义.pdf?raw=true) · [速查表 · 2 页](https://github.com/Huoyuuu/2026-llm-exam-solutions/blob/main/大模型技术深度解析-全册速查表.pdf?raw=true) |
| [高性能计算机体系结构](https://github.com/Huoyuuu/2026-computer-architecture-exam-solutions) | 14 套试卷，含流水线、分支预测与 Cache 一致性 | [开卷黑白版 · 77 页](https://github.com/Huoyuuu/2026-computer-architecture-exam-solutions/blob/main/解析版/高性能计算机体系结构_历年真题详解_开卷黑白版.pdf?raw=true) |
| [分布式数据库系统](https://github.com/Huoyuuu/2026-distributed-database-exam-solutions) | 分片、查询优化、事务与恢复 | [参考解析 · 29 页](https://github.com/Huoyuuu/2026-distributed-database-exam-solutions/blob/master/分布式数据库_往年试题参考解析.pdf?raw=true) |
| [最优化方法](https://github.com/Huoyuuu/2026-optimization-exam-solutions) | 2009–2025 年期末题与预测题 | [分专题 · 51 页](https://github.com/Huoyuuu/2026-optimization-exam-solutions/blob/main/打印版/最优化方法_往年试题_参考解析_打印版.pdf?raw=true) · [按年份 · 39 页](https://github.com/Huoyuuu/2026-optimization-exam-solutions/blob/main/打印版/最优化方法_往年试题_按年解答_打印版.pdf?raw=true) |
