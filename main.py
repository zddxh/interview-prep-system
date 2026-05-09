#!/usr/bin/env python3
"""
简历智能面试准备系统 — 主入口
支持完整四阶段工作流：
  Phase 1: 启动收集（简历 + JD生成/输入 + 公司信息）
  Phase 2: 深度分析（简历优化 + 行业调研 + 面试问题生成）
  Phase 3: 互动模拟（四维度评估 + 实时反馈）
  Phase 4: 综合报告（雷达图 + 行动计划 + 推荐建议）
"""
import os
import sys
import argparse
from typing import Optional

from models import Resume, JobDescription, Experience, Education
from orchestrator import Orchestrator
from agents import MockInterviewerAgent


def parse_resume_file(file_path: str) -> Resume:
    """解析简历文件 (.txt, .docx, .pdf)"""
    ext = os.path.splitext(file_path)[1].lower()

    resume = Resume()

    if ext == ".txt":
        with open(file_path, "r", encoding="utf-8") as f:
            resume.raw_text = f.read()
        _parse_text_resume(resume)

    elif ext == ".docx":
        try:
            import docx
            doc = docx.Document(file_path)
            resume.raw_text = "\n".join([p.text for p in doc.paragraphs])
            _parse_text_resume(resume)
        except ImportError:
            print("请安装 python-docx: pip install python-docx")
            sys.exit(1)

    elif ext == ".pdf":
        try:
            import PyPDF2
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() or ""
                resume.raw_text = text
            _parse_text_resume(resume)
        except ImportError:
            print("请安装 PyPDF2: pip install PyPDF2")
            sys.exit(1)
    else:
        print(f"不支持的文件格式: {ext}")
        sys.exit(1)

    return resume


def _parse_text_resume(resume: Resume) -> None:
    """从文本解析简历"""
    lines = resume.raw_text.split("\n")
    if lines:
        resume.name = lines[0].strip()
    resume.summary = resume.raw_text[:500]


def parse_jd_text(jd_text: str) -> JobDescription:
    """解析JD文本"""
    from models import CompanyInfo

    jd = JobDescription()
    jd.raw_text = jd_text

    lines = jd_text.split("\n")
    if lines:
        jd.title = lines[0].strip()

    # 提取职责
    for line in lines[1:]:
        line = line.strip()
        if line.startswith(("-", "•", "*")) or (line[0].isdigit() and ". " in line):
            jd.responsibilities.append(line.lstrip("-•* 0123456789. ").strip())
        elif len(line) > 20:
            jd.responsibilities.append(line)

    return jd


def interactive_mode():
    """完整交互式模式"""
    print("\n" + "=" * 60)
    print("  简历智能面试准备系统 v2.0")
    print("  一人一题一方案 · 多Agent协作")
    print("=" * 60)
    print()

    orch = Orchestrator()

    # ═══════════════════════════
    # Phase 1: 启动收集
    # ═══════════════════════════

    print("━" * 60)
    print(" Phase 1: 启动收集")
    print("━" * 60)

    # Step 1: 简历
    print("\n【1/4】请提供简历文件路径（支持 .txt / .docx / .pdf）")
    print("直接按回车使用示例简历")
    print("> ", end="")
    resume_path = input().strip()
    if resume_path and os.path.exists(resume_path):
        resume = parse_resume_file(resume_path)
    else:
        resume = _create_sample_resume()
    orch.load_resume(resume)

    # Step 2: JD — 选择输入方式
    print("\n【2/4】请选择职位描述（JD）输入方式：")
    print("  [1] 粘贴JD文本")
    print("  [2] 输入JD文件路径")
    print("  [3] 通过对话生成标准JD（填写岗位信息，AI生成完整JD）")
    print("  [4] 使用示例JD")
    print("> ", end="")
    jd_choice = input().strip()

    if jd_choice == "1":
        print("\n请粘贴职位描述（支持Markdown/纯文本，输入空行结束）：")
        jd_lines = []
        while True:
            line = input()
            if not line:
                break
            jd_lines.append(line)
        jd = parse_jd_text("\n".join(jd_lines))
        orch.load_jd(jd)
    elif jd_choice == "2":
        print("\n请输入JD文件路径：")
        jd_path = input().strip()
        if os.path.exists(jd_path):
            with open(jd_path, "r", encoding="utf-8") as f:
                jd = parse_jd_text(f.read())
            orch.load_jd(jd)
        else:
            print("文件不存在，使用示例JD")
            jd = _create_sample_jd()
            orch.load_jd(jd)
    elif jd_choice == "3":
        # JD生成模式
        print("\n--- JD生成器 ---")
        print("请提供以下信息（不填则基于行业常识推断）：")
        print("岗位名称（如：高级后端工程师）:", end=" ")
        title = input().strip()
        if not title:
            title = "技术经理"
        print("所属行业（如：互联网/电商/金融）:", end=" ")
        industry = input().strip()
        if not industry:
            industry = "互联网"
        print("工作年限要求（如：5-7年）:", end=" ")
        exp_years = input().strip()
        print("薪资范围（如：30K-45K）:", end=" ")
        salary = input().strip()
        print("补充信息（团队规模/技术栈/业务场景等，可选）:")
        extra = input().strip()

        jd_prompt = orch.generate_jd(
            title=title, industry=industry,
            experience_years=exp_years, salary_range=salary,
            extra_info=extra,
        )

        print(f"\n{'─' * 50}")
        print("JD生成提示词已准备就绪。")
        print("如需完整AI生成，请将以下提示词发送给Claude API等LLM。")
        print(f"提示词长度: {len(jd_prompt)} 字符")
        print(f"{'─' * 50}")

        # 演示模式：用基础解析构建JD
        print("\n当前为演示模式，将使用输入信息构建基础JD...")
        jd = JobDescription(
            title=title,
            requirements={
                "experience": f"{exp_years}年" if exp_years else "3-5年",
                "skills": "",
                "education": "本科及以上",
            },
            responsibilities=[
                "负责核心业务系统的架构设计和开发",
                "参与技术选型和方案评审",
                "指导和培养团队成员",
            ],
        )
        jd.company_info.industry = industry
        orch.load_jd(jd)
    else:
        jd = _create_sample_jd()
        orch.load_jd(jd)

    # Step 3: 公司信息
    print("\n【3/4】请输入目标公司信息（可选，提升定制化程度）")
    print("公司名称（如：字节跳动）:", end=" ")
    company_name = input().strip()
    if company_name:
        jd.company_info.name = company_name
    print("公司行业（如：互联网/电商）:", end=" ")
    company_industry = input().strip()
    if company_industry:
        jd.company_info.industry = company_industry
    print("补充信息（公司规模/特点/你知道的任何信息，可选）:")
    company_extra = input().strip()

    # Step 4: 确认
    print("\n【4/4】信息确认：")
    print(f"  候选人: {resume.name or '未指定'}")
    print(f"  岗位: {jd.title}")
    print(f"  公司: {jd.company_info.name or '未指定'}")
    print(f"  行业: {jd.company_info.industry or '未指定'}")
    print("\n开始深度分析？按回车继续...")
    input()

    # ═══════════════════════════
    # Phase 2: 深度分析
    # ═══════════════════════════

    orch.run_phase2_analysis(company_extra=company_extra)

    # ═══════════════════════════
    # Phase 3: 互动模拟
    # ═══════════════════════════

    interviewer = orch.run_phase3_simulation()

    # 开场白
    print(interviewer.start_interview(
        questions=orch.questions,
        candidate_name=resume.name or "候选人",
        position=jd.title,
    ))

    # 交互式面试循环
    while True:
        # 显示当前问题
        next_q = interviewer.get_next_question()
        if next_q:
            print(next_q)
            print("请输入你的回答: ", end="")
        else:
            # 所有问题已完成
            print("\n输入任意内容查看综合报告，或「结束」退出...")
            print("> ", end="")

        user_input = input().strip()

        # 处理特殊指令
        if user_input.lower() in ["结束", "end", "quit", "exit"]:
            print("\n" + "=" * 60)
            print("  面试提前结束")
            print("=" * 60)
            report_text = interviewer.format_comprehensive_report()
            print(report_text)

            # 询问是否保存报告
            print("保存报告？输入路径或按回车保存为默认路径:")
            save_path = input().strip()
            if save_path:
                orch.run_phase4_report(output_path=save_path)
            else:
                orch.run_phase4_report()
            break

        if user_input.lower() in ["跳过", "skip"]:
            skip_msg = interviewer.skip_question()
            if skip_msg:
                print(skip_msg)
                if interviewer.is_complete():
                    report_text = interviewer.format_comprehensive_report()
                    print(report_text)
                    print("保存报告？输入路径或按回车:")
                    save_path = input().strip()
                    orch.run_phase4_report(
                        output_path=save_path if save_path else None
                    )
                    break
            else:
                report_text = interviewer.format_comprehensive_report()
                print(report_text)
                break
            continue

        if user_input.lower() in ["重答", "retry"]:
            print(interviewer.retry_question())
            continue

        if user_input.lower() in ["提示", "hint"]:
            print(interviewer.give_hint())
            print("\n现在请输入你的回答: ", end="")
            continue

        if not user_input and not interviewer.is_complete():
            # 空输入 — 如果是面试中，提示输入
            if not interviewer.is_complete():
                print("请输入你的回答，或输入「跳过/提示/结束」")
            continue

        # 评估回答
        if interviewer.is_complete():
            # 已完成，显示报告
            report_text = interviewer.format_comprehensive_report()
            print(report_text)
            print("保存报告？输入路径或按回车保存为默认路径:")
            save_path = input().strip()
            orch.run_phase4_report(
                output_path=save_path if save_path else None
            )
            break

        feedback = interviewer.evaluate_answer(user_input)
        print(feedback)

        if interviewer.is_complete():
            # 自动显示综合报告
            report_text = interviewer.format_comprehensive_report()
            print(report_text)
            print("保存报告？输入路径或按回车保存为默认路径:")
            save_path = input().strip()
            orch.run_phase4_report(
                output_path=save_path if save_path else None
            )
            break

    print("\n感谢使用简历智能面试准备系统！")


def _create_sample_resume() -> Resume:
    """创建示例简历"""
    return Resume(
        name="张三",
        summary="5年经验的全栈工程师，擅长Python和云原生技术",
        experience=[
            Experience(
                company="某互联网公司",
                title="高级后端工程师",
                period="2021.03 - 至今",
                achievements=[
                    "主导重构订单系统，提升吞吐量300%",
                    "设计并实现微服务架构，降低系统耦合度",
                    "引入K8s容器化部署，缩短发布周期80%",
                ],
            ),
            Experience(
                company="某科技公司",
                title="后端开发工程师",
                period="2018.07 - 2021.02",
                achievements=[
                    "开发支付模块，日均处理交易100万+",
                    "优化数据库查询，性能提升40%",
                ],
            ),
        ],
        education=[
            Education(
                school="某理工大学",
                degree="本科",
                major="计算机科学与技术",
                graduation_year="2018",
            )
        ],
        skills={
            "technical": ["Python", "Go", "K8s", "Docker", "PostgreSQL", "Redis", "Kafka"],
            "soft": ["团队协作", "技术方案设计", "跨团队沟通"],
        },
        certifications=["AWS Solutions Architect"],
    )


def _create_sample_jd() -> JobDescription:
    """创建示例JD"""
    from models import CompanyInfo
    return JobDescription(
        title="技术经理",
        department="技术部",
        requirements={
            "experience": "5年以上开发经验，2年以上团队管理经验",
            "skills": ["Python", "Go", "微服务架构", "云原生", "团队管理"],
            "education": "本科及以上",
        },
        responsibilities=[
            "负责技术团队的管理和建设",
            "参与核心系统架构设计和技术选型",
            "推动研发流程优化和工程效能提升",
            "指导工程师的技术成长",
        ],
        company_info=CompanyInfo(name="某知名互联网公司", industry="互联网"),
    )


def main():
    parser = argparse.ArgumentParser(
        description="简历智能面试准备系统 — 多Agent协作，定制化面试准备"
    )
    parser.add_argument("--resume", "-r", help="简历文件路径")
    parser.add_argument("--jd", "-j", help="职位描述文件路径")
    parser.add_argument("--interactive", "-i", action="store_true", help="交互式模式")
    parser.add_argument(
        "--generate-jd",
        action="store_true",
        help="通过对话生成JD（需要 --title 参数）",
    )
    parser.add_argument("--title", help="JD生成：岗位名称")
    parser.add_argument("--industry", help="JD生成：所属行业")
    parser.add_argument("--experience", help="JD生成：工作年限要求")
    parser.add_argument("--salary", help="JD生成：薪资范围")
    parser.add_argument(
        "--demo", action="store_true", help="运行快速演示（跳过交互，使用示例数据）"
    )

    args = parser.parse_args()

    if args.demo:
        _run_demo()
    elif args.interactive or (not args.resume and not args.jd and not args.generate_jd):
        interactive_mode()
    elif args.generate_jd:
        # JD生成模式
        orch = Orchestrator()
        title = args.title or "技术经理"
        industry = args.industry or "互联网"
        prompt = orch.generate_jd(
            title=title,
            industry=industry,
            experience_years=args.experience or "",
            salary_range=args.salary or "",
        )
        print(prompt)
    else:
        # 文件输入模式
        orch = Orchestrator()
        if args.resume:
            resume = parse_resume_file(args.resume)
            orch.load_resume(resume)
        if args.jd:
            with open(args.jd, "r", encoding="utf-8") as f:
                jd = parse_jd_text(f.read())
            orch.load_jd(jd)
        if orch.resume and orch.jd:
            orch.run_phase2_analysis()
            print("\n分析完成！使用 -i 参数进入交互模式完成模拟面试。")


def _run_demo():
    """快速演示模式"""
    print("\n" + "=" * 60)
    print("  演示模式：快速体验面试系统")
    print("=" * 60)

    orch = Orchestrator()
    resume = _create_sample_resume()
    jd = _create_sample_jd()
    orch.load_resume(resume)
    orch.load_jd(jd)
    orch.run_phase2_analysis()

    interviewer = orch.run_phase3_simulation()

    print(interviewer.start_interview(
        questions=orch.questions,
        candidate_name=resume.name,
        position=jd.title,
    ))

    # 快速演示：自动回答几个问题
    demo_answers = [
        "在我上一份工作中，我主导了订单系统的重构项目。当时公司业务快速增长，旧系统无法支撑每天百万级订单的处理。我作为技术负责人，首先分析了系统瓶颈，然后提出了微服务化改造方案。我带领5人团队花了3个月时间，将单体架构拆分为独立的订单、支付、库存服务。最终系统吞吐量提升了300%，故障率从每月3次降到了0。这个项目让我深刻理解了分布式系统的设计原则。",
        "有一次我提出的技术方案被团队否决了。当时我坚持用A方案，但团队倾向B方案。我没有立刻妥协，而是花了一天时间做了两个方案的对比分析，包括性能测试和风险评估数据。最后数据表明B方案更合适，我接受了这个结果并从中学到了——技术决策要靠数据说话，不是靠谁更坚持。",
        "跳",
        "我最擅长Python后端开发。在之前公司的订单系统中，我用Python的异步框架处理高并发场景，单机QPS从500提升到了3000。",
    ]

    for i, answer in enumerate(demo_answers):
        q = interviewer.get_next_question()
        if q:
            print(q)

        if answer.lower() == "跳":
            print("⏭ 跳过")
            interviewer.skip_question()
            continue

        print(f"回答: {answer[:60]}...")
        feedback = interviewer.evaluate_answer(answer)
        print(feedback)

        if interviewer.is_complete():
            break

    print(interviewer.format_comprehensive_report())
    orch.run_phase4_report()


if __name__ == "__main__":
    main()
