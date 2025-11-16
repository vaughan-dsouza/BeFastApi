from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database import init_db
from app.routes import users, posts


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Startup logic ---
    init_db()
    print("✅ Database initialized")

    yield  # <-- the app runs while paused here

    # --- Shutdown logic (optional) ---
    print("🛑 App shutting down...")


app = FastAPI(
    title="FastAPI Auth + Posts API",
    lifespan=lifespan
)

# Allow requests from your frontend
origins = ["http://localhost:5173"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include your routers
app.include_router(users.router)
app.include_router(posts.router)


@app.get("/me")
def me():
    return {"message": "Authenticated FastAPI backend!"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=4000, reload=True)
