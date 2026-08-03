"""
Stage 6 - Fine-tune a transformer (MuRIL by default, or XLM-R).

Fine-tunes a pre-trained multilingual transformer on the labeled comments. MuRIL
is the primary choice because it was trained on transliterated/Romanized South
Asian text - exactly our code-mixed Nepali-English.

    python src/06_train_transformer.py            # MuRIL (default)
    python src/06_train_transformer.py xlmr        # XLM-R (secondary/fallback)

Saves the model to models/<name>/ and metrics to results/<name>_metrics.txt.
Uses the GPU if available, with a class-weighted loss for the protest/non balance.
"""

import os

# Force transformers to use PyTorch only (avoid a TensorFlow/Keras-3 import clash).
os.environ["USE_TF"] = "0"
os.environ["USE_TORCH"] = "1"
os.environ["TRANSFORMERS_NO_ADVISORY_WARNINGS"] = "1"
# Reduce VRAM fragmentation (helps GPU stability on the 6 GB laptop card).
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

import sys

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.utils.class_weight import compute_class_weight
import time
from transformers import (AutoModelForSequenceClassification, AutoTokenizer,
                          Trainer, TrainerCallback, TrainingArguments, set_seed)

import config

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

RESULTS_DIR = os.path.join(config.PROJECT_ROOT, "results")
MODELS_DIR = os.path.join(config.PROJECT_ROOT, "models")


class TextDataset(torch.utils.data.Dataset):
    def __init__(self, encodings, labels):
        self.encodings = encodings
        self.labels = labels

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, i):
        item = {k: torch.tensor(v[i]) for k, v in self.encodings.items()}
        item["labels"] = torch.tensor(self.labels[i])
        return item


class WeightedTrainer(Trainer):
    """Trainer with a class-weighted cross-entropy loss for imbalance."""
    def __init__(self, class_weights=None, **kwargs):
        super().__init__(**kwargs)
        self.class_weights = class_weights

    def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
        labels = inputs.pop("labels")
        outputs = model(**inputs)
        weight = self.class_weights.to(outputs.logits.device)
        loss = torch.nn.functional.cross_entropy(
            outputs.logits, labels, weight=weight,
            label_smoothing=config.LABEL_SMOOTHING)
        return (loss, outputs) if return_outputs else loss


def predict(trainer, dataset):
    logits = trainer.predict(dataset).predictions
    return np.argmax(logits, axis=1)


def evaluate(trainer, dataset, labels, name, lines):
    pred = predict(trainer, dataset)
    f1 = f1_score(labels, pred)
    lines.append(f"\n=== {name} (F1 = {f1:.3f}) ===")
    lines.append(classification_report(labels, pred,
                 target_names=["Non-Protest", "Protest"], digits=3))
    lines.append("confusion matrix [rows=true, cols=pred]:")
    lines.append(str(confusion_matrix(labels, pred)))
    return f1


class BreatheCallback(TrainerCallback):
    """Rest the GPU for a fraction of a second after each optimizer step so the
    card is not pegged at 100% continuously. This keeps power draw and temperature
    down, which is what trips the 6 GB laptop card into a driver crash or restart."""

    def on_step_end(self, args, state, control, **kwargs):
        if config.GPU_BREATHE_SECONDS > 0 and torch.cuda.is_available():
            torch.cuda.synchronize()
            time.sleep(config.GPU_BREATHE_SECONDS)
        return control


def main():
    set_seed(config.SPLIT_SEED)  # reproducible fine-tuning (same result each run)
    which = sys.argv[1].lower() if len(sys.argv) > 1 else "muril"
    model_name = config.XLMR_MODEL if which == "xlmr" else config.MURIL_MODEL
    out_name = "xlmr" if which == "xlmr" else "muril"
    print(f"Fine-tuning {model_name}  (device: "
          f"{'GPU' if torch.cuda.is_available() else 'CPU'})")
    if torch.cuda.is_available():
        torch.cuda.set_per_process_memory_fraction(config.GPU_MEM_FRACTION, 0)

    os.makedirs(RESULTS_DIR, exist_ok=True)
    train = pd.read_csv(config.TRAIN_CSV)
    val = pd.read_csv(config.VAL_CSV)
    test = pd.read_csv(config.TEST_CSV)

    tok = AutoTokenizer.from_pretrained(model_name)

    def encode(texts):
        return tok(list(texts), truncation=True, padding=True,
                   max_length=config.MAX_LEN)

    train_ds = TextDataset(encode(train["text"]), train["label"].tolist())
    val_ds = TextDataset(encode(val["text"]), val["label"].tolist())
    test_ds = TextDataset(encode(test["text"]), test["label"].tolist())

    weights = compute_class_weight("balanced", classes=np.array([0, 1]),
                                   y=train["label"].values)
    class_weights = torch.tensor(weights, dtype=torch.float)
    print(f"class weights (non, protest): {weights.round(3)}")

    model = AutoModelForSequenceClassification.from_pretrained(
        model_name, num_labels=2)

    args = TrainingArguments(
        output_dir=os.path.join(MODELS_DIR, f"_ckpt_{out_name}"),
        num_train_epochs=config.TRAIN_EPOCHS,
        per_device_train_batch_size=config.TRAIN_BATCH,
        per_device_eval_batch_size=config.EVAL_BATCH,
        learning_rate=config.LEARNING_RATE,
        weight_decay=config.WEIGHT_DECAY,
        warmup_ratio=config.WARMUP_RATIO,
        logging_steps=20,
        save_strategy="no",
        report_to="none",
        fp16=torch.cuda.is_available(),
        optim=config.OPTIMIZER,
        seed=config.SPLIT_SEED,
        data_seed=config.SPLIT_SEED,
    )

    trainer = WeightedTrainer(class_weights=class_weights, model=model,
                              args=args, train_dataset=train_ds,
                              callbacks=[BreatheCallback()])
    trainer.train()

    lines = [f"TRANSFORMER: {model_name}", f"train size = {len(train)}"]
    evaluate(trainer, val_ds, val["label"].values, "VALIDATION", lines)
    test_f1 = evaluate(trainer, test_ds, test["label"].values, "TEST", lines)

    report = "\n".join(lines)
    print(report)
    with open(os.path.join(RESULTS_DIR, f"{out_name}_metrics.txt"), "w",
              encoding="utf-8") as f:
        f.write(report + "\n")

    save_dir = os.path.join(MODELS_DIR, out_name)
    model.save_pretrained(save_dir)
    tok.save_pretrained(save_dir)
    print(f"\nSaved model -> models/{out_name}/")
    print(f"Saved metrics -> results/{out_name}_metrics.txt")
    print(f"\nHeadline: {out_name} TEST F1 = {test_f1:.3f}")


if __name__ == "__main__":
    main()
