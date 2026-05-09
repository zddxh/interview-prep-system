"""
面试相关数据模型 — 面试问题、评估、报告、公司调研、工作流状态
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional
from datetime import datetime


# ═══════════════════════════════════════════
# 面试问题与评估
# ═══════════════════════════════════════════

@dataclass
class InterviewQuestion:
    id: str
    type: str  # "behavioral", "technical", "case"
    question: str
    ideal_answer_framework: str = ""
    evaluation_criteria: List[str] = field(default_factory=list)
    sample_strengths: List[str] = field(default_factory=list)
    difficulty: str = "medium"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "type": self.type,
            "question": self.question,
            "ideal_answer_framework": self.ideal_answer_framework,
            "evaluation_criteria": self.evaluation_criteria,
            "sample_strengths": self.sample_strengths,
            "difficulty": self.difficulty,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "InterviewQuestion":
        return cls(
            id=data.get("id", ""),
            type=data.get("type", ""),
            question=data.get("question", ""),
            ideal_answer_framework=data.get("ideal_answer_framework", ""),
            evaluation_criteria=data.get("evaluation_criteria", []),
            sample_strengths=data.get("sample_strengths", []),
            difficulty=data.get("difficulty", "medium"),
        )


@dataclass
class Evaluation:
    question_id: str
    score: int  # 1-10
    feedback: str = ""
    strengths: List[str] = field(default_factory=list)
    improvements: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "question_id": self.question_id,
            "score": self.score,
            "feedback": self.feedback,
            "strengths": self.strengths,
            "improvements": self.improvements,
        }


@dataclass
class InterviewReport:
    candidate_name: str = ""
    position: str = ""
    company: str = ""
    generated_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M"))
    questions: List[InterviewQuestion] = field(default_factory=list)
    evaluations: List[Evaluation] = field(default_factory=list)
    overall_score: float = 0.0
    summary: str = ""
    strengths_summary: List[str] = field(default_factory=list)
    improvement_areas: List[str] = field(default_factory=list)
    final_recommendation: str = ""

    def calculate_overall_score(self) -> float:
        if not self.evaluations:
            return 0.0
        return sum(e.score for e in self.evaluations) / len(self.evaluations)

    def to_dict(self) -> dict:
        return {
            "candidate_name": self.candidate_name,
            "position": self.position,
            "company": self.company,
            "generated_at": self.generated_at,
            "questions": [q.to_dict() for q in self.questions],
            "evaluations": [e.to_dict() for e in self.evaluations],
            "overall_score": self.overall_score,
            "summary": self.summary,
            "strengths_summary": self.strengths_summary,
            "improvement_areas": self.improvement_areas,
            "final_recommendation": self.final_recommendation,
        }

    def to_markdown(self) -> str:
        lines = [
            f"# 模拟面试评估报告",
            f"",
            f"**候选人**: {self.candidate_name}",
            f"**应聘职位**: {self.position}",
            f"**公司**: {self.company}",
            f"**生成时间**: {self.generated_at}",
            f"",
            f"---",
            f"",
            f"## 综合评分",
            f"",
            f"**总分**: {self.overall_score:.1f}/10",
            f"",
            f"## 问题清单",
            f"",
        ]

        for q in self.questions:
            lines.append(f"### {q.id}. [{q.type.upper()}] {q.question}")
            lines.append(f"")
            lines.append(f"**理想答案框架**:")
            lines.append(f"{q.ideal_answer_framework}")
            lines.append(f"")

            eval_result = next(
                (e for e in self.evaluations if e.question_id == q.id), None
            )
            if eval_result:
                lines.append(f"**候选人回答评分**: {eval_result.score}/10")
                if eval_result.feedback:
                    lines.append(f"**反馈**: {eval_result.feedback}")
                if eval_result.strengths:
                    lines.append(f"**亮点**: " + ", ".join(eval_result.strengths))
                if eval_result.improvements:
                    lines.append(f"**改进建议**: " + ", ".join(eval_result.improvements))
            lines.append(f"")

        lines.extend([
            f"---",
            f"",
            f"## 总结",
            f"",
            f"{self.summary}",
            f"",
        ])

        if self.strengths_summary:
            lines.append(f"**优势**: " + ", ".join(self.strengths_summary))
            lines.append(f"")

        if self.improvement_areas:
            lines.append(f"**待改进**: " + ", ".join(self.improvement_areas))
            lines.append(f"")

        if self.final_recommendation:
            lines.append(f"**最终建议**: {self.final_recommendation}")
            lines.append(f"")

        return "\n".join(lines)


# ═══════════════════════════════════════════
# 分析报告相关
# ═══════════════════════════════════════════

@dataclass
class CompanyResearch:
    """公司调研结果"""
    company_name: str = ""
    industry: str = ""
    # 速读画像
    quick_profile: Dict[str, str] = field(default_factory=dict)
    # 深度分析
    business_analysis: str = ""
    strategy_analysis: str = ""
    competition_analysis: str = ""
    culture_analysis: str = ""
    # 机会与挑战
    opportunities: List[str] = field(default_factory=list)
    challenges: List[str] = field(default_factory=list)
    # 深度问题
    deep_questions: List[Dict] = field(default_factory=list)
    # 行业热点
    hot_topics: List[Dict] = field(default_factory=list)
    # 原始报告
    raw_report: str = ""


@dataclass
class ResumeAnalysisReport:
    """简历优化分析报告"""
    # 匹配度总结
    overall_match: float = 0.0
    skill_match: float = 0.0
    experience_match: float = 0.0
    culture_match: float = 0.0
    # 公司分析
    company_analysis: Dict[str, str] = field(default_factory=dict)
    hiring_purpose: Dict[str, str] = field(default_factory=dict)
    # 匹配矩阵
    match_matrix: List[Dict] = field(default_factory=list)
    # 优势与差距
    strengths: List[str] = field(default_factory=list)
    gaps: List[str] = field(default_factory=list)
    challenge_points: List[str] = field(default_factory=list)
    # STAR示例
    star_examples: List[Dict] = field(default_factory=list)
    # 优化建议
    suggestions: List[str] = field(default_factory=list)
    priority_matrix: List[Dict] = field(default_factory=list)
    # 原始报告
    raw_report: str = ""


@dataclass
class WorkflowState:
    """工作流状态追踪"""
    current_phase: str = "idle"  # idle / collection / analysis / simulation / report
    resume_loaded: bool = False
    jd_loaded: bool = False
    jd_generated: bool = False
    company_researched: bool = False
    analysis_done: bool = False
    interview_done: bool = False
    report_generated: bool = False
    # 统计
    total_questions: int = 0
    answered_questions: int = 0
    average_score: float = 0.0
    # 时间戳
    started_at: str = ""
    completed_at: str = ""
