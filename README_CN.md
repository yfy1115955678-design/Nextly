# Nextly 3.0｜Local-first 产品开发工作台

Nextly 面向需要并行推进多个产品概念、方案和版本的产品开发工作。它把项目资料、产品定义、方案版本、BOM、文件与决策记录保存在本机，逐步建立从研究依据到产品定义、落地验证和评审决策的连续工作记录。

当前版本以稳定的本地项目与产品定义能力为基础。市场研究数据集、Evidence / Finding、样品验证工作区和真实 AI 辅助尚未全部实现，不会以模拟数据呈现为已完成能力。

## 当前业务对象

```text
Project
└── Concept
    └── Variant
        └── Version
            ├── Product Definition
            ├── Personas / Requirements
            ├── Development Issues
            ├── Experience Flows
            ├── BOM / Supplier Quotes
            ├── Quality Standards / Risks
            └── Product Assets
```

- **Project**：一个独立的产品开发项目。
- **Concept**：项目中的产品概念。
- **Variant**：同一概念下可比较的产品方案。
- **Version**：某个方案的产品定义修订版本。
- **Evidence / Finding / Validation**：后续阶段逐步建设的研究依据、分析发现与样品验证资产。

数据库结构与业务内容分离。清理演示案例时不需要删除表、重建数据库或重新初始化迁移。

## 当前已实现

- 本地项目创建、读取、编辑、暂停与归档；
- Concept / Variant / Version 基础管理；
- 版本绑定的产品定义章节；
- 用户画像、需求、开发问题、体验流程；
- BOM、供应商报价、质量标准与风险；
- 产品资料上传与关联；
- 本地 SQLite 数据持久化；
- 项目文件管理、数据库备份与恢复；
- 产品定义 Excel 导出。

## 技术架构

- 前端：React 18、TypeScript、React Router、Vite；
- 本地 API：FastAPI；
- ORM / Migration：SQLAlchemy 2.0、Alembic；
- 数据库：SQLite；
- 文件：本地文件系统；
- 运行方式：Vite 通过 `/api` 代理访问本机 `127.0.0.1:8000)。

## Windows 本地运行

建议使用 Python 3.11 或更高版本及 Node.js LTS。

### 1. 安装依赖

在项目根目录打开 PowerShell：

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e "./backend[dev]"
npm --prefix webapp/frontend install
```

### 2. 初始化或升级数据库

```powershell
npm run db:upgrade
```

该命令只应用 Alembic 数据库迁移，不会导入示例项目。

### 3. 启动服务

终端 A：

```powershell
npm run dev:backend
```

终端 B：

```powershell
npm run dev
```

打开：

- 前端：http://127.0.0.1:5173/projects
- 后端健康检查：http://127.0.0.1:8000/api/health
- API 文档：http://127.0.0.1:8000/docs

## 清理旧演示数据

Nextly 3.0 不再提供 AquaPure 演示工作流。前端启动时会移除旧版专用 localStorage 键 `nextly-demo-project-state-v1`。

当前仓库没有向 SQLite 自动写入 AquaPure 项目的 seed 脚本。如果你曾经在本地项目库手动创建过同名项目，可以按以下步骤清理：

**先关闭 Nextly 本地 API。** 清理命令需要获取本地实例锁，避免应用运行时并发修改数据库。

先盘点数据（只读）：

```powershell
npm run db:inspect-data
```

预览精确匹配的 AquaPure S1 项目及其关联记录（只读）：

```powershell
npm run db:clean-aquapure
```

确认预览中的项目名称和关联记录无误后，执行清理：

```powershell
npm run db:clean-aquapure -- --apply --confirm-project-name "AquaPure S1"
```

执行前会自动创建包含 SQLite 数据库和本地文件的安全备份。命令只针对名称精确匹配的 AquaPure S1 项目及其依赖记录；其他项目不受影响。被其他项目引用的文件会保留并解除原项目归属。没有找到同名项目时不会删除任何数据。

**不要手动删除整个 `nextly.sqlite`、`storage` 或 `backups` 目录。** 数据库表结构、迁移、索引、约束和通用业务能力都需要保留。

## 数据位置

默认数据目录由 `platformdirs` 决定。Windows 通常位于当前用户的本地应用数据目录下的 `Formyself/Nextly`。可通过环境变量 `NEXTLY_DATA_DIR` 指定自定义位置。

主要目录：

- `database/nextly.sqlite`：业务数据库；
- `storage/`：项目文件；
- `backups/`：备份与恢复暂存文件。

## 开发验证

```powershell
npm run test:backend
npm run build
```

后端测试与前端构建通过不等同于 Windows 浏览器端到端验收。导航、表单保存、版本切换、文件操作和备份恢复仍需在本地实机验证。
