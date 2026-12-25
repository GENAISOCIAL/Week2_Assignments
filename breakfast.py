import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

if not os.getenv("GROQ_API_KEY"):
    raise SystemExit("GROQ_API_KEY is not set. Please add it to your .env file.")

llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.7)

prompt = """Give me exactly 5 healthy breakfast ideas.
Here, healthy means high in protein or fibre, no refined sugar,
and made with common Indian home ingredients.
Reply with a numbered list only, one idea per line.
No introduction, no explanation, no extra text."""

reply = llm.invoke(prompt)

# print(reply)          # first try this once, see the full message object
print(reply.content)    # then use this, only the text