from dataclasses import dataclass, field
from typing import List, Dict, Optional


@dataclass
class Experience:
    company: str
    title: str
    period: str  # e.g., "2020.01 - 2023.06"
    achievements: List[str] = field(default_factory=list)
    description: str = ""

    def to_dict(self) -> dict:
        return {
            "company": self.company,
            "title": self.title,
            "period": self.period,
            "achievements": self.achievements,
            "description": self.description
        }


@dataclass
class Education:
    school: str
    degree: str
    major: str
    graduation_year: str
    details: str = ""

    def to_dict(self) -> dict:
        return {
            "school": self.school,
            "degree": self.degree,
            "major": self.major,
            "graduation_year": self.graduation_year,
            "details": self.details
        }


@dataclass
class Resume:
    name: str = ""
    contact: Dict[str, str] = field(default_factory=dict)
    summary: str = ""
    experience: List[Experience] = field(default_factory=list)
    education: List[Education] = field(default_factory=list)
    skills: Dict[str, List[str]] = field(default_factory=lambda: {"technical": [], "soft": []})
    certifications: List[str] = field(default_factory=list)
    raw_text: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "contact": self.contact,
            "summary": self.summary,
            "experience": [exp.to_dict() for exp in self.experience],
            "education": [edu.to_dict() for edu in self.education],
            "skills": self.skills,
            "certifications": self.certifications,
            "raw_text": self.raw_text
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Resume":
        resume = cls()
        resume.name = data.get("name", "")
        resume.contact = data.get("contact", {})
        resume.summary = data.get("summary", "")
        resume.experience = [Experience(**exp) for exp in data.get("experience", [])]
        resume.education = [Education(**edu) for edu in data.get("education", [])]
        resume.skills = data.get("skills", {"technical": [], "soft": []})
        resume.certifications = data.get("certifications", [])
        resume.raw_text = data.get("raw_text", "")
        return resume

    def extract_keywords(self) -> List[str]:
        keywords = []
        keywords.extend(self.skills.get("technical", []))
        keywords.extend(self.skills.get("soft", []))
        for exp in self.experience:
            keywords.append(exp.title)
            keywords.append(exp.company)
            keywords.extend(exp.achievements)
        return list(set(keywords))
