import re
from functools import lru_cache

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# A compact, editable starter vocabulary. Extend it for your target industries.
SKILL_ALIASES = {
    "python": ["python"],
    "sql": ["sql", "structured query language"],
    "excel": ["excel", "microsoft excel", "spreadsheet"],
    "power bi": ["power bi", "powerbi"],
    "tableau": ["tableau"],
    "machine learning": ["machine learning", "ml"],
    "deep learning": ["deep learning"],
    "natural language processing": ["natural language processing", "nlp"],
    "computer vision": ["computer vision", "opencv"],
    "data analysis": ["data analysis", "data analytics", "analyzing data"],
    "statistics": ["statistics", "statistical analysis"],
    "pandas": ["pandas"],
    "numpy": ["numpy"],
    "scikit-learn": ["scikit-learn", "sklearn"],
    "tensorflow": ["tensorflow"],
    "pytorch": ["pytorch"],
    "llm": ["large language model", "llm", "generative ai"],
    "rag": ["retrieval augmented generation", "rag"],
    "fastapi": ["fastapi"],
    "flask": ["flask"],
    "api development": ["rest api", "api development", "apis"],
    "git": ["git", "github"],
    "docker": ["docker"],
    "cloud": ["aws", "azure", "google cloud", "cloud computing"],
    "communication": ["communication", "client communication", "stakeholder communication"],
    "project management": ["project management", "project coordination"],
    "business analysis": ["business analysis", "business analyst", "requirements gathering"],
    "jira": ["jira"],
    "testing": ["software testing", "qa testing", "quality assurance", "test cases"],
    "troubleshooting": ["troubleshooting", "technical support"],
    "leadership": ["leadership", "team management"],
    "html/css": ["html", "css"],
    "javascript": ["javascript"],
    "java": ["java"],
}


def _contains_phrase(text: str, phrase: str) -> bool:
    pattern = r"(?<![a-z0-9])" + re.escape(phrase.lower()) + r"(?![a-z0-9])"
    return re.search(pattern, text.lower()) is not None


def extract_skills(text: str) -> list[str]:
    lowered = text.lower()
    found = []
    for canonical, aliases in SKILL_ALIASES.items():
        if any(_contains_phrase(lowered, alias) for alias in aliases):
            found.append(canonical)
    return sorted(found)


@lru_cache(maxsize=1)
def _load_embedding_model():
    """Load on first use; downloads the small model on first run."""
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer("all-MiniLM-L6-v2")


def semantic_similarity(resume: str, job: str) -> tuple[float, str]:
    """Use sentence embeddings; gracefully fall back to TF-IDF if unavailable."""
    try:
        model = _load_embedding_model()
        vectors = model.encode([resume[:12000], job[:12000]], normalize_embeddings=True)
        score = float(np.dot(vectors[0], vectors[1]))
        return max(0.0, min(100.0, score * 100)), "Sentence Transformers (all-MiniLM-L6-v2)"
    except Exception:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform([resume, job])
        score = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
        return score * 100, "TF-IDF fallback"


def _experience_signal(resume: str, job: str) -> tuple[float, str]:
    resume_years = [int(x) for x in re.findall(r"(?<!\d)(\d{1,2})\+?\s+years?", resume.lower())]
    job_years = [int(x) for x in re.findall(r"(?<!\d)(\d{1,2})\+?\s+years?", job.lower())]
    if not job_years:
        return 70.0, "The job description did not state a clear number of years; experience score is neutral."
    required = max(job_years)
    if not resume_years:
        return 35.0, f"The job asks for approximately {required}+ years, but no explicit years-of-experience phrase was detected in the resume."
    candidate = max(resume_years)
    score = min(100.0, candidate / max(required, 1) * 100)
    return score, f"Detected approximately {candidate} years in the resume versus {required} years in the job description. Please verify the extraction."


def analyze_match(resume_text: str, job_text: str) -> dict:
    resume = resume_text.lower()
    job = job_text.lower()
    resume_skills = set(extract_skills(resume))
    job_skills = set(extract_skills(job))
    # If no dictionary skill appears in the JD, don't invent a skill score.
    if job_skills:
        matched = sorted(resume_skills & job_skills)
        missing = sorted(job_skills - resume_skills)
        skill_score = len(matched) / len(job_skills) * 100
    else:
        matched, missing, skill_score = [], [], 0.0

    semantic_score, semantic_method = semantic_similarity(resume_text, job_text)
    experience_score, experience_note = _experience_signal(resume_text, job_text)
    overall = (0.40 * skill_score + 0.35 * semantic_score + 0.15 * experience_score + 0.10 * _education_signal(resume, job))
    overall = round(overall, 1)
    skill_score = round(skill_score, 1)
    semantic_score = round(semantic_score, 1)
    experience_score = round(experience_score, 1)

    if overall >= 80:
        interpretation = "Strong alignment. Review the remaining gaps and ensure your resume provides evidence for the matched requirements."
    elif overall >= 60:
        interpretation = "Moderate alignment. You have relevant overlap, but targeted edits or additional evidence could improve the fit."
    elif overall >= 40:
        interpretation = "Partial alignment. Focus on the highest-priority requirements and consider adjacent roles."
    else:
        interpretation = "Limited detected alignment. Check that the correct resume and complete job description were provided, then review the role requirements."

    recommendations = []
    if missing:
        recommendations.append("Address the missing requirements where you genuinely have the skill; otherwise, plan a learning project or course.")
        recommendations.append("Add concrete project or work examples that demonstrate the matched skills, rather than listing skills alone.")
    if semantic_score < 55:
        recommendations.append("Tailor your summary and experience bullets to the responsibilities and terminology of this vacancy without copying claims you cannot support.")
    if experience_score < 60:
        recommendations.append("Make relevant internships, freelance projects, volunteering and measurable responsibilities easy to find.")
    recommendations.append("Use a simple, text-readable layout with standard headings such as Experience, Education, Skills and Projects.")
    recommendations.append("Keep dates, job titles and contact details consistent, and proofread the final document.")
    return {
        "overall_score": overall,
        "skill_score": skill_score,
        "semantic_score": semantic_score,
        "experience_score": experience_score,
        "matched_skills": matched,
        "missing_skills": missing,
        "resume_skills": sorted(resume_skills),
        "job_skills": sorted(job_skills),
        "interpretation": interpretation,
        "experience_note": experience_note,
        "semantic_method": semantic_method,
        "recommendations": recommendations,
    }


def _education_signal(resume: str, job: str) -> float:
    education_terms = ["bachelor", "b.tech", "btech", "degree", "master", "diploma", "phd"]
    required = [term for term in education_terms if term in job]
    if not required:
        return 70.0
    return 100.0 if any(term in resume for term in required) else 30.0


ROLE_PROFILES = {
    "Junior Data Analyst": ["python", "sql", "excel", "power bi", "tableau", "data analysis", "statistics", "pandas"],
    "AI / Machine Learning Associate": ["python", "machine learning", "deep learning", "natural language processing", "computer vision", "scikit-learn", "tensorflow", "pytorch"],
    "AI Business Analyst": ["business analysis", "communication", "python", "sql", "data analysis", "project management", "llm"],
    "QA / Software Testing Analyst": ["testing", "jira", "sql", "python", "communication", "troubleshooting", "git"],
    "Technical Support Analyst": ["troubleshooting", "communication", "cloud", "sql", "jira", "windows", "api development"],
    "Junior Python Developer": ["python", "api development", "fastapi", "flask", "sql", "git", "docker"],
    "Project / Technology Coordinator": ["project management", "communication", "leadership", "business analysis", "jira"],
}


def recommend_roles(profile_text: str) -> list[dict]:
    candidate = set(extract_skills(profile_text))
    if not candidate:
        return []
    results = []
    for title, required in ROLE_PROFILES.items():
        overlap = candidate.intersection(required)
        score = round(len(overlap) / len(required) * 100)
        if score:
            reason = "Relevant detected skills: " + ", ".join(sorted(overlap)) + "."
            results.append({"title": title, "score": score, "reason": reason})
    return sorted(results, key=lambda item: item["score"], reverse=True)[:5]
