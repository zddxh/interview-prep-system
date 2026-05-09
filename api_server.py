#!/usr/bin/env python3
"""
面试准备系统 API 服务
Flask REST API — 封装四阶段工作流
"""
import os
import sys
import uuid
import json
from datetime import datetime
from typing import Dict, Optional
from functools import wraps

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# 确保项目根目录在 path 中
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import Resume, JobDescription, CompanyInfo
from orchestrator import Orchestrator

app = Flask(__name__, static_folder="frontend", static_url_path="")
CORS(app)

# ═══════════════════════════════════════════
# 会话管理（简单内存存储）
# ═══════════════════════════════════════════

sessions: Dict[str, dict] = {}


def get_or_create_session(session_id: str = None) -> str:
    """获取或创建会话"""
    if session_id and session_id in sessions:
        return session_id
    new_id = session_id or uuid.uuid4().hex[:12]
    sessions[new_id] = {
        "orchestrator": Orchestrator(),
        "created_at": datetime.now().isoformat(),
        "phase": "collection",
    }
    return new_id


def get_orch(session_id: str) -> Orchestrator:
    """获取会话的 Orchestrator 实例"""
    return sessions[session_id]["orchestrator"]


def require_session(f):
    """装饰器：要求有效 session_id"""
    @wraps(f)
    def wrapper(*args, **kwargs):
        session_id = request.headers.get("X-Session-Id") or request.args.get("session_id")
        if not session_id or session_id not in sessions:
            return jsonify({"error": "无效或过期的会话"}), 400
        return f(*args, **kwargs)
    return wrapper


# ═══════════════════════════════════════════
# 会话 API
# ═══════════════════════════════════════════

@app.route("/api/session/start", methods=["POST"])
def start_session():
    """创建新会话"""
    session_id = get_or_create_session()
    return jsonify({
        "session_id": session_id,
        "phase": "collection",
        "message": "会话已创建，请上传简历和职位描述",
    })


@app.route("/api/session/status", methods=["GET"])
def session_status():
    """获取会话状态"""
    session_id = request.args.get("session_id")
    if not session_id or session_id not in sessions:
        return jsonify({"error": "无效会话"}), 400

    orch = get_orch(session_id)
    status = orch.get_workflow_status()
    return jsonify(status)


# ═══════════════════════════════════════════
# Phase 1: 数据收集 API
# ═══════════════════════════════════════════

@app.route("/api/resume/upload", methods=["POST"])
def upload_resume():
    """上传简历文件"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    if "file" in request.files:
        file = request.files["file"]
        filepath = os.path.join("/tmp", f"resume_{session_id}.txt")
        file.save(filepath)

        orch = get_orch(session_id)
        # 简单文本解析
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()

        resume = Resume()
        resume.raw_text = text
        lines = text.split("\n")
        if lines:
            resume.name = lines[0].strip()
        resume.summary = text[:500]

        # 尝试提取技能关键词
        common_skills = [
            "Python", "Java", "Go", "JavaScript", "TypeScript", "C++", "Rust",
            "React", "Vue", "Angular", "Node.js", "Django", "Flask", "Spring",
            "K8s", "Docker", "AWS", "Azure", "GCP", "Terraform",
            "MySQL", "PostgreSQL", "MongoDB", "Redis", "Kafka", "Elasticsearch",
            "机器学习", "深度学习", "NLP", "计算机视觉", "数据分析",
            "产品管理", "项目管理", "团队管理", "敏捷开发",
        ]
        found = [s for s in common_skills if s.lower() in text.lower()]
        if found:
            resume.skills["technical"] = found[:10]

        orch.load_resume(resume)
        sessions[session_id]["phase"] = "collection"
        sessions[session_id]["resume_name"] = resume.name

        return jsonify({
            "success": True,
            "name": resume.name,
            "skills_found": found,
            "message": f"简历已解析: {resume.name}",
        })

    elif "text" in request.form:
        text = request.form["text"]
        resume = Resume()
        resume.raw_text = text
        lines = text.split("\n")
        if lines:
            resume.name = lines[0].strip()
        resume.summary = text[:500]

        orch = get_orch(session_id)
        orch.load_resume(resume)
        sessions[session_id]["resume_name"] = resume.name

        return jsonify({
            "success": True,
            "name": resume.name,
            "message": f"简历已解析: {resume.name}",
        })

    return jsonify({"error": "请上传文件或提供文本"}), 400


@app.route("/api/jd/text", methods=["POST"])
def submit_jd_text():
    """提交JD文本"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    data = request.get_json()
    jd_text = data.get("text", "")

    if not jd_text:
        return jsonify({"error": "JD文本不能为空"}), 400

    # 解析JD — 智能提取职位名称
    jd = JobDescription()
    jd.raw_text = jd_text
    lines = [l.strip() for l in jd_text.strip().split("\n") if l.strip()]

    # 尝试找到真正的职位名称（短行、不含序号、不含职责关键词）
    jd.title = "该岗位"
    for line in lines:
        if len(line) < 25 and not line[0].isdigit() and "职责" not in line and "负责" not in line:
            jd.title = line
            break
    if jd.title == "该岗位" and lines:
        first = lines[0]
        jd.title = first[:25] if len(first) > 25 else first

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith(("-", "•", "*")) or (line and line[0].isdigit() and ". " in line):
            jd.responsibilities.append(line.lstrip("-•* 0123456789. ").strip())
        elif len(line) > 10 and len(jd.responsibilities) < 10:
            jd.responsibilities.append(line)

    orch = get_orch(session_id)
    orch.load_jd(jd)

    return jsonify({
        "success": True,
        "title": jd.title,
        "responsibilities_count": len(jd.responsibilities),
        "message": f"JD已解析: {jd.title}",
    })


@app.route("/api/jd/generate", methods=["POST"])
def generate_jd():
    """通过对话生成JD"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    data = request.get_json()
    title = data.get("title", "未指定")
    industry = data.get("industry", "互联网")
    experience_years = data.get("experience_years", "")
    salary_range = data.get("salary_range", "")
    extra_info = data.get("extra_info", "")

    orch = get_orch(session_id)

    # 构建基础JD
    jd = JobDescription(
        title=title,
        requirements={
            "experience": f"{experience_years}年" if experience_years else "3-5年",
            "skills": "",
            "education": "本科及以上",
        },
        responsibilities=[
            f"负责{title}相关的核心业务工作",
            "参与团队技术方案设计与评审",
            "推动工作流程优化和效率提升",
        ],
    )
    jd.company_info = CompanyInfo(industry=industry)
    orch.load_jd(jd)

    # 获取完整JD生成提示词
    jd_prompt = orch.generate_jd(
        title=title,
        industry=industry,
        experience_years=experience_years,
        salary_range=salary_range,
        extra_info=extra_info,
    )

    return jsonify({
        "success": True,
        "title": title,
        "jd_prompt": jd_prompt[:2000],
        "message": f"JD已生成: {title}",
    })


@app.route("/api/company", methods=["POST"])
def set_company():
    """设置公司信息"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    data = request.get_json()
    orch = get_orch(session_id)

    if orch.jd:
        orch.jd.company_info.name = data.get("name", orch.jd.company_info.name)
        orch.jd.company_info.industry = data.get("industry", orch.jd.company_info.industry)
        orch.jd.company_info.size = data.get("size", "")
        orch.jd.company_info.description = data.get("description", "")

    sessions[session_id]["company_name"] = data.get("name", "")
    sessions[session_id]["company_extra"] = data.get("extra_info", "")

    return jsonify({
        "success": True,
        "company": data.get("name", ""),
        "message": "公司信息已更新",
    })


# ═══════════════════════════════════════════
# Phase 2: 深度分析 API
# ═══════════════════════════════════════════

@app.route("/api/analyze", methods=["POST"])
def run_analysis():
    """执行深度分析"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    orch = get_orch(session_id)
    if not orch.resume or not orch.jd:
        return jsonify({"error": "请先上传简历和职位描述"}), 400

    company_extra = sessions[session_id].get("company_extra", "")
    orch.run_phase2_analysis(company_extra=company_extra)
    sessions[session_id]["phase"] = "analysis"

    return jsonify({
        "success": True,
        "message": "深度分析已完成",
        "phase": "analysis",
    })


# ═══════════════════════════════════════════
# Phase 3: 互动模拟 API
# ═══════════════════════════════════════════

@app.route("/api/interview/start", methods=["POST"])
def start_interview():
    """开始模拟面试"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    orch = get_orch(session_id)
    if not orch.resume or not orch.jd:
        return jsonify({"error": "请先完成数据收集和分析"}), 400

    interviewer = orch.run_phase3_simulation()

    candidate_name = orch.resume.name or "候选人"
    position = orch.jd.title

    intro = interviewer.start_interview(
        questions=orch.questions,
        candidate_name=candidate_name,
        position=position,
    )

    sessions[session_id]["phase"] = "simulation"
    sessions[session_id]["interviewer"] = interviewer
    sessions[session_id]["questions"] = [
        {"id": q.id, "type": q.type, "question": q.question, "difficulty": q.difficulty}
        for q in orch.questions
    ]

    first_question = interviewer.get_next_question()

    return jsonify({
        "success": True,
        "intro": intro,
        "first_question": first_question,
        "total_questions": len(orch.questions),
        "questions_summary": sessions[session_id]["questions"],
    })


@app.route("/api/interview/answer", methods=["POST"])
def submit_answer():
    """提交回答并获取反馈"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    interviewer = sessions[session_id].get("interviewer")
    if not interviewer:
        return jsonify({"error": "面试未开始"}), 400

    data = request.get_json()
    answer = data.get("answer", "")

    if not answer:
        return jsonify({"error": "回答不能为空"}), 400

    feedback = interviewer.evaluate_answer(answer)
    is_complete = interviewer.is_complete()

    response = {
        "success": True,
        "feedback": feedback,
        "is_complete": is_complete,
    }

    if not is_complete:
        next_q = interviewer.get_next_question()
        response["next_question"] = next_q
    else:
        sessions[session_id]["phase"] = "simulation_done"

    return jsonify(response)


@app.route("/api/interview/skip", methods=["POST"])
def skip_question():
    """跳过当前问题"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    interviewer = sessions[session_id].get("interviewer")
    if not interviewer:
        return jsonify({"error": "面试未开始"}), 400

    result = interviewer.skip_question()
    is_complete = interviewer.is_complete()

    response = {
        "success": True,
        "skipped": True,
        "is_complete": is_complete,
    }

    if not is_complete and result:
        response["next_question"] = result

    return jsonify(response)


@app.route("/api/interview/retry", methods=["POST"])
def retry_question():
    """重答当前问题"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    interviewer = sessions[session_id].get("interviewer")
    if not interviewer:
        return jsonify({"error": "面试未开始"}), 400

    result = interviewer.retry_question()
    return jsonify({"success": True, "message": result})


@app.route("/api/interview/hint", methods=["POST"])
def get_hint():
    """获取回答提示"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    interviewer = sessions[session_id].get("interviewer")
    if not interviewer:
        return jsonify({"error": "面试未开始"}), 400

    hint = interviewer.give_hint()
    return jsonify({"success": True, "hint": hint})


@app.route("/api/interview/jump", methods=["POST"])
def jump_question():
    """跳转到指定题目（用于回跳修改）"""
    session_id = get_or_create_session(
        request.headers.get("X-Session-Id")
    )

    interviewer = sessions[session_id].get("interviewer")
    if not interviewer:
        return jsonify({"error": "面试未开始"}), 400

    data = request.get_json()
    question_index = data.get("question_index", 0)

    result = interviewer.jump_to_question(question_index)
    if "error" in result:
        return jsonify({"success": False, "error": result["error"]}), 400

    sessions[session_id]["current_question_index"] = question_index

    return jsonify({
        "success": True,
        **result,
    })


@app.route("/api/interview/status", methods=["GET"])
def question_status():
    """获取所有题目的状态（用于导航栏）"""
    session_id = request.args.get("session_id")
    if not session_id or session_id not in sessions:
        return jsonify({"error": "无效会话"}), 400

    interviewer = sessions[session_id].get("interviewer")
    if not interviewer:
        return jsonify({"error": "面试未开始"}), 400

    states = interviewer.get_question_states()
    return jsonify({
        "success": True,
        "questions": states,
        "current_index": interviewer.current_question_index,
        "total": len(interviewer.questions),
    })


# ═══════════════════════════════════════════
# Phase 4: 综合报告 API
# ═══════════════════════════════════════════

@app.route("/api/report", methods=["GET"])
def get_report():
    """获取综合评估报告"""
    session_id = request.args.get("session_id")
    if not session_id or session_id not in sessions:
        return jsonify({"error": "无效会话"}), 400

    interviewer = sessions[session_id].get("interviewer")
    if not interviewer:
        return jsonify({"error": "面试未开始或已完成"}), 400

    report_text = interviewer.format_comprehensive_report()

    # 同时保存报告
    orch = get_orch(session_id)
    orch.run_phase4_report()
    sessions[session_id]["phase"] = "report"

    return jsonify({
        "success": True,
        "report": report_text,
        "phase": "report",
    })


# ═══════════════════════════════════════════
# 前端入口
# ═══════════════════════════════════════════

@app.route("/")
def index():
    """前端主页"""
    return send_from_directory("frontend", "index.html")


@app.route("/configure", methods=["POST"])
def configure_llm():
    """配置LLM API"""
    try:
        from llm_client import configure_llm as cfg, isConfigured, get_llm_client
        data = request.get_json()
        api_key = data.get("api_key", "").strip()
        provider = data.get("provider", "deepseek")
        if not api_key:
            return jsonify({"success": False, "error": "请提供API Key"}), 400
        cfg(provider=provider, api_key=api_key)
        llm = get_llm_client()
        test = llm.generate("你好，请回复OK", max_tokens=30)
        return jsonify({"success": True, "message": f"{provider} API 连接成功", "test": test[:80]})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/health", methods=["GET"])
def health():
    """健康检查"""
    return jsonify({"status": "ok", "sessions": len(sessions)})


if __name__ == "__main__":
    print("=" * 60)
    print("  面试准备系统 API 服务")
    print("  前端: http://localhost:8888")
    print("=" * 60)
    app.run(host="0.0.0.0", port=8888, debug=True)
