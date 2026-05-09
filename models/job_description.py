from dataclasses import dataclass, field
from typing import List, Dict


@dataclass
class CompanyInfo:
    name: str = ""
    industry: str = ""
    size: str = ""  # e.g., "1000-5000人"
    website: str = ""
    description: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "industry": self.industry,
            "size": self.size,
            "website": self.website,
            "description": self.description
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CompanyInfo":
        return cls(
            name=data.get("name", ""),
            industry=data.get("industry", ""),
            size=data.get("size", ""),
            website=data.get("website", ""),
            description=data.get("description", "")
        )


@dataclass
class JobDescription:
    title: str = ""
    department: str = ""
    location: str = ""
    requirements: Dict[str, str] = field(default_factory=lambda: {
        "experience": "",
        "skills": "",
        "education": ""
    })
    responsibilities: List[str] = field(default_factory=list)
    company_info: CompanyInfo = field(default_factory=CompanyInfo)
    salary_range: str = ""
    raw_text: str = ""

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "department": self.department,
            "location": self.location,
            "requirements": self.requirements,
            "responsibilities": self.responsibilities,
            "company_info": self.company_info.to_dict(),
            "salary_range": self.salary_range,
            "raw_text": self.raw_text
        }

    @classmethod
    def from_dict(cls, data: dict) -> "JobDescription":
        jd = cls()
        jd.title = data.get("title", "")
        jd.department = data.get("department", "")
        jd.location = data.get("location", "")
        jd.requirements = data.get("requirements", {"experience": "", "skills": "", "education": ""})
        jd.responsibilities = data.get("responsibilities", [])
        if "company_info" in data:
            jd.company_info = CompanyInfo.from_dict(data["company_info"])
        jd.salary_range = data.get("salary_range", "")
        jd.raw_text = data.get("raw_text", "")
        return jd

    def extract_keywords(self) -> List[str]:
        keywords = []
        keywords.append(self.title)
        keywords.append(self.department)
        keywords.extend(self.responsibilities)
        if isinstance(self.requirements.get("skills"), list):
            keywords.extend(self.requirements["skills"])
        elif isinstance(self.requirements.get("skills"), str):
            keywords.append(self.requirements["skills"])
        keywords.append(self.company_info.industry)
        return list(set(keywords))
