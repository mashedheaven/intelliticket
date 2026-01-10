# Common utilities (e.g., logger)
# utils.py
import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from typing import Optional

def setup_logging():
    """Set up logging configuration"""
    log_level = os.getenv("LOG_LEVEL", "INFO")
    log_dir = os.getenv("LOG_DIR", "logs")
    log_file = os.path.join(log_dir, "app.log")
    
    # Create logs directory if it doesn't exist
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # Configure logging
    logging.basicConfig(
        level=getattr(logging, log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            RotatingFileHandler(
                log_file, maxBytes=10485760, backupCount=5
            ),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Reduce verbosity of common libraries
    logging.getLogger("uvicorn").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)

def get_logger(name: Optional[str] = None) -> logging.Logger:
    """Get a logger for the specified name"""
    return logging.getLogger(name)

def format_response(data, message: str = None, success: bool = True):
    """Format a standardized API response"""
    response = {
        "success": success,
        "data": data
    }
    if message:
        response["message"] = message
    return response
