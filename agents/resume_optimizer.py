"""
简历优化师 Agent — 三层深度分析：公司背景 → 招聘目的 → 需求-简历匹配
"""
import os
from typing import Dict, List, Optional
from models import Resume, JobDescription


class ResumeOptimizerAgent:
    """简历优化师 Agent - 分析简历与JD匹配度并提供优化建议"""

    def __init__(self):
        prompt_path = os.path.join(
            os.path.dirname(__file__), "..", "prompts", "resume_optimizer.txt"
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
        执行三层简历优化分析

        Args:
            resume: 候选人简历对象
            jd: 职位描述对象
            company_background: 公司背景调研结果（可选，来自IndustryResearcher）

        Returns:
            优化分析提示词（供Claude API调用）
        """
        resume_text = self._format_resume_full(resume)
        jd_text = self._format_jd_full(jd)
        match_preview = self._generate_match_preview(resume, jd)

        prompt = self.prompt_template + "\n\n" + "\n\n".join([
            resume_text,
            jd_text,
            match_preview,
            company_background if company_background else "",
        ])

        return prompt

    def _format_resume_full(self, resume: Resume) -> str:
        """完整格式化简历（含所有详细信息）"""
        lines = [
            "# === 候选人简历 ===",
            f"**姓名**: {resume.name or '未提供'}",
            f"**联系方式**: {', '.join(f'{k}:{v}' for k, v in resume.contact.items()) if resume.contact else '未提供'}",
            "",
            "## 职业概要",
            resume.summary or "未提供",
            "",
        ]

        if resume.experience:
            lines.append("## 工作经历")
            for i, exp in enumerate(resume.experience, 1):
                lines.append(f"### 经历 {i}: {exp.title} @ {exp.company}")
                lines.append(f"**时间**: {exp.period}")
                if exp.description:
                    lines.append(f"**描述**: {exp.description}")
                if exp.achievements:
                    lines.append("**主要成就**:")
                    for ach in exp.achievements:
                        lines.append(f"  - {ach}")
                lines.append("")

        if resume.education:
            lines.append("## 教育背景")
            for edu in resume.education:
                lines.append(f"- {edu.degree} · {edu.major} · {edu.school} ({edu.graduation_year})")
                if edu.details:
                    lines.append(f"  {edu.details}")
            lines.append("")

        lines.append("## 技能矩阵")
        if resume.skills.get("technical"):
            lines.append(f"- **技术栈**: {', '.join(resume.skills['technical'])}")
        if resume.skills.get("soft"):
            lines.append(f"- **软技能**: {', '.join(resume.skills['soft'])}")
        lines.append("")

        if resume.certifications:
            lines.append("## 证书与资质")
            for cert in resume.certifications:
                lines.append(f"- {cert}")
            lines.append("")

        return "\n".join(lines)

    def _format_jd_full(self, jd: JobDescription) -> str:
        """完整格式化JD（含公司信息）"""
        lines = [
            "# === 目标职位描述 ===",
            f"**职位**: {jd.title}",
            f"**部门**: {jd.department or '未提供'}",
            f"**地点**: {jd.location or '未提供'}",
            f"**薪资**: {jd.salary_range or '未提供'}",
            "",
        ]

        if jd.company_info and jd.company_info.name:
            lines.append("## 公司信息")
            lines.append(f"- **公司**: {jd.company_info.name}")
            if jd.company_info.industry:
                lines.append(f"- **行业**: {jd.company_info.industry}")
            if jd.company_info.size:
                lines.append(f"- **规模**: {jd.company_info.size}")
            if jd.company_info.description:
                lines.append(f"- **简介**: {jd.company_info.description}")
            lines.append("")

        lines.append("## 岗位职责")
        for i, resp in enumerate(jd.responsibilities, 1):
            lines.append(f"{i}. {resp}")
        lines.append("")

        lines.append("## 任职要求")
        req = jd.requirements
        if req.get("experience"):
            lines.append(f"- **经验**: {req['experience']}")
        if req.get("skills"):
            skills = req["skills"]
            skill_str = ", ".join(skills) if isinstance(skills, list) else str(skills)
            lines.append(f"- **技能**: {skill_str}")
        if req.get("education"):
            lines.append(f"- **学历**: {req['education']}")

        return "\n".join(lines)

    def _generate_match_preview(self, resume: Resume, jd: JobDescription) -> str:
        """生成快速匹配预览，帮助LLM理解匹配情况"""
        lines = ["# === 自动匹配预览（供AI参考） ===", ""]

        # 技能匹配
        resume_skills = set()
        if resume.skills.get("technical"):
            resume_skills.update(s.lower() for s in resume.skills["technical"])
        if resume.skills.get("soft"):
            resume_skills.update(s.lower() for s in resume.skills["soft"])

        jd_skills = set()
        jd_skills_raw = jd.requirements.get("skills", "")
        if isinstance(jd_skills_raw, list):
            jd_skills.update(s.lower() for s in jd_skills_raw)
        elif isinstance(jd_skills_raw, str):
            jd_skills.update(s.strip().lower() for s in jd_skills_raw.split(","))

        matched = resume_skills & jd_skills
        missing = jd_skills - resume_skills
        extra = resume_skills - jd_skills

        lines.append("### 技能匹配速览")
        if matched:
            lines.append(f"- 🟢 已匹配: {', '.join(matched)}")
        if missing:
            lines.append(f"- 🔴 JD要求但简历缺失: {', '.join(missing)}")
        if extra:
            lines.append(f"- 🟡 简历有但JD未要求: {', '.join(extra)}")
        lines.append("")

        # 经验年限
        lines.append("### 经验统计")
        lines.append(f"- 工作经历段数: {len(resume.experience)}")
        if resume.experience:
            lines.append(f"- 最近职位: {resume.experience[0].title} @ {resume.experience[0].company}")
            lines.append(f"- 最近在职时间: {resume.experience[0].period}")
        lines.append("")

        return "\n".join(lines)

    def parse_response(self, response: str) -> Dict:
        """
        解析Agent返回的三层分析报告

        Args:
            response: Agent返回的原始文本

        Returns:
            包含结构化分析结果的字典
        """
        result = {
            "company_analysis": {},
            "hiring_purpose": {},
            "match_matrix": [],
            "strengths": [],
            "gaps": [],
            "challenge_points": [],
            "star_examples": [],
            "suggestions": [],
            "priority_matrix": [],
            "raw_report": response,
        }

        lines = response.split("\n")
        current_section = None
        current_subsection = None

        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue

            # 检测主章节
            if "第一层" in line_stripped or "公司背景" in line_stripped:
                current_section = "company"
            elif "第二层" in line_stripped or "逐项匹配" in line_stripped:
                current_section = "match"
            elif "第三层" in line_stripped or "优势与差距" in line_stripped:
                current_section = "gap_analysis"
            elif "招聘目的推断" in line_stripped:
                current_section = "hiring"

            # 子章节
            if current_section == "company":
                if "行业" in line_stripped and "**" in line_stripped:
                    result["company_analysis"]["industry"] = _extract_value(line_stripped)
                elif "发展阶段" in line_stripped:
                    result["company_analysis"]["stage"] = _extract_value(line_stripped)

            elif current_section == "hiring":
                if "招聘原因" in line_stripped:
                    result["hiring_purpose"]["reason"] = _extract_value(line_stripped)
                elif "痛点" in line_stripped:
                    result["hiring_purpose"]["pain_points"] = _extract_value(line_stripped)

            # 通用列表提取
            elif current_section == "gap_analysis":
                if "🟢" in line_stripped and "优势" in line_stripped:
                    current_subsection = "strengths"
                elif "🔴" in line_stripped and "差距" in line_stripped:
                    current_subsection = "gaps"
                elif "质疑点" in line_stripped:
                    current_subsection = "challenges"
                elif current_subsection == "strengths" and line_stripped[0].isdigit():
                    result["strengths"].append(line_stripped)
                elif current_subsection == "gaps" and line_stripped[0].isdigit():
                    result["gaps"].append(line_stripped)
                elif current_subsection == "challenges" and line_stripped[0].isdigit():
                    result["challenge_points"].append(line_stripped)

        return result


def _extract_value(line: str) -> str:
    """从 '**键**: 值' 格式中提取值"""
    if ": " in line:
        return line.split(": ", 1)[-1].strip()
    return ""
