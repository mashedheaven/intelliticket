"""Trains the classifier like the very first start does, only much smaller, and then starts it a second time.

A tiny BERT with random weights and a few made-up tickets stand in for the real ones, so nothing is
downloaded and it takes seconds. How good the real model gets can't be seen here.

Needs torch and transformers. Run from SystemCode:  python -m pytest tests/test_classifier.py
"""

import importlib.util
import os
import shutil

import pandas as pd
import pytest

torch = pytest.importorskip("torch", reason="install the backend requirements to run the classifier tests")
transformers = pytest.importorskip("transformers", reason="install the backend requirements to run the classifier tests")

SOURCE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend", "classifier", "prediction_utils.py")
FIX = "1. **Restart it** Ping 10.0.0.5, then wait 30 seconds.\n\n2. **Call us** Ring 555-0100 or see https://example.com/2."
ISSUES = {  # how many tickets each category has. The rarest one comes first in the alphabet on purpose.
    ("Access", "Locked account"): 4, ("Network", "VPN"): 12, ("Printing", "Paper jam"): 24, ("Uncategorized", "Uncategorized"): 5
}
WORDS = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]", "broken"] + sorted(set(" ".join(sum(ISSUES, ())).lower().split()))
TINY = dict(vocab_size=len(WORDS), hidden_size=16, num_hidden_layers=1, num_attention_heads=2, intermediate_size=16)

@pytest.fixture(scope="module")
def starts(tmp_path_factory):
    """The classifier after its first start and after its second start, in a folder of their own."""
    folder = tmp_path_factory.mktemp("classifier")
    with open(SOURCE, encoding="utf-8") as file:
        source = file.read()
    full_size, small = "BertModel(BertConfig())", f"BertModel(BertConfig(**{TINY}))"  # the saved model to expect
    assert source.count(full_size) == 1
    (folder / "prediction_utils.py").write_text(source.replace(full_size, small), encoding="utf-8")

    tickets = [(f"{category} {problem} broken", category, problem, FIX) for (category, problem), count in ISSUES.items() for _ in range(count)]
    columns = ["Description", "issue category", "issue sub-category", "Resolution"]
    pd.DataFrame(tickets, columns=columns).to_excel(folder / "1000Records_incident.xlsx", sheet_name="IssueHistory", index=False)

    original = folder / "bert-base-uncased"  # found here because this is also the working directory
    transformers.BertModel(transformers.BertConfig(**TINY)).save_pretrained(original)
    (original / "vocab.txt").write_text("\n".join(WORDS))

    def start():
        spec = importlib.util.spec_from_file_location("prediction_utils", folder / "prediction_utils.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(folder)
        first = start()
        shutil.rmtree(original)  # the second start has to do without the original model
        patch.setenv("HF_HUB_OFFLINE", "1")
        yield first, start()

def test_the_second_start_gives_the_same_answers(starts):
    first, second = starts
    answers = [[start.predict(f"{category} {problem} broken", threshold=0) for category, problem in ISSUES] for start in starts]
    assert answers[0] == answers[1]
    for name, weights in first.model.state_dict().items():
        assert torch.equal(weights, second.model.state_dict()[name]), name

def test_training_leaves_its_results_behind(starts):
    saved = set(os.listdir(starts[0].MODEL_DIR))
    assert {"pytorch_model.bin", "training_progress.png", "tokenizer_config.json"} <= saved
    assert "pytorch_model.bin.tmp" not in saved

def test_rare_categories_count_for_more(starts):
    """The weights used to be in the order of how common a category is, so most categories got one meant for another."""
    model = starts[1]
    assert list(model.le_label.classes_) == ["Access", "Network", "Printing"]  # "Uncategorized" is left out
    assert model.model.class_weights.tolist() == pytest.approx([40 / 4, 40 / 12, 40 / 24])

def test_an_incomplete_model_file_is_noticed(starts):
    model = starts[1]
    path = os.path.join(model.MODEL_DIR, "half.bin")
    torch.save({name: weights for name, weights in model.model.state_dict().items() if "subclassifier" not in name}, path)
    with pytest.raises(RuntimeError, match="not complete"):
        model.TwoHeadBERTClassifier.load(path, 3, 3, model.DEVICE, model.df)

####################### SUGGESTIONS #######################

def test_suggestions_are_split_into_steps(starts, monkeypatch):
    model = starts[1]
    monkeypatch.setattr(model, "predict", lambda text: ("Network", "VPN"))
    assert model.get_category_subcategory_resolutions("x") == {
        "category": "Network", "subCategory": "VPN",
        "resolutions": ["1. **Restart it** Ping 10.0.0.5, then wait 30 seconds.", "2. **Call us** Ring 555-0100 or see https://example.com/2."]
    }

@pytest.mark.parametrize("prediction", [("Access", "Paper jam"), ("No matching category or subcategory found.",) * 2])
def test_no_suggestion(starts, monkeypatch, prediction):
    model = starts[1]
    monkeypatch.setattr(model, "predict", lambda text: prediction)
    assert model.get_category_subcategory_resolutions("x")["resolutions"] == ["No matching resolution found."]
