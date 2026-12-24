import os
import random
import torch
import torch.nn as nn
import pandas as pd
import matplotlib.pyplot as plt
from transformers import BertTokenizer, BertModel
from sklearn.preprocessing import LabelEncoder
from torch.utils.data import TensorDataset, DataLoader, random_split

# Constants
BASE_DIR = os.path.dirname(__file__)
FILE_NAME = os.path.join(BASE_DIR, "1000Records_incident.xlsx")
MODEL_DIR = os.path.join(BASE_DIR,"saved_model")
BERT_MODEL_NAME = "bert-base-uncased"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
BATCH_SIZE = 4
NUM_EPOCHS = 4
LEARNING_RATE = 5e-5

# Load Data
df = pd.read_excel(FILE_NAME, sheet_name="IssueHistory")
employee_df = pd.read_excel(FILE_NAME, sheet_name="Employee")

# Preprocess Data
df = df.rename(columns={"Description": "text", "issue category": "label", "issue sub-category": "sublabel", "Resolution": "Action"})
df = df.dropna(subset=["text", "label", "sublabel", "Action"])
df = df[(df['label'] != 'Uncategorized') & (df['sublabel'] != 'Uncategorized')]

# Print Employee Data (Optional)
# print(employee_df.head())

# Tokenizer
if os.path.exists(MODEL_DIR):
    print(f"Loading tokenizer from {MODEL_DIR}")
    tokenizer = BertTokenizer.from_pretrained(MODEL_DIR)
else:
    print("Downloading pre-trained tokenizer...")
    tokenizer = BertTokenizer.from_pretrained(BERT_MODEL_NAME)

# Label Encoding
le_label = LabelEncoder()
le_sublabel = LabelEncoder()
df["label_enc"] = le_label.fit_transform(df["label"])
df["sublabel_enc"] = le_sublabel.fit_transform(df["sublabel"])

# Tokenization
tokens = tokenizer(df["text"].tolist(), padding=True, truncation=True, return_tensors="pt")
labels_tensor = torch.tensor(df["label_enc"].values)
sublabels_tensor = torch.tensor(df["sublabel_enc"].values)

# Dataset and Dataloader
dataset = TensorDataset(tokens["input_ids"], tokens["attention_mask"], labels_tensor, sublabels_tensor)
train_size = int(0.8 * len(dataset))
train_dataset, val_dataset = random_split(dataset, [train_size, len(dataset) - train_size])
train_dataloader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
val_dataloader = DataLoader(val_dataset, batch_size=BATCH_SIZE)


# Model Definition
class TwoHeadBERTClassifier(nn.Module):
    def __init__(self, bert_model_name, num_labels, num_sublabels, device, df):
        super().__init__()
        self.bert = BertModel.from_pretrained(bert_model_name)
        self.dropout = nn.Dropout(0.1)
        self.classifier = nn.Linear(self.bert.config.hidden_size, num_labels)
        self.subclassifier = nn.Linear(self.bert.config.hidden_size, num_sublabels)
        
        class_weights = 1.0 / df['label_enc'].value_counts(normalize=True)
        self.class_weights = torch.tensor(class_weights.values, dtype=torch.float32, device=device)

    def forward(self, input_ids, attention_mask, labels=None, sub_labels=None, token_type_ids=None):
        outputs = self.bert(input_ids=input_ids, attention_mask=attention_mask, token_type_ids=token_type_ids)
        pooled_output = self.dropout(outputs.pooler_output)
        
        logits_cat = self.classifier(pooled_output)
        logits_subcat = self.subclassifier(pooled_output)

        loss = None
        if labels is not None and sub_labels is not None:
            loss_cat = nn.functional.cross_entropy(logits_cat, labels.long(), weight=self.class_weights)
            loss_subcat = nn.functional.cross_entropy(logits_subcat, sub_labels.long())
            loss = loss_cat + loss_subcat

        return {"logits_cat": logits_cat, "logits_subcat": logits_subcat, "loss": loss}

    def save_pretrained(self, save_dir):
        os.makedirs(save_dir, exist_ok=True)
        torch.save(self.state_dict(), os.path.join(save_dir, "pytorch_model.bin"))

    @classmethod
    def from_pretrained(cls, load_directory, bert_model_name, num_labels, num_sublabels, device, df):
        model = cls(
            bert_model_name=bert_model_name,
            num_labels=num_labels,
            num_sublabels=num_sublabels,
            device=device,
            df=df
        )
        model_state_dict = torch.load(
            os.path.join(load_directory, "pytorch_model.bin"),
            map_location=device
        )
        model.load_state_dict(model_state_dict, strict=False)
        return model



# Load or Train Model
if os.path.exists(os.path.join(MODEL_DIR, "pytorch_model.bin")):
    print("✅ Found saved model. Loading...")
    model = TwoHeadBERTClassifier.from_pretrained(MODEL_DIR, BERT_MODEL_NAME, len(le_label.classes_), len(le_sublabel.classes_), DEVICE, df)
else:
    print("🛠️ No saved model found. Starting training...")
    model = TwoHeadBERTClassifier(BERT_MODEL_NAME, len(le_label.classes_), len(le_sublabel.classes_), DEVICE, df).to(DEVICE)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE)

    val_losses, val_accuracies_cat, val_accuracies_subcat = [], [], []

    for epoch in range(NUM_EPOCHS):
        model.train()
        for batch in train_dataloader:
            input_ids, attention_mask, labels, sublabels = [b.to(DEVICE) for b in batch]
            optimizer.zero_grad()
            outputs = model(input_ids, attention_mask=attention_mask, labels=labels, sub_labels=sublabels)
            outputs["loss"].backward()
            optimizer.step()

        # Validation
        model.eval()
        total_loss, correct_cat, correct_subcat = 0, 0, 0

        with torch.no_grad():
            for batch in val_dataloader:
                input_ids, attention_mask, labels, sublabels = [b.to(DEVICE) for b in batch]
                outputs = model(input_ids, attention_mask=attention_mask, labels=labels, sub_labels=sublabels)
                
                total_loss += outputs["loss"].item()
                preds_cat = torch.argmax(outputs["logits_cat"], dim=1)
                preds_subcat = torch.argmax(outputs["logits_subcat"], dim=1)
                correct_cat += (preds_cat == labels).sum().item()
                correct_subcat += (preds_subcat == sublabels).sum().item()

        avg_loss = total_loss / len(val_dataloader)
        acc_cat = correct_cat / len(val_dataset)
        acc_subcat = correct_subcat / len(val_dataset)

        print(f"Epoch {epoch+1}/{NUM_EPOCHS} | Val Loss: {avg_loss:.4f} | Cat Acc: {acc_cat:.4f} | Subcat Acc: {acc_subcat:.4f}")
        val_losses.append(avg_loss)
        val_accuracies_cat.append(acc_cat)
        val_accuracies_subcat.append(acc_subcat)

    # Save trained model
    model.save_pretrained(MODEL_DIR)
    tokenizer.save_pretrained(MODEL_DIR)

    # Plot training progress
    plt.figure(figsize=(12, 5))
    plt.subplot(1, 2, 1)
    plt.plot(range(1, NUM_EPOCHS+1), val_losses, marker='o')
    plt.title('Validation Loss')
    plt.xlabel('Epoch')
    plt.ylabel('Loss')

    plt.subplot(1, 2, 2)
    plt.plot(range(1, NUM_EPOCHS+1), val_accuracies_cat, marker='o', label='Category')
    plt.plot(range(1, NUM_EPOCHS+1), val_accuracies_subcat, marker='o', label='Sub-Category')
    plt.title('Validation Accuracy')
    plt.xlabel('Epoch')
    plt.ylabel('Accuracy')
    plt.legend()
    plt.tight_layout()
    plt.show()


# Prediction Functions
def predict(text, threshold=0.2):
    model.eval()
    inputs = tokenizer(text, padding=True, truncation=True, return_tensors="pt").to(DEVICE)
    
    with torch.no_grad():
        outputs = model(**inputs)
    
    # Get category and subcategory predictions
    cat_logits = outputs["logits_cat"]
    subcat_logits = outputs["logits_subcat"]

    
    # Get probabilities (softmax output)
    cat_probs = torch.nn.functional.softmax(cat_logits, dim=1)
    subcat_probs = torch.nn.functional.softmax(subcat_logits, dim=1)

    # Get predicted category and subcategory indices
    cat_idx = torch.argmax(cat_probs, dim=1).cpu().item()
    subcat_idx = torch.argmax(subcat_probs, dim=1).cpu().item()

    # Check if the prediction probability is below the threshold (indicating a possible mismatch)
    if cat_probs[0][cat_idx] < threshold or subcat_probs[0][subcat_idx] < threshold:
        return "No matching category or subcategory found.", "No matching category or subcategory found."
    
    # If confident, return the predicted category and subcategory
    # print(le_label.inverse_transform([cat_idx])[0])
    # print(le_sublabel.inverse_transform([subcat_idx])[0])
    return le_label.inverse_transform([cat_idx])[0], le_sublabel.inverse_transform([subcat_idx])[0]


# def get_category_subcategory_resolutions(text):
#     category, subcategory = predict(text)
#     print(text)
#     # print(predict(text))
    
#     # If no valid category/subcategory was found
#     if category == "No matching category or subcategory found.":
#         return {'category': category, 'subCategory': subcategory, 'resolutions': ["No matching resolution found."]}
    
#     # If valid category/subcategory, fetch matching resolutions
#     actions = df[(df["label"] == category) & (df["sublabel"] == subcategory)]["Action"].tolist()
#     if not actions:
#         return {'category': category, 'subCategory': subcategory, 'resolutions': ["No matching resolution found."]}
    
#     resolutions = random.choice(actions)
#     return {'category': category, 'subCategory': subcategory, 'resolutions': [resolutions]}

import random

import random

import random

import random

import random

import random

import random
import re

import random
import re

import random
import re

import re

import re

import re

import re

def get_category_subcategory_resolutions(text):
    # Predict category and subcategory based on the input text
    category, subcategory = predict(text)
    
    # If no valid category/subcategory was found
    if category == "No matching category or subcategory found.":
        return {'category': category, 'subCategory': subcategory, 'resolutions': ["No matching resolution found."]}
    
    # If valid category/subcategory, fetch matching resolutions
    actions = df[(df["label"] == category) & (df["sublabel"] == subcategory)]["Action"].tolist()
    
    # If no actions found for the category/subcategory
    if not actions:
        return {'category': category, 'subCategory': subcategory, 'resolutions': ["No matching resolution found."]}
    
    # Randomly choose one resolution action
    selected_action = random.choice(actions)
    
    # Each resolution runs from its "1. **Title**" to the next one, or to the end of the text.
    # Digits inside a step (hostnames, links, phone numbers) must not end it.
    resolution_pattern = r"\d+\.\s\*\*[^*]+\*\*.*?(?=\s\d+\.\s\*\*|\Z)"
    
    # Extract all resolutions using the pattern
    resolutions_list = re.findall(resolution_pattern, selected_action, flags=re.DOTALL)
    
    # If no resolutions were found, return a fallback
    if not resolutions_list:
        resolutions_list = ["No matching resolution found."]
    
    # Clean up any stray newlines or spaces from multi-line parts
    resolutions_list = [re.sub(r'[\n\s]+', ' ', resolution).strip() for resolution in resolutions_list]
    
    return {'category': category, 'subCategory': subcategory, 'resolutions': resolutions_list}



if __name__ == "__main__":
    issue_description = "The host is down on our monitoring solution"
    print(get_category_subcategory_resolutions(issue_description))
