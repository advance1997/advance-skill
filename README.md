# java-code-review

给 Java 后端开发者的独立 Agent Skill。审查 PR 和提交、分析慢 SQL 与生产故障，按触发条件查证据和反例。内置 11 条经验及 39 个审查样例。个人经验在用户确认后单独保存。

## 安装

已安装 Node.js 和 Git 时，在终端执行以下命令。选择你使用的 Agent 即可，无需安装配套工程。

```sh
npx skills add advance1997/advance-skill --skill java-code-review -g
```

也可以明确指定工具，例如只安装给 Codex 和 Claude Code。

```sh
npx skills add advance1997/advance-skill --skill java-code-review -g -a codex claude-code
```

去掉 `-g` 只在当前项目安装。项目级和用户级二选一，避免同名技能重复加载。若已手动链接到开发目录，先备份并确认链接目标，不要直接覆盖源码。离线安装可将 [java-code-review](java-code-review/) 整个目录放到支持的技能目录，如 `~/.agents/skills/` 或 Claude Code 的 `~/.claude/skills/`。安装后新开会话。

## 使用

- “用 java-code-review 审查当前分支相对 main 的变更，只给报告。”
- “Java 服务这条慢 SQL 只在历史号码上超时，结合执行计划帮我排查。”
- “把刚才确认的根因保存到个人经验库，补一个容易误判的反例。”

自然语言能否自动触发取决于 Agent。未触发时从技能菜单选择 java-code-review 或直接指定 SKILL.md。无需修改全局提示词。审查默认只读，普通 CRUD 和常规 SQL 不提示沉淀。规则见 [技能入口](java-code-review/SKILL.md) 和 [经验维护流程](java-code-review/references/learning.md)。

## 数据与升级

内置经验在 [references/experience](java-code-review/references/experience/index.md)，随包更新。部分条目中的演示路径与 Git 标签是开发时的证据出处，使用 Skill 不依赖演示仓库。

本地写入使用 Python 3.9+ 标准库。Agent 需有当前用户主目录读写权限。首次确认保存后生成以下文件，运行普通审查不会初始化目录。

```text
~/.java-review/
├── experience/
│   ├── entries/rule-<id>.json    原始记录、Markdown 正文和三类测试
│   └── index.md                  自动生成的索引
└── evals/personal-evals.json      自动生成的测试集
```

Windows 默认对应 `%USERPROFILE%\.java-review`。同一用户、同一文件系统下的 Agent 可共享。远程容器、其他账户和云端 Agent 不会自动同步。记录为本地明文，保存前请脱敏。脚本不联网，Agent 读取的内容可能进入模型上下文。确认由 Agent 在对话中判断，命令行标记只用于防误操作。

升级前可备份整个个人目录，然后重新运行同一安装命令。升级替换技能文件，不碰外部个人目录。若旧版曾直接修改安装目录，请先备份旧目录，将自定义条目逐条确认导入个人库，再升级。新版本不会自动收集旧数据。

在安装后的 java-code-review 目录可运行：

```sh
python scripts/experience.py list
python scripts/experience.py show <id>
python scripts/experience.py rebuild
```

将 `<id>` 替换为实际短名。前两条只读，最后一条从原始记录恢复派生文件。不要直接编辑派生文件。回归样例见 [evals](java-code-review/evals/evals.json)。
