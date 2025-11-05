from fastapi import FastAPI
import uvicorn

app = FastAPI()

@app.get("/")
def hello():
    return {"message": "Hello World! Test 123"}

@app.get("/test")
def test():
    return {"status": "working"}

if __name__ == "__main__":
    print("Starting server on http://localhost:8001")
    uvicorn.run(app, host="0.0.0.0", port=8001, access_log=True)
