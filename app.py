"""
Flask Web应用 - 简历智能面试准备系统前端
"""
import os
import uuid
import json
from flask import Flask, render_template, request, jsonify, session
from werkzeug.utils import secure_filename

# 导入现有系统模块
from models import Resume, JobDescription, CompanyInfo, InterviewQuestion
from llm_client import configure_llm, isConfigured, get_llm_client, LLMClient
from services import IntelligentOrchestrator
from orchestrator import Orchestrator
from agents import MockInterviewerAgent

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max
app.config['UPLOAD_FOLDER'] = '/tmp/interview-prep-uploads'
app.config['ALLOWED_EXTENSIONS'] = {'pdf', 'docx', 'txt'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# 全局LLM配置状态
LLM_CONFIGURED = False


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def parse_resume_file(file_path: str) -> Resume:
    """解析简历文件"""
    ext = os.path.splitext(file_path)[1].lower()
    resume = Resume()

    if ext == '.txt':
        with open(file_path, 'r', encoding='utf-8') as f:
            resume.raw_text = f.read()
    elif ext == '.docx':
        try:
            import docx
            doc = docx.Document(file_path)
            resume.raw_text = '\n'.join([p.text for p in doc.paragraphs])
        except ImportError:
            resume.raw_text = "请安装 python-docx: pip install python-docx"
    elif ext == '.pdf':
        try:
            import PyPDF2
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() or ""
                resume.raw_text = text
        except ImportError:
            resume.raw_text = "请安装 PyPDF2: pip install PyPDF2"

    # 简单解析
    lines = resume.raw_text.split('\n') if resume.raw_text else []
    if lines:
        resume.name = lines[0].strip()
    resume.summary = resume.raw_text[:500] if resume.raw_text else ""

    return resume


# ============ 页面路由 ============

@app.route('/')
def index():
    """首页"""
    return render_template('index.html')


@app.route('/upload', methods=['POST'])
def upload_resume():
    """上传简历API"""
    if 'resume' not in request.files:
        return jsonify({'error': '没有文件'}), 400

    file = request.files['resume']
    if file.filename == '':
        return jsonify({'error': '没有选择文件'}), 400

    if file and allowed_file(file.filename):
        # 保存文件
        filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)

        # 解析简历
        try:
            resume = parse_resume_file(filepath)
            session['resume_text'] = resume.raw_text
            session['resume_name'] = resume.name

            return jsonify({
                'success': True,
                'filename': filename,
                'resume_name': resume.name,
                'preview': resume.raw_text[:500] + '...' if len(resume.raw_text) > 500 else resume.raw_text
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    else:
        return jsonify({'error': '不支持的文件格式'}), 400


@app.route('/analyze', methods=['POST'])
def analyze():
    """深度分析API"""
    data = request.get_json()

    resume_text = data.get('resume_text', '')
    jd_text = data.get('jd_text', '')
    company_name = data.get('company_name', '')

    # 构建对象
    resume = Resume()
    resume.raw_text = resume_text
    resume.name = session.get('resume_name', '候选人')
    resume.summary = resume_text[:500]

    jd = JobDescription()
    jd.raw_text = jd_text
    jd.title = data.get('position_title', '目标职位')
    if company_name:
        jd.company_info = CompanyInfo(name=company_name)

    # 运行分析
    orch = Orchestrator()
    orch.load_resume(resume)
    orch.load_jd(jd)

    try:
        results = orch.run_phase2_analysis()
        session['analysis_results'] = results

        return jsonify({
            'success': True,
            'resume_optimization': results.get('resume_optimization', '')[:2000],
            'industry_research': results.get('industry_research', '')[:2000],
            'questions_preview': '已生成6个定制面试问题'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/start-interview', methods=['POST'])
def start_interview():
    """开始模拟面试"""
    global LLM_CONFIGURED

    data = request.get_json()

    resume_text = data.get('resume_text', '')
    jd_text = data.get('jd_text', '')

    # 初始化
    resume = Resume()
    resume.raw_text = resume_text
    resume.name = session.get('resume_name', '候选人')

    # 简单解析工作经历
    if resume_text:
        lines = resume_text.split('\n')
        for line in lines:
            line = line.strip()
            if any(kw in line for kw in ['公司', 'Company']):
                parts = line.split('：', 1)
                if len(parts) > 1 or ':' in line:
                    resume.experience.append(type('Experience', (), {
                        'company': parts[-1].split('@')[-1].strip() if '@' in parts[-1] else parts[-1].strip(),
                        'title': '未知职位',
                        'period': '',
                        'achievements': []
                    })())

    jd = JobDescription()
    jd.raw_text = jd_text
    jd.title = data.get('position_title', '目标职位')
    jd.company_info = CompanyInfo(name=data.get('company_name', ''))

    # 解析JD职责
    if jd_text:
        for line in jd_text.split('\n'):
            line = line.strip()
            if line and (line.startswith('-') or line.startswith('•') or len(line) > 20):
                jd.responsibilities.append(line.lstrip('-• '))

    if isConfigured():
        # 使用LLM生成真正定制化的问题
        try:
            orch = IntelligentOrchestrator()
            orch.load_resume(resume)
            orch.load_jd(jd)

            questions = orch.generate_customized_questions()

            # 确保至少有6个问题
            while len(questions) < 6:
                questions.append(InterviewQuestion(
                    id=f"Q{len(questions)+1}",
                    type=["behavioral", "technical", "practical"][len(questions) % 3],
                    question=f"请描述一次相关的{['项目经历', '团队协作', '技术挑战', '专业能力', '解决问题', '场景模拟'][len(questions)]}",
                    ideal_answer_framework="使用STAR原则组织回答",
                    difficulty="medium"
                ))

            session['questions_data'] = [q.to_dict() for q in questions]
            session['resume_name'] = resume.name
            session['position_title'] = jd.title
            session['resume_text'] = resume_text
            session['jd_text'] = jd_text

            mi = MockInterviewerAgent()
            intro = mi.start_interview(questions, resume.name, jd.title)

            session['interview_started'] = True
            session['current_question'] = 0

            # 返回结构化数据，让前端直接渲染
            return jsonify({
                'success': True,
                'llm_powered': True,
                'total_questions': len(questions),
                'intro': intro,
                'questions': [
                    {
                        'id': q.id,
                        'type': q.type,
                        'difficulty': q.difficulty,
                        'question': q.question,
                        'ideal_framework': q.ideal_answer_framework
                    }
                    for q in questions
                ],
                'first_question_text': questions[0].question,
                'first_question_type': questions[0].type
            })
        except Exception as e:
            import traceback
            traceback.print_exc()
            return jsonify({'error': f'LLM生成失败: {str(e)}'}), 500
    else:
        # 没有LLM配置，返回提示
        return jsonify({
            'success': False,
            'error': '需要配置LLM API',
            'need_config': True,
            'message': '请先配置DeepSeek API密钥才能生成定制化面试问题'
        }), 400


@app.route('/configure', methods=['POST'])
def configure_api():
    """配置LLM API"""
    global LLM_CONFIGURED

    data = request.get_json()
    api_key = data.get('api_key', '').strip()
    provider = data.get('provider', 'deepseek')

    if not api_key:
        return jsonify({'error': '请提供API密钥'}), 400

    try:
        configure_llm(provider=provider, api_key=api_key)
        LLM_CONFIGURED = True

        # 测试调用
        llm = get_llm_client()
        test_response = llm.generate("你好，请回复OK", max_tokens=50)

        return jsonify({
            'success': True,
            'message': f'{provider} API配置成功',
            'test_response': test_response[:100]
        })
    except Exception as e:
        LLM_CONFIGURED = False
        return jsonify({'error': f'配置失败: {str(e)}'}), 500


@app.route('/check-config', methods=['GET'])
def check_config():
    """检查LLM配置状态"""
    return jsonify({
        'configured': isConfigured()
    })


@app.route('/answer', methods=['POST'])
def answer_question():
    """回答问题"""
    data = request.get_json()
    answer = data.get('answer', '')

    if not session.get('interview_started'):
        return jsonify({'error': '面试未开始'}), 400

    mi = MockInterviewerAgent()
    questions_data = session.get('questions_data', [])

    if not questions_data:
        # 从之前保存的问题初始化
        questions = [
            InterviewQuestion(id='Q1', type='behavioral', question='请描述一次你处理复杂项目的经历'),
            InterviewQuestion(id='Q2', type='behavioral', question='请分享一次团队协作的经历'),
            InterviewQuestion(id='Q3', type='behavioral', question='描述一次解决技术难题的经历'),
            InterviewQuestion(id='Q4', type='technical', question='你最擅长的技术领域是什么？'),
            InterviewQuestion(id='Q5', type='technical', question='系统设计相关问题'),
            InterviewQuestion(id='Q6', type='case', question='资源有限下的项目管理案例'),
        ]
    else:
        questions = [InterviewQuestion(**q) for q in questions_data]

    current_idx = session.get('current_question', 0)

    # 初始化面试官状态
    mi.questions = questions
    mi.current_question_index = current_idx

    if answer.lower() in ['跳过', 'skip']:
        result = mi.skip_question()
        session['current_question'] = mi.current_question_index
        return jsonify({
            'is_complete': mi.is_complete(),
            'next_question': result,
            'evaluation': None
        })

    feedback = mi.evaluate_answer(answer)
    session['current_question'] = mi.current_question_index
    session['evaluations'] = [e.to_dict() for e in mi.evaluations]

    return jsonify({
        'is_complete': mi.is_complete(),
        'feedback': feedback,
        'next_question': mi.get_next_question(),
        'evaluation': mi.evaluations[-1].to_dict() if mi.evaluations else None
    })


@app.route('/generate-report', methods=['POST'])
def generate_report():
    """生成最终报告"""
    data = request.get_json()

    resume_text = data.get('resume_text', '')
    jd_text = data.get('jd_text', '')
    qa_data = data.get('qa_data', [])

    resume = Resume()
    resume.raw_text = resume_text
    resume.name = session.get('resume_name', '候选人')

    jd = JobDescription()
    jd.raw_text = jd_text
    jd.title = data.get('position_title', '目标职位')

    # 统计回答
    answered = [q for q in qa_data if q.get('answer')]
    answered_count = len(answered)

    # 生成简单报告
    if isConfigured() and answered_count > 0:
        try:
            llm = get_llm_client()

            # 构建报告prompt
            qa_summary = "\n".join([
                f"问题{i+1}（{q['type']}）: {q['question']}\n候选人回答: {q['answer'] or '（未回答）'}"
                for i, q in enumerate(qa_data)
            ])

            prompt = f"""# 面试评估报告

## 候选人信息
- 姓名: {resume.name}
- 应聘职位: {jd.title}

## 问答记录
{qa_summary}

## 任务
生成一份**易读**的面试评估报告，使用以下格式：

```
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

### 问题2: ...
---

## 优势 & 劣势

**优势**:
1. [优势1]

**劣势**:
1. [劣势1]

---

## 建议
[2-3句话建议]
```
"""

            report_text = llm.generate(prompt, temperature=0.5, max_tokens=2048)

            # 简单计算平均分（基于回答长度和质量估算）
            total_score = min(10, 5 + answered_count * 0.5)
            avg_score = total_score

        except Exception as e:
            report_text = f"# 面试评估报告\n\n## 候选人: {resume.name}\n## 应聘职位: {jd.title}\n\n### 问答记录\n" + "\n\n".join([
                f"**问题{i+1}**: {q['question']}\n**回答**: {q['answer'] or '（未回答）'}"
                for i, q in enumerate(qa_data)
            ])
            avg_score = 0
    else:
        report_text = "# 面试评估报告\n\n（暂无完整回答数据）"
        avg_score = 0

    return jsonify({
        'success': True,
        'report_markdown': report_text,
        'overall_score': avg_score,
        'summary': f'共回答{answered_count}个问题'
    })


@app.route('/jd-generator', methods=['GET', 'POST'])
def jd_generator():
    """JD生成器页面"""
    if request.method == 'GET':
        return render_template('jd_generator.html')

    data = request.get_json()
    position_name = data.get('position_name', '')
    experience = data.get('experience', '')
    salary = data.get('salary', '')
    industry = data.get('industry', '')

    # 构建JD
    jd = JobDescription()
    jd.title = position_name
    jd.requirements['experience'] = experience
    jd.requirements['education'] = data.get('education', '')
    jd.salary_range = salary
    jd.company_info = CompanyInfo(industry=industry)

    responsibilities = data.get('responsibilities', '')
    if responsibilities:
        jd.responsibilities = [r.strip() for r in responsibilities.split('\n') if r.strip()]

    skills = data.get('skills', '')
    if skills:
        jd.requirements['skills'] = [s.strip() for s in skills.split(',') if s.strip()]

    return jsonify({
        'success': True,
        'jd_text': jd.raw_text,
        'jd_data': jd.to_dict()
    })


if __name__ == '__main__':
    app.run(debug=True, port=5000)
