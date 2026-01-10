import torch
from transformers import BertTokenizer, BertForSequenceClassification

# Load the saved model and tokenizer
model = BertForSequenceClassification.from_pretrained('../classifier/ticket_classifier_model')
tokenizer = BertTokenizer.from_pretrained('../classifier/ticket_classifier_tokenizer')

# Define id2label mapping for predictions
id2label = {
    0: "Billing Issue",
    1: "Login Issue",
    2: "Product Issue",
    3: "Technical Support"
}

# Define function for making predictions
def predict(text):
    inputs = tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=512)
    outputs = model(**inputs)
    logits = outputs.logits
    predicted_class = torch.argmax(logits, dim=-1).item()
    predicted_label = id2label[predicted_class]
    return predicted_label

# Test the model on a new sample
sample_ticket = "Account access issue after device change"
predicted_category = predict(sample_ticket)
print(f"Predicted ticket category: {predicted_category}")
