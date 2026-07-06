# 제이나이

# 1. 라이브러리 불러오기
from dotenv import load_dotenv
from google import genai

# 2. .env 파일의 환경변수를 불러오기
load_dotenv()

# 3. 클라이언트 생성 (환경변수 GEMINI_API_KEY를 자동으로 읽어옴)
client = genai.Client()

resp = client.models.generate_content(model="gemini-2.5-flash", contents="안녕")
print(resp.text)


# OPENAI
# 1. 라이브러리 불러오기
from dotenv import load_dotenv
from openai import OpenAI

# 2. .env 파일의 환경변수를 불러오기
load_dotenv()

# 3. 클라이언트 생성 (환경변수 OPENAI_API_KEY를 자동으로 읽어옴)
client = OpenAI()

resp = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "user", "content": "안녕"}
    ]
)
print(resp.choices[0].message.content)
