"""
面试教练 Agent — 基于CV+JD+公司背景交叉生成定制面试问题
支持两种模式：行为面试模式 + 模块化JD验证模式
"""
import os
from typing import Dict, List, Optional
from models import Resume, JobDescription, InterviewQuestion


class InterviewCoachAgent:
    """面试教练 Agent - 生成定制化面试问题清单"""

    def __init__(self):
        prompt_path = os.path.join(
            os.path.dirname(__file__), "..", "prompts", "interview_coach.txt"
        )
        with open(prompt_path, "r", encoding="utf-8") as f:
            self.prompt_template = f.read()

    def run(
        self,
        resume: Resume,
        jd: JobDescription,
        company_background: str = "",
    ) -> str:
        """
        生成基于CV+JD+公司背景交叉的定制面试问题提示词
        默认输出6个问题：3 behavioral + 2 technical + 1 case

        Args:
            resume: 候选人简历
            jd: 职位描述
            company_background: 公司背景信息（来自IndustryResearcher）

        Returns:
            面试问题生成提示词
        """
        resume_text = self._format_resume_full(resume)
        jd_text = self._format_jd_full(jd)

        prompt = self.prompt_template + "\n\n" + "\n\n".join([
            resume_text,
            jd_text,
            company_background if company_background else "",
        ])

        return prompt

    def generate_jd_module_questions(
        self,
        jd: JobDescription,
        company_info: Optional[str] = None,
    ) -> str:
        """
        基于JD生成模块化面试题（任职资格/职业发展/业务能力）
        不依赖候选人简历，纯基于JD

        Args:
            jd: 职位描述
            company_info: 公司信息

        Returns:
            模块化面试题提示词
        """
        jd_text = self._format_jd_full(jd)

        prompt = (
            "# 任务：基于以下JD，按三个模块生成面试题\n\n"
            f"{jd_text}\n\n"
            f"{company_info if company_info else ''}\n\n"
            "## 请按以下三模块生成6个问题（每模块2题）\n\n"
            "### 模块A · 任职资格验证（2题）\n"
            "- A1: 验证技术技能熟练度的场景题\n"
            "- A2: 验证经验真实性的追问设计\n\n"
            "### 模块B · 职业发展验证（2题）\n"
            "- B1: 验证成长潜力和学习能力\n"
            "- B2: 验证职业规划与公司方向匹配度\n\n"
            "### 模块C · 业务能力验证（2题）\n"
            "- C1: 验证业务理解深度\n"
            "- C2: 验证解决实际问题的结构化思维\n\n"
            "每题包含：问题正文、考察点、理想回答要点、评价标准（优秀/合格/不达标）"
        )

        return prompt

    def _format_resume_full(self, resume: Resume) -> str:
        """完整格式化简历"""
        lines = [
            "# === 候选人简历 ===",
            f"**姓名**: {resume.name or '未提供'}",
            f"**职业概要**: {resume.summary or '未提供'}",
            "",
        ]

        if resume.experience:
            lines.append("## 工作经历")
            for i, exp in enumerate(resume.experience, 1):
                lines.append(f"### {i}. {exp.title} @ {exp.company} ({exp.period})")
                if exp.description:
                    lines.append(f"  描述: {exp.description}")
                if exp.achievements:
                    lines.append("  成就:")
                    for ach in exp.achievements:
                        lines.append(f"    - {ach}")
                lines.append("")

        if resume.education:
            lines.append("## 教育背景")
            for edu in resume.education:
                lines.append(
                    f"- {edu.degree} · {edu.major} · {edu.school} ({edu.graduation_year})"
                )
            lines.append("")

        lines.append("## 技能")
        if resume.skills.get("technical"):
            lines.append(f"**技术**: {', '.join(resume.skills['technical'])}")
        if resume.skills.get("soft"):
            lines.append(f"**软技能**: {', '.join(resume.skills['soft'])}")
        lines.append("")

        if resume.certifications:
            lines.append("## 证书")
            for cert in resume.certifications:
                lines.append(f"- {cert}")

        return "\n".join(lines)

    def _format_jd_full(self, jd: JobDescription) -> str:
        """完整格式化JD"""
        lines = [
            "# === 目标职位描述 ===",
            f"**职位**: {jd.title}",
            f"**部门**: {jd.department or '未指定'}",
            f"**地点**: {jd.location or '未指定'}",
            f"**薪资**: {jd.salary_range or '未公开'}",
            "",
        ]

        if jd.company_info and jd.company_info.name:
            lines.append("## 公司信息")
            lines.append(f"- **公司**: {jd.company_info.name}")
            if jd.company_info.industry:
                lines.append(f"- **行业**: {jd.company_info.industry}")
            if jd.company_info.size:
                lines.append(f"- **规模**: {jd.company_info.size}")
            lines.append("")

        lines.append("## 岗位职责")
        for i, resp in enumerate(jd.responsibilities, 1):
            lines.append(f"{i}. {resp}")
        lines.append("")

        lines.append("## 任职要求")
        req = jd.requirements
        if req.get("experience"):
            lines.append(f"- 经验: {req['experience']}")
        if req.get("skills"):
            skills = req["skills"]
            if isinstance(skills, list):
                lines.append(f"- 技能: {', '.join(skills)}")
            else:
                lines.append(f"- 技能: {skills}")
        if req.get("education"):
            lines.append(f"- 学历: {req['education']}")

        return "\n".join(lines)

    def parse_response(self, response: str) -> List[InterviewQuestion]:
        """
        解析Agent返回的问题清单，提取结构化问题

        Args:
            response: Agent返回的问题清单文本

        Returns:
            InterviewQuestion对象列表
        """
        questions = []
        lines = response.split("\n")

        current_q = None
        current_section = None

        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue

            # 检测问题开始: ## 问题N · ...
            if line_stripped.startswith("## 问题") and "·" in line_stripped:
                if current_q and current_q.get("question"):
                    questions.append(InterviewQuestion(**current_q))

                parts = line_stripped.replace("##", "").strip()
                # 提取编号
                q_num = parts.split("·")[0].strip().replace("问题", "").strip()
                q_type_str = parts.split("·")[-1].strip().lower() if "·" in parts else ""

                if "行为" in q_type_str:
                    q_type = "behavioral"
                elif "技术" in q_type_str:
                    q_type = "technical"
                elif "案例" in q_type_str:
                    q_type = "case"
                else:
                    q_type = "behavioral"

                current_q = {
                    "id": f"Q-coach-{q_num}",
                    "type": q_type,
                    "question": "",
                    "ideal_answer_framework": "",
                    "evaluation_criteria": [],
                    "difficulty": "medium",
                    "sample_strengths": [],
                }
                current_section = None

            elif current_q:
                if "**问题ID**:" in line_stripped:
                    current_q["id"] = _extract_value(line_stripped)
                elif "**难度**:" in line_stripped:
                    diff = _extract_value(line_stripped).lower()
                    if diff in ("easy", "medium", "hard"):
                        current_q["difficulty"] = diff
                elif "**设计逻辑**:" in line_stripped:
                    current_q["design_logic"] = _extract_value(line_stripped)
                elif "**📋 问题正文**:" in line_stripped or "**问题正文**:" in line_stripped:
                    current_section = "question"
                elif current_section == "question" and line_stripped.startswith(">"):
                    current_q["question"] = line_stripped.lstrip(">").strip()
                elif "**🎯 考察维度**:" in line_stripped or "**考察维度**:" in line_stripped:
                    current_section = "criteria"
                elif current_section == "criteria" and line_stripped.startswith("-"):
                    current_q["evaluation_criteria"].append(line_stripped[2:].strip())
                elif "**📐 理想回答框架**:" in line_stripped or "**理想回答框架**:" in line_stripped:
                    current_section = "framework"
                elif current_section == "framework" and line_stripped.startswith("-"):
                    if not current_q["ideal_answer_framework"]:
                        current_q["ideal_answer_framework"] = line_stripped[2:].strip()
                    else:
                        current_q["ideal_answer_framework"] += "\n" + line_stripped[2:].strip()

        if current_q and current_q.get("question"):
            # 移除design_logic等非InterviewQuestion字段
            valid_fields = {'id', 'type', 'question', 'ideal_answer_framework',
                           'evaluation_criteria', 'sample_strengths', 'difficulty'}
            clean_q = {k: v for k, v in current_q.items() if k in valid_fields}
            questions.append(InterviewQuestion(**clean_q))

        return questions


def _extract_value(line: str) -> str:
    """从 '**键**: 值' 格式中提取值"""
    if ": " in line:
        return line.split(": ", 1)[-1].strip()
    return ""
