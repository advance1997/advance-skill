# 事务回调执行成功，数据库更新却未持久化

## 来源与现象

2021-05-26 的 [Spring Framework #26974](https://github.com/spring-projects/spring-framework/issues/26974) 使用 Spring Boot 2.5.0 和 JPA 演示图书标题更新未持久化。[Spring 注解文档](https://docs.spring.io/spring-framework/docs/current/javadoc-api/org/springframework/transaction/event/TransactionalEventListener.html) 说明了事务完成后的资源语义。

订单是教学改编。create() 保存 PENDING 并发布事件，主事务提交后 prepare() 将实体改为 READY，save() 正常返回，独立连接查主库仍为 PENDING。框架机制有公开依据，订单现象来自模拟材料。不要把模拟日志当作当前项目证据。

## 审查路径

1. 从发布点按事件类型查监听器，反向从变更的写方法查调用方。包含组合注解、间接调用及 TransactionSynchronization 回调。确认实际发布时有无事务、是否注册回调、触发的是成功还是回滚路径。
2. 标出写入相对于物理提交或回滚的顺序。@TransactionalEventListener 省略 phase 时默认 AFTER_COMMIT。AFTER_ROLLBACK 和 AFTER_COMPLETION 也在事务结束后，按各自触发条件判断。普通 @EventListener 不套用该默认值。
3. 找到真正的写入点，包括 JPA 脏检查。查线程切换、代理、传播属性、事务管理器、数据源与资源绑定。同步回调可能仍访问已完成事务的 EntityManager。此时同一管理器下的 REQUIRED 可能沿用旧资源。save 返回、内存值变化、事务活跃标志或出现 UPDATE SQL 都不能证明最终提交。
4. 在报告中引用发布点、回调阶段、写入位置及提交依据。仅当业务要求持久化、路径可达、写入沿用已完成的资源且没有后续有效提交点时，确认提交边界缺陷。区分代码推断和实测丢失。核心业务状态停滞可定 P1，其他影响按实际业务分级。

## 防止误报

- 纯读取、记录日志、没有预期数据库写入，排除此项。BEFORE_COMMIT 在有效主事务内写入并随之提交，也排除此项。
- 下游经代理进入正确管理器的 REQUIRES_NEW 或显式开启独立事务并提交时放行。检查同类自调用是否绕过代理。不要仅凭注解存在就通过或报错。
- 异步线程可能已有自己的事务。无事务发布时检查 fallbackExecution 和实际调用路径，默认未触发与写入未提交分开判断。响应式事务按实际上下文核实，不照搬线程绑定结论。
- 缺少处理器实现、资源归属或独立提交证据时，将具体疑点列为待验证，指出最少需要补看的代码或事务日志。不要假定所有 JDBC 驱动、不同数据源或版本都有相同表现。

## 修复与复验

同成同败的本地写入可移回主事务或 BEFORE_COMMIT，避免提前启动不可逆外部操作。确需成功提交后再写时，可委托独立代理 Bean 开启 REQUIRES_NEW，评估额外连接、失败补偿和重试幂等。仅改成 saveAndFlush 不能补上提交边界。

从无外层测试事务的入口执行，记录事务开始、提交、回调和写入顺序。回调结束后从独立事务绕过缓存查主库，对照修复前后状态。另测主事务回滚和后处理失败，按所选业务语义断言。

回归样例见 evals/evals.json 的 4–9。
