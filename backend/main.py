from fastapi import FastAPI

app = FastAPI(title="FundingFinder API")


@app.get("/health")
def health():
    return {"status": "ok"}
