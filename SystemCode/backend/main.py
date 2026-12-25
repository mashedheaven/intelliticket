from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session
from app.api.endpoints import incidents_router, comments_router, knowledge_router, categories_router, users_router, chatbot_router,issue_resolution_router,employee_router,classifier_router
from app.database import engine, get_db, Base
from app import models  # makes every table known to Base

# Create FastAPI app
app = FastAPI(
    title="ITMS API",
    description="API for PostgreSQL database operations with future classifier chatbot integration",
    version="1.0.0"
)

# Create any database tables that don't exist yet
Base.metadata.create_all(bind=engine)
print("Database connection was successful!")

# Include routers
app.include_router(incidents_router, prefix="/incidents", tags=["incidents"])
app.include_router(comments_router, prefix="/comments", tags=["comments"])
app.include_router(knowledge_router, prefix="/knowledge", tags=["knowledge"])
app.include_router(categories_router, prefix="/categories", tags=["categories"])
app.include_router(users_router, prefix="/users", tags=["users"])
app.include_router(chatbot_router, prefix="/chatbot", tags=["chatbot"])
app.include_router(issue_resolution_router,prefix="/issue-resolutions",tags=["issue_resolutions"])
app.include_router(employee_router,prefix="/employees",tags=["employees"])
app.include_router(classifier_router,prefix="/classifier",tags=["classifier"])

@app.exception_handler(SQLAlchemyError)
def database_error(request, error):
    """
    Say what went wrong without showing the SQL and the values in it.
    """
    if isinstance(error, (DataError, IntegrityError)):
        # The database refused a value, such as a missing name, so the request is what needs fixing
        reason = getattr(getattr(error.orig, "diag", None), "message_primary", None) or str(error.orig)
        return JSONResponse(status_code=400, content={"detail": f"The database refused this: {reason}"})
    if isinstance(error, OperationalError):
        return JSONResponse(status_code=503, content={"detail": "The database isn't answering"})
    raise error

@app.get("/")
def read_root():
    return {"message": "IT Service Management API is running"}

@app.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(status_code=503, detail="The database isn't answering")
    return {"status": "healthy"}

# Run the application with uvicorn if this file is executed directly
if __name__ == "__main__":
    import uvicorn
    # The API has no login, so only this computer can reach it
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
