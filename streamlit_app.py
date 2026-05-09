"""
Streamlit版本 - 简历智能面试准备系统
"""
import streamlit as st
import os
from models import Resume, JobDescription, CompanyInfo, InterviewQuestion
from llm_client import configure_llm, isConfigured, get_llm_client
from services import IntelligentOrchestrator
from agents import MockInterviewerAgent

# 页面配置
st.set_page_config(
    page_title="简历智能面试准备系统",
    page_icon="📋",
    layout="wide"
)

# 初始化session state
if 'questions' not in st.session_state:
    st.session_state.questions = []
if 'current_idx' not in st.session_state:
    st.session_state.current_idx = 0
if 'answers' not in st.session_state:
    st.session_state.answers = {}
if 'report' not in st.session_state:
    st.session_state.report = None
if 'resume_text' not in st.session_state:
    st.session_state.resume_text = ""
if 'jd_text' not in st.session_state:
    st.session_state.jd_text = ""
if 'position_title' not in st.session_state:
    st.session_state.position_title = ""
if 'configured' not in st.session_state:
    st.session_state.configured = False


def configure_api(api_key: str, provider: str = "deepseek"):
    """配置API"""
    try:
        configure_llm(provider=provider, api_key=api_key)
        st.session_state.configured = True
        return True
    except Exception as e:
        st.error(f"配置失败: {e}")
        return False


def generate_questions():
    """生成面试问题"""
    if not isConfigured():
        st.error("请先配置API密钥")
        return []

    resume = Resume()
    resume.raw_text = st.session_state.resume_text

    jd = JobDescription()
    jd.raw_text = st.session_state.jd_text
    jd.title = st.session_state.position_title

    try:
        orch = IntelligentOrchestrator()
        orch.load_resume(resume)
        orch.load_jd(jd)
        questions = orch.generate_customized_questions()

        # 确保有6个问题
        while len(questions) < 6:
            questions.append(InterviewQuestion(
                id=f"Q{len(questions)+1}",
                type=["behavioral", "technical", "practical"][len(questions) % 3],
                question=f"请描述一次相关的{['项目经历', '团队协作', '技术挑战', '专业能力', '解决问题', '场景模拟'][len(questions)]}",
                ideal_answer_framework="使用STAR原则组织回答"
            ))

        return questions
    except Exception as e:
        st.error(f"生成问题失败: {e}")
        return []


def generate_report():
    """生成评估报告"""
    if not isConfigured():
        return None

    try:
        llm = get_llm_client()

        qa_lines = []
        for i, q in enumerate(st.session_state.questions):
            ans = st.session_state.answers.get(i, "")
            qa_lines.append(f"问题{i+1}: {q.question}\n回答: {ans or '（未回答）'}")

        qa_summary = "\n\n".join(qa_lines)

        prompt = f"""# 面试评估报告

## 候选人信息
姓名: {st.session_state.get('candidate_name', '未知')}
应聘职位: {st.session_state.position_title}

## 简历摘要
{st.session_state.resume_text[:500]}

## JD摘要
{st.session_state.jd_text[:300]}

## 问答记录
{qa_summary}

## 任务
生成一份易读的面试评估报告，包含：

# 面试评估报告

## 综合评分
评分: X/10 | 评价: [一句话总结]

---

## 各题分析

### 问题1: [问题摘要]
| 维度 | 得分 | 说明 |
|------|------|------|
| 专业性 | X/10 | [一句话] |
| 完整性 | X/10 | [一句话] |
| 具体性 | X/10 | [一句话] |

**亮点**:
- [亮点1]

**不足**:
- [不足1]

---

## 优势 & 劣势

**优势**:
1. [优势1]

**劣势**:
1. [劣势1]

---

## 建议
[2-3句话建议]
"""

        report = llm.generate(prompt, temperature=0.5, max_tokens=2048)
        return report

    except Exception as e:
        st.error(f"生成报告失败: {e}")
        return None


# ==================== 页面内容 ====================

# 侧边栏 - API配置
with st.sidebar:
    st.header("⚙️ API配置")

    provider = st.selectbox("选择API", ["DeepSeek", "OpenAI", "Claude"])

    api_key = st.text_input("API密钥", type="password", help="sk-...")

    if st.button("配置"):
        if api_key:
            provider_map = {"DeepSeek": "deepseek", "OpenAI": "openai", "Claude": "claude"}
            if configure_api(api_key, provider_map[provider]):
                st.success("✅ 配置成功！")
        else:
            st.warning("请输入API密钥")

    st.divider()

    if isConfigured():
        st.success("✅ API已配置")
    else:
        st.info("请配置API密钥")

    st.divider()
    st.caption("DeepSeek获取: platform.deepseek.com")


# 主页面
st.title("📋 简历智能面试准备系统")
st.markdown("---")

# 阶段1: 输入信息
if not st.session_state.questions:

    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("📄 上传简历")
        resume_input = st.text_area(
            "粘贴简历内容",
            height=300,
            placeholder="请粘贴简历的完整内容..."
        )
        if resume_input:
            st.session_state.resume_text = resume_input

    with col2:
        st.subheader("💼 职位信息")
        position = st.text_input("职位名称", placeholder="例如：电商运营经理")
        company = st.text_input("公司名称", placeholder="例如：字节跳动")

        jd_input = st.text_area(
            "粘贴JD（可选）",
            height=150,
            placeholder="粘贴职位描述，越详细问题越精准..."
        )

        if position:
            st.session_state.position_title = position
        if jd_input:
            st.session_state.jd_text = jd_input

    st.markdown("---")

    if st.button("🚀 开始生成面试问题", type="primary", use_container_width=True):
        if not isConfigured():
            st.error("请先配置API密钥")
        elif not resume_input:
            st.error("请粘贴简历内容")
        elif not position:
            st.error("请输入职位名称")
        else:
            with st.spinner("正在生成定制化面试问题..."):
                questions = generate_questions()
                if questions:
                    st.session_state.questions = questions
                    st.session_state.answers = {}
                    st.session_state.current_idx = 0
                    st.rerun()

# 阶段2: 面试答题
elif st.session_state.questions and not st.session_state.report:

    questions = st.session_state.questions
    total = len(questions)
    idx = st.session_state.current_idx

    # 顶部导航
    st.subheader("📝 模拟面试")
    cols = st.columns(total)
    for i, q in enumerate(questions):
        with cols[i]:
            answered = i in st.session_state.answers and st.session_state.answers[i]
            if i == idx:
                st.markdown(f"**问题{i+1}** 👈")
            elif answered:
                st.markdown(f"问题{i+1} ✅")
            else:
                st.markdown(f"问题{i+1} ⬜")

    st.markdown("---")

    # 当前问题
    q = questions[idx]
    q_type_map = {"behavioral": "行为面试", "technical": "技术问题", "practical": "实操题"}
    st.markdown(f"**类型**: {q_type_map.get(q.type, '面试题')}")
    st.markdown(f"### {q.question}")

    # 回答输入
    st.markdown("**请输入你的回答:**")
    default_answer = st.session_state.answers.get(idx, "")
    answer = st.text_area(
        "回答区域",
        value=default_answer,
        height=200,
        label_visibility="collapsed"
    )

    col1, col2, col3 = st.columns([1, 1, 1])

    with col1:
        if st.button("⬅️ 上一题", disabled=idx == 0):
            if answer:
                st.session_state.answers[idx] = answer
            st.session_state.current_idx -= 1
            st.rerun()

    with col2:
        if st.button("💾 保存答案", use_container_width=True):
            st.session_state.answers[idx] = answer
            st.success("答案已保存")

    with col3:
        if st.button("下一题 ➡️", disabled=idx == total - 1):
            if answer:
                st.session_state.answers[idx] = answer
            st.session_state.current_idx += 1
            st.rerun()

    st.markdown("---")

    # 显示已回答数量
    answered_count = len([a for a in st.session_state.answers.values() if a])
    st.progress(answered_count / total, text=f"已回答 {answered_count}/{total} 题")

    # 完成面试按钮
    if answered_count > 0:
        if st.button("📊 生成评估报告", type="primary", use_container_width=True):
            with st.spinner("正在生成评估报告..."):
                report = generate_report()
                if report:
                    st.session_state.report = report
                    st.rerun()

# 阶段3: 报告
elif st.session_state.report:
    st.subheader("📊 面试评估报告")

    # 重新开始按钮
    if st.button("🔄 重新开始"):
        st.session_state.questions = []
        st.session_state.answers = {}
        st.session_state.current_idx = 0
        st.session_state.report = None
        st.rerun()

    st.markdown("---")

    # 渲染Markdown报告
    st.markdown(st.session_state.report)

    # 下载报告按钮
    st.download_button(
        "📥 下载报告",
        st.session_state.report,
        file_name="面试评估报告.md",
        mime="text/markdown"
    )
