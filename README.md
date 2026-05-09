# 简历智能面试准备系统

基于多Agent协作的面试问题生成和模拟面试系统，实现"一人一题一方案"的定制化面试准备。

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                     主控协调器 (Orchestrator)                     │
│  四阶段工作流：启动收集 → 深度分析 → 互动模拟 → 综合报告          │
└─────────────────────────────────────────────────────────────────┘
           │              │              │              │
           ▼              ▼              ▼              ▼
┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│ 简历优化师  │  │ 行业研究员  │  │ 面试教练    │  │ 模拟面试官  │
│   Agent     │  │   Agent     │  │   Agent     │  │   Agent     │
└─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘
```

## 四阶段工作流

### Phase 1: 启动收集
- 读取简历文件 (PDF/DOCX/TXT)
- 输入目标职位描述
- 输入公司信息（可选）

### Phase 2: 深度分析
- **简历优化师**: 分析简历匹配度，用STAR原则重写
- **行业研究员**: 调研公司背景，生成3个深度问题
- **面试教练**: 基于简历+JD生成6个定制面试问题

### Phase 3: 互动模拟
- 模拟面试官Agent启动对话
- 逐题提问并实时评分反馈
- 支持跳过/重答

### Phase 4: 综合报告
- 生成Markdown格式评估报告
- 包含评分、反馈、改进建议

## 快速开始

### 方式一：交互式模式
```bash
cd interview-prep-system
python main.py --interactive
```

### 方式二：文件输入模式
```bash
python main.py --resume 简历.pdf --jd 职位描述.txt
```

## 项目结构

```
interview-prep-system/
├── main.py                 # CLI入口
├── orchestrator.py         # 工作流协调器
├── agents/                 # Agent实现
│   ├── resume_optimizer.py
│   ├── industry_researcher.py
│   ├── interview_coach.py
│   └── mock_interviewer.py
├── models/                 # 数据模型
│   ├── resume.py
│   ├── job_description.py
│   └── interview.py
├── prompts/                # Agent提示词
│   ├── resume_optimizer.txt
│   ├── industry_researcher.txt
│   ├── interview_coach.txt
│   └── mock_interviewer.txt
└── reports/                # 输出报告
```

## 配置Claude API（可选）

当前系统可独立运行演示模式。如需完整AI能力，请配置Claude API：

```python
# 在调用Agent时传入Claude API key
import anthropic
client = anthropic.Anthropic(api_key="your-api-key")

# Agent会生成提示词，然后调用Claude API获取结果
```

## 使用示例

```python
from orchestrator import Orchestrator
from models import Resume, JobDescription

orch = Orchestrator()
orch.load_resume(resume)
orch.load_jd(jd)
orch.run_phase2_analysis()  # 生成分析
orch.run_phase3_simulation()  # 模拟面试
report = orch.run_phase4_report()  # 生成报告
```

## 生成的问题类型

| 类型 | 数量 | 示例 |
|------|------|------|
| 行为面试 | 3个 | 描述一次处理复杂项目的经历 |
| 技术问题 | 2个 | 最擅长的技术领域及项目经历 |
| 案例分析 | 1个 | 资源有限下的项目管理规划 |

## 依赖

- Python 3.8+
- PyPDF2 (可选，用于PDF解析)
- python-docx (可选，用于DOCX解析)
