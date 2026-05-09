"""
模拟面试官 Agent — 专业交互式面试模拟
- 四维度评分（内容完整性30%/结构清晰度25%/具体性25%/深度反思20%）
- 逐题亮点提炼 + 改进建议 + 参考答案框架对比
- 综合评估报告（含雷达图、优势总结、成长领域、行动计划）
"""
import os
import json
import time
from typing import List, Dict, Optional, Any
from dataclasses import dataclass, field

from models import Resume, JobDescription, InterviewQuestion, Evaluation


@dataclass
class DetailedEvaluation:
    """详细的逐题评估（四维度评分）"""
    question_id: str = ""
    question_text: str = ""
    question_type: str = ""
    # 四维度评分
    score_completeness: int = 0   # 内容完整性 30%
    score_structure: int = 0      # 结构清晰度 25%
    score_specificity: int = 0    # 具体性 25%
    score_depth: int = 0          # 深度/反思 20%
    weighted_score: float = 0.0   # 加权综合得分
    # 定性反馈
    highlights: List[str] = field(default_factory=list)
    improvements: List[str] = field(default_factory=list)
    answer_summary: str = ""       # 候选人回答结构归纳
    ideal_structure: str = ""      # 理想回答结构
    gap_analysis: str = ""         # 主要差距
    upgrade_tip: str = ""          # 升级技巧
    # 原始回答
    candidate_answer: str = ""


@dataclass
class ComprehensiveReport:
    """综合评估报告"""
    candidate_name: str = ""
    position: str = ""
    company: str = ""
    interview_date: str = ""
    duration_minutes: int = 0
    total_questions: int = 0
    answered_questions: int = 0
    # 总分
    average_score: float = 0.0
    overall_grade: str = ""
    # 维度汇总
    avg_completeness: float = 0.0
    avg_structure: float = 0.0
    avg_specificity: float = 0.0
    avg_depth: float = 0.0
    # 总结
    core_strengths: List[str] = field(default_factory=list)
    growth_areas: List[str] = field(default_factory=list)
    short_term_actions: List[str] = field(default_factory=list)
    mid_term_actions: List[str] = field(default_factory=list)
    long_term_habits: List[str] = field(default_factory=list)
    recommendation_level: str = ""
    recommendation_reason: str = ""
    top_reminders: List[str] = field(default_factory=list)
    # 详细评估
    detailed_evaluations: List[DetailedEvaluation] = field(default_factory=list)


class MockInterviewerAgent:
    """模拟面试官 Agent — 交互式面试体验"""

    def __init__(self):
        prompt_path = os.path.join(
            os.path.dirname(__file__), "..", "prompts", "mock_interviewer.txt"
        )
        with open(prompt_path, "r", encoding="utf-8") as f:
            self.prompt_template = f.read()

        # 面试状态
        self.current_question_index: int = 0
        self.questions: List[InterviewQuestion] = []
        self.evaluations: List[Evaluation] = []  # 兼容旧接口
        self.detailed_evaluations: List[DetailedEvaluation] = []
        self.conversation_history: List[Dict] = []
        self.interview_start_time: float = 0
        self.candidate_name: str = ""
        self.position: str = ""

    # ═══════════════════════════════════════════
    # 面试流程控制
    # ═══════════════════════════════════════════

    def start_interview(
        self,
        questions: List[InterviewQuestion],
        candidate_name: str,
        position: str,
    ) -> str:
        """
        开始模拟面试 — 输出开场白

        Args:
            questions: 面试问题列表
            candidate_name: 候选人姓名
            position: 应聘职位

        Returns:
            开场白文本
        """
        self.questions = questions
        self.current_question_index = 0
        self.evaluations = []
        self.detailed_evaluations = []
        self.conversation_history = []
        self.interview_start_time = time.time()
        self.candidate_name = candidate_name
        self.position = position

        # 统计问题类型
        type_counts = {"behavioral": 0, "technical": 0, "case": 0}
        for q in questions:
            t = q.type
            if t in type_counts:
                type_counts[t] += 1

        intro = (
            f"{'=' * 60}\n"
            f"  你好{candidate_name}，我是今天的模拟面试官。\n"
            f"{'=' * 60}\n\n"
            f"在正式开始之前，简单介绍一下今天的流程：\n\n"
            f"  📋 共 {len(questions)} 个问题（{type_counts['behavioral']} 行为面试 · "
            f"{type_counts['technical']} 技术问题 · {type_counts['case']} 案例分析）\n\n"
            f"  📊 每题回答后给出四维度评分和具体反馈\n"
            f"  🏆 全部完成后输出综合评估报告\n\n"
            f"你可以随时输入以下指令：\n"
            f"  · 「跳过」进入下一题\n"
            f"  · 「重答」重新回答当前题\n"
            f"  · 「提示」获取回答框架线索\n"
            f"  · 「结束」提前终止并查看已完成的评估\n\n"
            f"准备好了吗？那我们开始。\n\n"
            f"{'=' * 60}\n\n"
        )

        return intro

    def get_next_question(self) -> Optional[str]:
        """获取下一个问题"""
        if self.current_question_index >= len(self.questions):
            return None

        q = self.questions[self.current_question_index]
        self.conversation_history.append({
            "role": "interviewer",
            "content": q.question,
            "timestamp": time.time(),
        })

        type_labels = {
            "behavioral": "行为面试",
            "technical": "技术问题",
            "case": "案例分析",
        }
        type_label = type_labels.get(q.type, q.type)

        difficulty_labels = {
            "easy": "基础",
            "medium": "中等",
            "hard": "挑战",
        }
        diff_label = difficulty_labels.get(q.difficulty, "")

        question_text = (
            f"{'-' * 50}\n"
            f"📌 第 {self.current_question_index + 1}/{len(self.questions)} 题 "
            f"| {type_label} | 难度: {diff_label}\n"
            f"{'-' * 50}\n\n"
            f"{q.question}\n\n"
        )

        if self.current_question_index == 0:
            question_text += (
                f"💡 提示: 请使用 STAR 原则（情境-任务-行动-结果）组织你的回答。\n"
            )

        return question_text

    def evaluate_answer(self, answer: str) -> str:
        """
        评估候选人回答 — 四维度评分 + 结构化反馈

        Args:
            answer: 候选人的回答文本

        Returns:
            格式化的评估反馈
        """
        if self.current_question_index >= len(self.questions):
            return "面试已全部完成。输入任意内容查看综合报告。"

        q = self.questions[self.current_question_index]

        # 记录对话
        self.conversation_history.append({
            "role": "candidate",
            "content": answer,
            "timestamp": time.time(),
        })

        # 执行四维度评估
        detailed = self._evaluate_with_dimensions(q, answer)

        # 保存 — 如果是回跳重答，覆盖已有评估；否则追加
        eval_idx = self._eval_by_qid(q.id)
        new_eval = Evaluation(
            question_id=q.id,
            score=round(detailed.weighted_score),
            feedback=self._format_improvements_summary(detailed),
            strengths=detailed.highlights,
            improvements=detailed.improvements,
        )
        if eval_idx >= 0:
            self.detailed_evaluations[eval_idx] = detailed
            self.evaluations[eval_idx] = new_eval
        else:
            self.detailed_evaluations.append(detailed)
            self.evaluations.append(new_eval)

        # 生成反馈文本
        feedback = self._format_feedback(detailed)

        self.current_question_index += 1

        # 下一题提示
        if self.current_question_index < len(self.questions):
            feedback += "\n按回车继续下一题，或输入「跳过/重答/结束」\n"
        else:
            feedback += (
                f"\n{'=' * 60}\n"
                f"  🎉 所有问题已完成！\n"
                f"{'=' * 60}\n\n"
                f"输入任意内容查看综合评估报告，或输入「结束」退出。\n"
            )

        return feedback

    def skip_question(self) -> Optional[str]:
        """跳过当前问题"""
        if self.current_question_index >= len(self.questions):
            return None

        q = self.questions[self.current_question_index]

        # 记录空评估
        skipped = DetailedEvaluation(
            question_id=q.id or f"Q{self.current_question_index + 1}",
            question_text=q.question,
            question_type=q.type,
            score_completeness=0,
            score_structure=0,
            score_specificity=0,
            score_depth=0,
            weighted_score=0.0,
            candidate_answer="[未回答]",
        )
        self.detailed_evaluations.append(skipped)
        self.evaluations.append(Evaluation(
            question_id=q.id,
            score=0,
            feedback="未回答",
            strengths=[],
            improvements=["建议后续补充此题准备"],
        ))

        self.current_question_index += 1

        skip_msg = f"⏭ 已跳过第 {self.current_question_index} 题。\n\n"

        if self.current_question_index < len(self.questions):
            return skip_msg + (self.get_next_question() or "")
        else:
            return skip_msg + "所有问题已完成。\n"

    def retry_question(self) -> str:
        """允许重新回答当前题"""
        # 不增加索引，只需重新提示
        if self.current_question_index < len(self.questions):
            q = self.questions[self.current_question_index]
            return (
                f"🔄 请重新回答本题：\n\n"
                f"{q.question}\n\n"
                f"（之前的回答已清除，请再次作答）\n"
            )
        return "所有问题已完成。"

    def give_hint(self) -> str:
        """给出当前问题的回答框架提示"""
        if self.current_question_index >= len(self.questions):
            return "所有问题已完成。"

        q = self.questions[self.current_question_index]

        hints = {
            "behavioral": (
                "💡 回答框架提示 (STAR):\n"
                "  S (Situation) - 描述当时的背景和复杂性\n"
                "  T (Task) - 你的角色和具体职责\n"
                "  A (Action) - 你采取的关键行动（使用强动词：主导/设计/推动/优化）\n"
                "  R (Result) - 量化的成果和影响（提升X%、节省Y万）\n\n"
                "请使用这个框架重新组织你的回答。"
            ),
            "technical": (
                "💡 回答框架提示:\n"
                "  1. 先简要概述你的技术理解和定位（30秒）\n"
                "  2. 用具体项目案例说明（1-2分钟）\n"
                "  3. 分享你在这个过程中学到的方法论或教训\n"
                "  4. 关联到该岗位的实际需求\n\n"
                "请基于这个结构组织你的回答。"
            ),
            "case": (
                "💡 回答框架提示:\n"
                "  1. 先确认你理解的问题边界和约束条件\n"
                "  2. 提出2-3个可选的解决思路\n"
                "  3. 选择最优方案并说明理由\n"
                "  4. 制定具体的执行步骤\n"
                "  5. 定义成功指标和风险预案\n\n"
                "请使用这个框架逐步分析。"
            ),
        }

        return hints.get(q.type, hints["behavioral"])

    def is_complete(self) -> bool:
        """检查面试是否完成"""
        return self.current_question_index >= len(self.questions)

    def _eval_by_qid(self, question_id: str) -> int:
        """根据 question_id 查找在 detailed_evaluations 中的索引，未找到返回 -1"""
        for i, ev in enumerate(self.detailed_evaluations):
            if ev.question_id == question_id:
                return i
        return -1

    def _format_question(self, index: int) -> str:
        """纯格式化一个问题（不修改状态），用于跳转回显"""
        q = self.questions[index]

        type_labels = {
            "behavioral": "行为面试",
            "technical": "技术问题",
            "case": "案例分析",
        }
        type_label = type_labels.get(q.type, q.type)

        difficulty_labels = {
            "easy": "基础",
            "medium": "中等",
            "hard": "挑战",
        }
        diff_label = difficulty_labels.get(q.difficulty, "")

        question_text = (
            f"{'-' * 50}\n"
            f"📌 第 {index + 1}/{len(self.questions)} 题 "
            f"| {type_label} | 难度: {diff_label}\n"
            f"{'-' * 50}\n\n"
            f"{q.question}\n\n"
        )

        if index == 0:
            question_text += (
                f"💡 提示: 请使用 STAR 原则（情境-任务-行动-结果）组织你的回答。\n"
            )

        return question_text

    def jump_to_question(self, index: int) -> dict:
        """跳转到指定题目（用于回跳修改）

        Args:
            index: 0-based 题目序号

        Returns:
            dict: {question_index, total, question_text, previous_answer,
                   previous_feedback, question_type, question_id}
        """
        if index < 0 or index >= len(self.questions):
            return {"error": f"无效的题目序号（有效范围: 1-{len(self.questions)}）"}

        self.current_question_index = index
        q = self.questions[index]
        qid = q.id

        prev_answer = ""
        prev_feedback = ""

        eval_idx = self._eval_by_qid(qid)
        if eval_idx >= 0:
            de = self.detailed_evaluations[eval_idx]
            if de.candidate_answer and de.candidate_answer != "[未回答]":
                prev_answer = de.candidate_answer
            if de.weighted_score > 0:
                prev_feedback = self._format_feedback_with_index(de, index)

        return {
            "question_index": index,
            "total": len(self.questions),
            "question_text": self._format_question(index),
            "question_type": q.type,
            "question_id": qid,
            "previous_answer": prev_answer,
            "previous_feedback": prev_feedback,
        }

    def get_question_states(self) -> list:
        """返回所有题目的状态列表，供前端导航栏使用

        Returns:
            [{index, question_id, type, status, score}, ...]
            status: 'pending' | 'answered' | 'skipped' | 'current'
        """
        states = []
        for i, q in enumerate(self.questions):
            eval_idx = self._eval_by_qid(q.id)
            if i == self.current_question_index and not self.is_complete():
                status = "current"
            elif eval_idx >= 0:
                de = self.detailed_evaluations[eval_idx]
                if de.candidate_answer == "[未回答]":
                    status = "skipped"
                else:
                    status = "answered"
            else:
                status = "pending"

            score = None
            if eval_idx >= 0 and self.detailed_evaluations[eval_idx].weighted_score > 0:
                score = self.detailed_evaluations[eval_idx].weighted_score

            states.append({
                "index": i,
                "question_id": q.id,
                "type": q.type,
                "status": status,
                "score": score,
            })
        return states

    # ═══════════════════════════════════════════
    # 四维度评估引擎
    # ═══════════════════════════════════════════

    def _evaluate_with_dimensions(
        self, question: InterviewQuestion, answer: str
    ) -> DetailedEvaluation:
        """执行四维度评分评估"""

        ev = DetailedEvaluation(
            question_id=question.id or f"Q{self.current_question_index + 1}",
            question_text=question.question,
            question_type=question.type,
            candidate_answer=answer,
        )

        # 维度1：内容完整性 (30%) — 是否覆盖问题核心
        ev.score_completeness = self._rate_completeness(question, answer)

        # 维度2：结构清晰度 (25%) — 是否有逻辑结构
        ev.score_structure = self._rate_structure(answer)

        # 维度3：具体性 (25%) — 是否有具体案例/数据/细节
        ev.score_specificity = self._rate_specificity(answer)

        # 维度4：深度/反思 (20%) — 是否有方法论提炼和反思
        ev.score_depth = self._rate_depth(answer)

        # 加权计算
        ev.weighted_score = round(
            ev.score_completeness * 0.30 +
            ev.score_structure * 0.25 +
            ev.score_specificity * 0.25 +
            ev.score_depth * 0.20,
            1
        )

        # 生成定性反馈
        self._generate_qualitative_feedback(ev, question, answer)

        return ev

    def _rate_completeness(self, question: InterviewQuestion, answer: str) -> int:
        """评估内容完整性"""
        score = 4  # 起始分

        answer_len = len(answer)

        if answer_len < 50:
            return 2
        if answer_len > 100:
            score += 1
        if answer_len > 300:
            score += 1
        if answer_len > 600:
            score += 1

        # 检查是否直接回答了问题的核心
        question_keywords = set(question.question.lower().split())
        # 去掉常见词
        common_words = {"的", "是", "你", "了", "在", "和", "有", "我", "不", "这", "也", "就", "都", "吗"}
        question_keywords -= common_words

        matched_keywords = sum(
            1 for kw in question_keywords
            if len(kw) > 1 and kw in answer.lower()
        )
        if matched_keywords >= 3:
            score += 1
        if matched_keywords >= 6:
            score += 1

        return min(10, max(1, score))

    def _rate_structure(self, answer: str) -> int:
        """评估结构清晰度"""
        score = 4

        answer_lower = answer.lower()

        # 检测STAR元素
        if any(kw in answer_lower for kw in ["情况", "背景", "当时", "之前"]):
            score += 1
        if any(kw in answer_lower for kw in ["任务", "目标", "职责", "角色", "我负责"]):
            score += 1
        if any(kw in answer_lower for kw in ["行动", "我采取", "我做了", "我决定", "推动", "主导"]):
            score += 1
        if any(kw in answer_lower for kw in ["结果", "最终", "达成", "实现", "完成", "因此", "所以"]):
            score += 1

        # 检测结构化标记
        structure_markers = ["第一", "第二", "第三", "首先", "其次", "最后", "总之", "总结"]
        marker_count = sum(1 for m in structure_markers if m in answer)
        if marker_count >= 1:
            score += 1
        if marker_count >= 3:
            score += 1

        return min(10, max(1, score))

    def _rate_specificity(self, answer: str) -> int:
        """评估具体性"""
        score = 4

        # 检测量化数据
        import re
        numbers = re.findall(r'\d+', answer)
        if len(numbers) >= 2:
            score += 1
        if len(numbers) >= 5:
            score += 1

        # 检测百分比
        if "%" in answer:
            score += 1

        # 检测具体指标词
        metrics = ["提升", "降低", "减少", "增加", "万", "亿", "人", "天", "周", "月",
                   "次/", "阶段", "版本", "用户", "客户"]
        metric_count = sum(1 for m in metrics if m in answer)
        if metric_count >= 2:
            score += 1
        if metric_count >= 5:
            score += 1

        # 检测具体的技术/工具名
        tech_indicators = ["github", "jira", "confluence", "slack", "docker",
                           "k8s", "aws", "mysql", "redis"]
        if any(t in answer.lower() for t in tech_indicators):
            score += 1

        return min(10, max(1, score))

    def _rate_depth(self, answer: str) -> int:
        """评估深度和反思"""
        score = 4

        # 方法论词
        reflection_words = ["方法论", "教训", "反思", "复盘", "总结", "规律", "模式",
                            "原因", "改进", "优化", "迭代", "学习到", "意识到", "此后",
                            "经验", "沉淀", "体系", "框架"]
        reflection_count = sum(1 for r in reflection_words if r in answer)
        if reflection_count >= 1:
            score += 1
        if reflection_count >= 3:
            score += 2
        if reflection_count >= 5:
            score += 1

        # 抽象思维层级
        abstraction_words = ["本质", "核心", "关键", "根因", "根本", "深层次",
                             "系统性", "整体", "长远"]
        if any(a in answer for a in abstraction_words):
            score += 1

        # 平衡视角（正反两面）
        if any(w in answer for w in ["但是", "然而", "不过", "另一方面", "同时", "权衡"]):
            score += 1

        return min(10, max(1, score))

    def _generate_qualitative_feedback(
        self,
        ev: DetailedEvaluation,
        question: InterviewQuestion,
        answer: str,
    ) -> None:
        """基于评分生成定性反馈"""

        weighted = ev.weighted_score

        # 亮点提炼
        if ev.score_completeness >= 7:
            ev.highlights.append("回答覆盖了问题的核心点，内容比较完整")
        if ev.score_structure >= 7:
            ev.highlights.append("回答结构清晰，逻辑层次分明")
        if ev.score_specificity >= 7:
            ev.highlights.append("有具体案例和数据支撑，回答有说服力")
        if ev.score_depth >= 7:
            ev.highlights.append("体现了深度的思考和经验沉淀")

        # 如果总体优秀
        if weighted >= 8 and not ev.highlights:
            ev.highlights.append("整体回答质量较高，展现出了扎实的专业能力")

        # 回答结构归纳
        structure_indicators = []
        if any(kw in answer for kw in ["情况", "背景", "当时"]):
            structure_indicators.append("S(情境)")
        if any(kw in answer for kw in ["任务", "目标", "我的职责"]):
            structure_indicators.append("T(任务)")
        if any(kw in answer for kw in ["行动", "我做了", "我决定"]):
            structure_indicators.append("A(行动)")
        if any(kw in answer for kw in ["结果", "最终", "达成"]):
            structure_indicators.append("R(结果)")

        if structure_indicators:
            ev.answer_summary = f"使用了 {' → '.join(structure_indicators)} 的结构"
        else:
            ev.answer_summary = "回答以平铺叙述为主，未使用明显结构化框架"

        ev.ideal_structure = (
            "完整的 STAR 结构：S(情境背景) → T(任务角色) → "
            "A(具体行动，使用强动词) → R(量化成果，体现影响)"
        )

        # 差距分析
        if weighted >= 8:
            ev.gap_analysis = "回答整体质量高，与理想框架接近。可以进一步增强量化数据的密度。"
        elif weighted >= 6:
            ev.gap_analysis = (
                "回答基本完整，但在结构清晰度和具体性上还有提升空间。"
                "建议用更明确的 STAR 标签分隔各部分。"
            )
        else:
            ev.gap_analysis = (
                "回答与理想框架存在较大差距。建议先按 STAR 框架列出要点再展开，"
                "并补充具体的经历细节和量化成果。"
            )

        # 改进建议
        if ev.score_structure < 7:
            ev.improvements.append(
                "回答结构可以更清晰 → 用「首先/其次/最后」或明确的 STAR 标签分隔各部分"
            )
        if ev.score_specificity < 7:
            ev.improvements.append(
                "需要更多具体细节 → 补充项目名称、团队规模、具体数据和量化成果"
            )
        if ev.score_depth < 7:
            ev.improvements.append(
                "缺少深度反思 → 在回答末尾增加一段你的方法论总结或改进复盘"
            )
        if len(answer) < 100:
            ev.improvements.append(
                "回答过于简短 → 建议至少展开到150-300字，包含完整的STAR要素"
            )

        # 升级技巧
        tips = {
            "behavioral": (
                "💡 升级技巧: 在每个STAR要素之间用1秒停顿（面试中可自然过渡），"
                "让面试官清晰感受到结构化的思维方式。"
            ),
            "technical": (
                "💡 升级技巧: 用「我理解这个问题可以分成三个层面来看...」开头，"
                "先展示你的框架思维，再深入具体细节。"
            ),
            "case": (
                "💡 升级技巧: 先用30秒复述你对问题的理解（确认边界条件），"
                "然后说「我会从以下三个方面来分析...」，展现结构化思维。"
            ),
        }
        ev.upgrade_tip = tips.get(question.type, tips["behavioral"])

    # ═══════════════════════════════════════════
    # 反馈格式化
    # ═══════════════════════════════════════════

    def _format_feedback(self, ev: DetailedEvaluation) -> str:
        """格式化逐题评估反馈"""
        return self._format_feedback_with_index(ev, self.current_question_index)

    def _format_feedback_with_index(self, ev: DetailedEvaluation, index: int) -> str:
        """格式化逐题评估反馈（显式指定题号）"""

        # 评分等级标签
        grade = self._get_grade_label(ev.weighted_score)

        lines = [
            "",
            "─" * 50,
            f"📊 第 {index + 1} 题评估",
            "─" * 50,
            "",
            f"**问题**: {ev.question_text}",
            f"**类型**: {ev.question_type}",
            "",
            "### 📈 评分详情",
            "",
            "| 维度 | 得分 | 满分 | 简评 |",
            "|------|------|------|------|",
            f"| 内容完整性 | {ev.score_completeness} | 10 | {'充分' if ev.score_completeness >= 7 else '可加强'} |",
            f"| 结构清晰度 | {ev.score_structure} | 10 | {'清晰' if ev.score_structure >= 7 else '可优化'} |",
            f"| 具体性 | {ev.score_specificity} | 10 | {'具体' if ev.score_specificity >= 7 else '可补充'} |",
            f"| 深度/反思 | {ev.score_depth} | 10 | {'有深度' if ev.score_depth >= 7 else '可深化'} |",
            f"| **综合得分** | **{ev.weighted_score}** | **10** | **{grade}** |",
            "",
        ]

        if ev.highlights:
            lines.append("### ✅ 亮点")
            for i, h in enumerate(ev.highlights, 1):
                lines.append(f"{i}. {h}")
            lines.append("")

        if ev.improvements:
            lines.append("### 🔧 改进建议")
            for i, imp in enumerate(ev.improvements, 1):
                lines.append(f"{i}. {imp}")
            lines.append("")

        lines.append("### 📖 回答框架对比")
        lines.append(f"- **你的结构**: {ev.answer_summary}")
        lines.append(f"- **理想结构**: {ev.ideal_structure}")
        lines.append(f"- **差距**: {ev.gap_analysis}")
        lines.append("")

        lines.append(f"{ev.upgrade_tip}")
        lines.append("")

        return "\n".join(lines)

    def _format_improvements_summary(self, ev: DetailedEvaluation) -> str:
        """生成简短的改进摘要"""
        parts = []
        if ev.improvements:
            parts.append("改进: " + "; ".join(ev.improvements[:2]))
        if ev.gap_analysis:
            parts.append(ev.gap_analysis[:100])
        return " | ".join(parts)

    def _get_grade_label(self, score: float) -> str:
        """获取评分等级标签"""
        if score >= 9:
            return "卓越 ⭐⭐⭐"
        elif score >= 7:
            return "优秀 ⭐⭐"
        elif score >= 5:
            return "合格 ⭐"
        elif score >= 3:
            return "薄弱"
        else:
            return "未达标"

    # ═══════════════════════════════════════════
    # 综合报告
    # ═══════════════════════════════════════════

    def get_comprehensive_report(self) -> ComprehensiveReport:
        """生成综合评估报告"""
        report = ComprehensiveReport(
            candidate_name=self.candidate_name,
            position=self.position,
            interview_date=time.strftime("%Y-%m-%d %H:%M"),
            duration_minutes=int((time.time() - self.interview_start_time) / 60),
            total_questions=len(self.questions),
            answered_questions=sum(1 for e in self.detailed_evaluations if e.weighted_score > 0),
        )

        if not self.detailed_evaluations:
            report.average_score = 0.0
            report.recommendation_level = "数据不足"
            return report

        valid_evals = [e for e in self.detailed_evaluations if e.weighted_score > 0]

        if valid_evals:
            report.average_score = round(
                sum(e.weighted_score for e in valid_evals) / len(valid_evals), 1
            )
            report.avg_completeness = round(
                sum(e.score_completeness for e in valid_evals) / len(valid_evals), 1
            )
            report.avg_structure = round(
                sum(e.score_structure for e in valid_evals) / len(valid_evals), 1
            )
            report.avg_specificity = round(
                sum(e.score_specificity for e in valid_evals) / len(valid_evals), 1
            )
            report.avg_depth = round(
                sum(e.score_depth for e in valid_evals) / len(valid_evals), 1
            )

        # 综合等级
        report.overall_grade = self._get_grade_label(report.average_score)

        # 核心优势（所有评估中重复出现的亮点）
        all_highlights = []
        for ev in valid_evals:
            all_highlights.extend(ev.highlights)
        from collections import Counter
        highlight_counts = Counter(all_highlights)
        report.core_strengths = [h for h, _ in highlight_counts.most_common(3)]

        # 成长领域（最常出现的改进建议）
        all_improvements = []
        for ev in valid_evals:
            all_improvements.extend(ev.improvements)
        imp_counts = Counter(all_improvements)
        report.growth_areas = [i for i, _ in imp_counts.most_common(3)]

        # 行动计划
        weak_dimension = min(
            [("completeness", report.avg_completeness),
             ("structure", report.avg_structure),
             ("specificity", report.avg_specificity),
             ("depth", report.avg_depth)],
            key=lambda x: x[1]
        )

        action_map = {
            "completeness": [
                "练习：用STAR框架列出每个核心经历的4个要素",
                "准备：为每段经历准备3个不同的故事版本（精简版/标准版/详细版）",
            ],
            "structure": [
                "练习：用手机录下自己的回答，回放检查是否使用了结构化框架",
                "准备：为每个常见问题类型准备一个固定的开头句式",
            ],
            "specificity": [
                "准备：为每段经历补充至少2个量化数据（如提升X%、节省Y万）",
                "练习：在描述中加入项目名称、团队规模、技术栈等具体细节",
            ],
            "depth": [
                "准备：每段经历末尾增加一段「反思」——你学到了什么，如果重做会怎样改进",
                "阅读：了解行业最佳实践，形成对比视角",
            ],
        }

        report.short_term_actions = action_map.get(weak_dimension[0], ["针对性练习薄弱维度"])[:2]

        report.mid_term_actions = [
            "完成3次完整的模拟面试练习，每次间隔至少1天进行复盘",
            "针对目标岗位的JD逐条准备对应的经历案例",
        ]

        report.long_term_habits = [
            "建立个人「经历案例库」：每完成一个重要项目，用STAR原则记录下来",
            "每月进行一次行业动态整理，保持对行业趋势的敏感度",
        ]

        # 推荐等级
        if report.average_score >= 8:
            report.recommendation_level = "强烈推荐"
            report.recommendation_reason = (
                "候选人在模拟面试中展现了优秀的专业能力和结构化表达能力，"
                "建议直接进入真实面试环节。"
            )
        elif report.average_score >= 6:
            report.recommendation_level = "推荐"
            report.recommendation_reason = (
                "候选人具备基本的面试能力，在关键维度上表现良好，"
                "建议针对薄弱环节做1-2天强化后再进入面试。"
            )
        elif report.average_score >= 4:
            report.recommendation_level = "有条件推荐"
            report.recommendation_reason = (
                "候选人需要针对性地提升面试表现，"
                "建议完成1周以上的系统练习后再次模拟。"
            )
        else:
            report.recommendation_level = "暂不推荐"
            report.recommendation_reason = (
                "建议候选人先系统学习结构化面试方法（STAR原则），"
                "准备每段经历的案例，积累至少2周后再评估。"
            )

        # 面试提醒
        report.top_reminders = [
            f"重点强化「{weak_dimension[0]}」维度的表现（当前均分 {weak_dimension[1]}）",
            "真实面试中，如果遇到准备不充分的问题，诚实承认并用相关经历巧妙转化",
            "面试结束时准备2-3个反问问题，体现你对公司的深度了解",
        ]

        report.detailed_evaluations = self.detailed_evaluations

        return report

    def format_comprehensive_report(self) -> str:
        """格式化综合评估报告为Markdown文本"""
        if not self.detailed_evaluations:
            return "暂无评估数据。至少完成1个问题的回答后可以生成报告。"

        report = self.get_comprehensive_report()

        lines = [
            "",
            "=" * 60,
            "  🎯 模拟面试综合评估报告",
            "=" * 60,
            "",
            f"> **候选人**: {report.candidate_name}",
            f"> **模拟岗位**: {report.position}",
            f"> **面试时间**: {report.interview_date}",
            f"> **用时**: {report.duration_minutes} 分钟",
            "",
            "─" * 60,
            "",
            "## 📈 总体表现",
            "",
            "### 分数总览",
            "",
            "| # | 题目 | 类型 | 得分 | 评级 |",
            "|---|------|------|------|------|",
        ]

        for i, ev in enumerate(report.detailed_evaluations, 1):
            short_q = ev.question_text[:40] + "..." if len(ev.question_text) > 40 else ev.question_text
            grade = self._get_grade_label(ev.weighted_score)
            type_label = {"behavioral": "行为", "technical": "技术", "case": "案例"}.get(
                ev.question_type, ev.question_type
            )
            lines.append(
                f"| {i} | {short_q} | {type_label} | "
                f"{ev.weighted_score if ev.weighted_score > 0 else '未答'} | "
                f"{grade} |"
            )

        lines.extend([
            f"| **综合均分** | | | **{report.average_score}/10** | **{report.overall_grade}** |",
            "",
            "### 维度雷达图（文字版）",
            "",
            f"内容完整性  {'█' * int(report.avg_completeness)}{'░' * (10 - int(report.avg_completeness))} [{report.avg_completeness}/10]",
            f"结构清晰度  {'█' * int(report.avg_structure)}{'░' * (10 - int(report.avg_structure))} [{report.avg_structure}/10]",
            f"具体性      {'█' * int(report.avg_specificity)}{'░' * (10 - int(report.avg_specificity))} [{report.avg_specificity}/10]",
            f"深度/反思   {'█' * int(report.avg_depth)}{'░' * (10 - int(report.avg_depth))} [{report.avg_depth}/10]",
            "",
            "─" * 60,
            "",
        ])

        if report.core_strengths:
            lines.append("## 🏆 核心优势")
            for i, s in enumerate(report.core_strengths, 1):
                lines.append(f"{i}. {s}")
            lines.append("")

        if report.growth_areas:
            lines.append("## 🎓 关键成长领域")
            for i, g in enumerate(report.growth_areas, 1):
                lines.append(f"{i}. {g}")
            lines.append("")

        lines.extend([
            "─" * 60,
            "",
            "## 📋 面试准备建议",
            "",
            "### 短期（本周可做）",
        ])
        for action in report.short_term_actions:
            lines.append(f"- {action}")
        lines.extend(["", "### 中期（1-2周）"])
        for action in report.mid_term_actions:
            lines.append(f"- {action}")
        lines.extend(["", "### 长期习惯"])
        for habit in report.long_term_habits:
            lines.append(f"- {habit}")

        lines.extend([
            "",
            "─" * 60,
            "",
            "## 🎤 最终建议",
            "",
            f"**推荐等级**: {report.recommendation_level}",
            "",
            f"**理由**: {report.recommendation_reason}",
            "",
            "**进入真实面试前，最需要注意的3件事**:",
        ])
        for i, reminder in enumerate(report.top_reminders, 1):
            lines.append(f"{i}. {reminder}")

        lines.extend([
            "",
            "=" * 60,
            "  感谢参与模拟面试！祝你面试顺利 🚀",
            "=" * 60,
            "",
        ])

        return "\n".join(lines)

    # ═══════════════════════════════════════════
    # 兼容旧接口
    # ═══════════════════════════════════════════

    def get_summary(self, candidate_name: str, position: str) -> str:
        """兼容旧接口 — 返回综合报告"""
        return self.format_comprehensive_report()

    def get_prompt(self) -> str:
        """获取提示词模板"""
        return self.prompt_template
