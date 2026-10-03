import os
from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel
from pathlib import Path
import time
load_dotenv()


groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("NO GROQ API")

client = Groq(api_key= groq_api_key)

model = "openai/gpt-oss-120b"

job_description = """
A Software Developer is a professional responsible for designing, coding, testing, and maintaining software applications to meet user needs and solve business problems.  This role involves participating in the full software development lifecycle (SDLC), from analyzing requirements to deploying and supporting final products. 

Key responsibilities include:

Writing clean, efficient code using languages such as Java, C++, Python, or JavaScript.
Collaborating with cross-functional teams, including product managers, designers, and QA testers, to define specifications.
Debugging and troubleshooting existing software to improve performance, security, and scalability. 
Conducting code reviews and creating technical documentation to ensure quality standards. 
Typical qualifications require a Bachelors degree in Computer Science or a related field, along with proficiency in Agile methodologies, version control systems like Git, and database management.  Senior roles may additionally require experience with cloud platforms (AWS, Azure) and leading technical design initiatives.


"""

class JobD(BaseModel):
    role: str
    required_skills: list[str]
    preferred_skills: list[str]
    minimun_experience: float | None
    education_requirement: list[str]
    responsibilities: list[str]

    model_config = {
    "extra": "forbid"
    }

json_schema = JobD.model_json_schema()

system_prompt = f"""
You are an expert HR assistant.

Your job is to analyse job description and extract structured information from them

Return only valid json matching this schema: {json_schema}

IMPORTANT:
Do not return the schema itself.
Do not return field like "properties", "title" and "type".
fill the schema with actuaal information extracted from the job description.

If the minimum experience is not mentioned, return null.
If the information for a list is missing, return empty list.
do not invent information
"""

user_prompt = f"""
Analyse the following job description:
{job_description}
"""

message_system = {
    "role": "system",
    "content": system_prompt
}
message_user= {
    "role": "user",
    "content": user_prompt
}
response_format = {
    "type": "json_schema",
    "json_schema": {
            "name": "resume_screening",
            "strict": True,
            "schema": json_schema
        }
}
messages = [message_system, message_user]

response = client.chat.completions.create(messages=messages, model=model, response_format=response_format)

answer = response.choices[0].message.content

import json
job_data = json.loads(answer)
job = JobD(**job_data)



class MatchDetails(BaseModel):
    candidate_name: str
    matching_skills: list[str]
    missing_skills: list[str]
    experience_requirement_met: bool
    verdict: str

    model_config = {
        "extra": "forbid"
    }


class MatchResult(BaseModel):
    score: float
    details: MatchDetails

    model_config = {
        "extra": "forbid"
    }

class Experience(BaseModel):
    company: str | None = None
    role: str | None = None
    duration: str | None = None
    description: str | None = None
    skills_used: list[str] = []

class Resume(BaseModel):
    name: str | None = None
    email: str | None = None
    phone: str | None = None
    total_experience_year: float |None= None

    skills: list[str] = []
    experience: list[Experience] = []
    education: list[str] = []
    projects: list[str] = []
    certifications: list[str] = []

resume_schema = Resume.model_json_schema()

def final_score(job, resume):
    match_schema = MatchResult.model_json_schema()
    prompt = f"""
    You are a Hr recruiter.
     
    Compare the candidates resume with the job description.

    JOB DESCRIPTION:
    {job.model_dump_json(indent = 2)}

    CANDIDATE RESUME:
    {resume.model_dump_json(indent = 2)}
    return JSON matching this schema:
    {match_schema}

    GIVE ME:
    1. canditates name
    2. matching skills
    3. missing important skills
    4. Whether experience required is met.
    5. Overall match percentage from 0 to 100
    6. a short final verdict

    keep the response concise and easy to read

"""
    message = {
        "role": "user",
        "content": prompt
    }

    messages= [message]
    response_format = {
        "type": "json_object"
    }
    response = client.chat.completions.create(model= model, messages= messages, response_format= response_format)
    data = json.loads(response.choices[0].message.content)
    return MatchResult(**data)

    

from pypdf import PdfReader
from docx import Document

def read_pdf(file_path):
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        page_text = page.extract_text()
        if page_text: 
            text += page_text + "\n"
    return text

def read_doc(file_path):
    document= Document(file_path)
    text = ""
    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            text += paragraph.text + "\n"

    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    text += cell.text + "\n"
    return text

def read_resume(file_path):
    if file_path.suffix.lower() == ".pdf":
        return read_pdf(file_path)
    elif file_path.suffix.lower() == ".docx":
        return read_doc(file_path)
    else: 
        return None

def parse_resume(resume_text):
    system_prompt = f"""
    You are an expert resume parser.

    Extract information from the resume based on its meaning,
    not only based on section heading.

    Different resumes may use different headings.

    for example-
    - experience
    - professfional experience
    - work experience
    - employment
    - internship

    These may all contain relevant experience.

    Skills may also appear in the skills section, work experience, internship or projects.

    Return only valid json matchiing this schema:
    {resume_schema}

    Important rules:
    1. Do not invent information.
    2. If a value is not available, return null.
    3. If a list has no information, return any empty list.
    4. Include internships inside experience.
    5 Extract skills mentioned across the entire resume.
"""
    
    user_prompt= f"""
    Parse the following resume:

    {resume_text}
"""
    message_system = {
        "role": "system",
        "content": system_prompt
    }
    message_user = {
        "role": "user",
        "content": user_prompt
    }
    messages = [message_system, message_user]
    response_format = {
        "type": "json_object"
    }
    response = client.chat.completions.create(model = model,messages=messages, response_format=response_format)
    raw_output = response.choices[0].message.content
    data = json.loads(raw_output)
    resume = Resume(**data)
    return resume

all_results = []

resume_folder = Path("resumes")
for file_path in resume_folder.iterdir():
    if file_path.suffix.lower() not in [".pdf", ".docx"]:
        continue;
    print("\nProcessing:", file_path.name)
    resume_text = read_resume(file_path)
    parsed_resume = parse_resume(resume_text)
    time.sleep(5)
    result = final_score(job, parsed_resume)
    time.sleep(5)
    print("Score: ", result.score)
    all_results.append({
        "name": parsed_resume.name,
        "score": result.score,
        "details": result.details
    })

all_results.sort(key=lambda candidate: candidate["score"],
                 reverse = True
                 )

top2 = all_results[:2]
worst2 = all_results[-2:]

print("top 2 candidates")
for candidate in top2:
    print(candidate["name"], "- ", candidate["score"], "%" )
    print(candidate["details"])
