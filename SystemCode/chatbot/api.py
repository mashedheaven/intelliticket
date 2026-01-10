from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Dict
from transformers import BertTokenizer, BertForSequenceClassification, BertConfig
from sklearn.preprocessing import LabelEncoder
from safetensors.torch import load_file
import torch
import pandas as pd

app = FastAPI()

clarification_questions = {
    "issue_details": "Can you provide more details about the issue you're facing?",
    "device_info": "Which device are you using?",
    "error_code": "Do you have any error code or screenshot?"
}

# ----------------- Data Models -----------------

class IssueData(BaseModel):
    name: str
    email: str
    issue: str
    extra_info: Dict = {}

class PriorityRequest(BaseModel):
    urgency: str
    impact: str

class AgentRequest(BaseModel):
    support_group: str
    agent_level: str

class UrgencyRequest(BaseModel):
    urgency: str

class ImpactRequest(BaseModel):
    impact: str

class MissingInfoResponse(BaseModel):
    missing: bool
    clarifications: List[str]
    title: str

# ----------------- Endpoints -----------------

@app.post("/missinginfo", response_model=MissingInfoResponse)
def check_missing_info(data: IssueData):
    missing_fields = []
    if len(data.issue) < 20:
        missing_fields.append("issue_details")
    if "error" not in data.issue.lower():
        missing_fields.append("error_code")

    if missing_fields:
        return MissingInfoResponse(
            missing=True,
            clarifications=[clarification_questions[field] for field in missing_fields],
            title="Clarification Needed"
        )

    return MissingInfoResponse(
        missing=False,
        clarifications=[],
        title="Information Complete"
    )

@app.post("/category")
def category(data: IssueData):
    try:
        df_incidents = pd.read_excel("incident.xlsx", sheet_name=0)
        df_incidents['issue category'] = df_incidents['issue category'].astype(str).str.strip()
        le = LabelEncoder()
        le.fit(df_incidents['issue category'])
        label_map = {i: label for i, label in enumerate(le.classes_)}

        MODEL_DIR = "saved_model"
        config = BertConfig.from_pretrained(MODEL_DIR)
        model = BertForSequenceClassification(config)
        model.load_state_dict(load_file(f"{MODEL_DIR}/model.safetensors"))
        tokenizer = BertTokenizer.from_pretrained(MODEL_DIR)

        inputs = tokenizer(data.issue, return_tensors="pt", truncation=True, padding=True, max_length=128)
        outputs = model(**inputs)
        pred = torch.argmax(outputs.logits, dim=1)
        predicted_category = label_map[pred.item()]

        return {"category": predicted_category}
    except Exception as e:
        print(f"[ERROR] {e}")
        return {"category": "Technical Support"}

@app.post("/urgency")
def urgency(data: UrgencyRequest):
    allowed = {"Low", "Moderate", "High", "Critical"}
    if data.urgency not in allowed:
        return {"error": "Invalid urgency level."}
    return {"urgency": data.urgency}

@app.post("/impact")
def impact(data: ImpactRequest):
    allowed = {"Low", "Medium", "High"}
    if data.impact not in allowed:
        return {"error": "Invalid impact level."}
    return {"impact": data.impact}

@app.post("/supportgrp")
def supportgrp(data: IssueData):
    return {"support_group": "Tech Support"}

@app.post("/priority")
def priority(data: PriorityRequest):
    if data.urgency == 'Low' and data.impact == 'Low':
        return {"priority": "Low"}
    elif data.urgency == 'Low' and data.impact == 'Medium':
        return {"priority": "Low"}
    elif data.urgency == 'Low' and data.impact == 'High':
        return {"priority": "Moderate"}
    elif data.urgency == 'Moderate' and data.impact == 'Low':
        return {"priority": "Low"}
    elif data.urgency == 'Moderate' and data.impact == 'Medium':
        return {"priority": "Moderate"}
    elif data.urgency == 'Moderate' and data.impact == 'High':
        return {"priority": "High"}
    elif data.urgency == 'High' and data.impact == 'Low':
        return {"priority": "Moderate"}
    elif data.urgency == 'High' and data.impact == 'Medium':
        return {"priority": "High"}
    elif data.urgency == 'High' and data.impact == 'High':
        return {"priority": "Critical"}
    elif data.urgency == 'Critical' and data.impact == 'Low':
        return {"priority": "High"}
    elif data.urgency == 'Critical' and data.impact == 'Medium':
        return {"priority": "Critical"}
    elif data.urgency == 'Critical' and data.impact == 'High':
        return {"priority": "Critical"}

@app.post("/agentlevel")
def agentlevel(data: Dict[str, str]):
    priority = data.get("priority", "Low")
    if priority == "Low" or priority == "Moderate":
        return {"agent_level": "L1"}
    elif priority == "High":
        return {"agent_level": "L2"}
    else:
        return {"agent_level": "L3"}

@app.post("/agent")
def agent(data: AgentRequest):
    if data.support_group == "Tech Support" and data.agent_level == "Senior":
        return {"agent": "John Doe"}
    return {"agent": "Jane Smith"}

@app.post("/resolution")
def resolution(data: IssueData):
    return {
        "resolution": (
            "Your access was restricted due to an admin error. We have resolved your issue. "
            "Please follow the steps provided.\n"
            "Step 1: Log into your email.\n"
            "Step 2. Click on the link that has been sent.\n"
            "Step 3: Log into your account with your existing credentials."
        )
    }