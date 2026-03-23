from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from agent import agent

app = FastAPI(title="Country Info Agent")


class Question(BaseModel):
    question: str


@app.get("/", response_class=HTMLResponse)
def home():
    with open("templates/index.html") as f:
        return f.read()


@app.post("/ask")
def ask(q: Question):
    if not q.question.strip():
        return {"answer": "Please ask a question about a country.", "success": False, "country": "", "fields": []}

    result = agent.invoke({
        "user_query": q.question,
        "country": "",
        "fields": [],
        "api_data": {},
        "answer": "",
        "error": ""
    })

    return {
        "answer": result["answer"],
        "country": result["country"],
        "fields": result["fields"],
        "success": result["error"] == ""
    }


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5502)
