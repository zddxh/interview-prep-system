"""
增强的Orchestrator - 真正调用LLM生成定制化内容
"""
import os
from typing import Dict, List, Optional
from models import Resume, JobDescription, InterviewQuestion, CompanyInfo

from llm_client import get_llm_client, isConfigured


class IntelligentOrchestrator:
    """智能Orchestrator - 调用LLM生成真实内容"""

    def __init__(self):
        self.resume: Optional[Resume] = None
        self.jd: Optional[JobDescription] = None
        self.questions: List[InterviewQuestion] = []
        self.resume_analysis: str = ""
        self.company_analysis: str = ""

    def load_resume(self, resume: Resume):
        self.resume = resume

    def load_jd(self, jd: JobDescription):
        self.jd = jd

    def generate_customized_questions(self) -> List[InterviewQuestion]:
        """
        基于简历和JD，调用LLM生成真正的定制化面试问题
        """
        if not self.resume or not self.jd:
            raise ValueError("请先加载简历和JD")

        if not isConfigured():
            raise ValueError("请先配置LLM API")

        llm = get_llm_client()

        # 构建详细prompt
        prompt = self._build_question_prompt()

        print("[*] 正在调用LLM生成定制化问题...")
        response = llm.generate(prompt, temperature=0.7, max_tokens=4096)

        # 解析问题
        questions = self._parse_questions_from_response(response)

        if not questions:
            raise ValueError("LLM生成问题解析失败")

        self.questions = questions
        return questions

    def _build_question_prompt(self) -> str:
        """构建问题生成prompt"""
        resume_text = self._format_resume()
        jd_text = self._format_jd()

        prompt = f"""# 面试问题生成任务

## 候选人简历
{resume_text}

## 目标职位JD
{jd_text}

## 任务
生成6个面试问题，**严格**按照以下JSON格式输出，不要输出任何其他内容：

```json
[
  {{"id": "Q1", "type": "behavioral", "question": "具体问题", "ideal_framework": "回答框架"}},
  {{"id": "Q2", "type": "technical", "question": "具体问题", "ideal_framework": "回答框架"}},
  ...
]
```

### 要求
1. type只能是: behavioral, technical, practical
2. question必须是具体问题，包含简历或JD中的具体信息
3. 生成6个问题，分布为: 3 behavioral, 2 technical, 1 practical
4. behavioral问题必须引用简历中的具体公司/项目/技术
5. technical问题必须基于JD要求的技术栈

现在开始生成JSON：
"""

        return prompt

    def _format_resume(self) -> str:
        """格式化简历 - 包含完整原始文本"""
        if not self.resume:
            return "未提供"

        lines = [
            f"【简历原始内容】",
            self.resume.raw_text or self.resume.summary or "无",
            ""
        ]

        # 如果有结构化数据，也附加上去
        if self.resume.experience:
            lines.append("## 工作经历")
            for exp in self.resume.experience:
                lines.append(f"- 公司: {exp.company}, 职位: {exp.title}, 时间: {exp.period}")
                if exp.achievements:
                    for ach in exp.achievements:
                        lines.append(f"  成就: {ach}")
            lines.append("")

        if self.resume.skills and (self.resume.skills.get("technical") or self.resume.skills.get("soft")):
            lines.append("## 技能标签")
            if self.resume.skills.get("technical"):
                lines.append(f"技术: {', '.join(self.resume.skills['technical'])}")
            if self.resume.skills.get("soft"):
                lines.append(f"软技能: {', '.join(self.resume.skills['soft'])}")

        return "\n".join(lines)

    def _format_jd(self) -> str:
        """格式化JD"""
        if not self.jd:
            return "未提供"

        lines = [
            f"职位: {self.jd.title}",
            f"部门: {self.jd.department or '未提供'}",
            f"地点: {self.jd.location or '未提供'}",
            ""
        ]

        if self.jd.company_info and self.jd.company_info.name:
            lines.append(f"公司: {self.jd.company_info.name}")
            lines.append(f"行业: {self.jd.company_info.industry or '未提供'}")

        lines.append("")
        lines.append("## 岗位职责")
        for resp in self.jd.responsibilities:
            lines.append(f"- {resp}")

        lines.append("")
        lines.append("## 任职要求")
        req = self.jd.requirements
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

    def _parse_questions_from_response(self, response: str) -> List[InterviewQuestion]:
        """从LLM响应中解析问题 - 尝试JSON格式"""
        import json

        # 尝试提取JSON数组
        json_str = None

        # 方法1: 直接在```json块中
        if "```json" in response:
            parts = response.split("```json")
            if len(parts) > 1:
                json_str = parts[1].split("```")[0].strip()

        # 方法2: 直接是JSON数组
        if not json_str:
            # 找到第一个[和最后一个]
            start = response.find("[")
            end = response.rfind("]")
            if start != -1 and end != -1 and end > start:
                json_str = response[start:end+1]

        if json_str:
            try:
                data = json.loads(json_str)
                questions = []
                for item in data:
                    if isinstance(item, dict) and "question" in item:
                        questions.append(InterviewQuestion(
                            id=item.get("id", f"Q{len(questions)+1}"),
                            type=item.get("type", "behavioral"),
                            question=item.get("question", ""),
                            ideal_answer_framework=item.get("ideal_framework", ""),
                            difficulty="medium"
                        ))
                if questions:
                    print(f"[✓] 成功解析{len(questions)}个问题")
                    return questions
            except json.JSONDecodeError as e:
                print(f"[!] JSON解析失败: {e}")

        # JSON解析失败，打印响应帮助调试
        print(f"[!] JSON解析失败，前800字符:")
        print(response[:800])
        return []

    def analyze_resume_jd_match(self) -> Dict:
        """
        分析简历与JD的匹配度
        """
        if not self.resume or not self.jd:
            raise ValueError("请先加载简历和JD")

        if not isConfigured():
            raise ValueError("请先配置LLM API")

        llm = get_llm_client()

        prompt = f"""# 简历-JD匹配度分析

## 候选人简历
{self._format_resume()}

## 目标职位JD
{self._format_jd()}

## 任务
请深度分析简历与JD的匹配度，输出JSON格式：

```json
{{
  "match_score": 75,  // 综合匹配度 0-100
  "strengths": [
    {{"point": "具体优势点", "evidence": "简历/简历中的证据"}}
  ],
  "gaps": [
    {{"gap": "差距点", "severity": "high/medium/low", "suggestion": "弥补建议"}}
  ],
  "interview_focus": ["面试重点1", "面试重点2"],
  "risk_points": ["可能被质疑的点1", "可能被质疑的点2"]
}}
```

请严格输出JSON，不要有其他内容：
"""

        print("[*] 正在分析简历与JD匹配度...")
        response = llm.generate(prompt, temperature=0.3, max_tokens=2048)

        # 提取JSON
        import json
        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            else:
                json_str = response.strip()
            return json.loads(json_str)
        except:
            return {"raw": response, "match_score": 50}
