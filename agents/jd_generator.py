"""
岗位职责生成器 Agent
通过连续对话收集信息 → 生成标准JD → 基于JD模块生成面试题
"""
import os
from typing import Dict, List, Optional
from models import JobDescription, CompanyInfo, InterviewQuestion


class JDGeneratorAgent:
    """JD生成器 Agent - 通过对话生成完整的岗位职责和模块化面试题"""

    def __init__(self):
        prompt_path = os.path.join(
            os.path.dirname(__file__), "..", "prompts", "jd_generator.txt"
        )
        with open(prompt_path, "r", encoding="utf-8") as f:
            self.prompt_template = f.read()

    def generate_jd(
        self,
        title: str,
        industry: str,
        experience_years: str = "",
        salary_range: str = "",
        extra_info: str = "",
    ) -> str:
        """
        基于基本信息生成完整JD提示词

        Args:
            title: 岗位名称
            industry: 所属行业
            experience_years: 工作年限要求
            salary_range: 薪资范围
            extra_info: 补充信息（团队规模、业务场景等）

        Returns:
            生成JD的提示词（供Claude API调用）
        """
        context = self._build_jd_context(
            title=title,
            industry=industry,
            experience_years=experience_years,
            salary_range=salary_range,
            extra_info=extra_info,
        )

        prompt = self.prompt_template.format(
            job_title=title,
            industry=industry,
            experience_years=experience_years,
            salary_range=salary_range,
            extra_info=extra_info,
            context=context,
        ) if "{" in self.prompt_template else (
            self.prompt_template + "\n\n" + context
        )

        return prompt

    def generate_module_questions(
        self,
        jd: JobDescription,
        company_info: Optional[CompanyInfo] = None,
    ) -> str:
        """
        基于JD按三个模块生成面试题提示词

        Args:
            jd: 职位描述对象
            company_info: 公司信息（可选）

        Returns:
            生成模块化面试题的提示词
        """
        jd_text = self._format_jd_for_module(jd, company_info)

        prompt = (
            f"# 任务：基于以下JD生成模块化面试题\n\n"
            f"{jd_text}\n\n"
            f"请严格按照以下三模块生成：\n"
            f"## 模块A：任职资格验证（2题）\n"
            f"## 模块B：职业发展验证（2题）\n"
            f"## 模块C：业务能力验证（2题）\n\n"
            f"每题必须包含：问题正文、考察点、理想回答要点、评价标准（优秀/合格/不达标）。\n"
            f"所有问题必须是开放式问题，拒绝'是否'类二选一问题。"
        )

        return prompt

    def _build_jd_context(
        self,
        title: str,
        industry: str,
        experience_years: str,
        salary_range: str,
        extra_info: str,
    ) -> str:
        """构建JD生成上下文"""
        lines = [
            "# 请基于以下信息生成完整的岗位职责说明书\n",
            f"**岗位名称**: {title}",
            f"**所属行业**: {industry}",
        ]

        if experience_years:
            lines.append(f"**工作年限要求**: {experience_years}")
        if salary_range:
            lines.append(f"**薪资范围**: {salary_range}")
        if extra_info:
            lines.append(f"**补充信息**: {extra_info}")

        lines.append("\n**要求**:")
        lines.append("- 信息不完整时基于行业常识推断并标注")
        lines.append("- 所有输出使用中文")
        lines.append("- 职责描述要具体、可衡量")
        lines.append("- 避免'熟悉'、'了解'等模糊词")

        return "\n".join(lines)

    def _format_jd_for_module(
        self, jd: JobDescription, company_info: Optional[CompanyInfo]
    ) -> str:
        """格式化JD用于模块化问题生成"""
        lines = [f"## 岗位: {jd.title}", f"行业: {jd.department or '未指定'}", ""]

        if company_info:
            lines.append(f"公司: {company_info.name}")
            if company_info.industry:
                lines.append(f"公司行业: {company_info.industry}")
            lines.append("")

        if jd.responsibilities:
            lines.append("### 岗位职责")
            for i, r in enumerate(jd.responsibilities, 1):
                lines.append(f"{i}. {r}")
            lines.append("")

        lines.append("### 任职资格")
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

    def parse_jd_response(self, response: str) -> JobDescription:
        """
        解析LLM返回的JD生成结果，构建JobDescription对象

        Args:
            response: LLM返回的JD文本

        Returns:
            JobDescription对象
        """
        jd = JobDescription()
        jd.raw_text = response

        lines = response.split("\n")

        current_section = None
        in_duties = False
        in_skills = False

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 提取字段
            if "**岗位名称**:" in line or "岗位名称**:" in line:
                jd.title = _extract_value(line)
            elif "**所属部门**:" in line or "所属部门**:" in line:
                jd.department = _extract_value(line)
            elif "**工作地点**:" in line or "工作地点**:" in line:
                jd.location = _extract_value(line)
            elif "**薪资范围**:" in line or "薪资范围**:" in line:
                jd.salary_range = _extract_value(line)
            elif "**所属行业**:" in line or "所属行业**:" in line:
                if not jd.company_info:
                    jd.company_info = CompanyInfo()
                jd.company_info.industry = _extract_value(line)

            # 职责部分
            elif "### 岗位职责" in line or "岗位职责" in line:
                in_duties = True
                in_skills = False
            elif "### 任职资格" in line or "任职资格" in line:
                in_duties = False
                in_skills = False
                current_section = "requirements"
            elif "硬性要求" in line:
                in_skills = True
            elif "软性要求" in line:
                in_skills = False

            # 收集职责
            elif in_duties and (line[0].isdigit() or line.startswith("- ")):
                text = line.lstrip("0123456789. -•* ").strip()
                if text and len(text) > 5:
                    jd.responsibilities.append(text)

            # 收集技能
            elif in_skills and line.startswith("- **技能**:"):
                skills_text = _extract_value(line)
                if skills_text:
                    jd.requirements["skills"] = [
                        s.strip() for s in skills_text.split("、") if s.strip()
                    ]
                    if not jd.requirements["skills"]:
                        jd.requirements["skills"] = [
                            s.strip() for s in skills_text.split(",") if s.strip()
                        ]
            elif in_skills and line.startswith("- **经验**:"):
                jd.requirements["experience"] = _extract_value(line)
            elif in_skills and line.startswith("- **学历**:"):
                jd.requirements["education"] = _extract_value(line)

        return jd

    def parse_module_questions(self, response: str) -> List[InterviewQuestion]:
        """
        解析LLM返回的模块化面试题

        Args:
            response: LLM返回的模块化面试题文本

        Returns:
            InterviewQuestion对象列表
        """
        questions = []
        lines = response.split("\n")

        current_q = None
        current_section = None

        # 模块类型映射
        module_map = {
            "A": "technical",
            "B": "behavioral",
            "C": "case",
        }

        for line in lines:
            line = line.strip()

            # 检测问题开始 (#### A1: / #### B2: 等)
            if line.startswith("#### ") and ":" in line:
                if current_q and current_q.get("question"):
                    questions.append(InterviewQuestion(**current_q))

                parts = line.replace("####", "").strip()
                q_label = parts.split(":")[0].strip()
                q_title = parts.split(":", 1)[-1].strip() if ":" in parts else ""

                module_key = q_label[0] if q_label else "A"
                q_type = module_map.get(module_key, "case")

                current_q = {
                    "id": f"Q-jd-{q_label}",
                    "type": q_type,
                    "question": "",
                    "ideal_answer_framework": "",
                    "evaluation_criteria": [],
                    "difficulty": "medium",
                    "sample_strengths": [],
                }

            elif current_q and line.startswith("**问题**:"):
                current_q["question"] = line.split("**问题**:", 1)[-1].strip().lstrip(">").strip()

            elif current_q and line.startswith("**考察点**:"):
                criteria_raw = line.split("**考察点**:", 1)[-1].strip()
                current_q["evaluation_criteria"] = [
                    c.strip() for c in criteria_raw.split(";") if c.strip()
                ]

            elif current_q and "理想回答" in line:
                current_section = "framework"

            elif current_section == "framework" and line.startswith("- "):
                if not current_q["ideal_answer_framework"]:
                    current_q["ideal_answer_framework"] = line[2:].strip()
                else:
                    current_q["ideal_answer_framework"] += "\n" + line[2:].strip()

            elif current_q and "评价标准" in line:
                current_section = "evaluation"

        if current_q and current_q.get("question"):
            questions.append(InterviewQuestion(**current_q))

        return questions


def _extract_value(line: str) -> str:
    """从 '**键**: 值' 格式中提取值"""
    if ": " in line:
        return line.split(": ", 1)[-1].strip()
    return ""
