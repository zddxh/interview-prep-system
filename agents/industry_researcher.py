"""
行业研究员 Agent — 公司深度调研 + 生成3个体现深度理解的面试提问
"""
import os
from typing import Dict, List
from models import Resume, JobDescription


class IndustryResearcherAgent:
    """行业研究员 Agent - 调研目标公司背景并生成深度面试问题"""

    def __init__(self):
        prompt_path = os.path.join(
            os.path.dirname(__file__), "..", "prompts", "industry_researcher.txt"
        )
        with open(prompt_path, "r", encoding="utf-8") as f:
            self.prompt_template = f.read()

    def run(
        self,
        resume: Resume,
        jd: JobDescription,
        extra_context: str = "",
    ) -> str:
        """
        执行公司背景调研和深度问题生成

        Args:
            resume: 候选人简历
            jd: 职位描述
            extra_context: 额外上下文（如用户补充的公司信息）

        Returns:
            包含公司研究和3个深度面试问题的提示词
        """
        company_info = self._format_company_info(jd)
        position_context = self._format_position_context(resume, jd)

        prompt = self.prompt_template + "\n\n" + "\n\n".join([
            company_info,
            position_context,
            extra_context if extra_context else "",
        ])

        return prompt

    def _format_company_info(self, jd: JobDescription) -> str:
        """完整格式化公司信息"""
        info = jd.company_info
        lines = [
            "# === 目标公司信息 ===",
            f"**公司名称**: {info.name or '待调研'}",
            f"**所属行业**: {info.industry or '待调研'}",
            f"**公司规模**: {info.size or '待调研'}",
            f"**官网**: {info.website or '待调研'}",
        ]

        if info.description:
            lines.append(f"**公司简介**: {info.description}")

        lines.append("")
        lines.append(f"**招聘职位**: {jd.title}")
        lines.append(f"**所属部门**: {jd.department or '未指定'}")
        lines.append(f"**薪资范围**: {jd.salary_range or '未公开'}")

        if jd.responsibilities:
            lines.append("")
            lines.append("### 该岗位职责")
            for i, r in enumerate(jd.responsibilities, 1):
                lines.append(f"{i}. {r}")

        return "\n".join(lines)

    def _format_position_context(self, resume: Resume, jd: JobDescription) -> str:
        """格式化候选人与职位的关联分析"""
        lines = [
            "# === 候选人-岗位关联分析 ===",
            f"**候选人**: {resume.name or '未提供'}",
            f"**应聘岗位**: {jd.title}",
            "",
            "## 技能交集",
        ]

        # 计算技能交集
        resume_skills = set()
        if resume.skills.get("technical"):
            resume_skills.update(s.lower() for s in resume.skills["technical"])
        if resume.skills.get("soft"):
            resume_skills.update(s.lower() for s in resume.skills["soft"])

        jd_skills_raw = jd.requirements.get("skills", "")
        jd_skills = set()
        if isinstance(jd_skills_raw, list):
            jd_skills.update(s.lower() for s in jd_skills_raw)
        elif isinstance(jd_skills_raw, str):
            jd_skills.update(s.strip().lower() for s in jd_skills_raw.split(","))

        matched = resume_skills & jd_skills
        if matched:
            lines.append(f"**匹配技能**: {', '.join(matched)}")
        else:
            lines.append("**匹配技能**: 未明确匹配，请基于职责推断")

        # 经历摘要
        if resume.experience:
            lines.append("")
            lines.append("## 经历摘要")
            for exp in resume.experience[:3]:
                lines.append(f"- {exp.title} @ {exp.company} ({exp.period})")
                if exp.achievements:
                    lines.append(f"  成就: {'; '.join(exp.achievements[:2])}")

        # 职业概要
        if resume.summary:
            lines.append("")
            lines.append(f"## 候选人自述: {resume.summary}")

        return "\n".join(lines)

    def parse_response(self, response: str) -> Dict:
        """
        解析Agent返回的深度调研报告

        Returns:
            结构化调研结果
        """
        result = {
            "quick_profile": {},
            "company_analysis": "",
            "opportunities": [],
            "challenges": [],
            "questions": [],
            "hot_topics": [],
            "raw_report": response,
        }

        lines = response.split("\n")
        current_section = None
        current_question = None

        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue

            # 速读画像解析
            if "核心业务" in line_stripped and "**" in line_stripped:
                result["quick_profile"]["core_business"] = _extract_value(line_stripped)
            elif "行业地位" in line_stripped and "**" in line_stripped:
                result["quick_profile"]["position"] = _extract_value(line_stripped)
            elif "发展阶段" in line_stripped and "**" in line_stripped:
                result["quick_profile"]["stage"] = _extract_value(line_stripped)
            elif "当前挑战" in line_stripped and "**" in line_stripped:
                result["quick_profile"]["challenge"] = _extract_value(line_stripped)
            elif "文化特征" in line_stripped and "**" in line_stripped:
                result["quick_profile"]["culture"] = _extract_value(line_stripped)

            # 问题解析
            if "### 问题" in line_stripped and "·" in line_stripped:
                if current_question:
                    result["questions"].append(current_question)
                current_question = {
                    "title": line_stripped.replace("###", "").strip(),
                    "content": "",
                    "timing": "",
                    "logic": "",
                    "response_framework": [],
                }
            elif current_question:
                if "**提问内容**:" in line_stripped:
                    current_question["content"] = _extract_value(line_stripped)
                elif "**提问时机**:" in line_stripped:
                    current_question["timing"] = _extract_value(line_stripped)
                elif "为什么这个问题好" in line_stripped or "设计逻辑" in line_stripped:
                    current_question["logic"] = _extract_value(line_stripped)
                elif "理想回答" in line_stripped or "反问答框架" in line_stripped:
                    current_question["section"] = "framework"
                elif current_question.get("section") == "framework" and line_stripped.startswith("- "):
                    current_question["response_framework"].append(line_stripped[2:].strip())

        if current_question:
            result["questions"].append(current_question)

        return result


def _extract_value(line: str) -> str:
    """从 '**键**: 值' 格式中提取值"""
    if ": " in line:
        return line.split(": ", 1)[-1].strip()
    return ""
