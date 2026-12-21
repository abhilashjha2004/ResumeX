"""NLP-based resume screening engine using TF-IDF, Cosine Similarity, and skill matching."""

import re
from typing import Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Predefined technical skills dictionary mapping canonical display names to search aliases.
# Ordered logically across languages, frameworks, databases, AI/ML, cloud/DevOps, and practices.
SKILL_SYNONYMS: Dict[str, List[str]] = {
    # Programming Languages
    "Python": ["python", "python3"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js", "ecmascript"],
    "TypeScript": ["typescript", "ts"],
    "C": ["c language", "c programming"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "c sharp", "csharp"],
    "Go": ["golang", "go language"],
    "Rust": ["rust"],
    "Ruby": ["ruby"],
    "PHP": ["php"],
    "Swift": ["swift"],
    "Kotlin": ["kotlin"],
    "Scala": ["scala"],
    "R": ["r programming", "r language"],
    "SQL": ["sql"],
    "Bash": ["bash", "shell scripting"],
    "PowerShell": ["powershell"],
    # Web & Backend Frameworks
    "FastAPI": ["fastapi", "fast api"],
    "Flask": ["flask"],
    "Django": ["django"],
    "Node.js": ["node.js", "nodejs", "node js"],
    "Express.js": ["express.js", "expressjs", "express js"],
    "React": ["react", "reactjs", "react.js"],
    "Next.js": ["next.js", "nextjs"],
    "Angular": ["angular", "angularjs"],
    "Vue.js": ["vue.js", "vuejs", "vue"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "Bootstrap": ["bootstrap", "bootstrap 5"],
    "Tailwind CSS": ["tailwind", "tailwindcss", "tailwind css"],
    "Spring Boot": ["spring boot", "springboot"],
    "ASP.NET": ["asp.net", ".net", "dotnet"],
    "REST API": ["rest api", "restful api", "rest apis", "restful"],
    "GraphQL": ["graphql"],
    # Databases
    "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"],
    "SQLite": ["sqlite", "sqlite3"],
    "MongoDB": ["mongodb", "mongo"],
    "Redis": ["redis"],
    "Elasticsearch": ["elasticsearch"],
    "Firebase": ["firebase"],
    "DynamoDB": ["dynamodb"],
    "Oracle": ["oracle db", "oracle sql"],
    "Supabase": ["supabase"],
    "SQLAlchemy": ["sqlalchemy"],
    # AI / ML / Data Science
    "Machine Learning": ["machine learning"],
    "Deep Learning": ["deep learning"],
    "Natural Language Processing": ["natural language processing", "nlp"],
    "Computer Vision": ["computer vision"],
    "Scikit-learn": ["scikit-learn", "scikit learn", "sklearn"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "Keras": ["keras"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "SciPy": ["scipy"],
    "Matplotlib": ["matplotlib"],
    "Seaborn": ["seaborn"],
    "Plotly": ["plotly"],
    "TF-IDF": ["tf-idf", "tfidf"],
    "Data Science": ["data science"],
    "Data Analysis": ["data analysis", "data analytics"],
    "Statistics": ["statistics", "statistical analysis"],
    "XGBoost": ["xgboost"],
    "Hugging Face": ["hugging face", "huggingface"],
    "LangChain": ["langchain"],
    "OpenAI API": ["openai api", "openai"],
    # Cloud, DevOps & Tools
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure", "microsoft azure"],
    "Google Cloud": ["google cloud", "gcp"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Git": ["git"],
    "GitHub": ["github"],
    "GitLab": ["gitlab"],
    "CI/CD": ["ci/cd", "ci cd", "github actions", "continuous integration"],
    "Linux": ["linux", "ubuntu"],
    "Terraform": ["terraform"],
    "Jenkins": ["jenkins"],
    "Nginx": ["nginx"],
    "Vercel": ["vercel"],
    "Uvicorn": ["uvicorn"],
    # Analytics & Engineering Practices
    "Pytest": ["pytest"],
    "Unit Testing": ["unit testing", "unit tests"],
    "Agile": ["agile"],
    "Scrum": ["scrum"],
    "Microservices": ["microservices", "microservice"],
    "System Design": ["system design"],
    "OOP": ["oop", "object oriented programming", "object-oriented programming"],
    "Data Structures": ["data structures"],
    "Algorithms": ["algorithms"],
    "Excel": ["excel", "microsoft excel", "ms excel"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
}


def _compile_skill_patterns() -> Dict[str, List[re.Pattern]]:
    """Precompile boundary-safe regex patterns for each canonical skill."""
    compiled: Dict[str, List[re.Pattern]] = {}
    for canonical, aliases in SKILL_SYNONYMS.items():
        patterns = []
        for alias in aliases:
            escaped = re.escape(alias.lower())
            # Allow trailing sentence punctuation (e.g., "Pandas.") while blocking
            # partial word/token matches like "Java" inside "JavaScript".
            pattern = re.compile(rf"(?<![a-z0-9+#]){escaped}(?![a-z0-9+#]|\.[a-z0-9])")
            patterns.append(pattern)
        compiled[canonical] = patterns
    return compiled


SKILL_PATTERNS = _compile_skill_patterns()


def preprocess_text(text: str) -> str:
    """Normalize text for TF-IDF vectorization while keeping technical tokens intact."""
    normalized = text.lower()
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip()


def extract_skills(text: str) -> List[str]:
    """Extract known technical skills from text using boundary-aware dictionary matching."""
    if not text or not text.strip():
        return []

    lowered = text.lower()
    found_skills: List[str] = []

    for canonical, patterns in SKILL_PATTERNS.items():
        if any(pattern.search(lowered) for pattern in patterns):
            found_skills.append(canonical)

    return found_skills


def calculate_similarity_score(job_description: str, resume_text: str) -> float:
    """Compute TF-IDF cosine similarity between job description and resume, scaled to 0-100."""
    clean_job = preprocess_text(job_description)
    clean_resume = preprocess_text(resume_text)

    if not clean_job or not clean_resume:
        return 0.0

    token_pattern = r"(?u)\b[a-zA-Z0-9][a-zA-Z0-9\+\#\.\-]*\b"

    try:
        vectorizer = TfidfVectorizer(
            stop_words="english",
            ngram_range=(1, 2),
            token_pattern=token_pattern,
        )
        tfidf_matrix = vectorizer.fit_transform([clean_job, clean_resume])
    except ValueError:
        # Fallback when all tokens were filtered as English stop words
        try:
            vectorizer = TfidfVectorizer(
                ngram_range=(1, 2),
                token_pattern=token_pattern,
            )
            tfidf_matrix = vectorizer.fit_transform([clean_job, clean_resume])
        except ValueError:
            return 0.0

    similarity = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])
    clamped = max(0.0, min(1.0, similarity))
    return round(clamped * 100, 2)


def get_recommendation(matching_score: float) -> str:
    """Map numeric matching score to recommendation tier."""
    if matching_score >= 75.0:
        return "Strong Match"
    if matching_score >= 50.0:
        return "Moderate Match"
    return "Low Match"


def screen_resume(job_description: str, resume_text: str) -> Dict[str, object]:
    """Run the complete NLP screening pipeline for a single resume against a job description."""
    matching_score = calculate_similarity_score(job_description, resume_text)
    required_skills = extract_skills(job_description)
    resume_skills = extract_skills(resume_text)

    resume_skill_set = set(resume_skills)
    matching_skills = [skill for skill in required_skills if skill in resume_skill_set]
    missing_skills = [skill for skill in required_skills if skill not in resume_skill_set]
    recommendation = get_recommendation(matching_score)

    return {
        "matching_score": matching_score,
        "required_skills": required_skills,
        "resume_skills": resume_skills,
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "recommendation": recommendation,
    }
