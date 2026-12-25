import os
import random
import re
import torch
import torch.nn as nn
import pandas as pd
from transformers import BertConfig, BertModel, BertTokenizerFast
from sklearn.preprocessing import LabelEncoder
from torch.utils.data import DataLoader, random_split

# Constants
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FILE_NAME = os.path.join(BASE_DIR, "1000Records_incident.xlsx")
MODEL_DIR = os.path.join(BASE_DIR, "saved_model")
MODEL_FILE = os.path.join(MODEL_DIR, "pytorch_model.bin")
BERT_MODEL_NAME = "bert-base-uncased"
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
BATCH_SIZE = 4
NUM_EPOCHS = 4
LEARNING_RATE = 5e-5
NO_MATCH = "No matching category or subcategory found."
NO_RESOLUTION = "No matching resolution found."

# Load Data
df = pd.read_excel(FILE_NAME, sheet_name="IssueHistory")

# Preprocess Data
df = df.rename(columns={"Description": "text", "issue category": "label", "issue sub-category": "sublabel", "Resolution": "Action"})
df = df.dropna(subset=["text", "label", "sublabel", "Action"])
df = df[(df['label'] != 'Uncategorized') & (df['sublabel'] != 'Uncategorized')]

# Label Encoding
le_label = LabelEncoder()
le_sublabel = LabelEncoder()
df["label_enc"] = le_label.fit_transform(df["label"])
df["sublabel_enc"] = le_sublabel.fit_transform(df["sublabel"])


# Model Definition
class TwoHeadBERTClassifier(nn.Module):
    def __init__(self, bert, num_labels, num_sublabels, device, df):
        super().__init__()
        self.bert = bert
        self.dropout = nn.Dropout(0.1)
        self.classifier = nn.Linear(self.bert.config.hidden_size, num_labels)
        self.subclassifier = nn.Linear(self.bert.config.hidden_size, num_sublabels)
        
        # Rare categories count for more. value_counts() puts the most common category first,
        # but the loss looks weights up by category number, so sort them by that.
        class_weights = 1.0 / df['label_enc'].value_counts(normalize=True).sort_index()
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

    def save(self, path):
        # Only a complete file gets the real name, in case the backend is stopped while saving
        torch.save(self.state_dict(), path + ".tmp")
        os.replace(path + ".tmp", path)

    @classmethod
    def load(cls, path, num_labels, num_sublabels, device, df):
        # BertConfig() describes bert-base-uncased. The saved file has all of its weights, so
        # there is no need to download the original model first.
        model = cls(BertModel(BertConfig()), num_labels, num_sublabels, device, df)
        missing, _ = model.load_state_dict(torch.load(path, map_location=device), strict=False)
        if missing:
            raise RuntimeError(f"{path} is not complete. Delete it to train the model again.")
        return model.to(device)


def train_model(tokenizer):
    def make_batch(tickets):
        """Pads a batch to its own longest ticket. Padding all to the longest one takes twice as long."""
        texts, labels, sublabels = zip(*tickets)
        tokens = tokenizer(list(texts), padding=True, truncation=True, return_tensors="pt")
        return tokens["input_ids"], tokens["attention_mask"], torch.tensor(labels), torch.tensor(sublabels)

    # Dataset and Dataloader
    dataset = list(zip(df["text"], df["label_enc"], df["sublabel_enc"]))
    train_size = int(0.8 * len(dataset))
    train_dataset, val_dataset = random_split(dataset, [train_size, len(dataset) - train_size])
    train_dataloader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True, collate_fn=make_batch)
    val_dataloader = DataLoader(val_dataset, batch_size=BATCH_SIZE, collate_fn=make_batch)

    bert = BertModel.from_pretrained(BERT_MODEL_NAME)
    model = TwoHeadBERTClassifier(bert, len(le_label.classes_), len(le_sublabel.classes_), DEVICE, df).to(DEVICE)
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

    # Save trained model. The model file goes last, because the next start only looks for that one.
    tokenizer.save_pretrained(MODEL_DIR)
    save_training_chart(val_losses, val_accuracies_cat, val_accuracies_subcat)
    model.save(MODEL_FILE)
    return model


def save_training_chart(val_losses, val_accuracies_cat, val_accuracies_subcat):
    """Saves the training progress as a picture. A window would keep the backend waiting until somebody closes it."""
    from matplotlib.figure import Figure

    epochs = range(1, len(val_losses) + 1)
    figure = Figure(figsize=(12, 5), layout="tight")
    loss, accuracy = figure.subplots(1, 2)
    loss.plot(epochs, val_losses, marker='o')
    loss.set(title='Validation Loss', xlabel='Epoch', ylabel='Loss')
    accuracy.plot(epochs, val_accuracies_cat, marker='o', label='Category')
    accuracy.plot(epochs, val_accuracies_subcat, marker='o', label='Sub-Category')
    accuracy.set(title='Validation Accuracy', xlabel='Epoch', ylabel='Accuracy')
    accuracy.legend()
    figure.savefig(os.path.join(MODEL_DIR, "training_progress.png"))


# Load or Train Model
if os.path.exists(MODEL_FILE):
    print("Found saved model. Loading...")
    tokenizer = BertTokenizerFast.from_pretrained(MODEL_DIR)
    model = TwoHeadBERTClassifier.load(MODEL_FILE, len(le_label.classes_), len(le_sublabel.classes_), DEVICE, df)
else:
    print("No saved model found. Training one now, which can take a while. This only happens once.")
    tokenizer = BertTokenizerFast.from_pretrained(BERT_MODEL_NAME)
    model = train_model(tokenizer)
model.eval()


# Prediction Functions
def predict(text, threshold=0.2):
    inputs = tokenizer(text, padding=True, truncation=True, return_tensors="pt").to(DEVICE)
    
    with torch.no_grad():
        outputs = model(**inputs)
    
    # Get probabilities (softmax output)
    cat_probs = torch.nn.functional.softmax(outputs["logits_cat"], dim=1)
    subcat_probs = torch.nn.functional.softmax(outputs["logits_subcat"], dim=1)

    # Get predicted category and subcategory indices
    cat_idx = torch.argmax(cat_probs, dim=1).cpu().item()
    subcat_idx = torch.argmax(subcat_probs, dim=1).cpu().item()

    # Check if the prediction probability is below the threshold (indicating a possible mismatch)
    if cat_probs[0][cat_idx] < threshold or subcat_probs[0][subcat_idx] < threshold:
        return NO_MATCH, NO_MATCH
    
    # If confident, return the predicted category and subcategory
    return le_label.inverse_transform([cat_idx])[0], le_sublabel.inverse_transform([subcat_idx])[0]


def get_category_subcategory_resolutions(text):
    # Predict category and subcategory based on the input text
    category, subcategory = predict(text)
    
    # If no valid category/subcategory was found
    if category == NO_MATCH:
        return {'category': category, 'subCategory': subcategory, 'resolutions': [NO_RESOLUTION]}
    
    # If valid category/subcategory, fetch matching resolutions
    actions = df[(df["label"] == category) & (df["sublabel"] == subcategory)]["Action"].tolist()
    
    # If no actions found for the category/subcategory
    if not actions:
        return {'category': category, 'subCategory': subcategory, 'resolutions': [NO_RESOLUTION]}
    
    # Randomly choose one resolution action
    selected_action = random.choice(actions)
    
    # Each resolution runs from its "1. **Title**" to the next one, or to the end of the text.
    # Digits inside a step (hostnames, links, phone numbers) must not end it.
    resolution_pattern = r"\d+\.\s\*\*[^*]+\*\*.*?(?=\s\d+\.\s\*\*|\Z)"
    
    # Extract all resolutions using the pattern
    resolutions_list = re.findall(resolution_pattern, selected_action, flags=re.DOTALL)
    
    # If no resolutions were found, return a fallback
    if not resolutions_list:
        resolutions_list = [NO_RESOLUTION]
    
    # Clean up any stray newlines or spaces from multi-line parts
    resolutions_list = [re.sub(r'[\n\s]+', ' ', resolution).strip() for resolution in resolutions_list]
    
    return {'category': category, 'subCategory': subcategory, 'resolutions': resolutions_list}


if __name__ == "__main__":
    issue_description = "The host is down on our monitoring solution"
    print(get_category_subcategory_resolutions(issue_description))
