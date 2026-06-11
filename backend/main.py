from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database.init_db import init_database
from routers import balance, thermodynamics, equilibrium

app = FastAPI(title="Chemistry Teaching Tool", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(balance.router, prefix="/api")
app.include_router(thermodynamics.router, prefix="/api")
app.include_router(equilibrium.router, prefix="/api")


@app.on_event("startup")
def startup():
    init_database()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
