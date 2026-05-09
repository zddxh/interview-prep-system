#!/usr/bin/env python3
"""
面试准备系统 — Streamlit 版
四阶段工作流：数据收集 → 深度分析 → 模拟面试 → 综合报告
支持题目间回跳修改
"""
import streamlit as st
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import Resume, JobDescription, CompanyInfo
from orchestrator import Orchestrator

st.set_page_config(
    page_title="面试准备系统",
    page_icon="🎯",
    layout="wide",
)

# ═══════════════════════════════════════════
# Session State 初始化
# ═══════════════════════════════════════════

DEFAULTS = {
    "orch": None,
    "phase": "collection",
    "resume_ok": False,
    "jd_ok": False,
    "llm_ok": False,
    "analysis_done": False,
    "questions": [],
    "interview_started": False,
    "current_idx": 0,
    "forward_idx": None,
    "jump_target": None,
    "answer_text": "",
    "feedback": "",
    "last_feedback": "",
    "interview_done": False,
    "company_name": "",
    "company_extra": "",
}

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


def get_orch():
    if st.session_state.orch is None:
        st.session_state.orch = Orchestrator()
    return st.session_state.orch


# ═══════════════════════════════════════════
# Sidebar
# ═══════════════════════════════════════════

with st.sidebar:
    st.markdown("## 🎯 面试准备")

    phase_labels = {
        "collection": "📋 数据收集",
        "analysis": "🔍 深度分析",
        "simulation": "🎙️ 模拟面试",
        "report": "📊 综合报告",
    }

    phase = st.radio(
        "阶段",
        list(phase_labels.keys()),
        format_func=lambda x: phase_labels[x],
        key="phase_radio",
        index=list(phase_labels.keys()).index(st.session_state.phase),
        label_visibility="collapsed",
    )

    if phase != st.session_state.phase:
        st.session_state.phase = phase
        st.rerun()

    st.divider()

    orch = get_orch()
    st.caption("**状态**")
    st.caption(f"简历: {'✅' if st.session_state.resume_ok else '⬜'}")
    st.caption(f"JD: {'✅' if st.session_state.jd_ok else '⬜'}")
    st.caption(f"LLM: {'✅' if st.session_state.llm_ok else '⬜'}")
    st.caption(f"分析: {'✅' if st.session_state.analysis_done else '⬜'}")

    if st.session_state.interview_started and hasattr(orch, 'mock_interviewer'):
        mi = orch.mock_interviewer
        answered = sum(1 for e in mi.detailed_evaluations if e.weighted_score > 0)
        st.caption(f"面试: {answered}/{len(mi.questions)} 题")


# ═══════════════════════════════════════════
# Phase 1: 数据收集
# ═══════════════════════════════════════════

def render_phase1():
    st.header("📋 第一步：准备面试素材")

    # --- Resume ---
    st.subheader("📄 上传简历")
    tab1, tab2 = st.tabs(["📁 文件上传", "📝 粘贴文本"])

    with tab1:
        uploaded = st.file_uploader("选择文件 (.txt / .pdf / .docx)", type=["txt", "pdf", "docx"])
        if uploaded and st.button("解析文件", key="parse_file"):
            with st.spinner("解析中..."):
                try:
                    text = ""
                    if uploaded.name.endswith(".txt"):
                        text = uploaded.read().decode("utf-8", errors="ignore")
                    elif uploaded.name.endswith(".pdf"):
                        try:
                            import PyPDF2
                            import io
                            reader = PyPDF2.PdfReader(io.BytesIO(uploaded.read()))
                            text = ""
                            for page in reader.pages:
                                text += page.extract_text() or ""
                        except Exception as e:
                            text = f"PDF解析失败: {e}。请复制文本粘贴。"
                    elif uploaded.name.endswith(".docx"):
                        try:
                            from docx import Document
                            import io
                            doc = Document(io.BytesIO(uploaded.read()))
                            text = "\n".join([p.text for p in doc.paragraphs])
                        except Exception as e:
                            text = f"DOCX解析失败: {e}。请复制文本粘贴。"

                    if text.strip():
                        orch = get_orch()
                        resume = Resume()
                        resume.raw_text = text
                        lines = text.strip().split("\n")
                        resume.name = lines[0].strip() if lines else "未知"
                        resume.summary = text[:500]
                        orch.load_resume(resume)
                        st.session_state.resume_ok = True
                        st.success(f"✓ 简历已加载: {resume.name}")
                    else:
                        st.error("未能解析文件内容，请复制文本粘贴")
                except Exception as e:
                    st.error(f"解析失败: {e}")

    with tab2:
        text = st.text_area("粘贴简历内容（第一行写姓名）", height=200, key="cv_text")
        if st.button("提交简历文本") and text.strip():
            orch = get_orch()
            resume = Resume()
            resume.raw_text = text
            lines = text.strip().split("\n")
            resume.name = lines[0].strip() if lines else "未知"
            resume.summary = text[:500]
            orch.load_resume(resume)
            st.session_state.resume_ok = True
            st.success(f"✓ 简历已加载: {resume.name}")

    st.divider()

    # --- JD ---
    st.subheader("📋 职位描述 (JD)")
    tab3, tab4 = st.tabs(["📝 粘贴JD", "🤖 按模板生成"])

    with tab3:
        jd_text = st.text_area("粘贴职位描述", height=150, key="jd_text")
        if st.button("提交JD") and jd_text.strip():
            orch = get_orch()
            jd = JobDescription()
            jd.raw_text = jd_text
            lines = [l.strip() for l in jd_text.strip().split("\n") if l.strip()]
            jd.title = "该岗位"
            for line in lines:
                if len(line) < 25 and not line[0].isdigit() and "职责" not in line and "负责" not in line:
                    jd.title = line
                    break
            for line in lines:
                if line.startswith(("-", "•", "*")) or (line and line[0].isdigit() and ". " in line):
                    jd.responsibilities.append(line.lstrip("-•* 0123456789. ").strip())
                elif len(line) > 10 and len(jd.responsibilities) < 10:
                    jd.responsibilities.append(line)
            orch.load_jd(jd)
            st.session_state.jd_ok = True
            st.success(f"✓ JD已加载: {jd.title} ({len(jd.responsibilities)}条职责)")

    with tab4:
        col1, col2 = st.columns(2)
        with col1:
            jd_title = st.text_input("岗位名称", placeholder="如：高级后端工程师")
            jd_exp = st.text_input("工作年限", placeholder="如：5-7年")
        with col2:
            jd_industry = st.text_input("所属行业", placeholder="互联网 / 电商")
            jd_salary = st.text_input("薪资范围", placeholder="如：30K-45K")
        jd_extra = st.text_input("补充信息（可选）", placeholder="技术栈、业务场景等")

        if st.button("生成JD") and jd_title:
            orch = get_orch()
            jd = JobDescription(
                title=jd_title,
                requirements={
                    "experience": f"{jd_exp}年" if jd_exp else "3-5年",
                    "skills": "",
                    "education": "本科及以上",
                },
                responsibilities=[f"负责{jd_title}相关的核心业务工作"],
            )
            jd.company_info = CompanyInfo(industry=jd_industry or "互联网")
            orch.load_jd(jd)
            st.session_state.jd_ok = True
            st.success(f"✓ JD已生成: {jd_title}")

    st.divider()

    # --- Company ---
    st.subheader("🏢 目标公司（可选）")
    col1, col2 = st.columns(2)
    with col1:
        co_name = st.text_input("公司名称", key="co_name")
    with col2:
        co_industry = st.text_input("行业", key="co_industry")
    co_extra = st.text_input("补充信息", key="co_extra", placeholder="规模、业务特点等")

    if st.button("保存公司信息"):
        orch = get_orch()
        if orch.jd:
            orch.jd.company_info.name = co_name or orch.jd.company_info.name
            orch.jd.company_info.industry = co_industry or orch.jd.company_info.industry
        st.session_state.company_name = co_name
        st.session_state.company_extra = co_extra
        st.success("✓ 公司信息已保存")

    st.divider()

    # --- LLM Config ---
    st.subheader("🔑 LLM API 配置（可选）")
    provider = st.selectbox("Provider", ["deepseek", "openai", "claude"])
    api_key = st.text_input("API Key", type="password", placeholder="sk-...")

    if st.button("连接测试") and api_key.strip():
        with st.spinner("连接中..."):
            try:
                from llm_client import configure_llm as cfg, get_llm_client
                cfg(provider=provider, api_key=api_key.strip())
                llm = get_llm_client()
                test = llm.generate("你好，请回复OK", max_tokens=30)
                st.session_state.llm_ok = True
                st.success(f"✓ {provider} API 连接成功")
            except Exception as e:
                st.error(f"连接失败: {e}")

    st.divider()

    # --- Start Analysis ---
    if st.session_state.resume_ok and st.session_state.jd_ok:
        st.success("✅ 简历和JD已就绪")
        if st.button("⚡ 开始深度分析", type="primary", use_container_width=True):
            with st.spinner("深度分析中..."):
                orch = get_orch()
                orch.run_phase2_analysis(company_extra=st.session_state.company_extra)
                st.session_state.analysis_done = True
                st.session_state.phase = "simulation"
                st.rerun()
    else:
        missing = []
        if not st.session_state.resume_ok:
            missing.append("简历")
        if not st.session_state.jd_ok:
            missing.append("JD")
        st.info(f"请先完成: {', '.join(missing)}")


# ═══════════════════════════════════════════
# Phase 2: 深度分析
# ═══════════════════════════════════════════

def render_phase2():
    st.header("🔍 深度分析")

    if not st.session_state.resume_ok or not st.session_state.jd_ok:
        st.warning("请先在「数据收集」步骤完成简历和JD的提交")
        if st.button("返回数据收集"):
            st.session_state.phase = "collection"
            st.rerun()
        return

    if not st.session_state.analysis_done:
        with st.spinner("分析中..."):
            orch = get_orch()
            orch.run_phase2_analysis(company_extra=st.session_state.company_extra)
            st.session_state.analysis_done = True
        st.success("✓ 深度分析完成")

    st.info("✅ 三层交叉分析已完成（行业研究 · 简历优化 · 问题生成）")
    if st.button("进入模拟面试 →", type="primary"):
        st.session_state.phase = "simulation"
        st.rerun()


# ═══════════════════════════════════════════
# Phase 3: 模拟面试
# ═══════════════════════════════════════════

def _start_interview():
    """初始化面试"""
    orch = get_orch()
    interviewer = orch.run_phase3_simulation()

    candidate_name = orch.resume.name or "候选人"
    position = orch.jd.title or "该岗位"

    intro = interviewer.start_interview(
        questions=orch.questions,
        candidate_name=candidate_name,
        position=position,
    )

    st.session_state.questions = [
        {"id": q.id, "type": q.type, "question": q.question, "difficulty": q.difficulty}
        for q in orch.questions
    ]
    st.session_state.interview_started = True
    st.session_state.current_idx = 0
    st.session_state.forward_idx = None
    st.session_state.jump_target = None
    st.session_state.answer_text = ""
    st.session_state.feedback = ""
    st.session_state.last_feedback = ""
    st.session_state.interview_done = False

    return intro


def render_phase3():
    st.header("🎙️ 模拟面试")

    orch = get_orch()

    if not orch.resume or not orch.jd:
        st.warning("请先完成数据收集和分析")
        if st.button("返回准备"):
            st.session_state.phase = "collection"
            st.rerun()
        return

    if not st.session_state.interview_started:
        with st.spinner("准备面试题目..."):
            intro = _start_interview()
        with st.expander("📋 面试说明", expanded=True):
            st.text(intro)

    mi = orch.mock_interviewer

    # Handle jump target
    if st.session_state.jump_target is not None:
        target = st.session_state.jump_target
        st.session_state.jump_target = None

        if st.session_state.forward_idx is None:
            st.session_state.forward_idx = st.session_state.current_idx

        result = mi.jump_to_question(target)
        if "error" not in result:
            st.session_state.current_idx = target
            st.session_state.answer_text = result.get("previous_answer", "")
            st.session_state.last_feedback = result.get("previous_feedback", "")
            st.session_state.feedback = ""
        st.rerun()

    # Navigator
    if mi.questions:
        st.markdown("### 题目导航")
        states = mi.get_question_states()
        cols = st.columns(len(states) + 1)
        for i, s in enumerate(states):
            emoji = {"answered": "🟢", "skipped": "🟡", "current": "🟣", "pending": "⚪"}.get(s["status"], "⚪")
            label = f"{emoji} Q{i+1}"
            with cols[i]:
                disabled = s["status"] == "current" and st.session_state.forward_idx is None
                if st.button(
                    label,
                    key=f"nav_q_{i}",
                    use_container_width=True,
                    type="primary" if s["status"] == "current" else "secondary",
                    disabled=disabled,
                    help=f"第{i+1}题 · {s['status']}{' · '+str(s['score'])+'分' if s['score'] else ''}",
                ):
                    st.session_state.jump_target = i
                    st.rerun()
        with cols[-1]:
            if st.session_state.forward_idx is not None:
                target = st.session_state.forward_idx
                if st.button(f"📍 回到Q{target + 1}", key="return_btn", use_container_width=True):
                    st.session_state.jump_target = target
                    st.session_state.forward_idx = None
                    st.rerun()

    # Complete?
    if st.session_state.interview_done or mi.is_complete():
        st.success("🎉 面试全部完成！")
        if st.button("📊 查看综合报告", type="primary"):
            st.session_state.interview_done = True
            st.session_state.phase = "report"
            st.rerun()
        return

    # Current question
    idx = st.session_state.current_idx
    total = len(mi.questions)

    if idx >= total:
        st.session_state.interview_done = True
        st.rerun()

    q = mi.questions[idx]

    type_labels = {"behavioral": "行为面试", "technical": "技术问题", "case": "案例分析"}
    diff_labels = {"easy": "基础", "medium": "中等", "hard": "挑战"}

    st.markdown(f"### 📌 第 {idx + 1}/{total} 题")
    st.caption(f"类型: {type_labels.get(q.type, q.type)} | 难度: {diff_labels.get(q.difficulty, '')}")

    with st.container(border=True):
        st.markdown(f"**{q.question}**")
        if idx == 0:
            st.info("💡 建议使用 STAR 原则（情境-任务-行动-结果）组织回答")

    if st.session_state.last_feedback:
        with st.expander("📊 上次评估反馈", expanded=False):
            st.markdown(st.session_state.last_feedback)

    # Feedback from current submission
    if st.session_state.feedback:
        with st.container(border=True):
            st.markdown("### 📊 评估反馈")
            st.markdown(st.session_state.feedback)

    # Answer input
    answer = st.text_area(
        "✍️ 你的回答",
        value=st.session_state.answer_text,
        height=200,
        key=f"answer_input_{idx}",
        placeholder="在此输入你的回答...",
    )

    col1, col2, col3 = st.columns([1, 1, 2])
    with col1:
        if st.button("💡 提示", use_container_width=True, key=f"hint_{idx}"):
            hint = mi.give_hint()
            st.info(hint)
    with col2:
        if st.button("⏭ 跳过", use_container_width=True, key=f"skip_{idx}"):
            mi.skip_question()
            st.session_state.answer_text = ""
            st.session_state.last_feedback = ""
            st.session_state.feedback = ""

            if mi.is_complete():
                st.session_state.interview_done = True
                st.rerun()

            if st.session_state.forward_idx is not None:
                target = st.session_state.forward_idx
                st.session_state.forward_idx = None
                result = mi.jump_to_question(target)
                if "error" not in result:
                    st.session_state.current_idx = target
                    st.session_state.answer_text = result.get("previous_answer", "")
            else:
                st.session_state.current_idx = mi.current_question_index
            st.rerun()

    with col3:
        submit_label = "📤 提交修改" if st.session_state.forward_idx is not None else "📤 提交回答"
        if st.button(submit_label, type="primary", use_container_width=True, key=f"submit_{idx}") and answer.strip():
            with st.spinner("评估中..."):
                feedback = mi.evaluate_answer(answer)
                st.session_state.feedback = feedback
                st.session_state.last_feedback = ""

                if mi.is_complete():
                    st.session_state.interview_done = True
                    st.rerun()

                if st.session_state.forward_idx is not None:
                    target = st.session_state.forward_idx
                    st.session_state.forward_idx = None
                    result = mi.jump_to_question(target)
                    if "error" not in result:
                        st.session_state.current_idx = target
                        st.session_state.answer_text = result.get("previous_answer", "")
                    st.toast("✓ 修改已保存，已回到当前题目")
                else:
                    st.session_state.current_idx = mi.current_question_index
                    st.session_state.answer_text = ""
                st.rerun()


# ═══════════════════════════════════════════
# Phase 4: 综合报告
# ═══════════════════════════════════════════

def render_phase4():
    st.header("📊 综合评估报告")

    orch = get_orch()
    mi = orch.mock_interviewer

    if not mi or not mi.detailed_evaluations:
        st.warning("暂无评估数据。请先完成至少一个问题的回答。")
        if st.button("进入面试"):
            st.session_state.phase = "simulation"
            st.rerun()
        return

    with st.spinner("生成报告..."):
        report_text = mi.format_comprehensive_report()
        orch.run_phase4_report()

    st.markdown(report_text)

    st.download_button(
        "📥 下载报告",
        data=report_text,
        file_name=f"interview_report_{mi.candidate_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
        mime="text/markdown",
    )

    if st.button("🔄 重新开始"):
        for k in DEFAULTS:
            st.session_state[k] = DEFAULTS[k]
        st.session_state.orch = None
        st.rerun()


# ═══════════════════════════════════════════
# Main
# ═══════════════════════════════════════════

render_map = {
    "collection": render_phase1,
    "analysis": render_phase2,
    "simulation": render_phase3,
    "report": render_phase4,
}

render_map[st.session_state.phase]()
