"""
主控协调器 — 管理完整四阶段工作流
集成 JDGenerator、三层分析、模块化面试题、四维度评估
"""
import os
import re
from typing import Dict, List, Optional
from datetime import datetime

from models import (
    Resume, JobDescription, InterviewQuestion, InterviewReport,
    CompanyResearch, ResumeAnalysisReport, WorkflowState,
)
from agents import (
    ResumeOptimizerAgent, IndustryResearcherAgent,
    InterviewCoachAgent, MockInterviewerAgent, JDGeneratorAgent,
)


class Orchestrator:
    """工作流协调器"""

    def __init__(self):
        self.resume_optimizer = ResumeOptimizerAgent()
        self.industry_researcher = IndustryResearcherAgent()
        self.interview_coach = InterviewCoachAgent()
        self.mock_interviewer = MockInterviewerAgent()
        self.jd_generator = JDGeneratorAgent()
        self.state = WorkflowState()
        self.resume: Optional[Resume] = None
        self.jd: Optional[JobDescription] = None
        self.analysis_results: Dict = {}
        self.questions: List[InterviewQuestion] = []
        self.report: Optional[InterviewReport] = None

    # ── Phase 1 ──
    def load_resume(self, resume: Resume) -> None:
        self.resume = resume
        self.state.resume_loaded = True
        print(f"[✓] 简历已加载: {resume.name or '未命名'}")

    def load_jd(self, jd: JobDescription) -> None:
        self.jd = jd
        self.state.jd_loaded = True
        c = jd.company_info.name if jd.company_info else "未指定公司"
        print(f"[✓] 职位描述已加载: {jd.title} @ {c}")

    def generate_jd(self, title: str, industry: str,
                    experience_years: str = "", salary_range: str = "",
                    extra_info: str = "") -> str:
        return self.jd_generator.generate_jd(
            title=title, industry=industry,
            experience_years=experience_years,
            salary_range=salary_range, extra_info=extra_info)

    # ── Phase 2 ──
    def run_phase2_analysis(self, company_extra: str = "") -> Dict:
        print("\nPhase 2: 深度分析")
        if not self.resume or not self.jd:
            raise ValueError("请先加载简历和职位描述")
        print("[1/3] 行业研究员...")
        ip = self.industry_researcher.run(self.resume, self.jd, extra_context=company_extra)
        print("[2/3] 简历优化师...")
        rp = self.resume_optimizer.run(self.resume, self.jd, company_background=ip)
        print("[3/3] 面试教练...")
        cp = self.interview_coach.run(self.resume, self.jd, company_background=ip)
        self.analysis_results = {
            "industry_research_prompt": ip,
            "resume_optimization_prompt": rp,
            "interview_questions_prompt": cp,
        }
        self.state.analysis_done = True
        self.state.current_phase = "analysis"
        print("[✓] 深度分析完成")
        return self.analysis_results

    # ── Phase 3 ──
    def run_phase3_simulation(self) -> MockInterviewerAgent:
        print("\nPhase 3: 互动模拟")
        raw = self.analysis_results.get("interview_questions_prompt", "")
        parsed = self.interview_coach.parse_response(raw) if raw else []
        if not self._is_valid_question_set(parsed):
            self.questions = self._generate_contextual_questions()
        else:
            self.questions = parsed
        self.state.total_questions = len(self.questions)
        self.state.current_phase = "simulation"
        print(f"[✓] 已准备 {len(self.questions)} 个面试问题")
        return self.mock_interviewer

    def _is_valid_question_set(self, qs: List[InterviewQuestion]) -> bool:
        if not qs or len(qs) < 3:
            return False
        for q in qs:
            if not q.question or "完整的问题措辞" in q.question or "需引用简历" in q.question:
                return False
        return True

    # ── Phase 4 ──
    def run_phase4_report(self, output_path: str = None) -> str:
        print("\nPhase 4: 生成综合报告")
        comprehensive = self.mock_interviewer.format_comprehensive_report()
        self.report = InterviewReport(
            candidate_name=self.resume.name if self.resume else "未知",
            position=self.jd.title if self.jd else "未知",
            company=(self.jd.company_info.name if self.jd and self.jd.company_info else "未知"),
            questions=self.questions,
            evaluations=self.mock_interviewer.evaluations,
            overall_score=self._avg_score(),
        )
        self._update_summary()
        if output_path is None:
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            name = self.resume.name if self.resume else "unknown"
            from config import REPORTS_DIR
            output_path = os.path.join(REPORTS_DIR, f"interview_report_{name}_{ts}.md")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(comprehensive)
        self.state.report_generated = True
        self.state.current_phase = "report"
        print(f"[✓] 报告已保存: {output_path}")
        return comprehensive

    def _avg_score(self) -> float:
        evs = self.mock_interviewer.evaluations
        valid = [e.score for e in evs if e.score > 0]
        return sum(valid) / len(valid) if valid else 0.0

    def _update_summary(self) -> None:
        if not self.report:
            return
        s, imp = [], []
        for e in self.mock_interviewer.evaluations:
            s.extend(e.strengths); imp.extend(e.improvements)
        self.report.strengths_summary = list(set(s))[:5]
        self.report.improvement_areas = list(set(imp))[:5]
        sc = self.report.overall_score
        self.report.final_recommendation = (
            "强烈推荐" if sc >= 8 else "推荐" if sc >= 6 else
            "有条件推荐" if sc >= 4 else "暂不推荐")
        answered = len([e for e in self.report.evaluations if e.score > 0])
        self.report.summary = f"完成{answered}题，综合得分{sc:.1f}/10。"

    # ═══════════════════════════════════════════
    # 核心：上下文感知问题生成
    # ═══════════════════════════════════════════

    def _clean_text(self, s: str) -> str:
        """过滤二进制乱码，只保留可打印的中文/英文/数字/标点"""
        return re.sub(r'[^\u4e00-\u9fff\u3000-\u303f\uff00-\uffefa-zA-Z0-9\s.,;:!?()（）【】《》""''、。，；：！？…—+%=/\\\[\]{}@#&*\-]', '', s)

    def _is_garbled(self, s: str) -> bool:
        """判断文本是否为乱码（非可打印字符占比过高）"""
        if not s:
            return True
        clean = self._clean_text(s)
        return len(clean) < len(s) * 0.5 or len(clean) < 5

    def _generate_contextual_questions(self) -> List[InterviewQuestion]:
        """深度分析简历+JD，生成与岗位高度相关的问题"""
        position = (self.jd.title or "").strip()
        # 如果 position 太长（>30字）或包含序号标记，说明是JD正文而非职位名
        if len(position) > 30 or any(kw in position for kw in ["负责", "1、", "1.", "职责", "要求"]):
            # 尝试从raw_text中提取更短的职位名
            if self.jd and self.jd.raw_text:
                lines = [l.strip() for l in self.jd.raw_text.split("\n") if l.strip()]
                for l in lines:
                    l = self._clean_text(l)
                    if 2 < len(l) < 25 and not l[0].isdigit() and "岗位" not in l and "职责" not in l:
                        position = l
                        break
            if len(position) > 30:
                position = "该岗位"

        company = ""
        if self.jd and self.jd.company_info:
            company = (self.jd.company_info.name or "").strip()

        # ── 解析 JD ──
        jd_duties = []
        if self.jd:
            jd_duties = [self._clean_text(r) for r in self.jd.responsibilities if len(r) > 3 and not self._is_garbled(r)]

        # ── 解析简历 ──
        past_roles = []
        exp_lines = []
        if self.resume:
            raw = self.resume.raw_text or ""
            # 先清理可能的二进制乱码
            raw_clean = self._clean_text(raw)
            # 尝试按符号拆经历条目
            for m in ["●", "◆", "▸", "\n- ", "\n• "]:
                for p in raw_clean.split(m)[1:]:
                    line = p.strip().split("\n")[0].strip()
                    if 10 < len(line) < 200 and not line.startswith("#") and not self._is_garbled(line):
                        exp_lines.append(line)
            if not exp_lines:
                for line in raw_clean.split("\n"):
                    line = line.strip()
                    if len(line) > 12 and any(kw in line for kw in
                        ["负责", "主导", "参与", "完成", "实现", "提升", "增长",
                         "管理", "运营", "策划", "推动", "搭建", "GMV", "ROI", "%", "万"]):
                        if not self._is_garbled(line):
                            exp_lines.append(line)
            for exp in (self.resume.experience or []):
                role = f"{exp.title}@{exp.company}" if exp.company else exp.title
                if role:
                    past_roles.append(role)
                if exp.achievements:
                    exp_lines.extend([a for a in exp.achievements if len(a) > 5 and not self._is_garbled(a)])

        role_ctx = past_roles[0] if past_roles else ""
        company_str = company or "公司"

        # ── 角色分类 ──
        pos_lower = position.lower()
        is_tech = any(kw in pos_lower for kw in [
            "工程师", "开发", "架构", "前端", "后端", "算法", "数据科学",
            "dev", "engineer", "程序员", "测试", "运维", "sre"])
        is_ops = any(kw in pos_lower for kw in [
            "运营", "直播", "电商", "新媒体", "内容", "社群", "用户",
            "市场", "品牌", "媒介", "商务", "销售", "渠道", "客服",
            "主播", "短视频", "达人", "投放"])

        # ── 从 exp_lines 提取引用 ──
        def best_exp_line(keywords: List[str]) -> str:
            best = ""
            for line in exp_lines:
                score = sum(1 for k in keywords if k in line)
                if score > sum(1 for k in keywords if k in best):
                    best = line
            return best

        if is_ops:
            return self._ops_questions(position, company_str, role_ctx, jd_duties, exp_lines)
        elif is_tech:
            return self._tech_questions(position, company_str, role_ctx, exp_lines)
        else:
            return self._generic_questions(position, company_str, role_ctx, jd_duties)

    def _ops_questions(self, position, company, role_ctx, jd_duties, exp_lines):
        """运营/市场/电商类"""
        duties_str = "、".join(jd_duties[:3]) if jd_duties else f"{position}的核心工作"
        exp_ref = f"比如你在{role_ctx}期间，" if role_ctx else "结合你的经历，"

        # 尝试从简历中找到具体案例引用（过滤乱码）
        best_case = ""
        for kw in ["GMV", "ROI", "转化", "粉丝", "直播", "增长", "%", "万"]:
            for line in exp_lines:
                if kw in line and len(line) > len(best_case) and not self._is_garbled(line):
                    best_case = line
                    break
        # 截断过长的引用
        if best_case and len(best_case) > 80:
            best_case = best_case[:80]
        case_hint = f"（比如你简历中提到「{best_case}...」，可以展开讲讲）" if best_case and len(best_case) > 10 else ""

        return [
            InterviewQuestion(id="Q-b-1", type="behavioral", question=(
                f"你在{role_ctx or '过往工作中'}负责过哪些与{position}直接相关的业务？"
                f"请选一个你认为最成功的案例，具体说明：目标是什么、你做了哪些关键动作、"
                f"最终达成了怎样的量化成果（如GMV、转化率、粉丝增长、ROI等）。{case_hint}"
            ), ideal_answer_framework=(
                f"选1个最相关案例 → 用数据说明背景和目标 → 按时间线描述关键策略和动作 → "
                f"量化结果（GMV提升X%、粉丝增长Y万、ROI达Z）→ 方法论沉淀"
            ), evaluation_criteria=["案例与岗位相关性", "策略清晰度", "数据量化", "方法论"],
             difficulty="medium"),

            InterviewQuestion(id="Q-b-2", type="behavioral", question=(
                f"这份{position}岗位需要负责{duties_str}。{exp_ref}"
                f"请描述一次你在这些方向上遇到具体困难并解决的经历。"
                f"遇到的最大阻力是什么？你用了什么方法分析问题？如何推动落地的？"
            ), ideal_answer_framework=(
                "具体问题（越具体越好）→ 分析方法（看数据？调研？）→ 解决方案 → "
                "推进中的阻力和应对 → 最终效果 + 学到什么"
            ), evaluation_criteria=["问题识别", "分析方法", "推动力", "复盘"],
             difficulty="medium"),

            InterviewQuestion(id="Q-b-3", type="behavioral", question=(
                f"运营工作通常需要跨部门协作。请分享一次你需要推动多个角色配合"
                f"（如主播、供应链、设计、投放等）才能完成目标的经历。"
                f"过程中有没有推不动的情况？你是怎么处理的？从中学到了什么？"
            ), ideal_answer_framework=(
                "涉及哪些部门/角色，目标是什么 → 协作中的矛盾 → "
                "你的沟通策略（如何对齐利益）→ 结果 → 协作方法论"
            ), evaluation_criteria=["跨部门沟通", "利益平衡", "推动力", "结果导向"],
             difficulty="medium"),

            InterviewQuestion(id="Q-t-1", type="technical", question=(
                f"作为{position}，数据驱动决策是核心能力。{exp_ref}"
                f"请举一个你通过数据分析发现问题并推动优化的具体案例。"
                f"你关注了哪些核心指标？用了什么分析工具/方法？优化后效果如何？"
            ), ideal_answer_framework=(
                "业务场景和数据背景 → 核心指标和关注原因 → "
                "数据发现的insight（说出具体模式/异常，不是笼统说「下降了」）→ "
                "优化方案 → 执行后数据变化 → 你建立的数据驱动习惯"
            ), evaluation_criteria=["数据敏感度", "分析逻辑", "优化有效性", "量化结果"],
             difficulty="medium"),

            InterviewQuestion(id="Q-t-2", type="technical", question=(
                f"如果你入职{company}担任{position}，前30天你会如何快速了解业务并找到发力点？"
                f"请给出具体行动计划：你会看什么数据？找谁聊？优先做哪件事？"
            ), ideal_answer_framework=(
                "第1周：熟悉账号/直播间数据、竞品分析、团队摸底 → "
                "第2周：找出1-2个可快速优化的点（排品/话术/投放等）→ "
                "第3-4周：小范围验证、拿结果、建立信任"
            ), evaluation_criteria=["计划具体性", "优先级判断", "业务理解", "落地性"],
             difficulty="medium"),

            InterviewQuestion(id="Q-c-1", type="case", question=(
                f"假设你是{company}的{position}，下月有一个大促节点，"
                f"老板要求直播间GMV翻倍但预算只增加20%。"
                f"请给出完整思路：从哪几个维度拆解目标？具体做哪些动作？"
                f"如果中途数据不及预期怎么办？"
            ), ideal_answer_framework=(
                "GMV = 流量 × 转化率 × 客单价，逐项拆解提升空间 → "
                "流量：免费+付费+私域组合 → 转化：排品节奏、话术、氛围 → "
                "客单价：满减/搭售 → 执行节奏：预热-爆发-返场 → 应急预案"
            ), evaluation_criteria=["结构化拆解", "策略全面性", "数据思维", "风险意识"],
             difficulty="hard"),
        ]

    def _tech_questions(self, position, company, role_ctx, exp_lines):
        """技术类"""
        skills = "、".join(self.resume.skills.get("technical", [])[:5]) if self.resume else ""
        skill_ref = f"你的技能涉及{skills}。" if skills else ""
        exp_ref = f"在{role_ctx}期间，" if role_ctx else ""

        return [
            InterviewQuestion(id="Q-b-1", type="behavioral", question=(
                f"请描述一个你主导的技术项目。{exp_ref}"
                f"背景和技术挑战是什么？你的角色？最终结果？请给出性能指标或业务数据。"
            ), ideal_answer_framework="项目背景和规模 → 核心技术挑战 → 你的角色和决策 → 方案和实现 → 量化结果",
             evaluation_criteria=["项目复杂度", "技术决策", "个人贡献", "数据量化"], difficulty="medium"),

            InterviewQuestion(id="Q-b-2", type="behavioral", question=(
                f"请分享一次技术方案评审中与其他工程师有较大分歧的经历。"
                f"双方方案分别是什么？你如何推动最终决策？学到了什么？"
            ), ideal_answer_framework="分歧技术点 → 方案优劣对比 → 沟通方式(是否做了benchmark/PoC) → 结果 → 反思",
             evaluation_criteria=["技术判断力", "沟通方式", "数据驱动", "反思"], difficulty="medium"),

            InterviewQuestion(id="Q-b-3", type="behavioral", question=(
                f"描述一次线上紧急问题响应经历。如何定位？如何平衡修bug和业务影响？"
                f"事后做了哪些改进？"
            ), ideal_answer_framework="问题现象和影响 → 定位过程 → 修复和灰度策略 → 复盘和改进",
             evaluation_criteria=["应急能力", "定位效率", "风险控制", "工程改进"], difficulty="medium"),

            InterviewQuestion(id="Q-t-1", type="technical", question=(
                f"{skill_ref}请选一个你最擅长的技术领域，深入讲一个体现技术深度的项目。"
                f"做过什么技术选型？踩过什么坑？方案有什么独特之处？"
            ), ideal_answer_framework="技术领域概述 → 项目场景 → 挑战 → 方案对比和选择 → 实现细节 → 成果和方法论",
             evaluation_criteria=["技术深度", "方案对比", "工程落地", "经验沉淀"], difficulty="hard"),

            InterviewQuestion(id="Q-t-2", type="technical", question=(
                f"加入{company}负责{position}，入职30天如何规划？"
                f"先了解什么？找谁聊？从哪个模块入手？"
            ), ideal_answer_framework="第一周：代码/架构/部署 → 第二周：关键人1v1、痛点 → 第三四周：快速改进点",
             evaluation_criteria=["适应策略", "技术敏锐度", "沟通规划", "主动性"], difficulty="medium"),

            InterviewQuestion(id="Q-c-1", type="case", question=(
                f"作为{position}，一个重要服务P99延迟从50ms恶化到500ms，暂无用户投诉。"
                f"资源有限（你+1个初级工程师），如何分析根因、制定方案、推动解决？"
            ), ideal_answer_framework="问题界定和优先级 → 排查思路 → 根因假设 → 验证和修复 → 灰度上线 → 长期预防",
             evaluation_criteria=["排查逻辑", "技术深度", "风险管控", "工程素养"], difficulty="hard"),
        ]

    def _generic_questions(self, position, company, role_ctx, jd_duties):
        """通用岗位"""
        duties_str = "、".join(jd_duties[:3]) if jd_duties else f"{position}的核心工作"
        exp_ref = f"在{role_ctx}期间，" if role_ctx else ""
        d0 = jd_duties[0] if jd_duties else "关键指标"

        return [
            InterviewQuestion(id="Q-b-1", type="behavioral", question=(
                f"你{role_ctx or '过往'}最满意的一个成果是什么？它和{duties_str}有什么关联？"
                f"请具体描述背景、你的角色、关键动作和量化成果。"
            ), ideal_answer_framework="项目背景 → 角色 → 关键动作(按时间线) → 量化成果 → 方法论",
             evaluation_criteria=["项目相关性", "角色明确", "行动具体", "数据量化"], difficulty="medium"),

            InterviewQuestion(id="Q-b-2", type="behavioral", question=(
                f"这份{position}岗位的核心职责包括{duties_str}。{exp_ref}"
                f"请描述一个你在这些方向上遇到困难并解决的经历。用了什么方法？"
            ), ideal_answer_framework="具体困难 → 分析方法 → 解决方案 → 关键决策 → 结果和反思",
             evaluation_criteria=["问题分析", "方法运用", "执行力", "复盘"], difficulty="medium"),

            InterviewQuestion(id="Q-b-3", type="behavioral", question=(
                f"请分享一次你需要推动多人/多部门协作才能完成目标的经历。"
                f"遇到的最大协作困难是什么？如何解决的？"
            ), ideal_answer_framework="协作背景和涉及方 → 困难/冲突 → 沟通策略 → 结果 → 方法论",
             evaluation_criteria=["跨部门沟通", "推动力", "冲突解决", "结果导向"], difficulty="medium"),

            InterviewQuestion(id="Q-t-1", type="technical", question=(
                f"作为{position}，你认为最核心的3项专业能力是什么？"
                f"请用实际案例说明你在其中一项上的水平。"
            ), ideal_answer_framework="列3项能力并说明原因 → 选1项深入: 背景 → 行为 → 成果 → 持续提升",
             evaluation_criteria=["岗位理解", "专业深度", "案例匹配", "自我认知"], difficulty="medium"),

            InterviewQuestion(id="Q-t-2", type="technical", question=(
                f"如果你加入{company}担任{position}，请描述入职前30天的具体行动计划。"
                f"先了解什么？找谁聊？从哪件事开始？"
            ), ideal_answer_framework="周计划拆解 → 信息获取方式 → 关键人识别 → 30天里程碑",
             evaluation_criteria=["计划具体性", "业务理解", "优先级", "主动性"], difficulty="medium"),

            InterviewQuestion(id="Q-c-1", type="case", question=(
                f"假设你作为{position}，老板要求在{d0}上有明显突破，但资源没有明显增加。"
                f"你如何拆解目标、制定方案、推动执行？"
            ), ideal_answer_framework="目标拆解 → 资源盘点 → 优先级排序 → 执行策略 → 风险预案 → 检查点",
             evaluation_criteria=["结构化思维", "资源利用", "策略合理性", "风险意识"], difficulty="hard"),
        ]

    def get_workflow_status(self) -> Dict:
        return {
            "phase": self.state.current_phase,
            "resume_loaded": self.state.resume_loaded,
            "jd_loaded": self.state.jd_loaded,
            "questions_count": len(self.questions),
            "evaluations_count": len(self.mock_interviewer.evaluations),
            "average_score": self.state.average_score,
        }
