# 003 · 同池同步等待导致线程饥饿

来源为本仓库 JDK 21 模拟实验，见 demo-broken 的 practice/03-pool/QuoteDemo.java。参考 [Oracle ThreadPoolExecutor 排队策略](https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/concurrent/ThreadPoolExecutor.html)。

**触发**：线程池配置、submit、异步编排、Future.get、join、锁存器或下游任务执行器变化。跨方法查真实执行器实例，不能仅看变量名。

1. 给父任务、子任务和等待者分别标注执行器。核实核心及最大线程数、队列、拒绝策略、并发入口与超时退出路径。无界队列通常先接收任务，单调高 maximumPoolSize 不会让已排队任务自动获得线程。
2. 构造可达时序。两个父任务占满固定双线程池，各自提交一个同池子任务并等待其结果。两个子任务都在队列中，父任务不释放工作线程。示例的启动门闩仅负责构造顺序，观察时已经打开。主线程限时等待用于结束实验，无法让池内任务自行推进。
3. 核心路径可稳定停滞可评 P1。结合连续线程栈、活动数、排队数和完成数验证。仅见满载或 get 不足以定性。池外等待、独立子池无反向依赖、非阻塞组合应排除此环。有限超时需分析能否恢复与重复拥塞。缺少执行器配置时列待验证。

**修复与验证**：用 thenApply 或 thenCompose 串联，避免在同池工作线程阻塞取结果。隔离执行器时验证容量和反向依赖。相同双请求，修复前 active=2、queued=2 并超时，修复后 total=84。回归 ID 13–15。
